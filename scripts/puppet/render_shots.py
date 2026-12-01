#!/usr/bin/env python3
"""Render puppet shots (RGBA PNG seqs) from /tmp/work/tl.json.

Usage: python3 render_shots.py <shot_name> [<shot_name> ...]
Frames: /tmp/puppet/<shot>/f_0000.png ... at 15 fps, crop-native size.
"""
import json, os, sys

sys.path.insert(0, "/home/z/my-project/scripts/puppet")
import rig

TL = json.load(open("/tmp/work/tl.json"))
FPS = 15


def local_cues(shot_name):
    sh = TL["shots"][shot_name]
    t0, t1 = sh["t0"], sh["t1"]
    out = []
    for c in TL["cues"]:
        if c["t1"] > t0 and c["t0"] < t1:
            out.append((max(0.0, c["t0"] - t0), min(t1 - t0, c["t1"] - t0),
                        c["state"], bool(c["talk"]), c["prop"], c["outfit"]))
    out.sort()
    return out, t1 - t0


def make_pose_fn(cues):
    def fn(t):
        cur = cues[0]
        prev = None
        for c in cues:
            if c[0] <= t:
                cur, prev = c, (cur if cur is not cues[0] else prev)
        # find active + previous properly
        active = cues[0]
        prev = None
        for i, c in enumerate(cues):
            if c[0] <= t:
                active = c
                prev = cues[i - 1] if i > 0 else None
        dt = t - active[0]
        tgt = rig.STATES[active[2]].copy()
        tgt["talk"] = active[3]
        if dt < 0.28 and prev is not None and prev[2] != active[2]:
            pv = rig.STATES[prev[2]].copy()
            pose = rig.lerp_pose(pv, tgt, rig.ease_out_cubic(dt / 0.28))
            pose["handL"] = tgt["handL"]; pose["handR"] = tgt["handR"]
            pose["layerL"] = tgt["layerL"]; pose["layerR"] = tgt["layerR"]
            pose["gaze"] = tgt["gaze"]; pose["eyeMode"] = tgt["eyeMode"]
            pose["fx"] = tgt["fx"] if dt > 0.12 else pv["fx"]
            talk = tgt["talk"]
        else:
            pose = tgt
            talk = tgt["talk"]
        return pose, talk, active[5], active[4], False
    return fn


def main():
    for name in sys.argv[1:]:
        cues, dur = local_cues(name)
        if not cues:
            print(f"{name}: no cues, skip"); continue
        sh = TL["shots"][name]
        crop = sh["crop"]
        vb, vw, vh = rig.CROPS[crop]
        d = os.path.join("/tmp/puppet", name)
        os.makedirs(d, exist_ok=True)
        fn = make_pose_fn(cues)
        blinks = rig.default_blinks(dur + 0.2)
        n = rig.render_shot(d, FPS, dur, fn, crop=crop, blink_times=blinks,
                            shadow=sh.get("shadow", False))
        print(f"{name}: {n} frames ({dur:.2f}s) crop={crop} -> {d}")


if __name__ == "__main__":
    main()
