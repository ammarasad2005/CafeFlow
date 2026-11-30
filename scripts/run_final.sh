#!/bin/bash
cd /tmp/walk
nohup ffmpeg -y -v info -stats \
  -i segA.mp4 -i segB_fix.mp4 -i segC.mp4 -i segD.mp4 \
  -filter_complex "[0:v][0:a][1:v][1:a][2:v][2:a][3:v][3:a]concat=n=4:v=1:a=1[v][a];[v]ass=captions.ass[v2]" \
  -map "[v2]" -map "[a]" -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p -c:a aac -b:a 160k -ar 44100 -movflags +faststart final2.mp4 \
  > f3.log 2>&1 &
echo "started $!"
sleep 115
tr '\r' '\n' < f3.log 2>/dev/null | grep -E "time=|rror" | tail -2
ls -la final2.mp4 2>/dev/null || echo "not yet"
