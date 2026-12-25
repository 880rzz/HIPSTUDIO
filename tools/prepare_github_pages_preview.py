# coding: utf-8
"""Adapt a review-only HIPStudio platform build for GitHub Pages project paths."""
from pathlib import Path
import json
import re

root = Path(__file__).resolve().parents[1] / "dist-platform"
prefix = "/HIPSTUDIO"
base = "https://880rzz.github.io" + prefix
manifest = json.loads((root / "platform-build.json").read_text(encoding="utf-8"))
if manifest.get("mode") != "review":
    raise SystemExit("Only review-mode output may be deployed to github.io")
html_files = list(root.rglob("*.html"))
if not html_files:
    raise SystemExit("No HTML files generated")
for path in html_files:
    html = path.read_text(encoding="utf-8")
    if 'content="noindex,nofollow"' not in html:
        raise SystemExit("Missing review noindex: " + str(path))
    # Prefix only root-relative HTML attributes, never protocol-relative URLs.
    html = re.sub(r'((?:href|src|action|poster)\s*=\s*["\'])/(?!/)', r'\1' + prefix + '/', html)
    # Each approved responsive image candidate must resolve below the project prefix too.
    def prefix_srcset(match):
        value=re.sub(r'(^|,\s*)/(?!/)',r'\1'+prefix+'/',match.group(2))
        return match.group(1)+value+match.group(3)
    html=re.sub(r'(srcset\s*=\s*["\'])([^"\']*)(["\'])',prefix_srcset,html)
    # Generated JSON-LD and canonical links use PLATFORM_URL set by CI.
    path.write_text(html, encoding="utf-8")
(root / "index.html").write_text(
    '<!doctype html><html lang="hu"><head><meta charset="utf-8">'
    '<meta name="robots" content="noindex,nofollow">'
    '<meta http-equiv="refresh" content="0;url=/HIPSTUDIO/hu/">'
    '<title>HIPStudio preview</title></head><body>'
    '<a href="/HIPSTUDIO/hu/">HIPStudio előnézet</a></body></html>',
    encoding="utf-8"
)
(root / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
(root / ".nojekyll").write_text("", encoding="utf-8")
print(f"GitHub Pages preview prepared: {len(html_files)} localized HTML pages, noindex retained")
