import argparse
import csv
import datetime
import json
import os
import subprocess
import sys
from getpass import getpass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


CHANNEL_ID = "3620368"
RESULT_COUNT = 2
OUTPUT_PATH = Path(__file__).with_name("thingspeak_data.csv")
REPOSITORY_ROOT = Path(__file__).resolve().parent
ENV_FILE = Path(__file__).with_name(".env")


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
        writer.writerows(
            sorted(feeds, key=lambda feed: feed.get("created_at") or "")
        )


def get_api_key():
    api_key = os.environ.get("THINGSPEAK_API_KEY", "").strip()
    if api_key:
        return api_key

    if ENV_FILE.is_file():
        try:
            lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            raise RuntimeError(f"Could not read {ENV_FILE.name}: {exc}") from exc

        for line in lines:
            name, separator, value = line.partition("=")
            if separator and name.strip() == "THINGSPEAK_API_KEY":
                api_key = value.strip().strip("\"'")
                if api_key:
                    return api_key

    return getpass("ThingSpeak API Key (input is hidden): ").strip()


def run_git(*args):
    result = subprocess.run(
        ["git", *args],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"Git command failed: {message}")
    return result.stdout.strip()


def git_push():
    relative_output = OUTPUT_PATH.relative_to(REPOSITORY_ROOT).as_posix()

    changed = subprocess.run(
        ["git", "diff", "--quiet", "--", relative_output],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
    ).returncode
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "--", relative_output],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
    ).stdout.strip()

    if changed == 0 and not untracked:
        print("No CSV changes; skipped Git commit and push.")
        return

    run_git("add", "--", relative_output)

    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    run_git("commit", "-m", f"Update ThingSpeak data - {timestamp}")
    run_git("push")
    print("Committed and pushed the updated CSV.")


def main():
    parser = argparse.ArgumentParser(description="Fetch ThingSpeak data and optionally push it to Git.")
    parser.add_argument(
        "--push",
        action="store_true",
        help="Commit and push thingspeak_data.csv when its contents change.",
    )
    args = parser.parse_args()

    try:
        api_key = get_api_key()
        if not api_key:
            raise RuntimeError("API Key cannot be empty.")
        feeds = fetch_feeds(api_key)
        save_feeds(feeds)
        if args.push:
            git_push()
    except (RuntimeError, OSError, csv.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Saved {len(feeds)} records to {OUTPUT_PATH.name}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
