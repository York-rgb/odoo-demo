#!/usr/bin/env bash
# Weekly check: UniFi (all sites) + Ring (alarm sensors, battery cameras).
# Writes JSON results to ./out/ and prints a short status line per part.
set -u
cd "$(dirname "$0")"
mkdir -p out
[ -d node_modules ] || npm install --silent >/dev/null 2>&1
[ -f /root/.ccr/ca-bundle.crt ] && export NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt

python3 unifi_check.py --protect > out/unifi.json; echo "unifi exit=$?"
node ring_check.mjs > out/ring.json 2> out/ring.err; echo "ring exit=$?"
