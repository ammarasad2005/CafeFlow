#!/usr/bin/env python3
"""Master timeline for the vibrant rebuild.

Reuses build_assembly's sentence lists + allocate() so caption timing,
slide cuts and mascot choreography all derive from the SAME audio timeline.
Writes /tmp/work/tl.json.
"""
import json, os, re, subprocess, sys

sys.path.insert(0, "/home/z/my-project/scripts")
import build_assembly as B   # gives S1..S6, allocate, speech_spans, dur

WK = "/tmp/work"
DL = "/home/z/my-project/download"


def seq_bounds(sentences, spans, total_audio):
    b = B.allocate(sentences, spans, total_audio)
    starts = [0.0] + [x - 0.02 for x in b[:-1]]
    ends = [x - 0.12 for x in b[:-1]] + [total_audio - 0.2]
    return list(zip(starts, ends))


def main():
    a_dur = B.dur(f"{WK}/segA_enh.wav")
    s4 = f"{DL}/enhanced_voice/04_AbdurRehman_Demo_enh.wav"
    s6 = f"{DL}/enhanced_voice/06_Ammar_Features_enh.wav"
    s4_dur, s6_dur = B.dur(s4), B.dur(s6)
    cd_dur = B.dur(f"{WK}/segCD_enh.wav")
    b1 = round(0.4 + s4_dur + 1.59, 2)
    b2 = round(0.4 + s6_dur + 1.45, 2)

    a_spans = B.speech_spans(f"{WK}/segA_enh.wav")
    sa = seq_bounds(B.S1 + B.S2 + B.S3, a_spans, a_dur)
    s4_spans = B.speech_spans(s4)
    sb1 = seq_bounds(B.S4, s4_spans, s4_dur)
    s6_spans = B.speech_spans(s6)
    sb2 = seq_bounds(B.S6, s6_spans, s6_dur)
    s5_spans = B.speech_spans(f"{WK}/segCD_enh.wav")
    scd = seq_bounds(B.S5, s5_spans, cd_dur)

    # segment offsets on the final video timeline
    offB1 = a_dur
    offB2 = a_dur + b1
    offCD = a_dur + b1 + b2
    offEND = a_dur + b1 + b2 + cd_dur

    # ---- slide cuts inside segA (snapped to sentence starts) ----
    slides = {
        "title":   [0.0, sa[1][0]],
        "problem": [sa[1][0], sa[7][0]],
        "d5":      [sa[7][0], sa[20][0]],
        "d6":      [sa[20][0], a_dur],
    }

    # ---- mascot choreography (video-global seconds) ----
    P = "p"   # pointer prefix for readability
    cues = []

    def cue(t0, t1, state, talk=None, prop="none", outfit="jacket"):
        cues.append(dict(t0=round(t0, 3), t1=round(t1, 3), state=state,
                         talk=(B_ := talk) if talk is not None else False,
                         prop=prop, outfit=outfit))

    def S(idx, arr, offset=0.0):
        """sentence start (video-global)"""
        return offset + arr[idx][0]

    def E(idx, arr, offset=0.0):
        return offset + arr[idx][1]

    # ── mascot = event-driven appearances; talk ONLY when Yasir speaks ──
    # title hero: wave hello, then present silently while Ammar opens
    t_end_title = slides["title"][1]
    cue(0.0, 2.3, "wave")
    cue(2.3, t_end_title - 0.15, "explaining")

    # (no mascot on the problem slide — Ammar narrates alone)

    # D5 punchline: brief shocked pop-in at the "0 of 8 guessed" stat
    cue(S(17, sa) + 0.2, S(19, sa) - 0.05, "shocked", prop="bug")

    # D6 (Yasir's own turn): minimal event presence — one short entrance
    # burst with brief talk, plus a silent point at the first and last
    # change cards; nothing sustained (v5 slim-down)
    d6_t0 = slides["d6"][0]
    cue(d6_t0 + 0.05, d6_t0 + 2.15, "eureka", talk=True)
    for first in (21, 33):
        cs = S(first, sa)
        cue(cs + 0.15, cs + 2.15, "pointLeft")

    # demo hook (segB1): mascot bottom-right, pointing at phone on the left
    h0 = offB1 + 0.30
    cue(h0, offB1 + 3.0, "pointLeft")
    # done-screen reaction: last ~5s of segB1
    cue(offB1 + b1 - 5.0, offB1 + b1 - 0.1, "thumbsUp")

    # features (segB2): two short non-talking pop-ins at the stat moments
    ev1 = offB2 + S(3, sb2, 0.4)
    cue(ev1 + 0.1, offB2 + S(5, sb2, 0.4) + 0.30, "celebrate")
    ev2 = offB2 + S(9, sb2, 0.4)
    cue(ev2 + 0.1, offB2 + S(11, sb2, 0.4) - 0.10, "thumbsUp")

    # closing: mascot pops in only for the thank-you line
    cue(offCD + S(5, scd), offCD + cd_dur - 0.15, "celebrate")

    # endcard
    cue(offEND + 0.1, offEND + 5.9, "pointRight")

    # ── second mascot ("the Regular" — teammate's own rig): silent
    #    event cameos only, never talks, ~17s total across the video ──
    # problem slide: hungry student with the BUG FUEL mug
    cue(25.0, 28.0, "shrug", prop="mug")
    # D5: co-framed double-take beside Yasir's shocked pop-in
    cue(S(18, sa) + 1.35, S(19, sa) - 0.05, "shocked")
    # demo done screen: satisfied customer (co-framed with Yasir thumbsUp)
    cue(offB1 + b1 - 2.4, offB1 + b1 - 0.2, "celebrate")
    # features: points at the stats phone with the pointer stick
    cue(ev1 + 3.0, offB2 + S(5, sb2, 0.4) + 0.25, "pointRight", prop="pointer")
    # endcard: team wave beside the QR
    cue(offEND + 0.85, offEND + 5.85, "wave")

    # ---- conversation clouds (bubble moments, video-global) ----
    bubbles = [
        dict(t0=0.9, t1=3.9, text="POV: 34th in line.", anchor="hero_title"),
        dict(t0=S(17, sa) + 0.55, t1=S(19, sa) - 0.10, text="0 of 8 guessed!", anchor="corner_d5"),
        dict(t0=slides["d6"][0] + 0.45, t1=slides["d6"][0] + 2.1, text="Traceable fixes!", anchor="corner_d6_a"),
        dict(t0=offB1 + 0.55, t1=offB1 + 3.0, text="Watch this", anchor="hook_demo"),
        dict(t0=ev1 + 0.45, t1=offB2 + S(5, sb2, 0.4) + 0.25, text="Rs 6000, guarded.", anchor="corner_features_a"),
        dict(t0=ev2 + 0.45, t1=offB2 + S(11, sb2, 0.4) - 0.20, text="Survives reloads!", anchor="corner_features_b"),
        dict(t0=offCD + S(5, scd) + 0.3, t1=offCD + cd_dur - 0.3, text="Team Dequeue!", anchor="corner_cd"),
        dict(t0=offEND + 0.5, t1=offEND + 5.7, text="Scan me!", anchor="endcard"),
        # the Regular's bubbles (draft copy approved)
        dict(t0=25.45, t1=27.9, text="Is this line moving?", anchor="reg_problem"),
        dict(t0=S(18, sa) + 1.85, t1=S(19, sa) - 0.10, text="No way!!", anchor="reg_d5"),
        dict(t0=offB1 + b1 - 1.95, t1=offB1 + b1 - 0.3, text="Skipped the line!", anchor="reg_done"),
    ]

    # ---- mascot placement per shot (video-global) ----
    SHOTS = {
        # name: dict(crop, scale, x, y, t0, t1)  box top-left in 1280x720
        "hero_title":      dict(crop="full",  scale=0.80, x=70,  y=118, t0=0.0, t1=slides["title"][1] - 0.05, shadow=True),
        "corner_d5":       dict(crop="waist", scale=0.68, x=915, y=268, t0=S(17, sa) + 0.2, t1=S(19, sa) - 0.05, shadow=False),
        "corner_d6_a": dict(crop="waist", scale=0.68, x=915, y=268, t0=slides["d6"][0] + 0.05, t1=slides["d6"][0] + 2.15, shadow=False),
        "corner_d6_b": dict(crop="waist", scale=0.68, x=915, y=268, t0=S(21, sa) + 0.15, t1=S(21, sa) + 2.15, shadow=False),
        "corner_d6_e": dict(crop="waist", scale=0.68, x=915, y=268, t0=S(33, sa) + 0.15, t1=S(33, sa) + 2.15, shadow=False),
        "hook_demo":       dict(crop="waist", scale=0.62, x=930, y=368, t0=offB1 + 0.30, t1=offB1 + 3.05, shadow=False),
        "done_demo":       dict(crop="waist", scale=0.58, x=975, y=395, t0=offB1 + b1 - 5.0, t1=offB1 + b1 - 0.1, shadow=False),
        "corner_features_a": dict(crop="waist", scale=0.62, x=930, y=368, t0=ev1 + 0.1, t1=offB2 + S(5, sb2, 0.4) + 0.30, shadow=False),
        "corner_features_b": dict(crop="waist", scale=0.62, x=930, y=368, t0=ev2 + 0.1, t1=offB2 + S(11, sb2, 0.4) - 0.10, shadow=False),
        "corner_cd":       dict(crop="waist", scale=0.68, x=915, y=268, t0=offCD + S(5, scd), t1=offCD + cd_dur - 0.08, shadow=False),
        "endcard":         dict(crop="full",  scale=0.36, x=92,  y=430, t0=offEND + 0.1, t1=offEND + 5.9, shadow=True),
        # the Regular (teammate's rig): pre-sized RGBA frames from /tmp/puppet2
        "reg_problem":  dict(kind="reg", x=952, y=270, t0=25.0, t1=28.0,
                            head=(0.55, -18)),
        "reg_d5":       dict(kind="reg", x=845, y=292, t0=S(18, sa) + 1.35, t1=S(19, sa) - 0.05,
                            head=(0.52, -16)),
        "reg_done":     dict(kind="reg", x=46, y=276, t0=offB1 + b1 - 2.4, t1=offB1 + b1 - 0.2,
                            head=(0.55, -16)),
        "reg_features": dict(kind="reg", x=50, y=272, t0=ev1 + 3.0, t1=offB2 + S(5, sb2, 0.4) + 0.25,
                            head=(0.52, -16)),
        "reg_endcard":  dict(kind="reg", x=690, y=471, t0=offEND + 0.85, t1=offEND + 5.85,
                            head=(0.50, -12)),
    }

    tl = dict(
        a_dur=a_dur, s4_dur=s4_dur, s6_dur=s6_dur, cd_dur=cd_dur,
        b1=b1, b2=b2, offB1=offB1, offB2=offB2, offCD=offCD, offEND=offEND,
        sa=sa, sb1=sb1, sb2=sb2, scd=scd, slides=slides,
        cues=cues, bubbles=bubbles, shots=SHOTS,
        take1=json.load(open("/tmp/walk/sim/plan1.json"))["take1"],
        take2=json.load(open("/tmp/walk/sim/plan2.json"))["take2"],
    )
    json.dump(tl, open(f"{WK}/tl.json", "w"), indent=1)
    print(f"segA {a_dur:.2f}  b1 {b1:.2f}  b2 {b2:.2f}  cd {cd_dur:.2f}  total {offEND+6:.2f}")
    print(f"cues {len(cues)}  bubbles {len(bubbles)}")
    for k, v in slides.items():
        print(f"slide {k}: {v[0]:.2f} -> {v[1]:.2f}")


if __name__ == "__main__":
    main()
