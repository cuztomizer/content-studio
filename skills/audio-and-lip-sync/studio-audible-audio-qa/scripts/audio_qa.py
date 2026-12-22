#!/usr/bin/env python3
"""Audible-audio QA gate for studio videos.

Fails (exit 1) when a video has no audio stream, has audio that starts late,
ends early or is cut off before the picture ends, is silent or near-silent,
has long silent stretches, or misses the loudness / true-peak targets.
Uses only ffprobe + ffmpeg (astats, ebur128, silencedetect).

Usage:
  python3 audio_qa.py final.mp4 [--target-lufs -14] [--tolerance 1.0]
        [--max-true-peak -1.0] [--max-silence 2.5] [--json report.json]
"""
import argparse, json, re, subprocess, sys

# Seconds of picture allowed with no audio under it, at the start or in total.
MAX_AUDIO_GAP_S = 0.5


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    p = run(["ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type,codec_name,channels,sample_rate,start_time,duration"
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


def decoded_audio_seconds(path, sample_rate):
    """Length of the first audio stream as decoded, from its sample count."""
    if not sample_rate:
        raise RuntimeError("ffprobe gave no sample rate for the audio stream")
    p = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0",
             "-af", "astats", "-f", "null", "-"])
    counts = re.findall(r"Number of samples:\s*(\d+)", p.stderr)
    if p.returncode != 0 or not counts:
        last = p.stderr.strip().splitlines()[-1:] or ["no output"]
        raise RuntimeError(f"ffmpeg exited {p.returncode} without a sample count: {last[0]}")
    return int(counts[-1]) / sample_rate


def check_coverage(report, path, audio, video, format_duration):
    """Fail when part of the picture has no audio samples under it.

    The silence checks only see samples that exist, so a track that starts
    late, ends early or is cut off mid-file looks clean to them.
    """
    picture = seconds(video.get("duration")) or format_duration
    a_start, v_start = seconds(audio.get("start_time")), seconds(video.get("start_time"))
    lead = None if a_start is None or v_start is None else a_start - v_start
    report["video_duration_s"] = round(picture, 3)
    report["audio_start_offset_s"] = None if lead is None else round(lead, 3)
    try:
        heard = decoded_audio_seconds(path, seconds(audio.get("sample_rate")))
    except RuntimeError as e:
        report["checks"]["audio_covers_picture"] = False
        report["failures"].append(f"COULD NOT COUNT AUDIO SAMPLES: {e}")
        return
    report["audio_decoded_s"] = round(heard, 3)
    covered = True
    if lead is not None and lead > MAX_AUDIO_GAP_S:
        covered = False
        report["failures"].append(
            f"AUDIO STARTS LATE: the audio starts {lead:.2f} s after the picture "
            f"(max {MAX_AUDIO_GAP_S} s).")
    if picture - heard > MAX_AUDIO_GAP_S:
        covered = False
        report["failures"].append(
            f"AUDIO SHORTER THAN PICTURE: {heard:.2f} s of audio for {picture:.2f} s of picture "
            f"(max {MAX_AUDIO_GAP_S} s short). The mix is short or has gaps, or the file is cut off.")
    elif heard - picture > MAX_AUDIO_GAP_S:
        report["warnings"].append(
            f"AUDIO LONGER THAN PICTURE: {heard:.2f} s of audio for {picture:.2f} s of picture. "
            "Not a failure; check the picture is not cut short.")
    report["checks"]["audio_covers_picture"] = covered


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--target-lufs", type=float, default=-14.0)
    ap.add_argument("--tolerance", type=float, default=1.0)
    ap.add_argument("--max-true-peak", type=float, default=-1.0)
    ap.add_argument("--max-silence", type=float, default=2.5,
                    help="longest allowed silent stretch in seconds")
    ap.add_argument("--silence-db", type=float, default=-45.0)
    ap.add_argument("--json")
    a = ap.parse_args()

    report = {"file": a.video, "checks": {}, "failures": [], "warnings": []}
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

    # Audio covers the picture (skipped for audio-only files such as a mix)
    if video:
        check_coverage(report, a.video, audio[0], video[0], duration)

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
    starts = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d\.]+)", p.stderr)]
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
