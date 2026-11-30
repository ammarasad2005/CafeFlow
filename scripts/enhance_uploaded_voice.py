#!/usr/bin/env python3
"""
Enhance the 5 uploaded D6 voiceover recordings:
  1. trim excessive leading/trailing silence (keep <=0.25s)
  2. highpass 75Hz (rumble), lowpass 15kHz (hiss above voice band)
  3. afftdn denoise (helps the 19kbps opus files most)
  4. atempo 1.10  -> "a little bit enhanced speed of delivery"
  5. two-pass EBU R128 loudnorm to -16 LUFS / -1.5 dBTP (consistent, loud, clean)

Outputs:
  download/D09-D6-resources/voiceover_lines/D09-D6-Video-Script-Distribution.txt
  download/D09-D6-resources/mp4_draft/D09-teamDequeue-D6.mp4
  download/D09-D6-resources/enhanced_voice/0X_..._ENHANCED.m4a
  download/D09-D6-resources/enhanced_voice/D09-D6-Narration_Full_ENHANCED.m4a / .wav
"""
import json
import os
import shutil
import subprocess
import sys

UP = "/home/z/my-project/upload"
OUT = "/home/z/my-project/download/D09-D6-resources"
ENH = os.path.join(OUT, "enhanced_voice")
LINES = os.path.join(OUT, "voiceover_lines")
DRAFT = os.path.join(OUT, "mp4_draft")
TMP = "/tmp/voice_enh"

FILES = [
    "01_Ammar_Opening.m4a",
    "02_Aashir_D5_Findings.opus",
    "03_Yasir_D6_Changes.opus",
    "04_AbdurRehman_Demo.opus",
    "05_Ammar_Close.m4a",
]

TEMPO = "1.10"
GAP = 0.6  # seconds between stitched sections


def run(cmd, tag=""):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        print(f"[FAIL {tag}] {' '.join(cmd)}\n{p.stderr[-1500:]}")
        sys.exit(1)
    return p


def probe_dur(path):
    p = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "json", path])
    return float(json.loads(p.stdout)["format"]["duration"])


def enhance(src, dst):
    """Two-pass loudnorm + denoise + tempo. Returns final duration."""
    base = os.path.splitext(os.path.basename(src))[0]
    os.makedirs(TMP, exist_ok=True)
    clean_wav = os.path.join(TMP, f"{base}_clean.wav")

    # Pass 0: decode + trim edges + band filters + denoise + tempo (loud, raw measurement next)
    af_pre = (
        "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.25,"
        "areverse,"
        "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.25,"
        "areverse,"
        "highpass=f=75,lowpass=f=15000,"
        "afftdn=nf=-24,"
        f"atempo={TEMPO}"
    )
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", af_pre,
         "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", clean_wav], "pre")

    # Pass 1: measure loudnorm stats
    af_measure = "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json"
    p = run(["ffmpeg", "-y", "-v", "info", "-i", clean_wav, "-af", af_measure,
             "-f", "null", "-"], "measure")
    err = p.stderr
    js = err[err.rfind("{"):err.rfind("}") + 1]
    m = json.loads(js)
    meas_I = m.get("measured_I", m.get("input_i"))
    meas_TP = m.get("measured_TP", m.get("input_tp"))
    meas_LRA = m.get("measured_LRA", m.get("input_lra"))
    meas_th = m.get("measured_thresh", m.get("input_thresh"))
    print(f"  measured: I={meas_I} TP={meas_TP} LRA={meas_LRA}")

    # Pass 2: apply measured loudnorm values (static, no pumping)
    af_final = (
        f"loudnorm=I=-16:TP=-1.5:LRA=11:"
        f"measured_I={meas_I}:measured_TP={meas_TP}:"
        f"measured_LRA={meas_LRA}:measured_thresh={meas_th}:"
        f"linear=true:print_format=none,"
        "alimiter=limit=0.94:level=false"
    )
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    run(["ffmpeg", "-y", "-v", "error", "-i", clean_wav, "-af", af_final,
         "-ar", "48000", "-ac", "1", "-c:a", "aac", "-b:a", "160k",
         "-movflags", "+faststart", dst], "final")
    return probe_dur(dst)


def main():
    os.makedirs(ENH, exist_ok=True)
    os.makedirs(LINES, exist_ok=True)
    os.makedirs(DRAFT, exist_ok=True)

    # --- static resources: script lines + mp4 draft ---
    shutil.copy2(os.path.join(UP, "D09-D6-Video-Script-Distribution.txt"),
                 os.path.join(LINES, "D09-D6-Video-Script-Distribution.txt"))
    shutil.copy2(os.path.join(UP, "D09-teamDequeue-D6.mp4"),
                 os.path.join(DRAFT, "D09-teamDequeue-D6_DRAFT.mp4"))
    print("copied: voiceover lines txt + mp4 draft")

    # --- enhance each recording ---
    parts = []
    for f in FILES:
        src = os.path.join(UP, f)
        dst = os.path.join(ENH, os.path.splitext(f)[0] + "_ENHANCED.m4a")
        d0 = probe_dur(src)
        d1 = enhance(src, dst)
        parts.append(dst)
        print(f"enhanced: {f}  {d0:.2f}s -> {d1:.2f}s  (x{TEMPO} tempo)")

    # --- stitched full narration (enhanced parts with 0.4-0.6s gaps) ---
    # gap method: silence between parts
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for p in parts:
        cmd += ["-i", p]
    cmd += ["-filter_complex",
            "anullsrc=r=48000:cl=mono,atrim=duration=0.4[s0];"
            "anullsrc=r=48000:cl=mono,atrim=duration=0.6[s1];"
            "anullsrc=r=48000:cl=mono,atrim=duration=0.6[s2];"
            "anullsrc=r=48000:cl=mono,atrim=duration=0.6[s3];"
            "anullsrc=r=48000:cl=mono,atrim=duration=0.6[s4];"
            "[0:a][s0][1:a][s1][2:a][s2][3:a][s3][4:a][s4]"
            "concat=n=10:v=0:a=1[cat]",
            "-map", "[cat]", "-ar", "48000", "-ac", "1",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
            os.path.join(ENH, "D09-D6-Narration_Full_ENHANCED.m4a")]
    run(cmd, "stitch m4a")

    cmd = ["ffmpeg", "-y", "-v", "error",
           "-i", os.path.join(ENH, "D09-D6-Narration_Full_ENHANCED.m4a"),
           "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1",
           os.path.join(ENH, "D09-D6-Narration_Full_ENHANCED.wav")]
    run(cmd, "stitch wav")

    print("\n=== FINAL VERIFICATION ===")
    for f in sorted(os.listdir(ENH)):
        p = os.path.join(ENH, f)
        d = probe_dur(p)
        sz = os.path.getsize(p) / 1024 / 1024
        print(f"  {f:48s} {d:7.2f}s  {sz:6.2f} MB")


if __name__ == "__main__":
    main()
