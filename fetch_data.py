import csv
import json
import os
import sys
from getpass import getpass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


CHANNEL_ID = "3620368"
RESULT_COUNT = 2
OUTPUT_PATH = Path(__file__).with_name("thingspeak_data.csv")


def fetch_feeds(api_key):
    query = urlencode({"api_key": api_key, "results": RESULT_COUNT})
    request = Request(
        f"https://api.thingspeak.com/channels/{CHANNEL_ID}/feeds.json?{query}",
        headers={"User-Agent": "personal-site-data-fetcher/1.0"},
    )

    try:
        with urlopen(request, timeout=15) as response:
            payload = json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f"ThingSpeak returned HTTP {exc.code}.") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not connect to ThingSpeak: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError("ThingSpeak returned invalid JSON.") from exc

    if not isinstance(payload, dict):
        raise RuntimeError("ThingSpeak returned an unexpected response.")
    if payload.get("error"):
        raise RuntimeError(f"ThingSpeak error: {payload['error']}")

    feeds = payload.get("feeds")
    if not isinstance(feeds, list) or any(not isinstance(feed, dict) for feed in feeds):
        raise RuntimeError("ThingSpeak response does not contain valid feed data.")

    return feeds


def save_feeds(feeds):
    field_names = {"created_at", "entry_id"}
    for feed in feeds:
        field_names.update(
            key
            for key in feed
            if key.startswith("field") and key[5:].isdigit()
        )

    columns = ["created_at", "entry_id"] + sorted(
        field_names - {"created_at", "entry_id"},
        key=lambda name: int(name[5:]),
    )
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(feeds)


def main():
    api_key = os.environ.get("THINGSPEAK_API_KEY", "").strip()
    if not api_key:
        api_key = getpass("ThingSpeak API Key (input is hidden): ").strip()
    if not api_key:
        print("Error: API Key cannot be empty.", file=sys.stderr)
        return 1

    try:
        feeds = fetch_feeds(api_key)
        save_feeds(feeds)
    except (RuntimeError, OSError, csv.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Saved {len(feeds)} records to {OUTPUT_PATH.name}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
