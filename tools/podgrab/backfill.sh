#!/bin/bash
set -uo pipefail

DB=${DB:-/storage/services/podgrab/config/podgrab.db}
SVC=${SVC:-__HOMELAB_SITE_SERVICE_ADDRESS_1__:8080}
MAX_INFLIGHT=${MAX_INFLIGHT:-3}

q() {
  local out rc
  for _ in 1 2 3 4 5; do
    out=$(sqlite3 -cmd ".timeout 30000" "$DB" "$1" 2>/dev/null); rc=$?
    if [ $rc -eq 0 ]; then printf '%s' "$out"; return 0; fi
    sleep 3
  done
  return 1
}

declare -A sent

total=$(q "select count(*) from podcast_items where download_status=0;") || total="?"
echo "queued for download: $total"

while :; do
  inflight=$(q "select count(*) from podcast_items where download_status=1;") || { sleep 15; continue; }
  if [ "${inflight:-0}" -ge "$MAX_INFLIGHT" ]; then sleep 10; continue; fi

  cand=$(q "select id from podcast_items where download_status=0 order by pub_date desc limit 40;") || { sleep 15; continue; }
  if [ -z "$cand" ]; then echo "queue drained"; break; fi

  picked=""
  for id in $cand; do
    if [ -z "${sent[$id]:-}" ]; then picked=$id; break; fi
  done
  if [ -z "$picked" ]; then sleep 20; continue; fi

  sent[$picked]=1
  curl -s -o /dev/null --max-time 20 "http://$SVC/podcastitems/$picked/download"
  left=$(q "select count(*) from podcast_items where download_status=0;") || left="?"
  echo "$(date +%H:%M:%S) queued $picked  ($left left)"
  sleep 4
done

echo BACKFILL_DONE
q "select download_status, count(*) from podcast_items group by download_status;"
