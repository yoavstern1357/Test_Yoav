#!/bin/bash
# Install generated clips: 12 fps ("on twos", no RIFE) -> 24 fps by frame duplication, 720x1280, near-lossless. Usage: install_clips.sh <raw_dir> <inst_dir> [ids...]
raw=$1; inst=$2; shift 2; mkdir -p "$inst"
for f in "$raw"/*.mp4; do id=$(basename "$f" .mp4); if [ $# -gt 0 ] && [[ ! " $* " =~ " $id " ]]; then continue; fi
  ffmpeg -v error -y -i "$f" -vf "fps=24,scale=720:1280:flags=lanczos" -c:v libx264 -crf 14 -preset fast -pix_fmt yuv420p -an "$inst/$id.mp4"; done
