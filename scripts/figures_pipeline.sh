#!/bin/sh
# Real result figures -> explainer page -> videos, in one go.
#   sh scripts/figures_pipeline.sh <folder-or-zip-of-PDFs>        extract, then STOP for review
#   sh scripts/figures_pipeline.sh --render [slug ...]             after review: rebuild page + re-render videos
# Step 1 writes assets/figures/review.html: open it, check the green picks, override any in
# assets/figures/selection.json ({"vidp": [4, "table 2"]}) and run  python3 scripts/extract_figures.py --sheet-only
set -e
cd "$(dirname "$0")/.."
if [ "$1" != "--render" ]; then
  [ -n "$1" ] || { echo "usage: $0 <pdf folder or .zip> | --render [slug ...]"; exit 1; }
  python3 scripts/extract_figures.py --pdfs "$1"
  echo "Now check assets/figures/review.html, then: sh scripts/figures_pipeline.sh --render"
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
