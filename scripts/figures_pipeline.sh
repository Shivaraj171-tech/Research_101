#!/bin/sh
# Real result figures -> explainer page -> videos.
#   0. (optional, on a computer that can download models)  python3 scripts/layout_detect.py --pdfs <folder or .zip>
#   1. sh scripts/figures_pipeline.sh <folder-or-zip-of-PDFs>   extract with every extractor available, quality
#      flags, contact sheets in assets/figures/sheets/, then STOP
#   2. vision check: a vision model (Claude) reads each sheet and fills assets/figures/vision.json following
#      assets/figures/VISION_CHECK.md; then  python3 scripts/extract_figures.py --repick
#   3. a person skims assets/figures/review.html; overrides go in assets/figures/selection.json, then --repick
#   4. sh scripts/figures_pipeline.sh --render [slug ...]       rebuild the page and re-render the videos
set -e
cd "$(dirname "$0")/.."
if [ "$1" != "--render" ]; then
  [ -n "$1" ] || { echo "usage: $0 <pdf folder or .zip> | --render [slug ...]"; exit 1; }
  python3 scripts/extract_figures.py --pdfs "$1"
  echo "Next: vision check (assets/figures/VISION_CHECK.md), then --repick, review.html, and --render"
  exit 0
fi
shift
python3 scripts/build_explainer_page.py
if [ $# -gt 0 ]; then SLUGS="$*"; else
  SLUGS=$(python3 -c "import json;d=json.load(open('assets/figures/index.json'));print(' '.join(s for s,v in d.items() if any(f.get('use') for f in v.get('figures',[]))))")
fi
[ -n "$SLUGS" ] || { echo "No papers with picked figures; nothing to render."; exit 0; }
N=6; i=0; LOG=$(mktemp -d)
for s in $SLUGS; do eval "B$((i % N))=\"\$B$((i % N)) $s\""; i=$((i+1)); done
for k in $(seq 0 $((N-1))); do
  eval "b=\$B$k"; [ -n "$b" ] || continue
  ( node scripts/record_videos.js assets/videos $b && node scripts/record_videos.js --short assets/videos/short $b ) > "$LOG/w$k.log" 2>&1 &
done
wait
cat "$LOG"/w*.log | grep -i "done\|error" || true
echo "Videos updated for: $SLUGS"
