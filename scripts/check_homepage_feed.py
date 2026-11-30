"""Fail a GitHub Pages build if personal feed is hidden, replaced by search or malformed."""
import json
import re
from pathlib import Path

home = Path("index.html").read_text(encoding="utf-8")
layout = Path("assets/morning.js").read_text(encoding="utf-8")
viewer = Path("social/personal-feed.js").read_text(encoding="utf-8")
content = json.loads(Path("social/personal-feed.json").read_text(encoding="utf-8"))
template = Path("scripts/daily.py").read_text(encoding="utf-8")
# The generated report is preserved; the published root is the independent learning page.
# Social recommendations remain optional and authentic, not a required first-screen module.
landing = Path("growth/home.html").read_text(encoding="utf-8")
daily_asset = Path("growth/daily-open.js").read_text(encoding="utf-8")
assert 'id="daily-lesson-slot"' in landing, "Learning homepage missing daily lesson"
assert '/growth/daily-open.js?' in landing, "Learning script missing"
assert 'href="/archive/latest.html"' in landing, "Latest news link missing"
assert 'href="/growth/#curated"' in landing, "Knowledge library link missing"
assert 'href="/social/"' in landing, "Optional social hub missing"
assert 'id="personal-recommendations"' in home and 'id="personal-rec-grid"' in home, "Archived news feed controls missing"
assert '/social/personal-feed.js?' in home, "Feed viewer missing from report archive"
assert "const mixed=[]" in viewer and "if(xhs[i])mixed.push(xhs[i])" in viewer, "All feed must include both platforms"
assert 'id=\\"personal-recommendations\\"' in template, "Generated report loses feed"
assert 'slot.replaceChildren(section)' in daily_asset, "Lesson renderer missing root mounting support"

# Personal journal must remain accessible on homepage and in every release.
journal_page = Path("journal/index.html").read_text(encoding="utf-8")
journal_script = Path("journal/journal.js").read_text(encoding="utf-8")
journal_data = json.loads(Path("journal/data.json").read_text(encoding="utf-8"))
learn_page = Path("learn/index.html").read_text(encoding="utf-8")
assert "function renderJournalModule(main)" in layout, "Homepage journal module missing"
assert "renderJournalModule(main);" in layout, "Homepage journal module not called"
assert 'id="capture-form"' in journal_page and 'id="review"' in journal_page, "Journal entry and recall views absent"
assert 'id="sync-token"' in journal_page and 'id="public-consent"' in journal_page, "Consent-based sync controls absent"
assert 'selected.has(item.id)' in journal_script, "Per-record publishing selection missing"
assert 'selection=all().filter' in journal_script, "Selected-only uploading required"
assert isinstance(journal_data.get("items"), list), "Journal public data must be a list"
assert 'href="/journal/' in home and 'href="/journal/' in learn_page, "Journal entrypoint missing in homepage or learning desk"

assert isinstance(content.get("items"), list), "Personal feed items must be a list"
for item in content["items"]:
    assert item.get("platform") in ("zhihu", "xiaohongshu")
    assert item.get("source") == "logged_in_recommendation_page"
    assert re.match(r"^https://", str(item.get("url") or ""))
    assert item.get("title")
assert (Path("social/index.html").read_text(encoding="utf-8").find('id="real-recommendation-entry"') >= 0), "Social hub has no real feed entry"
print("OK: Learning homepage and optional authentic social feed validated; news generation preserved.")
