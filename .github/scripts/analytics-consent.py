"""Overlay the approved release without modifying URLs, metadata, sitemap or baseline ZIP."""
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

root = Path(sys.argv[1]).resolve()
sitemap = root / "sitemap.xml"
before = sitemap.read_bytes()
ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
urls = [x.text for x in ET.fromstring(before).findall("s:url/s:loc", ns)]
assert len(urls) == len(set(urls)) == 71, "Unexpected canonical sitemap inventory"
tag = b'<script src="/assets/gripora-analytics.js" defer></script>'
paths = []
for url in urls:
    p = urlsplit(url)
    assert p.scheme == "https" and p.netloc == "griporagloves.com" and not p.query and not p.fragment, url
    path = root / (p.path.lstrip("/") or "index.html")
    assert path.is_file() and path.resolve().is_relative_to(root), str(path)
    data = path.read_bytes()
    assert not re.search(rb'<meta[^>]+(?:noindex|http-equiv=["\']?refresh)', data, re.I), str(path)
    # Homepage is overlaid from main and may already contain the exact tag.
    clean = data.replace(tag, b"")
    assert b"gripora-analytics.js" not in clean and b"googletagmanager.com/gtag/js" not in clean, str(path)
    match = re.search(rb"<head(?:\s[^>]*)?>", clean, re.I)
    assert match, str(path)
    updated = clean[:match.end()] + tag + clean[match.end():]
    assert updated.replace(tag, b"") == clean and updated.count(tag) == 1, str(path)
    if data != updated:
        path.write_bytes(updated)
    paths.append(path)
assert len(set(paths)) == 71
assert sitemap.read_bytes() == before
asset = root / "assets" / "gripora-analytics.js"
asset.parent.mkdir(exist_ok=True)
shutil.copyfile(Path(__file__).with_name("gripora-analytics.js"), asset)
print("GRIPORA_ANALYTICS_OVERLAY_PASS: 71 canonical HTML pages; sitemap unchanged; one consent script per page")
