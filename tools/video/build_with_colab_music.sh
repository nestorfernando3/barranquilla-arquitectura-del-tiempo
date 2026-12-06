#!/usr/bin/env bash
set -euo pipefail

# One-command Colab T4 offload for Barranquilla launch video soundtrack + dual MP4 delivery render.
# Usage (from repo root in macOS terminal):
#   ./tools/video/build_with_colab_music.sh [auto|tour|musicgen]

MODE="${1:-auto}"
REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO_ROOT"

mkdir -p video-lanzamiento/shared-audio video-lanzamiento/renders

echo "==> 1/3 Offloading Barranquilla soundtrack generation to Google Colab T4 (mode=$MODE)..."
colab-offload \
  --profile t4 \
  --name bq-music \
  --pip "yt-dlp transformers accelerate soundfile scipy" \
  --env "BGM_MODE=$MODE" \
  --script "$REPO_ROOT/tools/video/colab_barranquilla_music.py" \
  --out "$REPO_ROOT/video-lanzamiento/shared-audio"

BGM="$REPO_ROOT/video-lanzamiento/shared-audio/barranquilla-bgm.mp3"
if [[ ! -f "$BGM" ]]; then
  echo "Error: Expected $BGM from Colab offload." >&2
  exit 1
fi

echo "==> 2/3 Installing soundtrack into 9:16 and 16:9 HyperFrames projects..."
for proj in vertical-9x16 horizontal-16x9; do
  cp "$BGM" "$REPO_ROOT/video-lanzamiento/$proj/assets/audio/barranquilla-bgm.mp3"
  # Enable the bgm audio element if currently commented/disabled
  node -e '
    const fs = require("fs");
    const p = process.argv[1];
    let html = fs.readFileSync(p, "utf8");
    html = html.replace(/<!--\s*COLAB_BGM_START\s*([\s\S]*?)\s*COLAB_BGM_END\s*-->/, "$1");
    fs.writeFileSync(p, html, "utf8");
  ' "$REPO_ROOT/video-lanzamiento/$proj/index.html"
done

echo "==> 3/3 Checking and rendering both delivery MP4s..."
(
  cd "$REPO_ROOT/video-lanzamiento/vertical-9x16"
  hyperframes check --json >/dev/null
  hyperframes render --quality delivery -o ../renders/barranquilla-lanzamiento-9x16.mp4
)
(
  cd "$REPO_ROOT/video-lanzamiento/horizontal-16x9"
  hyperframes check --json >/dev/null
  hyperframes render --quality delivery -o ../renders/barranquilla-lanzamiento-16x9.mp4
)

echo "Done! Rendered:"
ls -lh "$REPO_ROOT/video-lanzamiento/renders/barranquilla-lanzamiento-9x16.mp4" \
       "$REPO_ROOT/video-lanzamiento/renders/barranquilla-lanzamiento-16x9.mp4"
