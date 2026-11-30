#!/usr/bin/env python3
"""Parse silencedetect log, build caption-sized speech chunks, cut them with ffmpeg."""
import subprocess, re, os, json

WAV = '/tmp/narr.wav'
OUT = '/tmp/captions'
os.makedirs(OUT, exist_ok=True)

# Run silencedetect and capture full log
r = subprocess.run(['ffmpeg', '-i', WAV, '-af', 'silencedetect=noise=-32dB:d=0.45',
                    '-f', 'null', '-'], capture_output=True, text=True)
log = r.stderr
starts = [float(m) for m in re.findall(r'silence_start: ([\d.]+)', log)]
ends = [float(m) for m in re.findall(r'silence_end: ([\d.]+)', log)]

# speech intervals: between silence_end[i] and silence_start[i+1]
dur = 268.62
speech = []
prev = 0.0
si = 0
for s in starts:
    e = ends[si] if si < len(ends) else dur
    if s > prev + 0.2:
        speech.append([prev, s])
    prev = e
    si += 1
if prev < dur - 0.2:
    speech.append([prev, dur])

# merge adjacent speech when gap handled (already merged) -> now merge into caption units:
# merge if combined duration <= 11s, else start new unit; min unit 1.2s
units = []
for seg in speech:
    if units and (seg[1] - units[-1][0]) <= 11.0 and (seg[1] - seg[0]) < 6:
        units[-1][1] = seg[1]
    else:
        units.append(list(seg))
# drop tiny fragments by merging into previous
merged = []
for u in units:
    if merged and (u[1] - u[0]) < 1.0 and (u[1] - merged[-1][0]) <= 13:
        merged[-1][1] = u[1]
    else:
        merged.append(u)

# pad each unit slightly
chunks = []
for i, (a, b) in enumerate(merged):
    a2 = max(0, a - 0.15)
    b2 = min(dur, b + 0.25)
    path = f'{OUT}/chunk_{i:03d}.wav'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', WAV, '-ss', f'{a2:.3f}',
                    '-to', f'{b2:.3f}', '-ac', '1', '-ar', '16000', path], check=True)
    chunks.append({'i': i, 'start': round(a, 2), 'end': round(b, 2), 'path': path})

with open(f'{OUT}/chunks.json', 'w') as f:
    json.dump(chunks, f, indent=1)
print(f'{len(chunks)} chunks')
for c in chunks:
    print(f"{c['i']:03d}  {c['start']:7.2f} -> {c['end']:7.2f}  ({c['end']-c['start']:.1f}s)")
