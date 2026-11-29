#!/bin/bash
# Final renders of Episodes 1 and 2 (9:16 + 16:9) + mobile files (< 15 MB) + QC. Run from tools/episode_maker after clips are installed and mouths made.
set -e
export FINAL=1
A=out/gpu-results/music-cues-v5-001/dumpling_out/audio
for e in ep01 ep02; do
  for o in "" "--land"; do
    if [ "$e" = ep01 ]; then MUSIC_FILE=$A/bed_b_pipa120__s502.flac python3 animatic/render.py $e $o; else MUSIC_FILE=$A/bed_c_kalimba90__s502.flac MUSIC_CUE=$A/emotional_dad90__s501.flac python3 animatic/render.py $e $o; fi
  done
done
for f in out/episode-0?-v5.mp4 out/episode-0?-v5-land.mp4; do
  m=${f%.mp4}-mobile.mp4
  if [[ $f == *land* ]]; then sc=1280:720; else sc=720:1280; fi
  ffmpeg -v error -y -i $f -vf scale=$sc:flags=lanczos -c:v libx264 -preset slow -b:v 900k -maxrate 1200k -bufsize 2400k -pix_fmt yuv420p -c:a aac -b:a 96k -ac 2 -movflags +faststart $m
  echo $m $(du -h $m | cut -f1) $(ffprobe -v error -show_entries format=duration -of csv=p=0 $m)
  python3 qc_flash.py $f | tail -1
  ffmpeg -nostats -i $f -af ebur128=peak=true -f null - 2>&1 | grep -A12 Summary | grep -E "I:|Peak:" | tr '\n' ' '; echo
done
