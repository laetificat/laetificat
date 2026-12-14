"""Update the blog section of the profile README from the site's RSS feed."""

import html
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit
from urllib.request import Request, urlopen

FEED_URL = "https://kevinheruer.nl/posts/index.xml"
MAX_FEED_BYTES = 1_048_576
START = "<!-- blog:start -->\n"
END = "<!-- blog:end -->\n"


def blog_lines(feed):
    # Hugo emits UTF-8. Reject DTDs so the XML parser cannot expand entities.
    if len(feed) > MAX_FEED_BYTES:
        raise ValueError("RSS feed exceeds the size limit")
    feed = feed.decode("utf-8-sig")
    if "<!DOCTYPE" in feed or "\0" in feed:
        raise ValueError("Unsupported XML in RSS feed")
    lines = []
    seen = set()
    for item in ET.fromstring(feed).findall("./channel/item"):
        title = " ".join((item.findtext("title") or "").split())
        link = (item.findtext("link") or "").strip()
        if not title or not link:
            continue
        url = urlsplit(urljoin(FEED_URL, link))
        if (url.scheme, url.netloc) != ("https", "kevinheruer.nl"):
            continue
        href = quote(url.geturl(), safe=":/?#[]@!$&'()*+,;=%")
        if href in seen:
            continue
        seen.add(href)
        title = re.sub(r"([\\\[\]`*_~])", r"\\\1", html.escape(title, quote=False))
        lines.append(f"- [{title}](<{href}>)")
        if len(lines) == 3:
            break
    if not lines:
        raise ValueError("RSS feed contains no usable posts; keeping the existing README")
    return lines


def replace_blog(readme, lines):
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError("Expected exactly one pair of blog markers in README.md")
    before, _, remaining = readme.partition(START)
    if END not in remaining:
        raise ValueError("README.md blog markers are out of order")
    _, _, after = remaining.partition(END)
    return before + START + "\n".join(lines) + "\n" + END + after


def main():
    path = Path("README.md")
    original = path.read_text(encoding="utf-8")
    request = Request(FEED_URL, headers={"User-Agent": "laetificat-profile-readme/1.0"})
    with urlopen(request, timeout=20) as response:
        lines = blog_lines(response.read(MAX_FEED_BYTES + 1))
    updated = replace_blog(original, lines)
    if updated != original:
        path.write_text(updated, encoding="utf-8")
        print(f"Updated README.md with {len(lines)} blog posts")
    else:
        print("README.md already up to date")


if __name__ == "__main__":
    main()
