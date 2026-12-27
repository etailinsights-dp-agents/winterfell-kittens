#!/usr/bin/env bash
# Checks that no file names a buyer and that every photo is ready to be public,
# makes the sized copies of the photos, builds the site, and checks the result: every
# address, the markup of every page, and each rebuilt page against what the Wix page said.
#
# The workflows and a person at a keyboard run this same script, so a pass means
# the same thing everywhere.
#
#   scripts/build.sh preview      the preview site, into _site
#   scripts/build.sh production   the live site, into _site-production
#
# Set JEKYLL to use another Jekyll command than "bundle exec jekyll".
set -euo pipefail
cd "$(dirname "$0")/.."

jekyll=${JEKYLL:-bundle exec jekyll}
case "${1:-}" in
  preview)    configs=_config.yml,_config.staging.yml; site=_site;            staging=--staging ;;
  production) configs=_config.yml;                     site=_site-production; staging= ;;
  *) echo "usage: scripts/build.sh preview|production" >&2; exit 2 ;;
esac

# This repo is public. Stop before building if any file names a buyer, or if a
# photo still carries camera or place data. Then make the sized copies of her photos.
mkdir -p _reports
python3 scripts/check_privacy.py | tee _reports/privacy.txt
python3 scripts/build_photos.py | tee _reports/photos.txt

# The staging flag in the settings is the only switch between the two builds. The
# build checks every kitten and litter record, and says in one line what it read.
JEKYLL_ENV=production $jekyll build --config "$configs" --destination "$site" | tee _reports/build.log
sed -n -e 's/\x1b\[[0-9;]*m//g' -e '/^ *Data: /{s/^ *Data: *//p;q}' _reports/build.log > _reports/data.txt
# All three checks run even when one fails, so that one report shows everything.
status=0
python3 scripts/check_urls.py built --site "$site" $staging --report "_reports/urls-built.md" || status=1
python3 scripts/check_html.py --site "$site" --report "_reports/html.md" || status=1
python3 scripts/check_parity.py --site "$site" --report "_reports/parity.md" || status=1
exit $status
