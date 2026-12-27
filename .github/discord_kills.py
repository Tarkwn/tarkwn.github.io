"""Updates the "Zombies killed worldwide" message in the Discord games channel with Inkfall's live total.

The webhook address comes from DISCORD_GAMES_WEBHOOK_URL; the message must have been posted by that webhook.
"""
import json, os, time, urllib.request

TOTAL = "https://inkfall-e62a5-default-rtdb.firebaseio.com/stats/zombieKills.json"
MESSAGE = "1586569335227285688"
HEADERS = {"User-Agent": "DiscordBot (https://tarkwn.com, 1.0)", "Content-Type": "application/json"}


def request(url, method="GET", body=None):
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data, HEADERS, method=method), timeout=20) as r:
        return json.loads(r.read() or "null")


def total():
    value = request(TOTAL)
    if not isinstance(value, int) or value <= 0:
        raise OSError("no total")
    return value


def message(value):
    return {"embeds": [{"title": "🧟 Zombies killed worldwide", "url": "https://tarkwn.com/inkfall/?lang=en", "color": 0xB3261E,
                        "description": f"# {value:,}\nBy every Inkfall player together. Updated <t:{int(time.time())}:R>."}],
            "allowed_mentions": {"parse": []}}


def main():
    hook = os.environ.get("DISCORD_GAMES_WEBHOOK_URL")
    if not hook:
        return print("No webhook set, nothing to do")
    try:
        value = total()
        if os.environ.get("POST_NEW") == "true":
            print(f"::notice::New message id {request(hook + '?wait=true', 'POST', message(value))['id']}")
        else:
            request(f"{hook}/messages/{MESSAGE}", "PATCH", message(value))
            print(f"Updated: {value:,}")
    except OSError as e:
        # A warning instead of a failed run, or GitHub would mail the owner every 10 minutes.
        why = e.read().decode(errors="replace")[:200] if hasattr(e, "read") else type(e).__name__
        print(f"::warning::Counter not updated: {getattr(e, 'code', '')} {why}")


if __name__ == "__main__":
    main()
