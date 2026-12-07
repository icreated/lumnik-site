#!/usr/bin/env python3
"""Tell IndexNow (Bing, Yandex, Seznam...) which pages of lumnik.fr a deploy changed.

Usage: indexnow.py BASE HEAD [--dry-run]

A page is submitted when its .html file changed between BASE and HEAD and its
URL is listed in the sitemap of either side: an added page is in HEAD's, a
deleted one in BASE's (IndexNow is also how a removal is announced).
"""
import json
import re
import subprocess
import sys
import urllib.request

HOST = "lumnik.fr"
KEY = "3e8ddbd1433f4f7ca13441127d964930"


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def sitemap(rev):
    return set(re.findall(r"<loc>\s*(\S+?)\s*</loc>", git("show", f"{rev}:sitemap.xml")))


def page_url(path):
    if not path.endswith(".html"):
        return None
    return f"https://{HOST}/" + re.sub(r"(^|/)index\.html$", r"\1", path)


def main():
    args = sys.argv[1:]
    dry_run = "--dry-run" in args
    base, head = [a for a in args if a != "--dry-run"]
    listed = sitemap(base) | sitemap(head)
    changed = git("diff", "--name-only", "--no-renames", "-z", base, head).split("\0")
    urls = sorted({u for u in map(page_url, changed) if u in listed})
    print("\n".join(urls) or "No listed page changed.")
    if dry_run or not urls:
        return
    body = {"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls}
    request = urllib.request.Request(
        "https://api.indexnow.org/IndexNow",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        print(f"IndexNow: HTTP {response.status} for {len(urls)} URL(s)")


if __name__ == "__main__":
    main()
