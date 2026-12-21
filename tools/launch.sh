#!/bin/sh
# Go-live in one commit. Run from the site folder: sh tools/launch.sh athletics.example.org
# Writes CNAME, points the site at the domain, turns indexing on. Does not push.
set -e
DOMAIN="$1"
[ -n "$DOMAIN" ] || { echo "usage: sh tools/launch.sh DOMAIN"; exit 1; }
cd "$(dirname "$0")/.."
if grep -q 'sample: true' _data/games.yml; then
  echo "Stop: sample games are still in _data/games.yml. Delete them first."; exit 1
fi
if grep -q '^launched: true' _config.yml; then
  echo "Already launched."; exit 1
fi
printf '%s\n' "$DOMAIN" > CNAME
sed -i.bak -e 's|^baseurl: .*|baseurl: ""|' -e "s|^url: .*|url: https://$DOMAIN|" -e 's|^launched: .*|launched: true|' _config.yml
rm -f _config.yml.bak
git add CNAME _config.yml
git commit -m "Launch on $DOMAIN"
echo "Committed. Push to main, then set the custom domain in the repo's Pages settings and check https://$DOMAIN loads the new site."
