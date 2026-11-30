#!/bin/bash
set -e
cd /tmp/walk
RAW=raw4/try1/f7fc8fea679daae9411b948bde884044.webm
T0=2.99

ffmpeg -y -v warning \
  -ss $T0 -i $RAW \
  -i phone_bezel.png \
  -ss 189.30 -to 249.067 -i /home/z/my-project/upload/D09-teamDequeue-D6.mp4 \
  -filter_complex "[0:v]fps=30,scale=294:594:flags=lanczos,tpad=stop_mode=clone:stop_duration=0.9,pad=1280:720:493:44:color=0x203864[b1];[b1][1:v]overlay=0:0[b2];[b2]drawbox=x=0:y=648:w=1280:h=72:color=0x0C1526:t=fill,format=yuv420p[vb]" \
  -map "[vb]" -map 2:a -t 59.767 -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p -c:a aac -b:a 160k -ar 44100 segB4.mp4

ffprobe -v error -show_entries format=duration -of default=nw=1 segB4.mp4
echo SEG-B4-OK
