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

    # title hero (full-body, shot-local = video-global)
    t_end_title = slides["title"][1]
    cue(0.0, 2.3, "wave")
    cue(2.3, t_end_title - 0.15, "explaining", talk=True)

    # corner presenter: problem slide
    t0 = slides["problem"][0]; t1 = slides["problem"][1]
    cue(t0 + 0.05, t0 + 2.6, "nervous", prop="mug")
    cue(t0 + 2.6, S(5, sa), "talking", talk=True, prop="mug")
    cue(S(4, sa), S(4, sa) + 2.3, "pointLeft", prop="none")
    cue(S(4, sa) + 2.3, S(6, sa), "talking", talk=True)
    cue(S(6, sa), S(6, sa) + 2.1, "shrug")
    cue(S(6, sa) + 2.1, t1 - 0.1, "talking", talk=True)

    # corner presenter: D5 findings
    t0 = slides["d5"][0]; t1 = slides["d5"][1]
    cue(t0 + 0.05, S(9, sa), "talking", talk=True)
    cue(S(9, sa), S(12, sa), "thumbsUp")
    cue(S(12, sa), S(14, sa), "talking", talk=True)
    cue(S(14, sa), S(14, sa) + 2.2, "facepalm")
    cue(S(14, sa) + 2.2, S(17, sa), "talking", talk=True)
    cue(S(17, sa), S(19, sa), "shocked", prop="bug")
    cue(S(19, sa), t1 - 0.1, "talking", talk=True)

    # corner presenter: D6 changes
    t0 = slides["d6"][0]; t1 = slides["d6"][1]
    cue(t0 + 0.05, t0 + 2.4, "eureka")
    cue(t0 + 2.4, S(21, sa), "talking", talk=True)
    for first in (21, 25, 29):
        nxt = first + 4 if first != 29 else 33
        cue(S(first, sa), S(first, sa) + 1.6, "pointLeft")
        cue(S(first, sa) + 1.6, S(nxt, sa), "talking", talk=True)
    cue(S(33, sa), S(33, sa) + 1.8, "shrug")
    cue(S(33, sa) + 1.8, t1 - 0.12, "talking", talk=True)

    # demo hook (segB1): mascot bottom-right, pointing at phone on the left
    h0 = offB1 + 0.30
    cue(h0, offB1 + 3.0, "pointLeft")
    # done-screen reaction: last ~5s of segB1
    cue(offB1 + b1 - 5.0, offB1 + b1 - 0.1, "thumbsUp")

    # features (segB2): presenter bottom-right
    f0 = offB2 + 0.35
    cue(f0, offB2 + S(2, sb2, 0.4), "talking", talk=True)
    cue(offB2 + S(2, sb2, 0.4), offB2 + S(3, sb2, 0.4), "pointLeft")
    cue(offB2 + S(3, sb2, 0.4), offB2 + S(6, sb2, 0.4), "celebrate")
    cue(offB2 + S(6, sb2, 0.4), offB2 + S(9, sb2, 0.4), "talking", talk=True)
    cue(offB2 + S(9, sb2, 0.4), offB2 + S(11, sb2, 0.4), "shocked")
    cue(offB2 + S(11, sb2, 0.4), offB2 + S(13, sb2, 0.4), "thumbsUp")
    cue(offB2 + S(13, sb2, 0.4), offB2 + b2 - 0.15, "wave")

    # limitations & thanks (segCD)
    c0 = offCD + 0.05
    cue(c0, offCD + S(3, scd), "thinking")
    cue(offCD + S(3, scd), offCD + S(5, scd), "talking", talk=True)
    cue(offCD + S(5, scd), offCD + cd_dur - 0.1, "celebrate")

    # endcard
    cue(offEND + 0.1, offEND + 5.9, "pointRight")

    # ---- conversation clouds (bubble moments, video-global) ----
    bubbles = [
        dict(t0=0.9, t1=3.9, text="POV: 34th in line.", anchor="hero_title"),
        dict(t0=slides["problem"][0] + 0.55, t1=slides["problem"][0] + 2.9, text="Still. In. Line.", anchor="corner_problem"),
        dict(t0=S(6, sa), t1=S(6, sa) + 2.0, text="R5? Not yet.", anchor="corner_problem"),
        dict(t0=S(14, sa) + 0.4, t1=S(14, sa) + 2.5, text="3 of 8 missed it!", anchor="corner_d5"),
        dict(t0=S(17, sa) + 0.3, t1=S(19, sa) - 0.05, text="0 of 8 guessed!", anchor="corner_d5"),
        dict(t0=slides["d6"][0] + 0.35, t1=slides["d6"][0] + 2.6, text="Traceable fixes!", anchor="corner_d6"),
        dict(t0=offB1 + 0.55, t1=offB1 + 3.0, text="Watch this", anchor="hook_demo"),
        dict(t0=offB2 + S(3, sb2, 0.4) + 0.2, t1=offB2 + S(5, sb2, 0.4), text="Rs 6000, guarded.", anchor="corner_features"),
        dict(t0=offB2 + S(9, sb2, 0.4) + 0.3, t1=offB2 + S(11, sb2, 0.4) - 0.1, text="Survives reloads!", anchor="corner_features"),
        dict(t0=offCD + S(5, scd) + 0.3, t1=offCD + cd_dur - 0.3, text="Team Dequeue!", anchor="corner_cd"),
        dict(t0=offEND + 0.5, t1=offEND + 5.7, text="Scan me!", anchor="endcard"),
    ]

    # ---- mascot placement per shot (video-global) ----
    SHOTS = {
        # name: dict(crop, scale, x, y, t0, t1)  box top-left in 1280x720
        "hero_title":      dict(crop="full",  scale=0.80, x=70,  y=118, t0=0.0, t1=slides["title"][1] - 0.05, shadow=True),
        "corner_problem":  dict(crop="waist", scale=0.68, x=915, y=268, t0=slides["problem"][0] + 0.05, t1=slides["problem"][1] - 0.08, shadow=False),
        "corner_d5":       dict(crop="waist", scale=0.68, x=915, y=268, t0=slides["d5"][0] + 0.05, t1=slides["d5"][1] - 0.08, shadow=False),
        "corner_d6":       dict(crop="waist", scale=0.68, x=915, y=268, t0=slides["d6"][0] + 0.05, t1=slides["d6"][1] - 0.1, shadow=False),
        "hook_demo":       dict(crop="waist", scale=0.62, x=930, y=368, t0=offB1 + 0.30, t1=offB1 + 3.05, shadow=False),
        "done_demo":       dict(crop="waist", scale=0.58, x=975, y=395, t0=offB1 + b1 - 5.0, t1=offB1 + b1 - 0.1, shadow=False),
        "corner_features": dict(crop="waist", scale=0.62, x=930, y=368, t0=offB2 + 0.35, t1=offB2 + b2 - 0.12, shadow=False),
        "corner_cd":       dict(crop="waist", scale=0.68, x=915, y=268, t0=offCD + 0.05, t1=offCD + cd_dur - 0.08, shadow=False),
        "endcard":         dict(crop="full",  scale=0.36, x=92,  y=430, t0=offEND + 0.1, t1=offEND + 5.9, shadow=True),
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
