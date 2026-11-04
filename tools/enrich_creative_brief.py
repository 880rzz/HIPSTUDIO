# coding: utf-8
"""Apply Tímea's approved-for-review service copy to existing generated service pages.

Run AFTER tools/build_platform_services.py. Does not publish candidate offers.
"""
from pathlib import Path
from html import escape
import json

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist-platform"
BRIEF = json.loads((ROOT / "content/creative-november-brief.json").read_text(encoding="utf-8"))
INVENTORY = json.loads((ROOT / "content/service-inventory.json").read_text(encoding="utf-8"))
ROUTES = {"hu": "szolgaltatasok", "en": "services", "de": "leistungen"}
MATCHED = 0
SKIPPED = []

for offer in BRIEF["offers"]:
    key = offer.get("inventoryKey")
    if not key:
        SKIPPED.append(offer["key"] + ": no canonical service mapping")
        continue
    matches = [
        (family_key, item)
        for family_key, family in INVENTORY["pillars"]["creative"]["families"].items()
        for item in family["services"]
        if item["key"] == key
    ]
    if len(matches) != 1:
        raise SystemExit(f"Expected one canonical service for {key}, got {len(matches)}")
    family_key, _ = matches[0]
    for lang in ROUTES:
        target = DIST / lang / ROUTES[lang] / "creative" / family_key / key / "index.html"
        # Actual pillar slug in generator is 'hipstudio', not 'creative'.
        target = DIST / lang / ROUTES[lang] / "hipstudio" / family_key / key / "index.html"
        if not target.exists():
            raise SystemExit(f"Missing generated service page: {target}")
        html = target.read_text(encoding="utf-8")
        title = escape(offer["title"][lang])
        summary = escape(offer["summary"][lang])
        # Append a distinct source-backed section immediately before the CTA;
        # avoid replacing canonical title, meta, schema or original offer.
        marker = '<section class="cta">'
        if html.count(marker) != 1:
            raise SystemExit(f"Expected exactly one CTA section: {target}")
        addition = (
            '<section class="section creative-brief" aria-label="' + title + '">'
            '<div class="section-head"><h2>' + title + '</h2></div>'
            '<p>' + summary + '</p></section>'
        )
        if 'class="section creative-brief"' in html:
            raise SystemExit(f"Already enriched: {target}")
        target.write_text(html.replace(marker, addition + marker, 1), encoding="utf-8")
        MATCHED += 1

print(f"Creative brief: enriched {MATCHED} localized existing pages; "
      f"candidate offers held for review: {', '.join(SKIPPED)}")
