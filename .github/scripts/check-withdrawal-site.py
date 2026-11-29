from html.parser import HTMLParser
import os
from pathlib import Path
import subprocess
import sys


class NoticeMetadata(HTMLParser):
    robots = set()

    def handle_starttag(self, tag, attrs):
        metadata = dict(attrs)
        if tag == "meta" and metadata.get("name", "").lower() == "robots":
            self.robots = set(metadata.get("content", "").lower().replace(" ", "").split(","))


root = Path(sys.argv[1]).resolve()
inventory = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
expected = {Path(name) for name in ("index.html", "404.html", "robots.txt")}
public = {Path(os.fsdecode(entry)) for entry in inventory.split(b"\0") if entry}
public = {path for path in public if path.parts[0] != ".github"}
if public != expected:
    raise SystemExit("Published files must be the withdrawal notice, its 404 copy, and robots.txt")
if any((root / path).is_symlink() or not (root / path).is_file() for path in expected):
    raise SystemExit("Published files must be regular files")

notice = (root / "index.html").read_text(encoding="utf-8")
if notice != (root / "404.html").read_text(encoding="utf-8"):
    raise SystemExit("The home page and the 404 page must show the same withdrawal notice")
if "配信終了" not in notice or "撤回" not in notice:
    raise SystemExit("The notice must communicate the end of distribution and withdrawal")
metadata = NoticeMetadata()
metadata.feed(notice)
if not {"noindex", "nofollow"} <= metadata.robots:
    raise SystemExit("The withdrawal notice must use noindex and nofollow")
directives = [line.strip().lower() for line in (root / "robots.txt").read_text().splitlines() if line.strip()]
if directives != ["user-agent: *", "disallow: /"]:
    raise SystemExit("robots.txt must disallow public crawling")

print("Withdrawal notice, HTTP 404 fallback source, and indexing directives are consistent.")
