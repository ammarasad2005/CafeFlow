#!/usr/bin/env python3
"""Assemble the D6 draft video:
  segA'  original 0..189.30 sped 1.10x + enhanced audio     (slides, sections 1-3)
  segB1  take1 (simulator core flow) + enhanced 04 narration
  segB2  take2v2 (features) + silence placeholder for user VO
  segCD' original 249.067..end sped 1.10x + enhanced audio  (limitations + thanks)
  endcard QR call-to-action, 6 s
  -> concat -> burn captions (translucent black + white, sentence-synced)
Output: download/D09-D6-Dequeue_draft.mp4
"""
import json, os, re, subprocess, sys

UP = "/home/z/my-project/upload"
DL = "/home/z/my-project/download"
WK = "/tmp/work"
SIM = "/tmp/walk/sim"
SPD = 1.10


def _load_take(plan_file, key):
    with open(f"{SIM}/{plan_file}") as f:
        d = json.load(f)[key]
    return d["video"], d["t0"]


TAKE1, TAKE1_T0 = _load_take("plan1.json", "take1")
TAKE2, TAKE2_T0 = _load_take("plan2.json", "take2")

VSEG = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
        "-pix_fmt", "yuv420p", "-r", "30"]
ASEG = ["-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "1"]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2500:])
        raise SystemExit("FAILED: " + " ".join(cmd[:10]))
    return r


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", p], capture_output=True, text=True)
    return float(r.stdout.strip())


def speech_spans(wav, noise="-37dB", d="0.42"):
    r = subprocess.run(["ffmpeg", "-i", wav, "-af",
                        f"silencedetect=n={noise}:d={d}", "-f", "null", "-"],
                       capture_output=True, text=True)
    toks = re.findall(r"silence_(start|end): ([0-9.]+)", r.stderr)
    sil = []
    pending_start = None
    for kind, v in toks:
        v = float(v)
        if kind == "start":
            pending_start = v
        elif pending_start is not None:
            sil.append((pending_start, v))
            pending_start = None
    if not sil:
        return [(0.0, dur(wav))]
    spans = []
    prev_end = 0.0
    for a, b in sil:
        if b - a > 0.05:
            spans.append((prev_end, a))
        prev_end = b
    if dur(wav) - prev_end > 0.05:
        spans.append((prev_end, dur(wav)))
    return spans


def allocate(sentences, spans, total_audio):
    """Map sentences onto the speech timeline proportionally to char length."""
    total_chars = sum(len(s) for s in sentences) or 1
    speech = [(b - a) for a, b in spans]
    total_speech = sum(speech)
    marks, acc_time, acc_char, si = [], 0.0, 0.0, 0
    # walk the speech timeline; boundaries land where cumulative char fraction matches
    target_fracs = []
    c = 0.0
    for s in sentences:
        c += len(s)
        target_fracs.append(c / total_chars)
    out = []
    t_pos, fi = 0.0, 0
    elapsed_speech = 0.0
    for a, b in spans:
        seg_len = b - a
        start_frac = elapsed_speech / total_speech
        end_frac = (elapsed_speech + seg_len) / total_speech
        while fi < len(target_fracs) and target_fracs[fi] <= end_frac + 1e-9:
            frac = max(0.0, min(1.0, (target_fracs[fi] - start_frac) / max(seg_len / total_speech, 1e-9)))
            out.append(a + frac * seg_len)
            fi += 1
        elapsed_speech += seg_len
    while len(out) < len(target_fracs):
        out.append(spans[-1][1] if spans else total_audio)
    return out


S1 = [
    "CafeFlow helps students decide what to order before they reach the café counter.",
    "In our field work we saw decision latency co-occurring with register congestion —",
    "students were still choosing while the line waited.",
    "From the evidence we derived five requirements.",
    "The three that mattered most for this iteration were:",
    "decide before the counter, reach a clear order-ready state, and do it with confidence.",
    "A fifth requirement — judging whether the visit is worth the wait — remained unsupported.",
]
S2 = [
    "In D5 we ran both expert evaluation and user testing with eight real participants —",
    "six classmates and two café patrons.",
    "What worked:",
    "Almost everyone could build an order card and reach the Done screen.",
    "Median time to order-ready was under twenty-five seconds.",
    "Average confidence was four-point-one out of five.",
    "What did not work:",
    "The order-card bar at the bottom was often missed —",
    "three participants paused and asked what the bar was.",
    "Unavailable items sitting inline with available ones created confusion.",
    "And every single participant failed the task that required judging wait time,",
    "because the prototype had no wait or queue signal at all.",
    "These three findings became the direct backlog for D6.",
]
S3 = [
    "Here is exactly what we changed.",
    "First — the order-card bar.",
    "We gave it a persistent label that always says \u201cYour order card\u201d plus the item count,",
    "strengthened the visual weight, and added a short entrance animation",
    "so it is noticed the moment the first item is added.",
    "Second — unavailable items.",
    "They no longer sit mixed inside the main menu sections.",
    "They now collect at the bottom under a clear heading: \u201cCurrently unavailable\u201d.",
    "Available items stay clean and scannable.",
    "Third — language.",
    "We removed every remaining payment-sounding phrase",
    "and the earlier claim that implied a filter existed.",
    "The final screen now simply says \u201cShow this list at the counter\u201d.",
    "We deliberately did not add a wait-time signal.",
    "Our D3 risk register had already flagged herding risk,",
    "and D5 confirmed the feature was completely missing.",
    "Rather than invent a weak estimate, we scoped Requirement 5 out of this version",
    "and documented it honestly.",
]
S4 = [
    "Here is the final working version.",
    "From the entry screen the message is now clean — decide before the counter, no payment inside the app.",
    "On the board, available items are immediate.",
    "Unavailable items are grouped separately at the bottom so they no longer interrupt scanning.",
    "As soon as I add the first item, the order-card bar appears with a clear label and a short animation. The total stays visible.",
    "I can open My Card, review or remove items, then confirm.",
    "The final screen no longer says \u201cCard ready\u201d. It simply tells the user: show this list at the counter.",
    "That is the complete core flow after the D6 iteration.",
]
S5 = [
    "We still have limitations —",
    "small sample, no dietary or screen-reader participants,",
    "and no real-time board feed yet.",
    "But the changes we shipped are directly traceable",
    "to what our participants and our own expert evaluation showed us.",
    "Thank you.",
]
S6 = [
    "CafeFlow also works as a personal cafe companion.",
    "Every completed order is logged right on this device,",
    "so when I tap Insights, it already knows my history.",
    "I can set a monthly budget — say, six thousand rupees —",
    "and the app tells me how much of it I have used,",
    "and what is left for the rest of the month.",
    "Below that, a pacing bar and daily expenses",
    "show when I am spending faster than usual.",
    "And a most-ordered list — my usual chai and samosa, right on top —",
    "so deciding takes even less time before I reach the counter.",
    "Because all of this lives directly on the device, nothing is lost.",
    "I can reload the whole app, and my history, budget, and card still stay.",
    "It installs straight from the browser, like a native application.",
    "No store, no account, no server.",
    "One tap on Insights, even from the entry screen —",
    "and I already know what I want, before I join the line.",
]


def ass_time(t):
    t = max(0.0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def wrap(text, limit=58):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > limit and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return "\\N".join(lines)


def build_ass(events, path):
    hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 860
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H66000000,-1,0,0,0,100,100,0,0,1,2,0,2,150,150,24,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(path, "w") as f:
        f.write(hdr)
        for a, b, txt in events:
            if b - a < 0.35:
                b = a + 0.35
            f.write(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{wrap(txt)}\n")


def main():
    os.makedirs(WK, exist_ok=True)
    os.makedirs(DL, exist_ok=True)

    # ── segA' ────────────────────────────────────────────────────────
    a_dur = dur(f"{WK}/segA_enh.wav")
    run(["ffmpeg", "-y", "-v", "error",
         "-ss", "0", "-to", "189.30", "-i", f"{UP}/D09-teamDequeue-D6.mp4",
         "-vf", f"setpts=PTS/{SPD},fps=30,tpad=stop_mode=clone:stop_duration=0.5",
         "-an", f"{WK}/v_segA.mp4"])
    run(["ffmpeg", "-y", "-v", "error", "-i", f"{WK}/v_segA.mp4",
         "-i", f"{WK}/segA_enh.wav", "-map", "0:v", "-map", "1:a",
         "-t", f"{a_dur:.3f}", *VSEG, *ASEG, f"{WK}/segA.mp4"])
    print(f"segA: {dur(f'{WK}/segA.mp4'):.2f}s")

    # ── segB1 (core flow + 04 narration) ────────────────────────────
    s4 = f"{DL}/enhanced_voice/04_AbdurRehman_Demo_enh.wav"
    s4_dur = dur(s4)
    b1 = round(0.4 + s4_dur + 1.59, 2)
    run(["ffmpeg", "-y", "-v", "error",
         "-ss", f"{TAKE1_T0 - 0.4:.2f}", "-to", f"{TAKE1_T0 - 0.4 + b1:.2f}",
         "-i", TAKE1,
         "-i", s4,
         "-af", "adelay=400:all=1,apad", "-map", "0:v", "-map", "1:a",
         "-t", f"{b1:.3f}", *VSEG, *ASEG, f"{WK}/segB1.mp4"])
    print(f"segB1: {dur(f'{WK}/segB1.mp4'):.2f}s")

    # ── segB2 (features + 06 narration, freeze-padded tail) ────────
    s6 = f"{DL}/enhanced_voice/06_Ammar_Features_enh.wav"
    s6_dur = dur(s6)
    b2 = round(0.4 + s6_dur + 1.45, 2)
    avail2 = dur(TAKE2) - (TAKE2_T0 - 0.4)
    pad2 = max(0.0, b2 - avail2)
    print(f"segB2 plan: narr {s6_dur:.2f}s -> b2 {b2:.2f}s (video pad {pad2:.2f}s)")
    run(["ffmpeg", "-y", "-v", "error",
         "-ss", f"{TAKE2_T0 - 0.4:.2f}", "-i", TAKE2,
         "-i", s6,
         "-af", "adelay=400:all=1,apad",
         "-vf", f"tpad=stop_mode=clone:stop_duration={pad2:.2f},fps=30",
         "-map", "0:v", "-map", "1:a",
         "-t", f"{b2:.3f}", *VSEG, *ASEG, f"{WK}/segB2.mp4"])
    print(f"segB2: {dur(f'{WK}/segB2.mp4'):.2f}s")

    # ── segCD' ───────────────────────────────────────────────────────
    cd_dur = dur(f"{WK}/segCD_enh.wav")
    run(["ffmpeg", "-y", "-v", "error",
         "-ss", "249.067", "-to", "268.618", "-i", f"{UP}/D09-teamDequeue-D6.mp4",
         "-vf", f"setpts=PTS/{SPD},fps=30,tpad=stop_mode=clone:stop_duration=0.5",
         "-an", f"{WK}/v_segCD.mp4"])
    run(["ffmpeg", "-y", "-v", "error", "-i", f"{WK}/v_segCD.mp4",
         "-i", f"{WK}/segCD_enh.wav", "-map", "0:v", "-map", "1:a",
         "-t", f"{cd_dur:.3f}", *VSEG, *ASEG, f"{WK}/segCD.mp4"])
    cd = dur(f"{WK}/segCD.mp4")
    print(f"segCD: {cd:.2f}s")

    # ── end card ─────────────────────────────────────────────────────
    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", "6", "-i",
         f"{WK}/endcard.png",
         "-f", "lavfi", "-t", "6", "-i", "anullsrc=r=48000:cl=mono",
         "-vf", "fps=30,format=yuv420p", "-map", "0:v", "-map", "1:a",
         *VSEG, *ASEG, f"{WK}/segEnd.mp4"])
    print(f"segEnd: {dur(f'{WK}/segEnd.mp4'):.2f}s")

    # ── captions ─────────────────────────────────────────────────────
    a_spans = speech_spans(f"{WK}/segA_enh.wav")
    bounds = allocate(S1 + S2 + S3, a_spans, a_dur)
    off_b1 = a_dur
    cd_off = a_dur + b1 + b2

    s4_spans = speech_spans(s4)
    b4 = allocate(S4, s4_spans, s4_dur)
    s5_spans = speech_spans(f"{WK}/segCD_enh.wav")
    b5 = allocate(S5, s5_spans, cd_dur)
    s6_spans = speech_spans(s6)
    b6 = allocate(S6, s6_spans, s6_dur)

    events = []

    def add_seq(sentences, starts_ends, offset):
        nonlocal prev
        for i, (st, en) in enumerate(starts_ends):
            a = offset + st
            b = offset + en
            events.append((max(prev + 0.02, a), b, sentences[i]))
            prev = b

    def seq_bounds(sentences, spans, total_audio):
        b = allocate(sentences, spans, total_audio)
        starts = [0.0] + [x - 0.02 for x in b[:-1]]
        ends = [x - 0.12 for x in b[:-1]] + [total_audio - 0.2]
        return list(zip(starts, ends))

    prev = 0.0
    add_seq(S1 + S2 + S3, seq_bounds(S1 + S2 + S3, a_spans, a_dur), 0.0)
    add_seq(S4, seq_bounds(S4, s4_spans, s4_dur), off_b1 + 0.4)
    add_seq(S6, seq_bounds(S6, s6_spans, s6_dur), off_b1 + b1 + 0.4)
    add_seq(S5, seq_bounds(S5, s5_spans, cd_dur), cd_off)
    build_ass(events, f"{WK}/captions.ass")
    print(f"captions: {len(events)} events")

    # ── concat + burn ────────────────────────────────────────────────
    with open(f"{WK}/concat.txt", "w") as f:
        for seg in ["segA", "segB1", "segB2", "segCD", "segEnd"]:
            f.write(f"file '{WK}/{seg}.mp4'\n")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", f"{WK}/concat.txt", "-c", "copy", f"{WK}/draft_nosub.mp4"])
    total = dur(f"{WK}/draft_nosub.mp4")
    print(f"concat: {total:.2f}s")
    run(["ffmpeg", "-y", "-v", "error", "-i", f"{WK}/draft_nosub.mp4",
         "-vf", f"ass={WK}/captions.ass",
         "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", "-c:a", "copy",
         f"{DL}/D09-D6-Dequeue_draft.mp4"])
    print(f"FINAL: {dur(f'{DL}/D09-D6-Dequeue_draft.mp4'):.2f}s")


if __name__ == "__main__":
    main()
