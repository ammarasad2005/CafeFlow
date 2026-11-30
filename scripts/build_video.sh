#!/bin/bash
# Build the final D6 video: slides kept, prototype walkthrough replaced by the
# real product (cafe-flow-fast.vercel.app), caption strip burned, QR end card appended.
set -e
W=/tmp/walk
VID=/home/z/my-project/upload/D09-teamDequeue-D6.mp4
RAW=$W/raw/14f9e45a0b0d06338cc76e7ebe4cc37e.webm

# boundaries (seconds)
CUT1=189.30            # slide -> prototype (now -> real product)
CUT2=249.067           # prototype -> limitations
ORIG_END=268.62
B_RAW_START=3.75       # walkthrough raw trim
B_RAW_END=63.517       # 59.767 s
DUR=9                  # QR end card

ENC="-c:v libx264 -crf 17 -preset medium -pix_fmt yuv420p -c:a aac -b:a 160k -ar 44100"

echo "== segment A (0 .. $CUT1) slides =="
ffmpeg -y -v error -ss 0 -to $CUT1 -i $VID \
  -vf "drawbox=x=0:y=648:w=1280:h=72:color=0x0C1526:t=fill" \
  $ENC $W/segA.mp4

echo "== segment B (real product walkthrough) =="
ffmpeg -y -v error \
  -ss $B_RAW_START -to $B_RAW_END -i $RAW \
  -loop 1 -framerate 30 -t 59.767 -i $W/phone_mask.png \
  -loop 1 -framerate 30 -t 59.767 -i $W/phone_bezel.png \
  -ss $CUT1 -to $CUT2 -i $VID \
  -filter_complex "\
[0:v]fps=30,scale=294:594:flags=lanczos[ph];\
[ph][1:v]alphamerge[phm];\
color=c=0x203864:s=1280x720:r=30:d=59.767[bg];\
[bg][phm]overlay=493:44[b1];\
[b1][2:v]overlay=0:0[b2];\
[b2]drawbox=x=0:y=648:w=1280:h=72:color=0x0C1526:t=fill,format=yuv420p[vb]" \
  -map "[vb]" -map 3:a -t 59.767 $ENC $W/segB.mp4

echo "== segment C (limitations) =="
ffmpeg -y -v error -ss $CUT2 -to $ORIG_END -i $VID \
  -vf "drawbox=x=0:y=648:w=1280:h=72:color=0x0C1526:t=fill" \
  $ENC $W/segC.mp4

echo "== segment D (QR end card) =="
ffmpeg -y -v error -loop 1 -framerate 30 -t $DUR -i $W/qr_card.png \
  -f lavfi -t $DUR -i anullsrc=r=44100:cl=stereo \
  -vf "fade=t=in:st=0.3:d=0.8,format=yuv420p" \
  -c:v libx264 -crf 17 -preset medium -c:a aac -b:a 160k -ar 44100 -shortest $W/segD.mp4

echo "== concat =="
cat > $W/list.txt <<EOF
file 'segA.mp4'
file 'segB.mp4'
file 'segC.mp4'
file 'segD.mp4'
EOF
ffmpeg -y -v error -f concat -safe 0 -i $W/list.txt -c copy $W/master.mp4

echo "== burn captions =="
ffmpeg -y -v error -i $W/master.mp4 -vf "ass=$W/captions.ass" \
  -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p \
  -c:a aac -b:a 160k -movflags +faststart $W/final.mp4

ffprobe -v error -show_entries format=duration,size -of default=nw=1 $W/final.mp4
echo "== done =="
