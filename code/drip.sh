#!/bin/bash
# 2h drip: +400 sample maps toward 1M (silent background run).
set -e
cd "$(dirname "$0")/.."
git pull -q --ff-only origin main || true
python3 code/gen_maps.py --n 400
python3 code/build_pages.py >/dev/null
python3 code/build_meta.py
# Guards: never commit/push an oversized archive (GitHub rejects files
# over 100 MB; the archive is sharded, so any big file means a regression).
big="$(find data -type f -size +90M -print -quit)"
if [ -n "$big" ]; then
  echo "DRIP GUARD: $big exceeds 90MB — not committing or pushing" >&2
  exit 1
fi
data_kb="$(du -sk data | cut -f1)"
if [ "$data_kb" -gt 819200 ]; then
  echo "DRIP GUARD: data/ is ${data_kb}KB, over the 800MB guard — not committing or pushing" >&2
  exit 1
fi
git add -A
git -c user.name="JAH System" -c user.email="jah@spacemap.local" commit -qm "Map drip: +400 samples" || true
git push -q origin main
echo "DRIP OK"
