"""Turn triage decisions into an actionable delete list + backfill queue.

Reads the library snapshot and the decisions the webapp saved, then writes an
auditable set of artifacts to out/. Nothing here deletes anything — delete.sh is
a plain, greppable list you run by hand on the lidarr RW pod.

    python3 scripts/apply_decisions.py

Outputs (out/):
    delete.sh            sh script: `sh delete.sh dry` (default) or `sh delete.sh run`
    backfill.tsv         artist<TAB>album<TAB>source  — albums to add+monitor in lidarr
    features_review.txt  want-none artists NOT ok-as-featured (guest tracks to hunt, optional)
    mislabeled_review.txt artists flagged as bad merges — split by hand, never deleted
    summary.txt          human-readable tally
"""
import json, os, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, 'web', 'library.json')
DEC = os.path.join(ROOT, 'data', 'decisions.json')
OUT = os.path.join(ROOT, 'out')
os.makedirs(OUT, exist_ok=True)

def load(p, default):
    try:
        return json.load(open(p))
    except Exception:
        return default

def main():
    lib = load(LIB, {'artists': []})
    dec = load(DEC, {})
    by_name = {a['name']: a for a in lib['artists']}

    del_artists = []
    prune_albums = []
    backfill = []
    feat_hunt = []
    keep_loose_note = []
    mislabeled = []

    for name, d in dec.items():
        v = d.get('verdict')
        art = by_name.get(name)
        if v == 'flag':
            mislabeled.append((name, d.get('note') or ''))
        elif v == 'none':
            del_artists.append((name, d.get('size_mb', 0), d.get('tracks', 0)))
            if not d.get('featured'):
                feat_hunt.append(name)
        elif v == 'some':
            keep = set(d.get('keep_albums') or [])
            if art:
                for al in art['albums']:
                    if al.get('loose'):
                        keep_loose_note.append(name)
                        continue
                    if al['name'] not in keep:
                        prune_albums.append((name, al['name'], al.get('size_mb', 0)))
            for title in (d.get('add_albums') or []):
                backfill.append((name, title, 'some'))
        elif v == 'all':
            add = d.get('add_albums')
            if add == '*' or add is None:
                add = []
            for title in add:
                backfill.append((name, title, 'all'))

    ts = time.strftime('%Y-%m-%d %H:%M')
    del_mb = sum(x[1] for x in del_artists) + sum(x[2] for x in prune_albums)
    lines = [
        '#!/bin/sh',
        f'# generated {ts} from decisions.json — QUARANTINE LIST for the music library.',
        '# Reversible by design: `run` MOVES folders into /music/.trash/<stamp>/ (mirroring',
        '# their path) rather than rm-ing them. Nothing is destroyed until you empty the trash.',
        '# Run on the lidarr pod (it mounts /music read-write; navidrome is read-only):',
        '#   kubectl -n lidarr exec -it deploy/lidarr -- sh   then paste this, or:',
        '#   kubectl -n lidarr cp delete.sh <pod>:/tmp/ && kubectl -n lidarr exec <pod> -- sh /tmp/delete.sh run',
        '# Usage:  sh delete.sh dry   (default, prints)   |   sh delete.sh run   (quarantines)',
        '# Restore:  mv /music/.trash/<stamp>/<path> /music/<path>',
        '# Empty (permanent):  rm -rf /music/.trash   (only once you are sure)',
        f'# Reclaims ~{del_mb / 1024:.1f} GB across {len(del_artists)} artists + {len(prune_albums)} pruned albums.',
        'set -eu',
        'MODE="${1:-dry}"',
        'cd /music',
        '# one timestamped trash dir per run so repeated runs never clobber each other.',
        'TRASH=".trash/$(date +%Y%m%d-%H%M%S)"',
        'quarantine() {',
        '  if [ ! -e "$1" ]; then echo "skip (already gone): $1"; return; fi',
        '  if [ "$MODE" = run ]; then',
        '    dest="$TRASH/$1"',
        '    mkdir -p "$(dirname "$dest")"',
        '    mv "$1" "$dest" && echo "QUARANTINED: $1 -> $dest"',
        '  else',
        '    echo "would quarantine: $1 -> $TRASH/$1"',
        '  fi',
        '}',
        '',
        f'# ===== want none: {len(del_artists)} whole artist folders =====',
    ]
    for name, _mb, _tk in sorted(del_artists):
        lines.append(f'quarantine {sh_quote(name)}')
    lines.append('')
    lines.append(f'# ===== want some: {len(prune_albums)} unselected albums pruned =====')
    for name, album, _mb in sorted(prune_albums):
        lines.append(f'quarantine {sh_quote(name + "/" + album)}')
    lines.append('')
    lines.append('echo "----"; echo "delete.sh finished in $MODE mode."')
    lines.append('if [ "$MODE" = run ]; then echo "trash: /music/$TRASH  (restore with mv, or rm -rf /music/.trash to purge)"; fi')
    write(os.path.join(OUT, 'delete.sh'), '\n'.join(lines) + '\n')
    os.chmod(os.path.join(OUT, 'delete.sh'), 0o755)

    bf = ['# artist\talbum\tsource  — add each artist in lidarr, monitor these albums,',
          '# then resume Soularr to fetch the monitored albums.']
    for name, album, src in backfill:
        bf.append(f'{name}\t{album}\t{src}')
    write(os.path.join(OUT, 'backfill.tsv'), '\n'.join(bf) + '\n')

    fr = ['# want-none artists you did NOT mark "ok as a featured guest".',
          '# Deleting their folder (above) removes their OWN releases; guest spots live',
          '# under OTHER artists\' folders and are left intact. To also scrub guest',
          '# appearances, run this on the lidarr pod (reads embedded tags, non-destructive):',
          '#',
          '#   cd /music && for a in $(cat features_review.txt | grep -v \'^#\'); do',
          '#     grep -rIl "$a" . 2>/dev/null; done   # then review before removing',
          '#']
    fr += [n for n in feat_hunt]
    write(os.path.join(OUT, 'features_review.txt'), '\n'.join(fr) + '\n')

    ml = ['# artists flagged as MISLABELED / bad merge in triage — two distinct acts',
          '# sharing one name or folder. NOT deleted and NOT backfilled: split each by',
          '# hand (retag the wrong act into its own artist folder), then re-triage.',
          '#']
    ml += [f'{name}\t{note}' if note else name for name, note in sorted(mislabeled)]
    write(os.path.join(OUT, 'mislabeled_review.txt'), '\n'.join(ml) + '\n')

    tally = {'none': 0, 'some': 0, 'all': 0, 'flag': 0}
    for d in dec.values():
        tally[d.get('verdict', '?')] = tally.get(d.get('verdict', '?'), 0) + 1
    summ = [
        f'triage summary ({ts})',
        f'  decided:            {len(dec)} artists',
        f'  want none (delete): {tally["none"]}',
        f'  want some (prune):  {tally["some"]}',
        f'  want all (keep):    {tally["all"]}',
        f'  mislabeled (flag):  {tally["flag"]}',
        '',
        f'  whole folders to delete: {len(del_artists)}',
        f'  albums to prune:         {len(prune_albums)}',
        f'  space reclaimed:         ~{del_mb / 1024:.1f} GB',
        f'  albums to backfill:      {len(backfill)}',
        f'  featured-guest hunts:    {len(feat_hunt)} (optional)',
        f'  mislabeled to split:     {len(mislabeled)} (see mislabeled_review.txt)',
    ]
    if keep_loose_note:
        summ.append(f'  note: kept loose tracks for {len(set(keep_loose_note))} want-some artists (not in any album folder)')
    text = '\n'.join(summ) + '\n'
    write(os.path.join(OUT, 'summary.txt'), text)
    print(text)
    print(f'wrote: {OUT}/{{delete.sh, backfill.tsv, features_review.txt, mislabeled_review.txt, summary.txt}}')

def sh_quote(s):
    return "'" + s.replace("'", "'\\''") + "'"

def write(p, s):
    with open(p, 'w') as f:
        f.write(s)

if __name__ == '__main__':
    main()
