#!/usr/bin/env bash

while true; do
  date '+%H:%M:%S'

  curl -sS \
    "https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/summary?event=401892815" \
    | jq -c '.header.competitions[0] | {
        clock: .status.displayClock,
        period: .status.period,
        teams: [.competitors[] | {
          team: .team.abbreviation,
          score: .score
        }]
      }'

  sleep 1
done