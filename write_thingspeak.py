import argparse
import math
import os
import re
import sys
from getpass import getpass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


UPDATE_URL = "https://api.thingspeak.com/update"
ENV_FILE = Path(__file__).with_name(".env")


def parse_field(value):
    match = re.fullmatch(r"field([1-8])=(.+)", value.strip())
    if not match:
        raise argparse.ArgumentTypeError(
            "Use field1=value through field8=value, for example field1=23.5."
        )
    return match.group(1), match.group(2)


def write_feed(api_key, fields):
    payload = {"api_key": api_key, **fields}
    request = Request(
        UPDATE_URL,
        data=urlencode(payload).encode("ascii"),
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "personal-site-data-writer/1.0",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=15) as response:
            result = response.read().decode("utf-8").strip()
    except HTTPError as exc:
        raise RuntimeError(f"ThingSpeak returned HTTP {exc.code}.") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not connect to ThingSpeak: {exc.reason}") from exc

    try:
        entry_id = int(result)
    except ValueError as exc:
        raise RuntimeError("ThingSpeak returned an unexpected response.") from exc

    if entry_id == 0:
        raise RuntimeError(
            "ThingSpeak did not save the update. Check the Write API Key and "
            "channel, and ensure the channel's update interval has elapsed."
        )
    return entry_id


def get_write_api_key():
    api_key = os.environ.get("THINGSPEAK_WRITE_API_KEY", "").strip()
    if api_key:
        return api_key

    if ENV_FILE.is_file():
        try:
            lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            raise RuntimeError(f"Could not read {ENV_FILE.name}: {exc}") from exc

        for line in lines:
            name, separator, value = line.partition("=")
            if separator and name.strip() == "THINGSPEAK_WRITE_API_KEY":
                api_key = value.strip().strip("\"'")
                if api_key:
                    return api_key

    return getpass("ThingSpeak Write API Key (input is hidden): ").strip()


def main():
    parser = argparse.ArgumentParser(
        description="Write one data point to the configured ThingSpeak channel."
    )
    parser.add_argument(
        "--field",
        action="append",
        type=parse_field,
        required=True,
        metavar="FIELD=VALUE",
        help="Field and value to write; repeat for multiple fields (field1 through field8).",
    )
    args = parser.parse_args()

    fields = dict(args.field)
    if len(fields) != len(args.field):
        parser.error("Each field can only be provided once.")
    if any(not value.strip() for value in fields.values()):
        parser.error("Field values cannot be empty.")
    for value in fields.values():
        try:
            number = float(value)
        except ValueError:
            continue
        if not math.isfinite(number):
            parser.error("Numeric field values must be finite.")

    try:
        api_key = get_write_api_key()
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if not api_key:
        print("Error: Write API Key cannot be empty.", file=sys.stderr)
        return 1

    try:
        entry_id = write_feed(api_key, fields)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"ThingSpeak saved the data (entry_id={entry_id}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
