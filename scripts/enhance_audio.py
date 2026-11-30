#!/usr/bin/env python3
"""Enhance the D6 video narration: denoise, EQ, compress, loudnorm (2-pass),
then speed up delivery by exactly 1.10x (atempo, pitch-preserving).

Outputs:
  download/enhanced_voice/01..05  (enhanced team voice clips, 48 kHz WAV)
  /tmp/work/segA_enh.wav          (enhanced audio of original video 0 -> 189.30)
  /tmp/work/segCD_enh.wav         (enhanced audio of original video 249.067 -> end)

The 1.10x factor is the single source of truth for video re-timing:
video segments are sped by setpts=PTS/1.10 so audio stays in sync.
"""
import json
import os
import subprocess
import sys

UP = "/home/z/my-project/upload"
DL = "/home/z/my-project/download/enhanced_voice"
WORK = "/tmp/work"
SPEED = "1.10"
SR = 48000

# Speech cleanup + polish chain (before loudness normalization).
CLEAN = (
    "highpass=f=85,"
    "afftdn=nr=14:nf=-26,"
    "equalizer=f=200:t=q:w=0.9:g=-2.0,"
    "equalizer=f=3200:t=q:w=1.4:g=2.0,"
    "acompressor=threshold=-19dB:ratio=2.6:attack=12:release=170:makeup=3.5"
)
LN_TARGET = "I=-16:TP=-1.5:LRA=11"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-3000:])
        raise SystemExit(f"FAILED: {' '.join(cmd[:8])}...")
    return r


def measure(wav):
    """Pass 1 of loudnorm: measure input loudness."""
    r = run([
        "ffmpeg", "-hide_banner", "-i", wav, "-af",
        f"{CLEAN},loudnorm={LN_TARGET}:print_format=json",
        "-f", "null", "-",
    ])
    out = r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1]
    return json.loads(out)


def enhance(src, dst, gain_probe_only=False):
    """2-pass loudnorm + tempo change. Returns output duration."""
    # decode source to raw wav first so both passes see identical input
    tmp = dst + ".src.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-ar", str(SR), "-ac", "1", tmp])
    m = measure(tmp)
    ln = (
        f"loudnorm={LN_TARGET}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
        f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
        f"offset={m['target_offset']}:linear=true"
    )
    af = f"{CLEAN},{ln},atempo={SPEED},aresample={SR}"
    run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", af,
         "-ar", str(SR), "-ac", "1", dst])
    os.remove(tmp)
    d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", dst], capture_output=True, text=True)
    return float(d.stdout.strip())


def dur_of(path):
    d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    return float(d.stdout.strip())


def main():
    os.makedirs(DL, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)

    clips = [
        ("01_Ammar_Opening.m4a", "01_Ammar_Opening_enh.wav"),
        ("02_Aashir_D5_Findings.opus", "02_Aashir_D5_Findings_enh.wav"),
        ("03_Yasir_D6_Changes.opus", "03_Yasir_D6_Changes_enh.wav"),
        ("04_AbdurRehman_Demo.opus", "04_AbdurRehman_Demo_enh.wav"),
        ("05_Ammar_Close.m4a", "05_Ammar_Close_enh.wav"),
    ]
    report = {}
    for src, dst in clips:
        s = dur_of(f"{UP}/{src}")
        d = enhance(f"{UP}/{src}", f"{DL}/{dst}")
        report[dst] = {"orig": round(s, 3), "enh": round(d, 3)}
        print(f"{dst}: {s:.2f}s -> {d:.2f}s  (ratio {d/s:.4f}, expect ~{1/1.10:.4f})")

    # Video audio ranges (aligned with the original build boundaries)
    VID = f"{UP}/D09-teamDequeue-D6.mp4"
    ranges = {
        f"{WORK}/segA_enh.wav": (0, 189.30),
        f"{WORK}/segCD_enh.wav": (249.067, 268.618),
    }
    for dst, (a, b) in ranges.items():
        tmp = dst + ".src.wav"
        run(["ffmpeg", "-y", "-v", "error", "-ss", str(a), "-to", str(b), "-i", VID,
             "-ar", str(SR), "-ac", "1", "-vn", tmp])
        m = measure(tmp)
        ln = (
            f"loudnorm={LN_TARGET}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
            f"offset={m['target_offset']}:linear=true"
        )
        af = f"{CLEAN},{ln},atempo={SPEED},aresample={SR}"
        run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", af,
             "-ar", str(SR), "-ac", "1", dst])
        os.remove(tmp)
        d = dur_of(dst)
        report[os.path.basename(dst)] = {"orig": round(b - a, 3), "enh": round(d, 3)}
        print(f"{os.path.basename(dst)}: {b-a:.2f}s -> {d:.2f}s")

    with open(f"{WORK}/enh_report.json", "w") as f:
        json.dump(report, f, indent=2)
    print("DONE")


if __name__ == "__main__":
    main()
