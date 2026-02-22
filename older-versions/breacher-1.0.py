#!/usr/bin/env python3
# breacher.py - Breach data lookup tool
# Author: Iam Phasm
# Version: 1.0

import argparse
import configparser
import json
import os
import sys
import requests

VERSION = "1.0"
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "breacher-api.config")
API_URL = "https://breachdirectory.p.rapidapi.com/"
API_HOST = "breachdirectory.p.rapidapi.com"

FUNCTIONS = ["auto", "sources", "password", "domain", "dehash"]


def load_api_key():
    if not os.path.exists(CONFIG_FILE):
        print(f"[ERROR] Config file not found: {CONFIG_FILE}")
        print("        Create breacher-api.config with your API key:")
        print("        breachdirectory=<your_api_key>")
        sys.exit(1)

    config = configparser.ConfigParser()
    # Add a dummy section header since configparser requires sections
    with open(CONFIG_FILE, "r") as f:
        content = "[default]\n" + f.read()
    config.read_string(content)

    try:
        key = config["default"]["breachdirectory"].strip()
    except KeyError:
        print("[ERROR] 'breachdirectory' key not found in breacher-api.config")
        sys.exit(1)

    if not key or key == "<input api key here>":
        print("[ERROR] API key not set in breacher-api.config")
        sys.exit(1)

    return key


def query_api(func, term, api_key):
    headers = {
        "x-rapidapi-key": api_key,
        "x-rapidapi-host": API_HOST,
    }
    params = {"func": func, "term": term}

    try:
        response = requests.get(API_URL, headers=headers, params=params, timeout=15)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        print("[ERROR] Unable to connect. Check your internet connection.")
        sys.exit(1)
    except requests.exceptions.Timeout:
        print("[ERROR] Request timed out.")
        sys.exit(1)
    except requests.exceptions.HTTPError as e:
        print(f"[ERROR] HTTP error: {e}")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] Request failed: {e}")
        sys.exit(1)


def format_results(func, term, data):
    lines = []
    lines.append(f"=== Breacher Results ===")
    lines.append(f"Function : {func}")
    lines.append(f"Term     : {term}")
    lines.append(f"{'=' * 24}")

    if isinstance(data, dict):
        success = data.get("success", True)
        if success is False:
            message = data.get("message", "Unknown error from API")
            lines.append(f"[API] {message}")
            return "\n".join(lines)

        result = data.get("result", data)

        if func == "auto":
            if not result:
                lines.append("No breached data found.")
            else:
                for i, entry in enumerate(result, 1):
                    lines.append(f"\n[Entry {i}]")
                    if entry.get("password"):
                        lines.append(f"  Password : {entry['password']}")
                    if entry.get("sha1"):
                        lines.append(f"  SHA-1    : {entry['sha1']}")
                    if entry.get("sources"):
                        lines.append(f"  Sources  : {', '.join(entry['sources'])}")

        elif func == "sources":
            if not result:
                lines.append("No sources found.")
            else:
                lines.append("Sources:")
                for src in result:
                    lines.append(f"  - {src}")

        elif func == "password":
            count = data.get("count", result)
            lines.append(f"Times leaked: {count}")

        elif func == "domain":
            if not result:
                lines.append("No results found for domain.")
            else:
                lines.append(f"Total entries: {len(result)}")
                for i, entry in enumerate(result, 1):
                    lines.append(f"\n[Entry {i}]")
                    if entry.get("email"):
                        lines.append(f"  Email    : {entry['email']}")
                    if entry.get("password"):
                        lines.append(f"  Password : {entry['password']}")
                    if entry.get("sha1"):
                        lines.append(f"  SHA-1    : {entry['sha1']}")
                    if entry.get("sources"):
                        lines.append(f"  Sources  : {', '.join(entry['sources'])}")

        elif func == "dehash":
            found = data.get("found", False)
            if found:
                lines.append(f"Decrypted  : {data.get('result', 'N/A')}")
            else:
                lines.append("Hash could not be decrypted.")

        else:
            lines.append(json.dumps(data, indent=2))

    else:
        lines.append(json.dumps(data, indent=2))

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        prog="breacher",
        description="Breacher - Breach data lookup tool using BreachDirectory API",
    )
    parser.add_argument(
        "-f",
        "--func",
        required=True,
        choices=FUNCTIONS,
        metavar="FUNC",
        help=f"API function to use: {', '.join(FUNCTIONS)}",
    )
    parser.add_argument(
        "-u",
        "--term",
        required=True,
        metavar="TERM",
        help="Search term (email, username, password, domain, or hash depending on -f)",
    )
    parser.add_argument(
        "-w",
        "--write",
        metavar="FILE",
        help="Write results to a file",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"Breacher v{VERSION}",
    )

    args = parser.parse_args()

    api_key = load_api_key()

    print(f"[*] Querying BreachDirectory ({args.func}) for: {args.term}")
    data = query_api(args.func, args.term, api_key)

    output = format_results(args.func, args.term, data)
    print(output)

    if args.write:
        try:
            with open(args.write, "w", encoding="utf-8") as f:
                f.write(output + "\n")
            print(f"\n[*] Results written to: {args.write}")
        except OSError as e:
            print(f"[ERROR] Could not write to file: {e}")
            sys.exit(1)


if __name__ == "__main__":
    main()
