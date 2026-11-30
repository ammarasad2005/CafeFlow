#!/bin/bash
cd /tmp/walk
nohup ffmpeg -y -v info -stats \
  -i segA.mp4 -i segB4.mp4 -i segC.mp4 -i segD.mp4 \
  -filter_complex "[0:v]setsar=1[v0];[1:v]setsar=1[v1];[2:v]setsar=1[v2];[3:v]setsar=1[v3];[v0][0:a][v1][1:a][v2][2:a][v3][3:a]concat=n=4:v=1:a=1[v][a];[v]ass=captions.ass[vout]" \
  -map "[vout]" -map "[a]" -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p -c:a aac -b:a 160k -ar 44100 -movflags +faststart final3.mp4 \
  > f4.log 2>&1 &
echo "started $!"
sleep 115
tr '\r' '\n' < f4.log 2>/dev/null | grep -E "time=|rror" | tail -2
ls -la final3.mp4 2>/dev/null || echo "not yet"
