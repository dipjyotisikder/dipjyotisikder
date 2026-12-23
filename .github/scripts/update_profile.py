"""Refresh the latest lessons and the NuGet download count in README.md."""
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

SITE = "https://dipjyotisikder.com/"
FEED = SITE + "feed.xml"
NUGET = "https://azuresearch-usnc.nuget.org/query?q=packageid:{}"
PACKAGES = ["Dipjyoti.PocketWallet.Bkash", "Knot"]
POSTS = 3


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "profile-readme-updater"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def latest_posts():
    lines = []
    for item in ET.fromstring(fetch(FEED)).iter("item"):
        title = re.sub(r"([\[\]<>*_`\\])", r"\\\1", " ".join(item.findtext("title").split()))
        link = item.findtext("link").strip()
        if not re.fullmatch(re.escape(SITE) + r"[\w/-]+", link):
            continue
        date = parsedate_to_datetime(item.findtext("pubDate"))
        lines.append(f"- [{title}]({link}) · {date.day} {date:%b %Y}")
        if len(lines) == POSTS:
            return "\n" + "\n".join(lines) + "\n"
    raise SystemExit("The feed has too few posts, so the README stays as it is.")


def downloads():
    total = 0
    for package in PACKAGES:
        data = json.loads(fetch(NUGET.format(package)))["data"]
        if not data:
            raise SystemExit(f"NuGet returned nothing for {package}.")
        total += data[0]["totalDownloads"]
    return f"{total // 100 * 100:,}+"


def replace(text, name, value):
    pattern = rf"(<!-- {name}:start -->).*?(<!-- {name}:end -->)"
    text, count = re.subn(pattern, lambda m: m[1] + value + m[2], text, flags=re.S)
    if count != 1:
        raise SystemExit(f"Expected one {name} block in the README, found {count}.")
    return text


readme = Path("README.md")
text = readme.read_text(encoding="utf-8")
text = replace(text, "posts", latest_posts())
text = replace(text, "downloads", downloads())
readme.write_text(text, encoding="utf-8", newline="\n")
