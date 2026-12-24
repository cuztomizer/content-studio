#!/usr/bin/env python3
"""Audible-audio QA gate for studio videos.

Fails (exit 1) when a video has no audio stream, leaves more than 0.5 s of
the picture with no audio under it (audio that starts late, ends early, has
gaps or is cut off), is silent or near-silent, has long silent stretches, or
misses the loudness / true-peak targets.

Hard gates added after doubled-audio, overlap, language-bleed, and duration
mismatches shipped:
- video and audio durations must match within 0.15 s
- more than one audio stream fails (patched intros muxed on top of a mix)
- cold-open (0:00-0:20) splice clicks / dropouts fail
- optional --timeline fails overlapping TTS beats
- optional --expected-lang / --asr flags wrong-language bleed and doubled
  opening phrases

Uses ffprobe + ffmpeg. ASR uses faster-whisper when installed.

Usage:
  python3 audio_qa.py final.mp4 [--target-lufs -14] [--tolerance 1.0]
        [--max-true-peak -1.0] [--max-silence 2.5] [--json report.json]
        [--timeline tts_timeline.json] [--expected-lang en|es] [--asr]
"""
import argparse, json, os, re, struct, subprocess, sys, tempfile

# Seconds of picture allowed with no audio under it, at the start or in total.
MAX_AUDIO_GAP_S = 0.5
# Hard duration-match gate: fail when picture and audio lengths differ by more.
MAX_DURATION_DELTA_S = 0.15
DURATION_EPSILON_S = 1e-6
# The coverage check resamples to this rate before astats counts samples.
COUNT_RATE = 48000
COLD_OPEN_S = 20.0
CLICK_RATE = 48000
# Isolated high-frequency impulse: splice click, not a speech/music attack.
CLICK_IMPULSE = 0.25
CLICK_RMS_RATIO = 6.0
CLICK_NEIGHBOR_RATIO = 10.0
CLICK_DEDUPE_S = 0.008
# Persistent DC / hard-cut step that stays offset after the jump.
DC_STEP_JUMP = 0.22
DC_STEP_DELTA = 0.18
DROPOUT_MIN_S = 0.030
DROPOUT_MAX_S = 0.120
DROPOUT_RMS = 0.008
AUDIBLE_RMS = 0.02
LANG_PROB_MIN = 0.55

TTS_START_KEYS = (
    "tts_start_sec", "tts_start", "voice_start_sec", "voice_start",
    "audio_start_sec", "audio_start",
)
TTS_END_KEYS = (
    "tts_end_sec", "tts_end", "voice_end_sec", "voice_end",
    "audio_end_sec", "audio_end",
)
START_KEYS = (
    "start_sec", "start", "start_s", "start_time", "startTime", "t_start",
    "begin", "from", "offset",
)
END_KEYS = (
    "end_sec", "end", "end_s", "end_time", "endTime", "t_end", "stop", "to",
)
START_MS_KEYS = ("start_ms", "startMs", "t_start_ms")
END_MS_KEYS = ("end_ms", "endMs", "t_end_ms")
BEAT_LIST_KEYS = (
    "tts_timeline", "tts_beats", "ttsBeats", "voice_beats", "voiceBeats",
    "timeline", "beats", "segments", "cues", "lines", "items", "tracks",
)

ENGLISH_MARKERS = {
    "the", "and", "you", "this", "that", "with", "from", "have", "they",
    "what", "when", "your", "about", "would", "there", "their", "which",
    "because", "into", "than", "then", "these", "those", "been", "were",
    "was", "are", "isn't", "aren't", "don't", "doesn't", "didn't", "can't",
    "won't", "it's", "that's", "there's", "here's", "we're", "they're",
    "i'm", "you're", "he's", "she's", "we've", "they've", "i've",
    "hello", "please", "thanks", "thank", "because", "before", "after",
    "where", "while", "whose", "whom", "being", "does", "did", "will",
    "shall", "should", "could", "must", "might", "every", "each",
}
SPANISH_MARKERS = {
    "el", "la", "los", "las", "una", "unos", "unas", "del", "que", "por",
    "para", "como", "pero", "porque", "está", "estan", "están", "también",
    "tambien", "muy", "más", "mas", "hay", "fue", "fueron", "cuando",
    "donde", "quién", "quien", "este", "esta", "estos", "estas", "ese",
    "esa", "hola", "gracias", "señor", "senor", "señora", "senora",
    "nosotros", "ellos", "ellas", "usted", "ustedes", "nuestro", "nuestra",
    "tiene", "tienen", "hacer", "puede", "pueden", "después", "despues",
    "antes", "sobre", "entre", "hasta", "desde", "sin", "ya", "sí",
}


def run(cmd):
    # ffmpeg reads keys from stdin while it runs ('q' stops it), so it must
    # never see the caller's stdin, such as a list of files piped to a loop.
    return subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def run_bytes(cmd):
    return subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL)


def probe(path):
    p = run(["ffprobe", "-v", "error", "-show_entries",
             "stream=index,codec_type,codec_name,channels,sample_rate,start_time,duration"
             ":stream_disposition=attached_pic:format=duration",
             "-of", "json", path])
    if p.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {p.stderr.strip()}")
    return json.loads(p.stdout)


def seconds(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def frame_times(path, video):
    """(time, length) of every frame the file shows, from its packets.

    Packets flagged D are frames an edit list hides (a stream-copy cut), so
    they are skipped.
    """
    p = run(["ffprobe", "-v", "error", "-select_streams", str(video.get("index", "v:0")),
             "-show_entries", "packet=pts_time,duration_time,flags", "-of", "csv=p=0", path])
    frames = []
    for line in p.stdout.splitlines():
        pts, frame_length, flags = (line.split(",") + ["", ""])[:3]
        if "D" in flags or seconds(pts) is None:
            continue
        frames.append((seconds(pts), seconds(frame_length) or 0.0))
    return frames


def picture_span(path, video):
    """(start, end) of the picture in seconds on the file's own clock, or None.

    The end is the later of the stream's recorded length and the end of its
    last frame. Either alone can fall short. In MP4 the recorded length is
    the sum of the decode steps, which stops before the last frame when a
    variable frame rate meets B-frames. ffprobe lists only the packets it can
    read, so the frames of a cut file look complete. MKV, WebM and a file
    written to a pipe record no stream length, so their frames decide. Never
    the file's duration, which a longer audio track or a late subtitle
    stretches past the last frame.
    """
    start, length = seconds(video.get("start_time")), seconds(video.get("duration"))
    frames = frame_times(path, video)
    if not frames:
        return (start, start + length) if start is not None and length else None
    first = start if start is not None else min(t for t, _ in frames)
    end = max(t + d for t, d in frames)
    if start is not None and length:
        end = max(end, start + length)
    return first, end


def audio_seconds_between(path, start, end):
    """Seconds of the first audio stream whose samples fall from start to end.

    -copyts keeps the file's own clock, so the times from ffprobe line up, and
    atrim drops every sample outside the picture before astats counts them.
    When the audio format changes part way (MPEG-TS parts joined with cat),
    ffmpeg starts a new filter graph and astats prints one count per graph,
    so the counts are resampled to one rate and added up.
    """
    p = run(["ffmpeg", "-hide_banner", "-nostats", "-copyts", "-i", path, "-map", "0:a:0",
             "-af", f"atrim=start={start:.6f}:end={end:.6f},aresample={COUNT_RATE},astats",
             "-f", "null", "-"])
    if p.returncode != 0:
        last = p.stderr.strip().splitlines()[-1:] or ["no output"]
        raise RuntimeError(f"ffmpeg exited {p.returncode}: {last[0]}")
    # Only astats' own log lines: ffmpeg also prints the file's tags, and a
    # tag could carry the same words.
    counts = re.findall(r"^\[Parsed_astats_\d+ @ [^\]]+\] Number of samples: (\d+)\s*$",
                        p.stderr, re.M)
    if not counts:
        raise RuntimeError(
            f"ffmpeg printed no count for {start:.2f}-{end:.2f} s, where the picture is. "
            "Either no audio overlaps the picture, or this ffmpeg's astats prints no count.")
    return sum(int(c) for c in counts) / COUNT_RATE


def decoded_audio_seconds(path):
    """Decoded length of the first audio stream, in seconds."""
    p = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0",
             "-af", f"aresample={COUNT_RATE},astats", "-f", "null", "-"])
    if p.returncode != 0:
        last = p.stderr.strip().splitlines()[-1:] or ["no output"]
        raise RuntimeError(f"ffmpeg exited {p.returncode}: {last[0]}")
    counts = re.findall(r"^\[Parsed_astats_\d+ @ [^\]]+\] Number of samples: (\d+)\s*$",
                        p.stderr, re.M)
    if not counts:
        raise RuntimeError("ffmpeg printed no sample count for the audio stream.")
    return sum(int(c) for c in counts) / COUNT_RATE


def check_coverage(report, path, audio, video):
    """Fail when part of the picture has no audio samples under it.

    The silence checks only see samples that exist, so a track that starts
    late, ends early, has gaps or is cut off mid-file looks clean to them.
    Only samples inside the picture's time span count, so audio that plays
    before or after the picture cannot make up for a gap within it.
    """
    a_start, v_start = seconds(audio.get("start_time")), seconds(video.get("start_time"))
    lead = None if a_start is None or v_start is None else a_start - v_start
    report["audio_start_offset_s"] = None if lead is None else round(lead, 3)
    span = picture_span(path, video)
    if not span or span[1] <= span[0]:
        report["video_duration_s"] = None
        report["checks"]["audio_covers_picture"] = False
        report["failures"].append(
            "COULD NOT READ THE PICTURE LENGTH: ffprobe gave no duration or frame times "
            "for the video stream.")
        return
    picture = span[1] - span[0]
    report["video_duration_s"] = round(picture, 3)
    try:
        heard = audio_seconds_between(path, *span)
    except RuntimeError as e:
        report["checks"]["audio_covers_picture"] = False
        report["failures"].append(f"COULD NOT COUNT AUDIO SAMPLES: {e}")
        return
    report["audio_under_picture_s"] = round(heard, 3)
    covered = True
    if lead is not None and lead > MAX_AUDIO_GAP_S:
        covered = False
        report["failures"].append(
            f"AUDIO STARTS LATE: the audio starts {lead:.2f} s after the picture "
            f"(max {MAX_AUDIO_GAP_S} s).")
    if heard - picture > MAX_AUDIO_GAP_S:
        # Only samples inside the picture's span are counted, so this means the
        # count is wrong, for example a clock that restarts part way.
        covered = False
        report["failures"].append(
            f"AUDIO COUNT DOES NOT ADD UP: {heard:.2f} s of audio counted under {picture:.2f} s "
            "of picture. The file's clock may restart part way (parts joined with cat); "
            "re-export the final as one MP4 and run the check again.")
    if picture - heard > MAX_AUDIO_GAP_S:
        covered = False
        report["failures"].append(
            f"AUDIO SHORTER THAN PICTURE: {heard:.2f} s of audio under {picture:.2f} s of picture "
            f"(max {MAX_AUDIO_GAP_S} s short). The mix is short or has gaps, it is offset from "
            "the picture, or the file is cut off.")
    audio_length = seconds(audio.get("duration"))
    if audio_length and audio_length - picture > MAX_AUDIO_GAP_S:
        report["warnings"].append(
            f"AUDIO LONGER THAN PICTURE: {audio_length:.2f} s of audio for {picture:.2f} s of "
            "picture. Not a failure on its own; check the picture is not cut short.")
    report["checks"]["audio_covers_picture"] = covered


def check_extra_audio_streams(report, audio_streams):
    count = len(audio_streams)
    report["audio_stream_count"] = count
    ok = count == 1
    report["checks"]["single_audio_stream"] = ok
    if count > 1:
        report["failures"].append(
            f"EXTRA AUDIO STREAMS: the file has {count} audio streams (max 1). "
            "A patched intro muxed on top of the mix, or leftover source audio on a dub, "
            "leaves a second track. Rebuild from clean stems and keep one mixed stream.")
    elif count < 1:
        report["checks"]["single_audio_stream"] = False


def audio_duration_seconds(path, audio):
    recorded = seconds(audio.get("duration"))
    if recorded and recorded > 0:
        return recorded
    return decoded_audio_seconds(path)


def check_duration_match(report, path, audio, video, max_delta):
    """Fail when picture length and audio length differ by more than max_delta."""
    picture = report.get("video_duration_s")
    if picture is None:
        span = picture_span(path, video)
        if not span or span[1] <= span[0]:
            report["checks"]["duration_match"] = False
            report["failures"].append(
                "VIDEO/AUDIO DURATION MISMATCH: could not read the picture length.")
            return
        picture = span[1] - span[0]
        report["video_duration_s"] = round(picture, 3)
    try:
        audio_length = audio_duration_seconds(path, audio)
    except RuntimeError as e:
        report["checks"]["duration_match"] = False
        report["failures"].append(f"VIDEO/AUDIO DURATION MISMATCH: could not read audio length: {e}")
        return
    report["audio_duration_s"] = round(audio_length, 3)
    delta = abs(picture - audio_length)
    report["duration_delta_s"] = round(delta, 3)
    # Round to milliseconds so an exact 0.15 s mismatch is not lost to binary
    # float noise such as 0.15000000000000036.
    ok = round(delta, 3) <= max_delta + DURATION_EPSILON_S
    report["checks"]["duration_match"] = ok
    if not ok:
        report["failures"].append(
            f"VIDEO/AUDIO DURATION MISMATCH: picture {picture:.2f} s vs audio {audio_length:.2f} s "
            f"(delta {delta:.2f} s, max {max_delta:.2f} s).")


def decode_cold_open_samples(path, seconds_limit=COLD_OPEN_S):
    p = run_bytes(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0",
                   "-t", f"{seconds_limit:.3f}", "-ac", "1", "-ar", str(CLICK_RATE),
                   "-f", "s16le", "-"])
    if p.returncode != 0:
        err = (p.stderr or b"").decode("utf-8", "replace").strip().splitlines()[-1:] or ["no output"]
        raise RuntimeError(f"ffmpeg exited {p.returncode}: {err[0]}")
    data = p.stdout or b""
    n = len(data) // 2
    if n < 3:
        raise RuntimeError("cold-open decode produced no audio samples")
    samples = struct.unpack("<" + "h" * n, data[: n * 2])
    return [s / 32768.0 for s in samples]


def _rms(chunk):
    if not chunk:
        return 0.0
    return (sum(x * x for x in chunk) / len(chunk)) ** 0.5


def _mean(chunk):
    if not chunk:
        return 0.0
    return sum(chunk) / len(chunk)


def find_clicks(samples):
    """Flag isolated splice clicks, not speech consonants or music attacks.

    A real click is a brief high-frequency impulse: the second difference
    spikes far above the local RMS and the surrounding neighborhood, then the
    waveform returns. A plosive or orchestral attack stays loud after the
    onset, so it does not return and is ignored. Detections inside one 8 ms
    window collapse to a single hit.
    """
    if len(samples) < 8:
        return []
    rms_win = max(int(0.008 * CLICK_RATE), 1)
    neigh = max(int(0.012 * CLICK_RATE), 1)
    local = max(int(0.0005 * CLICK_RATE), 1)
    pre_n = max(int(0.002 * CLICK_RATE), 1)
    post_a = max(int(0.0015 * CLICK_RATE), 1)
    post_b = max(int(0.004 * CLICK_RATE), 1)
    dedupe = max(int(CLICK_DEDUPE_S * CLICK_RATE), 1)
    d2 = [0.0, 0.0]
    for i in range(2, len(samples)):
        d2.append(abs(samples[i] - 2 * samples[i - 1] + samples[i - 2]))
    hits = []
    last_hit = -dedupe
    i = 2
    while i < len(samples) - 2:
        impulse = d2[i]
        # Peak-pick first so a multi-sample transient is one candidate.
        if impulse < CLICK_IMPULSE or impulse < d2[i - 1] or impulse < d2[i + 1]:
            i += 1
            continue
        rms = _rms(samples[max(0, i - rms_win): min(len(samples), i + rms_win)]) + 1e-6
        if impulse < CLICK_RMS_RATIO * rms:
            i += 1
            continue
        left = d2[max(2, i - neigh): max(2, i - local)]
        right = d2[min(len(d2), i + local): min(len(d2), i + neigh)]
        neighbor = left + right
        neighbor_med = sorted(neighbor)[len(neighbor) // 2] if neighbor else 1e-6
        isolated = impulse >= CLICK_NEIGHBOR_RATIO * max(neighbor_med, 1e-6)
        pre = samples[max(0, i - pre_n): max(0, i - 2)]
        post = samples[min(len(samples), i + post_a): min(len(samples), i + post_b)]
        pre_rms = _rms(pre)
        post_rms = _rms(post)
        returns = abs(post_rms - pre_rms) < 0.08 or post_rms < pre_rms * 1.8
        if isolated and returns and i - last_hit >= dedupe:
            hits.append({
                "time_s": round(i / CLICK_RATE, 3),
                "impulse": round(impulse, 4),
                "kind": "click",
            })
            last_hit = i
            i += dedupe
            continue
        i += 1
    return hits


def find_dc_steps(samples):
    """Flag a hard DC / splice step that stays offset after the jump."""
    pre = max(int(0.020 * CLICK_RATE), 1)
    guard = max(int(0.002 * CLICK_RATE), 1)
    hop = max(int(0.002 * CLICK_RATE), 1)
    hits = []
    i = pre
    last_hit = -pre
    while i < len(samples) - pre:
        before = samples[i - pre: i - guard]
        after = samples[i + guard: i + pre]
        jump = abs(_mean(after) - _mean(before))
        if jump >= DC_STEP_JUMP:
            earlier = samples[i - pre - pre: i - pre] if i >= pre + pre else before
            later = samples[i + pre: i + pre + pre] if i + pre + pre <= len(samples) else after
            persist = abs(_mean(earlier) - _mean(before)) < 0.08 and abs(_mean(later) - _mean(after)) < 0.08
            local = max(
                abs(samples[j] - samples[j - 1])
                for j in range(max(1, i - guard), min(len(samples), i + guard))
            )
            if persist and local >= DC_STEP_DELTA and i - last_hit >= pre:
                hits.append({
                    "time_s": round(i / CLICK_RATE, 3),
                    "jump": round(jump, 4),
                    "kind": "dc_step",
                })
                last_hit = i
                i += pre
                continue
        i += hop
    return hits


def find_dropouts(samples):
    win = max(int(CLICK_RATE * 0.010), 1)
    windows = []
    for i in range(0, len(samples) - win + 1, win):
        chunk = samples[i:i + win]
        rms = (sum(x * x for x in chunk) / len(chunk)) ** 0.5
        windows.append(rms)
    hits = []
    i = 0
    while i < len(windows):
        if windows[i] > DROPOUT_RMS:
            i += 1
            continue
        j = i
        while j < len(windows) and windows[j] <= DROPOUT_RMS:
            j += 1
        dur = (j - i) * 0.010
        before = windows[i - 1] if i > 0 else 0.0
        after = windows[j] if j < len(windows) else 0.0
        if (DROPOUT_MIN_S <= dur <= DROPOUT_MAX_S
                and before >= AUDIBLE_RMS and after >= AUDIBLE_RMS):
            hits.append({"start_s": round(i * 0.010, 3), "dur_s": round(dur, 3)})
        i = j
    return hits


def check_cold_open(report, path):
    try:
        samples = decode_cold_open_samples(path)
    except RuntimeError as e:
        report["checks"]["cold_open_clean"] = False
        report["failures"].append(f"COULD NOT SCAN THE COLD OPEN: {e}")
        return
    clicks = find_clicks(samples)
    steps = find_dc_steps(samples)
    dropouts = find_dropouts(samples)
    report["cold_open_clicks"] = clicks
    report["cold_open_dc_steps"] = steps
    report["cold_open_dropouts"] = dropouts
    ok = not clicks and not steps and not dropouts
    report["checks"]["cold_open_clean"] = ok
    if clicks:
        times = ", ".join(f"{c['time_s']}s" for c in clicks)
        report["failures"].append(
            f"COLD-OPEN SPLICE DISCONTINUITY: abrupt click(s) in 0:00-0:20 at {times}. "
            "Rebuild the intro from clean stems; do not splice a patched intro onto muxed audio.")
    if steps:
        times = ", ".join(f"{c['time_s']}s" for c in steps)
        report["failures"].append(
            f"COLD-OPEN SPLICE DISCONTINUITY: DC/hard-cut step(s) in 0:00-0:20 at {times}. "
            "Rebuild the intro from clean stems; do not splice a patched intro onto muxed audio.")
    if dropouts:
        spans = ", ".join(f"{d['start_s']}+{d['dur_s']}s" for d in dropouts)
        report["failures"].append(
            f"COLD-OPEN SPLICE DISCONTINUITY: short dropout(s) in 0:00-0:20 at {spans}.")


def numeric(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        if re.fullmatch(r"-?\d+(\.\d+)?", text):
            return float(text)
        parts = text.split(":")
        if 2 <= len(parts) <= 3 and all(re.fullmatch(r"\d+(\.\d+)?", p) for p in parts):
            seconds_total = 0.0
            for part in parts:
                seconds_total = seconds_total * 60 + float(part)
            return seconds_total
    return None


def is_visual_beats_document(payload):
    if not isinstance(payload, dict):
        return False
    beats = payload.get("beats")
    if not isinstance(beats, list) or not beats:
        return False
    sample = next((b for b in beats if isinstance(b, dict)), None)
    if sample is None:
        return False
    return bool(
        payload.get("schema_version")
        or sample.get("visual")
        or sample.get("tts_audio")
        or sample.get("spoken")
    )


def beat_bounds(beat, visual_beats=False):
    if not isinstance(beat, dict):
        return None
    start = end = None
    for key in TTS_START_KEYS:
        if key in beat:
            start = numeric(beat.get(key))
            if start is not None:
                break
    for key in TTS_END_KEYS:
        if key in beat:
            end = numeric(beat.get(key))
            if end is not None:
                break
    # Visual beats.json may carry output times on the beat itself. Never read
    # visual.start_sec / visual.end_sec: those are source-clip times.
    if start is None:
        for key in START_KEYS:
            if key in beat:
                start = numeric(beat.get(key))
                if start is not None:
                    break
    if end is None:
        for key in END_KEYS:
            if key in beat:
                end = numeric(beat.get(key))
                if end is not None:
                    break
    if start is None:
        for key in START_MS_KEYS:
            if key in beat:
                ms = numeric(beat.get(key))
                if ms is not None:
                    start = ms / 1000.0
                    break
    if end is None:
        for key in END_MS_KEYS:
            if key in beat:
                ms = numeric(beat.get(key))
                if ms is not None:
                    end = ms / 1000.0
                    break
    if start is None or end is None:
        return None
    return start, end


def extract_beats(payload):
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return None
    for key in BEAT_LIST_KEYS:
        value = payload.get(key)
        if isinstance(value, list):
            return value
        if isinstance(value, dict):
            nested = extract_beats(value)
            if nested is not None:
                return nested
    audio = payload.get("audio")
    if isinstance(audio, dict):
        nested = extract_beats(audio)
        if nested is not None:
            return nested
    return None


def load_timeline_beats(path):
    try:
        with open(path, encoding="utf-8") as fh:
            payload = json.load(fh)
    except FileNotFoundError as e:
        raise RuntimeError(f"timeline file not found: {path}") from e
    except json.JSONDecodeError as e:
        raise RuntimeError(f"timeline JSON is invalid: {e}") from e
    beats = extract_beats(payload)
    if not beats:
        raise RuntimeError(
            "timeline JSON has no beat list (expected tts_timeline, beats, timeline, segments, or a list).")
    visual_beats = is_visual_beats_document(payload)
    parsed = []
    missing = 0
    for i, beat in enumerate(beats):
        bounds = beat_bounds(beat if isinstance(beat, dict) else {}, visual_beats=visual_beats)
        if bounds is None:
            missing += 1
            continue
        start, end = bounds
        label = ""
        if isinstance(beat, dict):
            label = str(beat.get("beat_id") or beat.get("id") or beat.get("spoken") or "")[:40]
        parsed.append({"index": i, "start": start, "end": end, "label": label})
    if visual_beats and missing:
        # Valid visual beats.json may omit output times. Skip rather than fail.
        return {"skipped": True, "reason": "visual beats.json has no complete TTS timeline",
                "beats": parsed}
    if missing:
        raise RuntimeError(f"timeline beat is missing start/end times ({missing} incomplete).")
    if not parsed:
        raise RuntimeError("timeline JSON has no usable TTS start/end times.")
    parsed.sort(key=lambda b: (b["start"], b["end"], b["index"]))
    return parsed


def check_timeline_overlap(report, path):
    try:
        loaded = load_timeline_beats(path)
    except RuntimeError as e:
        report["checks"]["tts_timeline_clear"] = False
        report["failures"].append(f"TTS TIMELINE UNREADABLE: {e}")
        return
    if isinstance(loaded, dict) and loaded.get("skipped"):
        report["checks"]["tts_timeline_clear"] = None
        report["warnings"].append(
            "TTS TIMELINE SKIPPED: visual beats.json has no complete output TTS times. "
            "Pass an explicit tts_timeline.json with tts_start_sec/tts_end_sec.")
        return
    beats = loaded
    report["timeline_beats"] = len(beats)
    overlaps = []
    for beat in beats:
        if beat["end"] < beat["start"]:
            overlaps.append(
                f"beat {beat['index']} has negative duration "
                f"({beat['start']:.3f}-{beat['end']:.3f})")
        elif beat["end"] == beat["start"]:
            overlaps.append(f"beat {beat['index']} has zero duration at {beat['start']:.3f}s")
    for prev, nxt in zip(beats, beats[1:]):
        slack = nxt["start"] - prev["end"]
        if prev["end"] > nxt["start"] or slack < 0:
            overlaps.append(
                f"beat {prev['index']} ends at {prev['end']:.3f}s after beat {nxt['index']} "
                f"starts at {nxt['start']:.3f}s (slack {slack:.3f}s)")
    ok = not overlaps
    report["checks"]["tts_timeline_clear"] = ok
    report["timeline_overlaps"] = overlaps
    if overlaps:
        report["failures"].append("TTS BEATS OVERLAP: " + "; ".join(overlaps))


def tokenize(text):
    return re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ']+", text or "")


def language_bleed(transcript, expected_lang):
    words = [w.lower() for w in tokenize(transcript)]
    if expected_lang == "es":
        hits = [w for w in words if w in ENGLISH_MARKERS and w not in SPANISH_MARKERS]
        return hits
    if expected_lang == "en":
        hits = [w for w in words if w in SPANISH_MARKERS and w not in ENGLISH_MARKERS]
        return hits
    return []


def repeated_opening_phrase(transcript):
    """Flag doubled intro speech, not short rhetorical hook repetition.

    Immediate repeats of 1-3 words ("No. No.") and non-adjacent callbacks
    ("Doom wins. Doom always wins.") pass. An opening phrase of 4+ words that
    repeats immediately, or a 5+ word phrase that repeats back-to-back later
    in the cold open, fails.
    """
    words = [w.lower() for w in tokenize(transcript)]
    if len(words) < 8:
        return None
    max_n = min(12, len(words) // 2)
    for n in range(max_n, 3, -1):
        if words[:n] == words[n:n * 2]:
            return " ".join(words[:n])
    for n in range(max_n, 4, -1):
        for i in range(0, len(words) - 2 * n + 1):
            if words[i:i + n] == words[i + n:i + 2 * n]:
                return " ".join(words[i:i + n])
    return None


def faster_whisper_available():
    try:
        import faster_whisper  # noqa: F401
        return True
    except ImportError:
        return False


def transcribe_cold_open(path, expected_lang=None):
    """Transcribe the cold open with language auto-detect.

    Forcing language=expected_lang would push Whisper to hallucinate the
    expected language during wrong-language bleed, so language stays None.
    """
    from faster_whisper import WhisperModel
    wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    wav.close()
    try:
        p = run(["ffmpeg", "-hide_banner", "-nostats", "-y", "-i", path, "-map", "0:a:0",
                 "-t", f"{COLD_OPEN_S:.3f}", "-ac", "1", "-ar", "16000", wav.name])
        if p.returncode != 0:
            raise RuntimeError("could not extract cold-open WAV for ASR")
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        segments, info = model.transcribe(wav.name, language=None)
        text = " ".join(seg.text.strip() for seg in segments if seg.text).strip()
        detected = getattr(info, "language", None)
        probability = getattr(info, "language_probability", None)
        return {
            "text": text,
            "language": detected,
            "language_probability": probability,
        }
    finally:
        try:
            os.unlink(wav.name)
        except OSError:
            pass


def check_asr(report, path, expected_lang, force_asr, fixture_text):
    want = bool(force_asr or expected_lang or fixture_text is not None
                or faster_whisper_available())
    if not want:
        report["checks"]["cold_open_asr"] = None
        return
    transcript = fixture_text
    detected_lang = None
    detected_prob = None
    if transcript is None:
        if not faster_whisper_available():
            report["checks"]["cold_open_asr"] = False
            report["failures"].append(
                "ASR REQUESTED BUT UNAVAILABLE: install faster-whisper or pass --asr-fixture.")
            return
        try:
            asr = transcribe_cold_open(path, expected_lang)
        except Exception as e:
            report["checks"]["cold_open_asr"] = False
            report["failures"].append(f"COULD NOT RUN COLD-OPEN ASR: {e}")
            return
        transcript = asr.get("text") or ""
        detected_lang = asr.get("language")
        detected_prob = asr.get("language_probability")
    report["cold_open_transcript"] = transcript
    if detected_lang:
        report["cold_open_language"] = detected_lang
        report["cold_open_language_probability"] = detected_prob
    failures_before = len(report["failures"])
    repeated = repeated_opening_phrase(transcript)
    if repeated:
        report["failures"].append(
            f"DOUBLED OPENING PHRASE: cold-open ASR repeats '{repeated}'.")
    if expected_lang:
        bleed = language_bleed(transcript, expected_lang)
        report["language_bleed_tokens"] = bleed
        if bleed:
            shown = ", ".join(sorted(set(bleed))[:12])
            report["failures"].append(
                f"WRONG-LANGUAGE BLEED: expected {expected_lang}, heard {shown}.")
        if (detected_lang and detected_lang != expected_lang
                and (detected_prob is None or float(detected_prob) >= LANG_PROB_MIN)):
            report["failures"].append(
                f"WRONG-LANGUAGE BLEED: expected {expected_lang}, ASR detected "
                f"{detected_lang} (p={detected_prob}).")
    report["checks"]["cold_open_asr"] = len(report["failures"]) == failures_before


def read_fixture(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--target-lufs", type=float, default=-14.0)
    ap.add_argument("--tolerance", type=float, default=1.0)
    ap.add_argument("--max-true-peak", type=float, default=-1.0)
    ap.add_argument("--max-silence", type=float, default=2.5,
                    help="longest allowed silent stretch in seconds")
    ap.add_argument("--silence-db", type=float, default=-45.0)
    ap.add_argument("--max-duration-delta", type=float, default=MAX_DURATION_DELTA_S,
                    help="max allowed abs(video_duration - audio_duration) in seconds")
    ap.add_argument("--timeline",
                    help="explicit TTS timeline JSON (tts_timeline.json); overlapping beats fail")
    ap.add_argument("--expected-lang", choices=("en", "es"),
                    help="expected spoken language for the cold-open ASR check")
    ap.add_argument("--asr", action="store_true",
                    help="run cold-open ASR even when faster-whisper is absent (then fail closed)")
    ap.add_argument("--asr-fixture",
                    help="use this transcript text file instead of running faster-whisper")
    ap.add_argument("--json")
    a = ap.parse_args()

    report = {"file": a.video, "checks": {}, "failures": [], "warnings": []}
    if a.json:
        # Replace any older report first, so a run that stops part way (for
        # example with ffmpeg missing) leaves a FAIL, not a stale PASS.
        with open(a.json, "w") as fh:
            json.dump(dict(report, passed=False, error="audio QA did not finish"), fh, indent=2)
    try:
        info = probe(a.video)
    except (OSError, RuntimeError, ValueError) as e:
        report["error"] = str(e)
        report["failures"].append(f"COULD NOT READ THE FILE: {e}")
        return finish(report, a)
    duration = float(info.get("format", {}).get("duration", 0) or 0)
    audio = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
    video = [s for s in info.get("streams", []) if s.get("codec_type") == "video"
             and not (s.get("disposition") or {}).get("attached_pic")]
    report["duration_s"] = round(duration, 3)
    report["checks"]["audio_stream_present"] = bool(audio)
    if not audio:
        report["failures"].append("NO AUDIO STREAM: the file is silent.")
        return finish(report, a)

    check_extra_audio_streams(report, audio)

    # Audio covers the picture (skipped for audio-only files such as a mix)
    if video:
        check_coverage(report, a.video, audio[0], video[0])
        check_duration_match(report, a.video, audio[0], video[0], a.max_duration_delta)

    check_cold_open(report, a.video)

    if a.timeline:
        check_timeline_overlap(report, a.timeline)

    fixture_text = None
    if a.asr_fixture:
        try:
            fixture_text = read_fixture(a.asr_fixture)
        except OSError as e:
            report["failures"].append(f"ASR FIXTURE UNREADABLE: {e}")
            report["checks"]["cold_open_asr"] = False
            fixture_text = ""
    check_asr(report, a.video, a.expected_lang, a.asr, fixture_text)

    # Loudness + true peak (EBU R128)
    p = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.video, "-map", "0:a:0",
             "-af", "ebur128=peak=true", "-f", "null", "-"])
    err = p.stderr
    summary = err[err.rfind("Summary:"):] if "Summary:" in err else err
    m_i = re.search(r"I:\s+(-?[\d\.]+|-inf)\s+LUFS", summary)
    m_p = re.search(r"Peak:\s+(-?[\d\.]+|-inf)\s+dBFS", summary)
    lufs = float(m_i.group(1)) if m_i and m_i.group(1) != "-inf" else float("-inf")
    tp = float(m_p.group(1)) if m_p and m_p.group(1) != "-inf" else float("-inf")
    report["integrated_lufs"] = lufs
    report["true_peak_dbtp"] = tp

    if lufs == float("-inf") or lufs < -50:
        report["failures"].append(f"SILENT OR NEAR-SILENT AUDIO: integrated loudness {lufs} LUFS.")
    elif abs(lufs - a.target_lufs) > a.tolerance:
        report["failures"].append(
            f"LOUDNESS OFF TARGET: {lufs} LUFS (target {a.target_lufs} +/- {a.tolerance}).")
    if tp > a.max_true_peak:
        report["failures"].append(f"TRUE PEAK TOO HIGH: {tp} dBTP (max {a.max_true_peak}).")

    # Silence stretches
    p = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.video, "-map", "0:a:0",
             "-af", f"silencedetect=noise={a.silence_db}dB:d=0.5", "-f", "null", "-"])
    if p.returncode != 0:
        # A failed run prints no silences, which would read as none found.
        report["failures"].append(f"COULD NOT RUN THE SILENCE CHECK: ffmpeg exited {p.returncode}.")
    starts =[float(x) for x in re.findall(r"silence_start:\s*(-?[\d\.]+)", p.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d\.]+)", p.stderr)]
    spans = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else duration
        spans.append({"start": round(s, 2), "end": round(e, 2), "dur": round(e - s, 2)})
    report["silences"] = spans
    silent_total = sum(s["dur"] for s in spans)
    if duration and silent_total / duration > 0.9:
        report["failures"].append("AUDIO IS SILENT FOR >90% OF THE VIDEO.")
    long_spans = [s for s in spans if s["dur"] > a.max_silence]
    if long_spans:
        report["failures"].append(
            "LONG SILENT STRETCH(ES): " + ", ".join(f"{s['start']}-{s['end']}s" for s in long_spans))
    return finish(report, a)


def finish(report, a):
    report["passed"] = not report["failures"]
    text = json.dumps(report, indent=2)
    if a.json:
        open(a.json, "w").write(text)
    print(text)
    print("AUDIO QA:", "PASS" if report["passed"] else "FAIL")
    sys.exit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
