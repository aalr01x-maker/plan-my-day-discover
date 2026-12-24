"""Daily refresh: python -m pipeline [section ...]

Each section is built independently. A section's new data is published only if it
passes validation; otherwise the last valid dataset stays (kept in state/last/,
which persists between runs) and meta.json marks it stale with the reason.
Nothing here runs when someone visits the site -- it's all precomputed.
"""
from __future__ import annotations

import shutil
import sys
import traceback
from datetime import datetime

from . import common, games, innovations, movies, music, news, sports, trends
from .ai import AI
from .youtube import YouTube

LAST = common.STATE / "last"
ORDER = ["news", "movies", "games", "sports", "music"]  # sports first: its few YouTube searches must not wait on music's daily budget


def _count(data: dict, section: str) -> int:
    if section == "news":
        return sum(len(r["today"]) + len(r["week"]) + len(r.get("month", [])) for r in data["regions"].values())
    if section == "movies":
        return sum(len(t[k]) for media in ("movies", "tv") for t in data[media].values() for k in ("all_time", "recent", "trending"))
    if section in ("games", "music"):
        return sum(len(g["all_time"]) for g in data["genres"].values())
    if section == "sports":
        return sum(len(s["results"]) + len(s["latest"]) for s in data["sports"].values())
    return 0


MINIMUM = {"news": 30, "movies": 100, "games": 60, "music": 16, "sports": 40}  # music: YouTube lookups fill over the first days


def _with_innovations(data: dict, ai) -> dict:
    """Discover Innovations ships inside news.json (owner, 18 Dec 2026); it must never stop the news update."""
    try:
        data["innovations"] = innovations.build(ai)
    except Exception as exc:
        common.log(f"innovations failed: {exc}")
        last = common.load_json(LAST / "news.json", {}).get("innovations")
        if last:
            data["innovations"] = last
    return data


def _with_trends(data: dict, ai) -> dict:
    """Trending online now ships inside news.json too (24 Dec 2026); it must never stop the news update."""
    try:
        data["trends"] = trends.build(ai)
    except Exception as exc:
        common.log(f"trends failed: {exc}")
        last = common.load_json(LAST / "news.json", {}).get("trends")
        if last:
            data["trends"] = last   # shown with its own time
    return data


NEWS_FRESH_HOURS = 12


def news_is_fresh(meta: dict, now=None) -> bool:
    """Owner, 20 Dec 2026: news updates at 06:00 Kuwait on its own, so the noon full run leaves it alone when
    that run worked. If the early run failed or never came, the noon run rebuilds news as before."""
    m = (meta.get("sections") or {}).get("news") or {}
    try:
        updated = datetime.fromisoformat(m["updated_at"])
    except (KeyError, TypeError, ValueError):
        return False
    return bool(m.get("ok")) and common.within(updated, NEWS_FRESH_HOURS, now or common.now_utc())


def main(argv: list[str]) -> int:
    meta = common.load_json(LAST / "meta.json", {"sections": {}})
    wanted = [s for s in argv if s in ORDER]
    if not wanted:   # a full run: every section, except news when this morning's news run already updated it
        wanted = [s for s in ORDER if not (s == "news" and news_is_fresh(meta))]
        if "news" not in wanted:
            common.log("news: already updated by the 06:00 Kuwait news run; skipped (run `python -m pipeline news` to force)")
    ai, yt = AI(), YouTube()
    started = common.now_utc()
    builders = {
        "news": lambda: _with_trends(_with_innovations(news.build(ai, yt), ai), ai),
        "movies": movies.build,
        "games": lambda: games.build(yt),
        "music": lambda: music.build(yt),
        "sports": lambda: sports.build(ai, yt),
    }
    failures = 0
    for n_done, section in enumerate(wanted):
        common.progress("run", n_done, len(wanted), f"starting {section}")
        entry = meta["sections"].setdefault(section, {})
        entry["last_attempt"] = common.iso(common.now_utc())
        try:
            data = builders[section]()
            n = _count(data, section)
            if n < MINIMUM[section]:
                raise RuntimeError(f"validation failed: only {n} items (minimum {MINIMUM[section]})")
            # never publish a list that collapsed (e.g. YouTube's quota ran out mid-run; owner, 9 Nov 2026:
            # music fell from 610 songs to 37): under 60% of the last valid run keeps the last valid data
            try:
                before = _count(common.load_json(LAST / f"{section}.json", {}), section)
            except Exception:
                before = 0
            if before and n < 0.6 * before:
                raise RuntimeError(f"validation failed: {n} items, down from {before} last time (kept the last valid data)")
            data["generated_at"] = common.iso(common.now_utc())
            common.save_json(LAST / f"{section}.json", data)
            entry.update({"updated_at": data["generated_at"], "ok": True, "error": None, "items": n})
            common.log(f"{section}: OK ({n} items)")
        except Exception as exc:  # keep going: one broken source must not stop the others
            failures += 1
            entry.update({"ok": False, "error": str(exc)[:300]})
            common.log(f"{section}: FAILED -- {exc}; keeping the last valid data")
            traceback.print_exc()
        finally:
            ai.save()
            yt.save()
    meta["run"] = {"started": common.iso(started), "finished": common.iso(common.now_utc()),
                   "ai": ai.status(), "youtube_units": yt.units, "failures": failures}
    meta["order"] = ORDER
    meta["schedule"] = {"tz": "Asia/Kuwait", "hour": 12, "news_hour": 3}   # fixed daily update times
    common.save_json(LAST / "meta.json", meta)

    # publish: copy every last-valid dataset into site/data (each file replaced atomically)
    common.SITE_DATA.mkdir(parents=True, exist_ok=True)
    for f in LAST.glob("*.json"):
        tmp = common.SITE_DATA / (f.name + ".tmp")
        shutil.copyfile(f, tmp)
        tmp.replace(common.SITE_DATA / f.name)
    common.save_json(common.STATE / "last_run_log.json", common.run_log())
    # fail the workflow only when nothing at all could be published
    published = [s for s in ORDER if (LAST / f"{s}.json").exists()]
    return 0 if published else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
