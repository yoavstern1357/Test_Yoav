#!/bin/bash
# Re-render ONE episode (9:16 master + mobile file, optionally 16:9) after clips were replaced (import_improved.py) or re-made.
# Usage (from anywhere): tools/episode_maker/final_one.sh ep01|ep02 [--land]
# Same music, mastering and QC as final_all.sh; run final_all.sh instead when both episodes changed.
set -e
cd "$(dirname "$0")"
e=$1; [ "$e" = ep01 ] || [ "$e" = ep02 ] || { echo "usage: final_one.sh ep01|ep02 [--land]"; exit 2; }
export FINAL=1
A=out/gpu-results/music-cues-v5-001/dumpling_out/audio
orients=("")
[ "$2" = "--land" ] && orients=("" "--land")
for o in "${orients[@]}"; do
  if [ "$e" = ep01 ]; then MUSIC_FILE=$A/bed_b_pipa120__s502.flac python3 animatic/render.py $e $o
  else MUSIC_FILE=$A/bed_c_kalimba90__s502.flac MUSIC_CUE=$A/emotional_dad90__s501.flac python3 animatic/render.py $e $o; fi
done
n=${e#ep}
for f in out/episode-$n-v5.mp4 $( [ "$2" = "--land" ] && echo out/episode-$n-v5-land.mp4 ); do
  m=${f%.mp4}-mobile.mp4
  if [[ $f == *land* ]]; then sc=1280:720; else sc=720:1280; fi
  ffmpeg -v error -y -i $f -vf scale=$sc:flags=lanczos -c:v libx264 -preset slow -b:v 900k -maxrate 1200k -bufsize 2400k -pix_fmt yuv420p -c:a aac -b:a 96k -ac 2 -movflags +faststart $m
  echo $m $(du -h $m | cut -f1) $(ffprobe -v error -show_entries format=duration -of csv=p=0 $m)
  python3 qc_flash.py $f | tail -1
  ffmpeg -nostats -i $f -af ebur128=peak=true -f null - 2>&1 | grep -A12 Summary | grep -E "I:|Peak:" | tr '\n' ' '; echo
done
