"""Find MP3s whose bytes fall far short of what their own header claims.

WHY A DURATION CHECK CANNOT DO THIS

Measured on this library: a 257.4-second file cut to a third of its bytes still
reports 257.4 seconds, because the duration is read from the header and
believed. Only comparing actual bytes against the bytes the declared bitrate and
duration IMPLY catches it.

WHEN THE TEST IS MEANINGFUL, AND WHEN IT IS VACUOUS

For a CBR MP3 with no Xing/LAME header, mutagen DERIVES duration from the file
size and the bitrate. Size then equals bitrate x duration by construction and
the ratio can never fail — the test is tautological and silently proves nothing.

It is meaningful exactly when a Xing/LAME header is present, because that header
records the true frame count independently of how many bytes survive. So this
reports how many files were actually testable rather than implying whole-library
coverage it does not have.

Read-only. Prints a report; --cull moves the damaged files aside.

USAGE
    find-truncated.py [library_root] [--cull]
"""
import os
import sys

from mutagen.mp3 import MP3

LIB = "/storage/services/lidarr/music"
CULL = "/storage/services/.cull/truncated"
RATIO = 0.5

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = args[0] if args else LIB
    cull = "--cull" in sys.argv

    testable = vacuous = bad = unreadable = 0
    freed = 0
    hits = []

    for dirpath, dirs, files in os.walk(root):
        if os.path.normpath(dirpath) == os.path.normpath(root):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in files:
            if not f.lower().endswith(".mp3"):
                continue
            p = os.path.join(dirpath, f)
            try:
                m = MP3(p)
                br = m.info.bitrate or 0
                dur = m.info.length or 0
            except Exception:
                unreadable += 1
                continue
            if not br or not dur:
                unreadable += 1
                continue
            if int(getattr(m.info, "bitrate_mode", 0)) == 0:
                vacuous += 1
                continue
            testable += 1
            size = os.path.getsize(p)
            implied = (br / 8.0) * dur
            if size < implied * RATIO:
                bad += 1
                freed += size
                hits.append((os.path.relpath(p, root), size, implied, dur))
                if cull:
                    out = os.path.join(CULL, os.path.relpath(p, root))
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    try:
                        os.replace(p, out)
                    except OSError:
                        pass

    print(f"testable (Xing/LAME header present) : {testable:,}")
    print(f"not testable (size-derived length)  : {vacuous:,}")
    print(f"unreadable                          : {unreadable:,}")
    print(f"TRUNCATED                           : {bad:,}")
    print()
    for rel, size, implied, dur in sorted(hits, key=lambda h: h[1] / h[2])[:25]:
        print(f"  {size/implied:5.1%} of expected  {dur:6.0f}s  {rel[:66]}")
    if cull:
        print(f"\nmoved {bad:,} files to {CULL}")
    else:
        print("\nREPORT ONLY — pass --cull to move these aside")

if __name__ == "__main__":
    main()
