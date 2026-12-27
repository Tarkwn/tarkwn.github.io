"""Posts patch notes that are new on tarkwn.com to a Discord channel webhook.

Usage: discord_news.py OLD.html NEW.html [--send]
       discord_news.py --latest NEW.html [--send]
Without --send it only prints the messages. The webhook address comes from DISCORD_WEBHOOK_URL.
"""
import json, os, re, sys, time, urllib.request
from html.parser import HTMLParser

SITE = "https://tarkwn.com"
TAG = "PATCH NOTES"  # Articles without this tag are never sent.
LIMIT = 3500  # Discord allows 4096 characters in an embed description.
AGENT = "DiscordBot (https://tarkwn.com, 1.0)"
BLOCKS = {"p", "li", "h3", "h4"}


class News(HTMLParser):
    """Reads every <article class="post" id="..."> into title, meta, image and Markdown lines."""

    def __init__(self):
        super().__init__()
        self.posts, self.post, self.buf, self.block, self.skip, self.href = [], None, "", None, 0, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "article" and "post" in (a.get("class") or "").split() and a.get("id"):
            self.post = {"id": a["id"], "title": "", "meta": [], "image": None, "lines": []}
            self.posts.append(self.post)
            return
        if not self.post:
            return
        if "post-cover" in (a.get("class") or "") and not self.post["image"]:
            self.post["image"] = a.get("poster") if tag == "video" else a.get("src")
        if tag in ("figure", "table", "script", "style"):
            self.skip += 1
        elif tag in BLOCKS or tag == "h2":
            self.block, self.buf = tag, ""
        elif tag in ("span", "time") and not self.block and not self.post["title"]:
            self.block, self.buf = "meta", ""
        elif self.block in BLOCKS and tag in ("strong", "b"):
            self.buf += "**"
        elif self.block in BLOCKS and tag == "a":
            self.href = a.get("href") or ""
            self.buf += "["

    def handle_endtag(self, tag):
        if not self.post:
            return
        if tag == "article":
            self.post = None
        elif tag in ("figure", "table", "script", "style"):
            self.skip -= 1
        elif self.block in BLOCKS and tag in ("strong", "b"):
            self.buf += "**"
        elif self.block in BLOCKS and tag == "a" and self.href is not None:
            self.buf += f"]({SITE + self.href if self.href.startswith('/') else self.href})"
            self.href = None
        elif tag == self.block or (self.block == "meta" and tag in ("span", "time")):
            text = " ".join(self.buf.split())
            if text and not self.skip:
                if tag == "h2":
                    self.post["title"] = self.post["title"] or text
                elif self.block == "meta":
                    self.post["meta"].append(text)
                else:
                    self.post["lines"].append({"li": "- ", "h3": "\n### ", "h4": "\n**"}.get(tag, "") + text + ("**" if tag == "h4" else ""))
            self.block = None

    def handle_data(self, data):
        if self.block:
            self.buf += re.sub(r"([*_~`|\\])", r"\\\1", data)


def read(path):
    parser = News()
    with open(path, encoding="utf-8") as f:
        parser.feed(f.read())
    return [p for p in parser.posts if TAG in p["meta"]]


def message(post):
    # ?lang=en keeps the site from switching to the visitor's language.
    link = f"{SITE}/news/?lang=en#{post['id']}"
    text, cut = "", False
    for line in post["lines"]:
        if len(text) + len(line) > LIMIT:
            cut = True
            break
        text += line + "\n"
    text = text.strip() + ("\n\n…" if cut else "") + f"\n\n[Read on the site]({link})"
    embed = {"title": post["title"][:256], "url": link, "description": text, "color": 0xB3261E,
             "footer": {"text": " · ".join(post["meta"])[:2048]}}
    if post["image"]:
        embed["image"] = {"url": SITE + post["image"] if post["image"].startswith("/") else post["image"]}
    return {"username": "Tarkwn", "embeds": [embed], "allowed_mentions": {"parse": []}}


def request(url, data=None):
    headers = {"User-Agent": AGENT, "Content-Type": "application/json"}
    return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=20)


def wait_until_live(post_id):
    for _ in range(40):
        with request(f"{SITE}/news/?t={time.time_ns()}") as page:
            if f'id="{post_id}"' in page.read().decode("utf-8"):
                return
        time.sleep(15)
    sys.exit(f"{post_id} is not live yet, nothing sent")


def main():
    posts = read(sys.argv[2])
    if sys.argv[1] == "--latest":
        known = {p["id"] for p in posts[1:]}
    else:
        known = {p["id"] for p in read(sys.argv[1])}
    fresh = [p for p in posts if p["id"] not in known]
    print(f"{len(fresh)} new post(s)")
    if not known or len(fresh) > 5:
        sys.exit("Too many new posts, or the old page is empty: nothing sent")
    for post in reversed(fresh):
        body = message(post)
        if "--send" not in sys.argv:
            print(json.dumps(body, ensure_ascii=False, indent=1))
            continue
        wait_until_live(post["id"])
        request(os.environ["DISCORD_WEBHOOK_URL"], json.dumps(body).encode()).close()
        print("sent", post["id"])
        time.sleep(1)


if __name__ == "__main__":
    main()
