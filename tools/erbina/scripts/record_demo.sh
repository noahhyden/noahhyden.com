#!/usr/bin/env bash
# Regenerate docs/demo.gif via docs/demo.tape; needs vhs, ffmpeg and the claude CLI.
set -euo pipefail

cd "$(dirname "$0")/.."
export PATH="$HOME/go/bin:$HOME/.local/bin:$PATH"

REPO="$(pwd)"
WORKDIR="$HOME/.cache/erbina-demo"
RAW=docs/.demo-raw.gif
OUT=docs/demo.gif

# Work dir the tape drives: an erbina.mcp.json pointing at this checkout's server.py.
echo "setting up work dir $WORKDIR…"
mkdir -p "$WORKDIR"
printf '{ "mcpServers": { "erbina": { "command": "uv", "args": ["run", "--script", "%s/server.py"] } } }\n' \
  "$REPO" > "$WORKDIR/erbina.mcp.json"

# fresh state so the install actually runs in the recording
pipx uninstall httpie >/dev/null 2>&1 || true

echo "recording $RAW via vhs…"
vhs docs/demo.tape

# Crop the usage footer (672px keeps the conversation), speed up 2x, hold the final answer.
echo "cropping footer + speeding up + holding the answer → $OUT…"
ffmpeg -y -i "$RAW" \
  -vf "crop=1200:672:0:0,scale=960:-1:flags=lanczos,setpts=PTS/2,tpad=stop_mode=clone:stop_duration=2,fps=15,split[s0][s1];[s0]palettegen=max_colors=128:stats_mode=full[p];[s1][p]paletteuse=dither=bayer" \
  "$OUT"

rm -f "$RAW"
echo "done: $OUT ($(du -h "$OUT" | cut -f1))"
