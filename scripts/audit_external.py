"""Report remote static resources in rendered HTML and CSS (not a runtime audit)."""
import re
import sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit

ROOT = Path(sys.argv[1])
allowed = {"samuele-bovo.github.io", "www.googletagmanager.com", "www.google-analytics.com"}
issues = set()

def check(value, path):
    value = value.strip()
    if not value.startswith(("https://", "http://", "//")):
        return
    host = urlsplit(value).hostname
    if host not in allowed:
        issues.add((str(path), value))

def css(text, path):
    for match in re.finditer(r"""url\(\s*['"]?([^'")]+)|@import\s+['"]([^'"]+)""", text, re.I):
        check(match.group(1) or match.group(2), path)

class Parser(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.in_style = False
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for key in ("src", "poster", "data" if tag == "object" else "src"):
            if attrs.get(key):
                check(attrs[key], self.path)
        if tag == "link" and set((attrs.get("rel") or "").lower().split()) & {"stylesheet", "preload", "prefetch", "preconnect", "dns-prefetch", "icon", "modulepreload"}:
            check(attrs.get("href") or "", self.path)
        if attrs.get("srcset"):
            for item in attrs["srcset"].split(","):
                if item.strip():
                    check(item.strip().split()[0], self.path)
        css(attrs.get("style") or "", self.path)
        if tag == "style":
            self.in_style = True
    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False
    def handle_data(self, data):
        if self.in_style:
            css(data, self.path)

if not ROOT.is_dir():
    sys.exit("Rendered website directory not found")
for path in ROOT.rglob("*"):
    if path.suffix.lower() == ".html":
        Parser(path).feed(path.read_text(encoding="utf-8", errors="replace"))
    elif path.suffix.lower() == ".css":
        css(path.read_text(encoding="utf-8", errors="replace"), path)
for path, value in sorted(issues):
    print(f"{path}: {value}")
print(f"Unexpected remote static resources: {len(issues)}")
sys.exit(bool(issues))
