#!/usr/bin/env python3
"""Audible-audio QA gate for studio videos.

Fails (exit 1) when a video has no audio stream, is silent or near-silent,
has long silent stretches, or misses the loudness / true-peak targets.
Uses only ffprobe + ffmpeg (ebur128, silencedetect).

Usage:
  python3 audio_qa.py final.mp4 [--target-lufs -14] [--tolerance 1.0]
        [--max-true-peak -1.0] [--max-silence 2.5] [--json report.json]
"""
import argparse, json, re, subprocess, sys


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    p = run(["ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type,codec_name,channels,sample_rate:format=duration",
             "-of", "json", path])
    if p.returncode != 0:
        raise SystemExit(f"ffprobe failed: {p.stderr.strip()}")
    return json.loads(p.stdout)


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

    report = {"file": a.video, "checks": {}, "failures": []}
    info = probe(a.video)
    duration = float(info.get("format", {}).get("duration", 0) or 0)
    audio = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
    report["duration_s"] = round(duration, 3)
    report["checks"]["audio_stream_present"] = bool(audio)
    if not audio:
        report["failures"].append("NO AUDIO STREAM: the file is silent.")
        return finish(report, a)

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
