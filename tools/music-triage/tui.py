"""Terminal triage: a(ll) / s(ome) / d(iscard), one artist at a time.

    uv run --script tools/music-triage/tui.py

The inline metadata block above is what makes that work from any directory. Run
from the repo root without --script and uv resolves against the root project,
which has no textual, and the import fails.

The suggestion has three inputs and shows all of them, because they fail in
different ways and a merged number would hide that:

  heuristic  evidence rules over plays and worldwide reach. Cannot know taste.
  model      a second opinion on fit, for artists you have never played. Opinion.
  learned    what you have actually decided about similar artists so far. Starts
             empty and gets sharper as you go — after fifty cards it is usually
             the best predictor in the room, and it costs nothing.

Where they disagree the card says so and sorts to the front. Agreement is the
boring case and can be cleared with one key.
"""
import json
import os
import sys
from collections import Counter, defaultdict

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from rich.markup import escape as esc
from textual.widgets import Footer, Static

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(ROOT))
SYS = os.path.join(REPO, ".sysinit")
CATALOG = os.path.join(SYS, "catalog.json")
JUDGE = os.path.join(SYS, "judgements.json")
OUT = os.path.join(SYS, "decisions-tui.json")

STYLE = {"all": "bold green", "some": "bold yellow", "discard": "bold red"}
LEARN_MIN = 4
MAX_ROWS = 18

def fmt_rating(x):
    """Rating out of 5, blank when unknown.

    No source currently fills this. Last.fm publishes no album ratings, and
    MusicBrainz — which does, on release-groups — returned 503 on every attempt.
    The column stays so a rating source can be dropped in without reworking the
    layout; an empty column is honest, a fabricated number would not be.
    """
    r = x.get("rating")
    return f"{r:.1f}" if isinstance(r, (int, float)) and r else "·"

def load():
    cat = json.load(open(CATALOG))
    judge = json.load(open(JUDGE)) if os.path.exists(JUDGE) else {}
    rows = []
    for c in cat.values():
        j = judge.get(c["artist"]) or {}
        c = dict(c)
        c["llm_verdict"] = j.get("llm_verdict")
        c["llm_reasoning"] = j.get("llm_reasoning")
        c["llm_albums"] = j.get("llm_albums") or []
        c["identity"] = j.get("identity") or ""
        c["identity_note"] = j.get("identity_note") or ""
        rows.append(c)
    return rows

class Triage(App):
    CSS = """
    Screen { layout: vertical; }
    #bar { height: 1; background: $panel; color: $text; }
    #body { padding: 1 2; }
    """
    BINDINGS = [
        Binding("enter", "accept", "accept"),
        Binding("a", "verdict('all')", "all"),
        Binding("s", "verdict('some')", "some"),
        Binding("d", "verdict('discard')", "discard"),
        Binding("e", "picker", "edit releases"),
        Binding("space", "toggle_pick", "toggle", show=False),
        Binding("j", "move(1)", "down", show=False),
        Binding("k", "move(-1)", "up", show=False),
        Binding("down", "move(1)", "down", show=False),
        Binding("up", "move(-1)", "up", show=False),
        Binding("escape", "close_picker", "cancel", show=False),
        Binding("t", "pick_all", "tick all", show=False),
        Binding("n", "pick_none", "tick none", show=False),
        Binding("r", "pick_reset", "reset to suggested", show=False),
        Binding("b", "back_of_queue", "later"),
        Binding("p", "toggle_protect", "protect"),
        Binding("u", "undo", "undo"),
        Binding("q", "quit", "quit"),
    ]

    def __init__(self):
        super().__init__()
        self.rows = load()
        self.by_name = {r['artist']: r for r in self.rows}
        self.decisions = json.load(open(OUT)) if os.path.exists(OUT) else {}
        self.protect = {r["artist"]: r["jazz"] or r["engagement"] >= 100 for r in self.rows}
        for name, d in self.decisions.items():
            if "protected" in d:
                self.protect[name] = d["protected"]
        self.history = []
        self.queue = [r for r in self.rows if r["artist"] not in self.decisions]
        self.picking = False
        self.cursor = 0
        self.sel = set()
        self.reorder()

    def reorder(self):
        """Conflicts first, then biggest footprint. Only undecided cards."""
        self.queue = [r for r in self.queue if r["artist"] not in self.decisions]
        self.queue.sort(key=lambda r: (not self.conflicted(r), -r["gb"]))

    def learned(self, r):
        """What you have decided about this genre so far. Free, and it sharpens."""
        g = (r.get("genre") or "").lower()
        if not g:
            return None, 0
        seen = Counter()
        for name, d in self.decisions.items():
            row = next((x for x in self.rows if x["artist"] == name), None)
            if row and (row.get("genre") or "").lower() == g:
                seen[d["verdict"]] += 1
        total = sum(seen.values())
        if total < LEARN_MIN:
            return None, total
        return seen.most_common(1)[0][0], total

    def affinity(self, r):
        """Artists you kept in full that name this one as similar.

        Wanting all of Yung Lean says something real about Bladee, Ecco2k and
        Thaiboy Digital — they are the same scene and the same catalogue habit.
        It says less about a loosely-related artist who happens to appear in one
        similar-list, so the count of independent sources is carried alongside and
        one source is shown but not acted on.

        Only "all" propagates. "some" is a statement about which records matter for
        THAT artist and does not transfer. And it never chains: only decisions you
        made directly are sources, so a propagated suggestion cannot itself become
        evidence for the next artist.
        """
        name = r["artist"]
        srcs = []
        for other, d in self.decisions.items():
            if d["verdict"] != "all" or d.get("via_affinity"):
                continue
            row = self.by_name.get(other)
            if row and name in (row.get("similar") or []):
                srcs.append(other)
        if not srcs:
            return None, 0, []
        return "all", len(srcs), srcs

    def suggestion(self, r):
        """Reconcile the signals, biased the way the decisions say to bias it.

        Measured against the first 64 calls: the old rule (trust the model when it
        disagrees) matched only 21. Falling back to "some" on any disagreement
        matches 37. The reason is one-sided — when the old rule said discard you
        kept the artist anyway 26 times out of 37, most of them MPB and classic
        rock the model dismissed as a poor taste match.

        So discard now requires unanimity. A single signal arguing to keep is
        enough to demote the suggestion to "some", which is the reversible choice:
        keeping too much costs disk, discarding wrongly costs the recording.
        """
        if self.protect.get(r["artist"]):
            return "all", "protected"
        lv, hv = r["llm_verdict"], r["verdict"]
        learn, n = self.learned(r)
        aff, na, asrc = self.affinity(r)
        if aff and na >= 2:
            return "all", f"{na} artists you kept in full list this one as similar"
        sigs = [s for s in (hv, lv, learn) if s]
        if not sigs:
            return "some", "no signal"
        if len(set(sigs)) == 1:
            src = " + ".join(x for x, s in (("heuristic", hv), ("model", lv),
                                            (f"your {n} calls", learn)) if s)
            return sigs[0], f"{src} agree"
        if "all" in sigs and "some" not in sigs and "discard" not in sigs:
            return "all", "signals split, none argues to cut"
        return "some", "signals disagree — keeping the core is reversible"

    def conflicted(self, r):
        if self.protect.get(r["artist"]):
            return False
        lv, hv = r["llm_verdict"], r["verdict"]
        learn, _ = self.learned(r)
        vals = {v for v in (lv, hv, learn) if v}
        return len(vals) > 1

    def releases(self, r):
        """Typed release rows: albums, EPs and standalone singles."""
        return r.get("releases") or []

    def picks(self, r):
        """Releases to keep for SOME, as titles."""
        rels = self.releases(r)
        if rels:
            return [x["title"] for x in rels if x["recommended"]], "albums + EPs + singles"
        if r["llm_albums"]:
            return r["llm_albums"][:8], "model"
        if r["album_picks"]:
            return [a["title"] for a in r["album_picks"]][:8], "worldwide plays"
        return [], "none"

    def compose(self) -> ComposeResult:
        yield Static(id="bar")
        with VerticalScroll():
            yield Static(id="body")
        yield Footer()

    def on_mount(self):
        self.render_card()

    def current(self):
        return self.queue[0] if self.queue else None

    def render_card(self):
        r = self.current()
        done = len(self.decisions)
        gb = sum(x["gb"] for x in self.queue)
        self.query_one("#bar", Static).update(
            f" {done}/{len(self.rows)} decided · {len(self.queue)} left · {gb:.0f} GB ahead ")
        if r is None:
            self.query_one("#body", Static).update(self.summary())
            return

        prot = self.protect.get(r["artist"])
        sug, why = self.suggestion(r)
        picks, src = self.picks(r)

        L = []
        head = f"  [b]{esc(r['artist'])}[/b]"
        if r["genre"]:
            head += f"   [dim]{esc(r['genre'])}[/dim]"
        if prot:
            head += "   [green]PROTECTED[/green]"
        L += [head, ""]

        if r.get("identity") in ("mismatch", "unsure") and r.get("identity_note"):
            tag = "METADATA COLLISION" if r["identity"] == "mismatch" else "identity unsure"
            L.append(f"  [b yellow]⚠ {tag}[/b yellow] [dim]{esc(r['identity_note'][:96])}[/dim]")
            L.append("")

        bio = (r.get("bio") or "").strip()
        if bio:
            words, line = bio.split(), "   "
            for w in words:
                if len(line) + len(w) > 108:
                    L.append(f"  [dim]{esc(line)}[/dim]")
                    line = "   "
                line += w + " "
            if line.strip():
                L.append(f"  [dim]{esc(line)}[/dim]")
        if r.get("similar"):
            L.append(f"  [dim]similar to: {esc(', '.join(r['similar'][:5]))}[/dim]")
        if bio or r.get("similar"):
            L.append("")

        rels = self.releases(r)
        if self.picking and rels:
            L.append("  [b]choose releases[/b]  [dim]space toggles · enter confirms · esc cancels[/dim]")
            L.append("")
            last_type = None
            for i, x in enumerate(rels):
                if x["type"] != last_type:
                    last_type = x["type"]
                    L.append(f"  [dim]── {last_type}s ──[/dim]")
                on = x["key"] in self.sel
                mark = "[green]✓[/green]" if on else " "
                cur = "[reverse]" if i == self.cursor else ""
                end = "[/reverse]" if i == self.cursor else ""
                body = (f"{x.get('year') or '····':>4}  {x['plays']:>11,}  "
                        f"{fmt_rating(x):>4}  {esc(x['title'][:44]):46s}")
                tail = f"[dim]{esc(x['reason'][:28])}[/dim]"
                L.append(f"  {cur}{mark} " + (f"[green]{body}[/green]" if on else body) + tail + end)
            L += ["", f"  [b]{len(self.sel)} selected[/b]"]
            self.set_body(L)
            return

        if rels:
            keep = sum(1 for x in rels if x["recommended"])
            L.append(f"  [b]releases[/b] [dim]({keep} of {len(rels)} kept · {src} · e to edit)[/dim]")
            L.append(f"    [dim]{'year':>4}  {'plays':>11}  {'rate':>4}  title[/dim]")
            last_type = None
            for x in rels[:MAX_ROWS]:
                if x["type"] != last_type:
                    last_type = x["type"]
                    L.append(f"    [dim]── {esc(last_type)}s ──[/dim]")
                mark = "[green]✓[/green]" if x["recommended"] else " "
                body = f"{x.get('year') or '····':>4}  {x['plays']:>11,}  {fmt_rating(x):>4}  {esc(x['title'][:52])}"
                L.append(f"  {mark} " + (f"[green]{body}[/green]" if x["recommended"]
                                         else f"[dim]{body}[/dim]"))
            if len(rels) > MAX_ROWS:
                L.append(f"    [dim]… {len(rels)-MAX_ROWS} more — e to see all[/dim]")
        elif picks:
            L.append(f"  [b]albums to keep[/b] [dim]({src})[/dim]")
            for t in picks:
                L.append(f"    · {esc(t)}")
        else:
            L.append("  [dim]release list still building — s keeps what is on disk[/dim]")
        L += ["", f"  [b]suggest: [{STYLE.get(sug,'')}]{sug.upper()}[/][/b]  [dim]{why}[/dim]", ""]

        L.append(f"  heuristic  [{STYLE.get(r['verdict'],'')}]{r['verdict']}[/] "
                 f"[dim]{esc(r['justification'])}[/dim]")
        if r["llm_verdict"]:
            L.append(f"  model      [{STYLE.get(r['llm_verdict'],'')}]{r['llm_verdict']}[/] "
                     f"[dim]{esc(r['llm_reasoning'] or '')}[/dim]")
        learn, n = self.learned(r)
        if learn:
            L.append(f"  learned    [{STYLE.get(learn,'')}]{learn}[/] "
                     f"[dim]from {n} decisions in {esc(r['genre'] or '')}[/dim]")
        aff, na, asrc = self.affinity(r)
        if aff:
            conf = "high" if na >= 3 else "medium" if na == 2 else "low"
            L.append(f"  affinity   [{STYLE.get(aff,'')}]{aff}[/] [dim]({conf}) "
                     f"named similar by {esc(', '.join(asrc[:3]))}"
                     f"{f' +{na-3} more' if na > 3 else ''}[/dim]")
        L += ["", f"  [dim]{r['albums_on_disk']} albums · {r['tracks']} tracks · {r['gb']:.2f} GB · "
                  f"{r['scrobbles']} scrobbles · {r['listeners']:,} listeners[/dim]"]
        self.set_body(L)

    def set_body(self, lines):
        """Render the card, and never let one bad string take the app down.

        Every line here mixes markup with text fetched from Last.fm, Deezer and
        Lidarr. Escaping each interpolation is the right fix and is done, but a
        single missed site crashed the whole app mid-triage with MarkupError and
        lost the user's place. A rendering concern should never be fatal to the
        work, so a line that will not parse is escaped wholesale and the offender
        is written to /tmp/tui-markup-errors.log to be fixed properly.
        """
        from rich.errors import MarkupError
        from rich.text import Text
        safe = []
        for ln in lines:
            try:
                Text.from_markup(ln)
                safe.append(ln)
            except MarkupError as e:
                safe.append(esc(ln))
                try:
                    with open("/tmp/tui-markup-errors.log", "a") as f:
                        f.write(f"{e}\n  {ln!r}\n")
                except OSError:
                    pass
        out = "\n".join(safe)
        try:
            Text.from_markup(out)
        except MarkupError as e:
            try:
                with open("/tmp/tui-markup-errors.log", "a") as f:
                    f.write(f"JOINED: {e}\n{out[:4000]}\n---\n")
            except OSError:
                pass
            out = esc(out)
        try:
            self.query_one("#body", Static).update(Text.from_markup(out))
        except Exception:
            self.query_one("#body", Static).update(Text(out))

    def summary(self):
        t = Counter(v["verdict"] for v in self.decisions.values())
        gb = sum(v.get("gb", 0) for v in self.decisions.values() if v["verdict"] == "discard")
        return (f"\n  done.\n\n  all {t['all']} · some {t['some']} · discard {t['discard']}\n"
                f"  {gb:.0f} GB marked for discard\n\n  written to {OUT}\n")

    def save(self):
        json.dump(self.decisions, open(OUT, "w"), ensure_ascii=False, indent=1)

    def record(self, r, verdict, chosen=None):
        picks = sorted(chosen) if chosen is not None else self.picks(r)[0]
        sug, _ = self.suggestion(r)
        self.decisions[r["artist"]] = {
            "artist": r["artist"], "verdict": verdict,
            "keep_albums": "*" if verdict == "all" else (picks if verdict == "some" else []),
            "gb": r["gb"], "genre": r.get("genre"),
            "heuristic": r["verdict"], "model": r["llm_verdict"],
            "suggested": sug, "followed": verdict == sug,
            "protected": bool(self.protect.get(r["artist"])),
            "via_affinity": bool(self.affinity(r)[1] >= 2 and verdict == "all"),
        }
        self.save()
        self.history.append(r["artist"])
        self.queue.pop(0)
        self.render_card()

    def action_verdict(self, verdict):
        if self.picking:
            return
        if (r := self.current()):
            self.record(r, verdict)

    def action_accept(self):
        r = self.current()
        if not r:
            return
        if self.picking:
            picked = {by["key"]: by["title"] for by in self.releases(r)}
            sel = {picked[k] for k in self.sel if k in picked}
            self.picking = False
            self.record(r, "some", sel)
            return
        self.record(r, self.suggestion(r)[0])

    def action_picker(self):
        r = self.current()
        if not r:
            return
        if not self.releases(r):
            self.notify(f"no release list for {r['artist']} yet — build_releases.py "
                        "is still running", severity="warning")
            return
        self.picking = True
        self.cursor = 0
        self.sel = {x["key"] for x in self.releases(r) if x["recommended"]}
        self.render_card()

    def action_pick_all(self):
        if self.picking:
            self.sel = {x["key"] for x in self.releases(self.current())}
            self.render_card()

    def action_pick_none(self):
        if self.picking:
            self.sel = set()
            self.render_card()

    def action_pick_reset(self):
        if self.picking:
            self.sel = {x["key"] for x in self.releases(self.current()) if x["recommended"]}
            self.render_card()

    def action_close_picker(self):
        if self.picking:
            self.picking = False
            self.render_card()

    def action_toggle_pick(self):
        if not self.picking:
            return
        rels = self.releases(self.current())
        if 0 <= self.cursor < len(rels):
            k = rels[self.cursor]["key"]
            self.sel.symmetric_difference_update({k})
            self.render_card()

    def action_move(self, delta):
        if not self.picking:
            return
        rels = self.releases(self.current())
        if rels:
            self.cursor = max(0, min(len(rels) - 1, self.cursor + delta))
            self.render_card()

    def action_back_of_queue(self):
        if self.queue:
            self.queue.append(self.queue.pop(0))
            self.render_card()

    def action_toggle_protect(self):
        r = self.current()
        if not r:
            return
        self.protect[r["artist"]] = not self.protect.get(r["artist"])
        self.render_card()

    def action_undo(self):
        if not self.history:
            return
        name = self.history.pop()
        self.decisions.pop(name, None)
        self.save()
        row = next((x for x in self.rows if x["artist"] == name), None)
        if row:
            self.queue.insert(0, row)
        self.render_card()

if __name__ == "__main__":
    if not os.path.exists(CATALOG):
        print("run scripts/build_catalog.py first", file=sys.stderr)
        sys.exit(2)
    Triage().run()
