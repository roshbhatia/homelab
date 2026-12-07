# iPod (Rockbox) setup

Target: iPod Video (5/5.5G) running Rockbox 4.0, iFlash board, 1 TB SD card.
Library goal: the whole library at 320 kbps MP3 — see the `ipod-target-format` memory.

## Files

| file | purpose |
| --- | --- |
| `rockbox-config.cfg` | loadable Rockbox settings, key names and value ranges read from Rockbox's `apps/settings_list.c` |
| `eq-ccz-dc03.cfg` | EQ for the CCZ DC03 IEMs; load after the config above |
| `sync-ipod.py` | make the iPod match `/music` without recopying what is already there |
| `build-ipod-database.sh` | build the Rockbox database on __HOMELAB_SITE_SITE_HOST_3__ instead of scanning on-device |

## Order of operations

1. `sync-ipod.py plan` then `apply` — get the files right first.
2. `build-ipod-database.sh` — index what is now on the device.
3. Load `rockbox-config.cfg` on the device.

## 1. Sync

```bash
ssh __HOMELAB_SITE_SITE_HOST_3__
python3 sync-ipod.py plan     # reports counts and space, writes nothing
python3 sync-ipod.py apply
```

Re-run `plan` immediately before `apply`. A plan built while acquisition or a
transcode is still writing to `/music` is stale.

It keys files on `(artist folder, file size)`, which costs nothing to read because
size is directory metadata. Files already at the right path are left alone, moved
files are renamed in place (a vfat directory-entry write, no data movement), and
only genuinely new content is copied. `apply` deletes before it copies, because the
device runs at 96% full; both `plan` and `apply` refuse to proceed under 5 GiB of
projected headroom.

## 2. Database

```bash
ssh __HOMELAB_SITE_SITE_HOST_3__
./build-ipod-database.sh --selftest   # optional, indexes a throwaway tree
./build-ipod-database.sh
```

Rockbox's own indexer builds as a native host binary (`configure --type=D`), so
__HOMELAB_SITE_SITE_HOST_3__ can produce the `.tcd` files in minutes over USB instead of the iPod's
1.8" disk seeking across ~82,000 files for hours. It runs in a container so the k0s
node collects no build dependencies. The old database is stashed and restored if
the run fails, so a failure never leaves the device with no database.

`tools/database/database.c` sets `sim_root_dir = "."`, so the tool treats its
working directory as the device root. That is the whole contract — the binary does
not need copying onto the device, unlike the recipe in `Olsro/rockbox-docker`.

**After this, do not run `Main Menu > Database > Initialize Now`.** It discards the
database this built and rescans on-device for hours.

## 3. Settings

```bash
cp tools/ipod/rockbox-config.cfg /mnt/ipod/.rockbox/roshan.cfg
```
Then on the device: **Main Menu > Manage Settings > Load Settings > roshan.cfg**

Loading is additive — it writes the listed keys into the running config and leaves
everything else alone.

### What this hardware can actually do

The codec is a Wolfson WM8758 at 44.1 kHz / 16-bit, which is exactly what a 320 kbps
MP3 decodes to. Nothing resamples and nothing changes bit depth unless DSP is on.
Rockbox 4.0 on this target offers:

- **Crossfeed** — `off` / `meier` / `custom`. Not `on`; that value is invalid and is
  silently ignored. Meier is the more transparent implementation.
- **Dithering** — matters here. Any active DSP forces a truncation back to 16-bit on
  output, and truncation error is signal-correlated distortion. Dither replaces it
  with a fixed low noise floor.
- **ReplayGain** — album gain plus noclip.
- **Equalizer** — 10 bands: low shelf, 8 parametric peaking filters, high shelf.
  Left off; an EQ is a per-headphone correction, not a library setting.
- **PBE** (Perceptual Bass Enhancement, 0-100) and **AFR** (Auditory Fatigue
  Reduction, off/weak/moderate/strong) — both effective, both colouration rather
  than reproduction. The device currently has `pbe: 50` and `afr enabled: moderate`.
  The config file turns them off for transparency and says how to put them back.
- **Surround**, **compressor**, **timestretch** — off. Surround fights crossfeed;
  the compressor reduces dynamic range.

## Scale warning

At ~82,000 tracks this hardware is at its limit. `tagcache_ram: off` is deliberate:
the whole database will not fit in 64 MB of RAM. Expect database browsing to be
noticeably slower than on a small library.

## Plugins worth knowing about

Already on the device under `/.rockbox/rocks/`.

- `pictureflow.rock` — the Cover Flow browser. Same idea as the iPod Classic's
  album-art wall: turn the wheel to riffle through covers, click to open. Reads
  art from the Rockbox database, so build the database first.
- `battery_bench.rock` — measures real battery life instead of guessing at it.
- `disktidy.rock` — deletes the junk files desktop OSes leave on the volume.

The rest of the plugin set (games, emulators, visualisers, `mpegplayer`) is
installed and works, but is not part of this setup.

## Menu-only settings worth changing

- `Settings > General Settings > System > Battery > Battery Capacity` — set your
  cell's real mAh, otherwise the remaining-time estimate is fiction. Default is
  400 mAh for a thin 5G and 600 for a thick one; a replacement is usually higher.
- `Settings > General Settings > Display > LCD Settings > Sleep After Backlight Off`
  — the 5G supports real LCD sleep. This is a bigger battery win than anything in
  the playback settings.
- `Settings > General Settings > Display > Backlight` — timeout and brightness are
  the largest remaining power draw once the LCD sleeps.

**Anti-Skip Buffer matters here, and an earlier version of this file said the
opposite.** The old reasoning was that an iFlash SD card has no spin-up to hide,
so a big buffer buys nothing. That is true of seek latency and irrelevant to the
actual failure: Rockbox's buffering thread makes the UI unresponsive *while it
refills* (Rockbox tracker FS#8397). What matters is refill FREQUENCY, and the
default margin is only 5 seconds. `antiskip: 120` is now set in the config.

`Disk Spindown` genuinely is inert on flash.

## Sources

- `apps/settings_list.c` in the Rockbox tree — authoritative for config key names,
  value ranges and defaults. Preferred over the manual, which is behind Anubis bot
  protection on `rockbox.org` and cannot be fetched.
- `tools/configure` line 4361 and `tools/database/database.c` — the database tool
  build type and its working-directory contract.
- <https://github.com/Olsro/rockbox-docker> — the original off-device database recipe.
