#!/usr/bin/env bash
# Builds the site and checks every address in the result.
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

# The staging flag in the settings is the only switch between the two builds.
JEKYLL_ENV=production $jekyll build --config "$configs" --destination "$site"
python3 scripts/check_urls.py built --site "$site" $staging --report "_reports/urls-built.md"
