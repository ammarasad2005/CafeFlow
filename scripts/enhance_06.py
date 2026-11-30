#!/usr/bin/env python3
"""Enhance 06_Ammar_Features.m4a with the v2 chain + edge-silence trim.
Outputs download/enhanced_voice/06_Ammar_Features_enh.wav and prints duration."""
import json, os, subprocess, sys

sys.path.insert(0, "/home/z/my-project/scripts")
from enhance_audio import CLEAN, LN_TARGET, SR, measure

UP = "/home/z/my-project/upload/06_Ammar_Features.m4a"
DL = "/home/z/my-project/download/enhanced_voice/06_Ammar_Features_enh.wav"
TMP = "/tmp/work/06.src.wav"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2000:])
        raise SystemExit("FAILED: " + " ".join(cmd[:8]))
    return r


def dur_of(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", p], capture_output=True, text=True)
    return float(r.stdout.strip())


run(["ffmpeg", "-y", "-v", "error", "-i", UP, "-ar", str(SR), "-ac", "1", TMP])
raw = dur_of(TMP)

# measure edge silence on the decoded wav
r = run(["ffmpeg", "-i", TMP, "-af",
         "silencedetect=n=-40dB:d=0.25", "-f", "null", "-"])
sil = r.stderr
print("edge silence log lines:")
for ln in sil.splitlines():
    if "silence_" in ln:
        print("  " + ln.strip()[-80:])

TRIM = ("silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.30,"
        "areverse,"
        "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.30,"
        "areverse,")

m = measure(TMP)
ln = (f"loudnorm={LN_TARGET}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
      f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
      f"offset={m['target_offset']}:linear=true")
af = TRIM + CLEAN + "," + ln + ",atempo=1.10,aresample=" + str(SR)
run(["ffmpeg", "-y", "-v", "error", "-i", TMP, "-af", af, "-ar", str(SR), "-ac", "1", DL])
os.remove(TMP)
d = dur_of(DL)
print(f"06_enh: raw {raw:.2f}s -> enhanced {d:.2f}s")
