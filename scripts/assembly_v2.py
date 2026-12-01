#!/usr/bin/env python3
"""Assembly v2 — vibrant rebuild with mascot + revamped slides.

Same audio timeline as build_assembly (segA_enh / 04 / 06 / segCD_enh),
same caption events; visuals replaced by rendered slides + puppet overlays.
Output: download/D09-D6-Dequeue_vibrant_v5.mp4  (v4 file is kept untouched)
"""
import json, os, subprocess, sys

sys.path.insert(0, "/home/z/my-project/scripts")
import build_assembly as B

WK = "/tmp/work"
DL = "/home/z/my-project/download"
TL = json.load(open(f"{WK}/tl.json"))
FPS = 15
VSEG = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p"]
ASEG = B.ASEG


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2500:])
        raise SystemExit("FAILED: " + " ".join(cmd[:12]))
    return r


def frames_to_mp4(d, out, t=None):
    if os.path.exists(out):
        print(f"skip {out}")
        return
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
           "-i", f"{d}/f_%04d.png", "-r", "30", *VSEG]
    if t:
        cmd += ["-t", f"{t:.3f}"]
    run(cmd + [out])


def overlay_input(name):
    """PNG seq input args (decode measured fast)."""
    return ["-framerate", str(FPS), "-i", f"/tmp/overlay/{name}/f_%04d.png"]


def seq_bounds(arr):
    starts = [0.0] + [x - 0.02 for x in arr[:-1]]
    ends = [x - 0.12 for x in arr[:-1]] + [arr and 0]
    return starts, ends


def main():
    a_dur = TL["a_dur"]
    b1, b2, cd_dur = TL["b1"], TL["b2"], TL["cd_dur"]
    s4 = f"{DL}/enhanced_voice/04_AbdurRehman_Demo_enh.wav"
    s6 = f"{DL}/enhanced_voice/06_Ammar_Features_enh.wav"

    # ── segA: revamped slides ────────────────────────────────────
    if not os.path.exists(f"{WK}/v2_segA.mp4"):
        slide_segs = []
        for kind in ["title", "problem", "d5", "d6"]:
            out = f"{WK}/v2_slide_{kind}.mp4"
            frames_to_mp4(f"/tmp/slides/{kind}", out)
            slide_segs.append(out)
            print(f"slide {kind}: {B.dur(out):.2f}s")
        with open(f"{WK}/v2_segA_concat.txt", "w") as f:
            for s in slide_segs:
                f.write(f"file '{s}'\n")
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", f"{WK}/v2_segA_concat.txt", "-c", "copy", f"{WK}/v2_vsegA.mp4"])
        run(["ffmpeg", "-y", "-v", "error", "-i", f"{WK}/v2_vsegA.mp4",
             "-i", f"{WK}/segA_enh.wav", "-map", "0:v", "-map", "1:a",
             "-t", f"{a_dur:.3f}", *VSEG, *ASEG, f"{WK}/v2_segA.mp4"])
    print(f"v2_segA: {B.dur(f'{WK}/v2_segA.mp4'):.2f}s")

    # ── segB1: take1 + punch-in zoom + overlays + 04 ──────────
    if not os.path.exists(f"{WK}/v2_segB1.mp4"):
        TAKE1, T0 = TL["take1"]["video"], TL["take1"]["t0"]
        fc = (
            "[0:v]trim=0:1.0,setpts=PTS-STARTPTS,"
            "zoompan=z='1.10-0.10*on/30':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:fps=30,"
            "fps=30[h];"
            "[0:v]trim=start=1.0,setpts=PTS-STARTPTS,fps=30[r];"
            "[h][r]concat=n=2:v=1:a=0[bg];"
            "[bg][1:v]overlay=0:0:eof_action=pass,format=yuv420p[v]"
        )
        run(["ffmpeg", "-y", "-v", "error",
             "-ss", f"{T0 - 0.4:.2f}", "-to", f"{T0 - 0.4 + b1:.2f}", "-i", TAKE1,
             *overlay_input("b1"),
             "-i", s4,
             "-filter_complex", fc,
             "-map", "[v]", "-map", "2:a",
             "-af", "adelay=400:all=1,apad", "-t", f"{b1:.3f}",
             *VSEG, *ASEG, f"{WK}/v2_segB1.mp4"])
    print(f"v2_segB1: {B.dur(f'{WK}/v2_segB1.mp4'):.2f}s")

    # ── segB2: take2 + overlays + 06 ──────────────────────────
    if not os.path.exists(f"{WK}/v2_segB2.mp4"):
        TAKE2, T02 = TL["take2"]["video"], TL["take2"]["t0"]
        fc2 = ("[0:v]fps=30[bg];[bg][1:v]overlay=0:0:eof_action=pass,"
               "format=yuv420p[v]")
        run(["ffmpeg", "-y", "-v", "error",
             "-ss", f"{T02 - 0.4:.2f}", "-i", TAKE2,
             *overlay_input("b2"),
             "-i", s6,
             "-filter_complex", fc2,
             "-map", "[v]", "-map", "2:a",
             "-af", "adelay=400:all=1,apad", "-t", f"{b2:.3f}",
             *VSEG, *ASEG, f"{WK}/v2_segB2.mp4"])
    print(f"v2_segB2: {B.dur(f'{WK}/v2_segB2.mp4'):.2f}s")

    # ── segCD ─────────────────────────────────────────────────────
    frames_to_mp4("/tmp/slides/cd", f"{WK}/v2_slide_cd.mp4")
    if not os.path.exists(f"{WK}/v2_segCD.mp4"):
        run(["ffmpeg", "-y", "-v", "error", "-i", f"{WK}/v2_slide_cd.mp4",
             "-i", f"{WK}/segCD_enh.wav", "-map", "0:v", "-map", "1:a",
             "-t", f"{cd_dur:.3f}", *VSEG, *ASEG, f"{WK}/v2_segCD.mp4"])
    print(f"v2_segCD: {B.dur(f'{WK}/v2_segCD.mp4'):.2f}s")

    # ── end card ──────────────────────────────────────────────
    frames_to_mp4("/tmp/slides/endcard", f"{WK}/v2_endcard.mp4")
    if not os.path.exists(f"{WK}/v2_segEnd.mp4"):
        run(["ffmpeg", "-y", "-v", "error", "-i", f"{WK}/v2_endcard.mp4",
             "-f", "lavfi", "-t", "6", "-i", "anullsrc=r=48000:cl=mono",
             "-map", "0:v", "-map", "1:a", "-t", "6", *VSEG, *ASEG, f"{WK}/v2_segEnd.mp4"])
    print(f"v2_segEnd: {B.dur(f'{WK}/v2_segEnd.mp4'):.2f}s")

    # ── captions (identical timing to build_assembly) ────────────────
    sa, sb1, sb2, scd = TL["sa"], TL["sb1"], TL["sb2"], TL["scd"]

    def pairs(arr, total):
        starts = [0.0] + [x - 0.02 for x in arr[:-1]]
        ends = [x - 0.12 for x in arr[:-1]] + [total - 0.2]
        return list(zip(starts, ends))

    S1, S2, S3, S4, S5, S6 = B.S1, B.S2, B.S3, B.S4, B.S5, B.S6
    events = []
    prev = 0.0

    def add_seq(sentences, ses, offset):
        nonlocal prev
        for i, (st, en) in enumerate(ses):
            a = offset + st
            b = offset + en
            events.append((max(prev + 0.02, a), b, sentences[i]))
            prev = b

    # ── per-segment caption burn + concat ─────────────────────
    nA = len(S1) + len(S2) + len(S3)
    ends_a = [e for _, e in sa[:nA]]
    add_seq(S1 + S2 + S3, pairs(ends_a, a_dur), 0.0)
    add_seq(S4, pairs([e for _, e in sb1], TL["s4_dur"]), TL["offB1"] + 0.4)
    add_seq(S6, pairs([e for _, e in sb2], TL["s6_dur"]), TL["offB2"] + 0.4)
    add_seq(S5, pairs([e for _, e in scd], cd_dur), TL["offCD"])
    print(f"captions: {len(events)} events")

    segs = ["v2_segA", "v2_segB1", "v2_segB2", "v2_segCD", "v2_segEnd"]
    bounds = [0.0]
    for s in segs:
        bounds.append(bounds[-1] + B.dur(f"{WK}/{s}.mp4"))

    # per-segment .ass files with events shifted into segment-local time
    import re as _re
    final_segs = []
    for si, s in enumerate(segs):
        lo, hi = bounds[si], bounds[si + 1]
        sub_events = [(a - lo, b - lo, txt) for (a, b, txt) in events
                      if b > lo + 0.05 and a < hi - 0.05]
        ass_path = f"{WK}/v2_cap_{s}.ass"
        B.build_ass(sub_events, ass_path)
        out = f"{WK}/f_{s}.mp4"
        if not os.path.exists(out):
            run(["ffmpeg", "-y", "-v", "error", "-i", f"{WK}/{s}.mp4",
                 "-vf", f"pad=1280:860:0:720:black,ass={ass_path}",
                 "-c:v", "libx264", "-crf", "15", "-preset", "ultrafast",
                 "-pix_fmt", "yuv420p", "-c:a", "copy", out])
        final_segs.append(out)
        print(f"burned {s}: {B.dur(out):.2f}s ({len(sub_events)} caps)")

    with open(f"{WK}/v2_final_concat.txt", "w") as f:
        for s in final_segs:
            f.write(f"file '{s}'\n")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", f"{WK}/v2_final_concat.txt", "-c", "copy",
         f"{DL}/D09-D6-Dequeue_vibrant_v5.mp4"])
    print(f"FINAL: {B.dur(f'{DL}/D09-D6-Dequeue_vibrant_v5.mp4'):.2f}s")


if __name__ == "__main__":
    main()
