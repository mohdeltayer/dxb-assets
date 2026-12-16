#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONUTF8=1
python -c "from PIL import features; assert features.check('raqm'), 'Pillow needs RAQM'"
node validate-cover.cjs arabic-reel-cover-layouts.json
node test-cover.cjs
python test_visual.py
python test_release.py
python test_v12.py
python test_v13.py
echo 'PASS: all suites completed. Local fixtures only; not production approval.'
