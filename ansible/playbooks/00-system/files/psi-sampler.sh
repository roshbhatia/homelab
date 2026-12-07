#!/usr/bin/env bash
# Samples pressure-stall and blocked-task state to the root SSD, so evidence of a
# host stall survives the reboot that clears it. Deliberately writes to /var/log
# (sda) and never touches the USB-attached ZFS pool, which is the suspected stall.
set -uo pipefail

INTERVAL="${PSI_SAMPLE_INTERVAL:-10}"
LOG="${PSI_SAMPLE_LOG:-/var/log/psi-sampler.log}"

psi_field() {
  # $1 = file under /proc/pressure, $2 = line prefix (some|full)
  awk -v want="$2" '$1 == want { for (i = 2; i <= NF; i++) if ($i ~ /^avg10=/) { sub(/^avg10=/, "", $i); print $i; exit } }' \
    "/proc/pressure/$1" 2>/dev/null || echo "NA"
}

while :; do
  ts="$(date -Is)"
  load="$(awk '{print $1","$2","$3}' /proc/loadavg 2>/dev/null)"
  runq="$(awk '{print $4}' /proc/loadavg 2>/dev/null)"

  cpu_some="$(psi_field cpu some)"
  io_some="$(psi_field io some)"
  io_full="$(psi_field io full)"
  mem_some="$(psi_field memory some)"

  # Uninterruptible-sleep tasks: the discriminator between CPU starvation and
  # blocked I/O, since loadavg counts both.
  dcount="$(awk '$3 == "D" {n++} END {print n+0}' /proc/[0-9]*/stat 2>/dev/null)"
  dtasks="$(ps -eo state,comm --no-headers 2>/dev/null | awk '$1 ~ /^D/ {print $2}' | sort | uniq -c | sort -rn | head -5 | tr '\n' ' ' | tr -s ' ')"

  printf '%s load=%s runq=%s psi_cpu_some=%s psi_io_some=%s psi_io_full=%s psi_mem_some=%s d_tasks=%s dtop=[%s]\n' \
    "$ts" "$load" "$runq" "$cpu_some" "$io_some" "$io_full" "$mem_some" "$dcount" "${dtasks% }" >> "$LOG"

  sleep "$INTERVAL"
done
