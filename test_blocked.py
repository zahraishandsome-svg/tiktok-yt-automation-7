"""A video that YouTube blocked at home is replaced once, and only then.   python test_blocked.py   (no network)"""
import importlib, os, pathlib, sys
from datetime import date, datetime, timedelta

repo = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(repo)); os.environ["DB_PAGE_ID"] = "test_blocked_tmp"; os.environ["YT_API_KEY"] = "test"
db = importlib.import_module("src.db"); runner = importlib.import_module("src.channel_runner"); bc = importlib.import_module("src.blocked_check")
F = repo / "data" / "test_blocked_tmp.db"
CH = {"id": "channel_test", "tiktok_username": "someone", "youtube_channel_name": "Test", "upload_mode": "viral_long_short",
      "google_credentials_file": "x", "oauth_token_file": "y", "replace_blocked": True, "home_country": "US"}
bc.time.sleep = lambda s: None
picked = []
runner._pick_next_video = lambda ch, slot, mode, exclude_ids=None: picked.append(slot)      # returns None = "no_content"
runner._skip_if_already_on_channel = lambda ch, video, tried: video
ALL = [f"X{n}" for n in range(248)] + ["US"]
bad = 0


def case(name, answer, want_new_clip, runs=1, channel=CH, key="test"):
    """answer = YouTube's regionRestriction, or an exception. want_new_clip = does the run go on to pick another clip?"""
    global bad
    for x in F.parent.glob("test_blocked_tmp.db*"): x.unlink()
    db.init_db(); db.upsert_channel(channel)
    for n in range(runs):
        r = db.start_run(channel["id"], 2); db.mark_uploaded(channel["id"], f"77{n}", f"video{n:06d}", format_type="short")
        db.finish_run(r, "success", videos_uploaded=1)
    asked = []
    def ask(video_id, k):
        asked.append(video_id)
        if isinstance(answer, Exception): raise answer
        return [] if answer is None else [{"contentDetails": {"regionRestriction": answer} if answer else {}}]
    bc._ask = ask; os.environ["YT_API_KEY"] = key; picked.clear()
    res = runner.run_channel(channel, 2); new = bool(picked); ok = new == want_new_clip and res["status"] == ("no_content" if new else "skipped")
    bad += not ok; print("ok  " if ok else "FAIL", name, "|", res["status"], "| asked for", asked or "nothing")


case("nothing blocked: the slot is done", {}, False)
case("blocked in every country: one other clip", {"blocked": ALL}, True)
case("blocked in Russia only: the slot is done", {"blocked": ["RU"]}, False)
case("allowed in two countries, not at home: one other clip", {"allowed": ["JP", "KR"]}, True)
case("allowed at home: the slot is done", {"allowed": ["US", "CA"]}, False)
case("YouTube does not answer: the slot is done", OSError("line down"), False)
case("video not listed: the slot is done", None, False)
case("no key: the slot is done", {"blocked": ALL}, False, key="")
case("replaced once already: never a third upload", {"blocked": ALL}, False, runs=2)
case("switched off for the channel: as before", {"blocked": ALL}, False, channel={k: v for k, v in CH.items() if k != "replace_blocked"})
# a slot that has not run yet is not touched by the check
for x in F.parent.glob("test_blocked_tmp.db*"): x.unlink()
db.init_db(); picked.clear(); bc._ask = lambda *a: 1 / 0; os.environ["YT_API_KEY"] = "test"; res = runner.run_channel(CH, 2)
ok = picked == [2]; bad += not ok; print("ok  " if ok else "FAIL", "first run of the day: picks as always |", res["status"])
for x in F.parent.glob("test_blocked_tmp.db*"): x.unlink()
print("ALL PASSED" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
