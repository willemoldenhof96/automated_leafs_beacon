#!/usr/bin/env bash

while true; do
  date '+%H:%M:%S'

  curl -sS -D - -o /dev/null \
    "https://api-web.nhle.com/v1/gamecenter/2026020420/landing?_=$(date +%s)" \
    | grep -iE '^(HTTP|age|cache-control|cf-cache-status)'

  echo "-------------------------"
  sleep 1
done