#!/usr/bin/env bash
set -euo pipefail

if [[ -z ${AUDIBLE_TO_ABS_SHELL:-} ]]; then
  export AUDIBLE_TO_ABS_SHELL=1
  exec nix-shell -p audible-cli curl ffmpeg jq --run "$(printf '%q ' "$0" "$@")"
fi

readonly LIBRARY_HOST="${LIBRARY_HOST:-__HOMELAB_SITE_SITE_HOST_3__.local}"
readonly LIBRARY_ROOT="${LIBRARY_ROOT:-/storage/services/audiobookshelf/audiobooks}"
readonly ABS_URL="${ABS_URL:-https://audiobookshelf.__HOMELAB_SITE_TAILNET_DOMAIN_2__}"
readonly OP_ITEM="${OP_ITEM:-op://Homelab/homelab.audiobookshelf}"

KEEP=0
WORK=""

cleanup() {
  [[ ${KEEP} -eq 1 || -z ${WORK} ]] || rm -rf "${WORK:?}"
}
trap cleanup EXIT

log() { echo "[audible-to-abs] $*" >&2; }
die() {
  echo "ERROR: $*" >&2
  exit 1
}

usage() {
  cat >&2 << 'EOF'
usage: audible-to-audiobookshelf.sh --asin ASIN [--keep]

Downloads an owned Audible title, strips DRM into a chaptered .m4b, copies it
into the Audiobookshelf library on __HOMELAB_SITE_SITE_HOST_3__, then triggers a library scan.

options:
  --asin ASIN   Audible ASIN. List owned titles with: audible library list
  --keep        keep the work dir instead of deleting it on exit

env overrides:
  LIBRARY_HOST  ssh target holding the library   (default __HOMELAB_SITE_SITE_HOST_3__.local)
  LIBRARY_ROOT  library root on that host
  ABS_URL       Audiobookshelf base URL
  OP_ITEM       1Password item holding api_token and library_id
EOF
}

sanitize() {
  printf '%s' "$1" | tr '/' '-' | sed -e 's/[[:space:]]\{1,\}/ /g' -e 's/^ *//' -e 's/ *$//'
}

remote() {
  local quoted
  quoted="$(printf '%q ' "$@")"
  ssh "${LIBRARY_HOST}" "${quoted}"
}

remote_put() {
  local src="$1" dst="$2"
  ssh "${LIBRARY_HOST}" "cat > $(printf '%q' "${dst}")" < "${src}"
}

main() {
  local asin=""

  while [[ $# -gt 0 ]]; do
    case "$1" in
      --asin)
        asin="${2:-}"
        shift 2
        ;;
      --keep)
        KEEP=1
        shift
        ;;
      -h | --help)
        usage
        exit 0
        ;;
      *) die "unknown argument: $1" ;;
    esac
  done

  [[ -n ${asin} ]] || {
    usage
    die "--asin is required"
  }

  local cmd
  for cmd in audible curl ffmpeg ffprobe jq op ssh; do
    command -v "${cmd}" > /dev/null || die "${cmd} not found on PATH"
  done
  [[ -f "${HOME}/.audible/audible.json" ]] ||
    die "no Audible auth. Run: nix-shell -p audible-cli --run 'audible quickstart'"

  WORK="$(mktemp -d "${TMPDIR:-/tmp}/audible-to-abs.XXXXXX")"
  local work="${WORK}"
  log "work dir ${work}"

  log "fetching metadata for ${asin}"
  audible api "/1.0/library/${asin}" \
    -p response_groups=contributors,series,product_desc,product_attrs \
    > "${work}/meta.json" ||
    die "metadata fetch failed. Is ${asin} in your library?"

  local author title series seq
  author="$(sanitize "$(jq -r '.item.authors[0].name' "${work}/meta.json")")"
  title="$(sanitize "$(jq -r '.item.title' "${work}/meta.json")")"
  series="$(sanitize "$(jq -r '.item.series[0].title // ""' "${work}/meta.json")")"
  seq="$(jq -r '.item.series[0].sequence // ""' "${work}/meta.json")"
  [[ -n ${author} && ${author} != "null" ]] || die "no author in metadata"
  [[ -n ${title} && ${title} != "null" ]] || die "no title in metadata"

  local book_dir="${title}"
  if [[ -n ${series} && ${seq} =~ ^[0-9]+$ ]]; then
    book_dir="$(printf '%s %02d - %s' "${series}" "${seq}" "${title}")"
  elif [[ -n ${series} && -n ${seq} ]]; then
    book_dir="${series} ${seq} - ${title}"
  fi
  local dest="${LIBRARY_ROOT}/${author}/${book_dir}"
  log "target ${dest}"

  log "downloading from Audible"
  audible download --asin "${asin}" --aaxc --cover --cover-size 1215 \
    --chapter -y -o "${work}" > /dev/null ||
    die "download failed"

  local encrypted
  encrypted="$(find "${work}" -maxdepth 1 -name '*.aaxc' | head -1)"
  [[ -n ${encrypted} ]] || encrypted="$(find "${work}" -maxdepth 1 -name '*.aax' | head -1)"
  [[ -n ${encrypted} ]] || die "no .aaxc or .aax landed in ${work}"

  local -a decrypt_args
  if [[ ${encrypted} == *.aaxc ]]; then
    local voucher="${encrypted%.aaxc}.voucher"
    [[ -f ${voucher} ]] || die "voucher missing for ${encrypted}"
    decrypt_args=(
      -audible_key "$(jq -r '.content_license.license_response.key' "${voucher}")"
      -audible_iv "$(jq -r '.content_license.license_response.iv' "${voucher}")"
    )
  else
    decrypt_args=(-activation_bytes "$(audible activation-bytes)")
  fi

  local m4b="${work}/${author} - ${title}.m4b"
  log "decrypting to m4b"
  ffmpeg -y -loglevel error "${decrypt_args[@]}" -i "${encrypted}" \
    -c copy -map_metadata 0 -map_chapters 0 "${m4b}" ||
    die "ffmpeg decrypt failed"

  local minutes chapters
  minutes="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "${m4b}" |
    awk '{printf "%d", $1 / 60}')"
  chapters="$(ffprobe -v error -show_chapters -print_format json "${m4b}" | jq '.chapters | length')"
  [[ ${chapters} -gt 0 ]] || die "no chapters in output"
  ffmpeg -v error -t 60 -i "${m4b}" -f null - || die "output does not decode"

  local expected drift
  expected="$(jq -r '.item.runtime_length_min // 0' "${work}/meta.json")"
  drift=$((minutes - expected))
  [[ ${drift} -ge 0 ]] || drift=$((-drift))
  log "verified: ${minutes} min (Audible says ${expected}), ${chapters} chapters"
  [[ ${expected} -eq 0 || ${drift} -le 1 ]] ||
    die "duration ${minutes} min does not match Audible's ${expected} min"

  log "publishing to ${LIBRARY_HOST}"
  remote mkdir -p -- "${dest}"
  remote_put "${m4b}" "${dest}/${author} - ${title}.m4b"

  local cover
  cover="$(find "${work}" -maxdepth 1 -name '*.jpg' | head -1)"
  if [[ -n ${cover} ]] && ! remote test -e "${dest}/cover.jpg"; then
    remote_put "${cover}" "${dest}/cover.jpg"
  fi

  local local_size remote_size
  local_size="$(wc -c < "${m4b}" | tr -d ' ')"
  remote_size="$(remote stat -c '%s' "${dest}/${author} - ${title}.m4b")"
  [[ ${local_size} == "${remote_size}" ]] ||
    die "size mismatch after copy: ${local_size} local vs ${remote_size} remote"

  log "triggering Audiobookshelf scan"
  local token library_id
  token="$(op read "${OP_ITEM}/api_token")"
  library_id="$(op read "${OP_ITEM}/library_id")"
  curl -fsS -o /dev/null -X POST -H "Authorization: Bearer ${token}" \
    "${ABS_URL}/api/libraries/${library_id}/scan" ||
    die "scan trigger failed"

  local rel_path="${author}/${book_dir}" item_id="" waited=0
  while [[ ${waited} -lt 60 ]]; do
    item_id="$(curl -fsS -H "Authorization: Bearer ${token}" \
      "${ABS_URL}/api/libraries/${library_id}/items?limit=500" |
      jq -r --arg p "${rel_path}" '.results[] | select(.relPath == $p) | .id')"
    [[ -z ${item_id} ]] || break
    sleep 2
    waited=$((waited + 2))
  done
  [[ -n ${item_id} ]] || die "scan did not surface ${rel_path} within 60s"

  log "matching metadata against the Audible provider"
  curl -fsS -o /dev/null -X POST -H "Authorization: Bearer ${token}" \
    -H "Content-Type: application/json" \
    -d "$(jq -nc --arg t "${title}" --arg a "${author}" \
      '{provider: "audible", title: $t, author: $a}')" \
    "${ABS_URL}/api/items/${item_id}/match" ||
    die "metadata match failed"

  log "done: ${author}/${book_dir}"
}

main "$@"
