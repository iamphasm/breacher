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

VERSION = "2.2"
AUTHOR = "Kristian Daae-Johansen (IamPhasm)"
GITHUB_URL = "https://github.com/iamphasm/breacher"
WEAKPASS_URL = "https://weakpass.com/api/v1/search/"
PROXYNOVA_URL = "https://api.proxynova.com/comb"
SEP = "-" * 65

BANNER = f"""
██████╗ ██████╗ ███████╗ █████╗  ██████╗██╗  ██╗███████╗██████╗
██╔══██╗██╔══██╗██╔════╝██╔══██╗██╔════╝██║  ██║██╔════╝██╔══██╗
██████╔╝██████╔╝█████╗  ███████║██║     ███████║█████╗  ██████╔╝
██╔══██╗██╔══██╗██╔══╝  ██╔══██║██║     ██╔══██║██╔══╝  ██╔══██╗
██████╔╝██║  ██║███████╗██║  ██║╚██████╗██║  ██║███████╗██║  ██║
╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝
{SEP}
Breach data lookup tool — BreachDirectory API with ProxyNova COMB fallback
Version: {VERSION}  Author: {AUTHOR}
Webpage: {GITHUB_URL}
{SEP}"""

HELP_TEXT = f"""
[*] Showing functions:

Function:                Command:
{SEP}
Check Email:             python breacher.py -u <email>
Check Password:          python breacher.py -u <password> -f password
Check breaches/sources:  python breacher.py -u <email or password> -f sources

ENTERPRISE FUNCTIONS (needs ultra plan: https://rapidapi.com/rohan-patra/api/breachdirectory)
Check Domains breaches:  python breacher.py -u <yourdomain.com> -f domain

Other:
Write results to file:   python breacher.py -u <email> -w <file>
Limit fallback results:  python breacher.py -u <email> -l <number>
Raw fuzzy fallback:      python breacher.py -u <email> --fuzzy
Check version:           python breacher.py --version
{SEP}

[*] Fallback (no API key needed):
If the BreachDirectory API is unavailable (no key set, or the request
fails), Breacher falls back to the keyless ProxyNova COMB API for email/
username lookups, returning cleartext email:password pairs.

COMB matches fuzzily, so Breacher filters the results down to exact
account matches by default. Use --fuzzy to see the raw, unfiltered
results. The sources, password, domain and dehash functions require a
BreachDirectory key and are not available via the ProxyNova fallback.
{SEP}
"""
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "breacher-api.config")
API_URL = "https://breachdirectory.p.rapidapi.com/"
API_HOST = "breachdirectory.p.rapidapi.com"

FUNCTIONS = ["auto", "sources", "password", "domain", "dehash"]


def load_api_key():
    """Return the BreachDirectory API key, or None if it is missing / not set up.

    Returning None (instead of exiting) lets the caller fall back to the
    keyless ProxyNova COMB API for email/username lookups.
    """
    if not os.path.exists(CONFIG_FILE):
        return None

    config = configparser.ConfigParser()
    # Add a dummy section header since configparser requires sections
    with open(CONFIG_FILE, "r") as f:
        content = "[default]\n" + f.read()
    config.read_string(content)

    try:
        key = config["default"]["breachdirectory"].strip()
    except KeyError:
        return None

    if not key or key == "<input api key here>":
        return None

    return key


class BreachDirectoryError(Exception):
    """Raised when the BreachDirectory request fails, so the caller can fall back."""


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
        raise BreachDirectoryError("Unable to connect. Check your internet connection.")
    except requests.exceptions.Timeout:
        raise BreachDirectoryError("Request timed out.")
    except requests.exceptions.HTTPError as e:
        raise BreachDirectoryError(f"HTTP error: {e}")
    except requests.exceptions.RequestException as e:
        raise BreachDirectoryError(f"Request failed: {e}")


def get_source_string(sources):
    """Normalize sources field — handles both string and list."""
    if isinstance(sources, list):
        return "".join(sources)
    return str(sources)


def weakpass_lookup(sha1):
    """Look up a SHA-1 hash on weakpass.com. Returns plaintext password or None."""
    try:
        response = requests.get(WEAKPASS_URL + sha1, timeout=30)
        if response.status_code == 200:
            data = response.json()
            return data.get("pass")
        return None
    except Exception:
        return None


def query_proxynova(term, start=0, limit=20):
    """Query the keyless ProxyNova COMB API. Returns parsed JSON dict.

    COMB only serves the first 100 results: it rejects limit > 100 and
    start + limit > 100 with HTTP 400, so both are clamped here.
    """
    start = max(0, min(start, 99))
    limit = max(1, min(limit, 100 - start))
    params = {"query": term, "start": start, "limit": limit}
    try:
        response = requests.get(PROXYNOVA_URL, params=params, timeout=15)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        print("[ERROR] Unable to connect to ProxyNova. Check your internet connection.")
        sys.exit(1)
    except requests.exceptions.Timeout:
        print("[ERROR] ProxyNova request timed out.")
        sys.exit(1)
    except requests.exceptions.HTTPError as e:
        print(f"[ERROR] ProxyNova HTTP error: {e}")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] ProxyNova request failed: {e}")
        sys.exit(1)


def proxynova_collect(term, limit):
    """Fetch COMB results and keep only lines whose account matches `term` exactly.

    COMB does fuzzy substring matching: searching an email returns any account
    sharing the local part, and when the exact account has no records it falls
    back to flooding the whole domain (e.g. every '@gmail.com'). COMB only ever
    serves the first 100 results, so we fetch that window once and filter it
    down to exact account matches, returning up to `limit`.

    Returns (matches, scanned).
    """
    needle = term.strip().lower()
    is_email = "@" in needle

    data = query_proxynova(term, start=0, limit=100)
    results = data.get("lines", []) or [] if isinstance(data, dict) else []

    matches = []
    for entry in results:
        account = entry.split(":", 1)[0].strip().lower()
        if is_email:
            hit = account == needle
        else:
            hit = account.split("@", 1)[0] == needle
        if hit:
            matches.append(entry)
            if len(matches) >= limit:
                break

    return matches, len(results)


def _render_entries(entries):
    """Render 'email:password' strings as numbered result blocks."""
    lines = []
    for i, entry in enumerate(entries, 1):
        # Each entry is "email:password"; split on the first colon only.
        if ":" in entry:
            identity, password = entry.split(":", 1)
        else:
            identity, password = entry, ""
        lines.append(f"\n#{i} - Source: ProxyNova (COMB)")
        lines.append(f"-------------------------------------")
        lines.append(f"Email      : {identity}")
        if password:
            lines.append(f"Password   : {password}")
    return lines


def proxynova_fallback(term, limit, fuzzy=False):
    """Run a ProxyNova COMB lookup and return the formatted output string.

    Prints the fallback/loading banner lines before returning. By default the
    fuzzy COMB results are filtered down to exact account matches; pass
    fuzzy=True to show the raw (unfiltered) results instead.
    """
    print(f"[*] Falling back to ProxyNova COMB API for: {term}")

    if fuzzy:
        data = query_proxynova(term, limit=limit)
        results = data.get("lines", []) or [] if isinstance(data, dict) else []
        print(f"[*] Loading results: {len(results)} (fuzzy match) for {term}")
        print(SEP)
        out = [f"Showing (fuzzy)      : {len(results)}", f"{'=' * 31}"]
        if not results:
            out.append("No breached data found.")
        else:
            out.append("[!] Fuzzy mode: results may include unrelated accounts that")
            out.append("    only share the local part or domain of your query.")
            out.extend(_render_entries(results))
        return "\n".join(out)

    matches, scanned = proxynova_collect(term, limit)
    print(f"[*] Loading results: {len(matches)} exact match(es) for {term} (scanned {scanned})")
    print(SEP)
    out = [f"Exact matches        : {len(matches)}", f"{'=' * 31}"]
    if not matches:
        out.append(f"No breached credentials found for {term}.")
        out.append("")
        out.append("ProxyNova COMB uses fuzzy matching and returned only unrelated")
        out.append("accounts (sharing the domain), which were filtered out.")
        out.append("Use --fuzzy to see the raw, unfiltered COMB results.")
    else:
        out.extend(_render_entries(matches))
    return "\n".join(out)


def format_results(func, term, data):
    lines = []

    if isinstance(data, dict):
        success = data.get("success", True)
        if success is False:
            message = data.get("message", "Unknown error from API")
            lines.append(f"{'=' * 31}")
            lines.append(f"[API] {message}")
            return "\n".join(lines)

        result = data.get("result", data)

        if func == "auto":
            count = len(result) if result else 0
            lines.append(f"Entries              : {count}")
            lines.append(f"{'=' * 31}")
            if not result:
                lines.append("No breached data found.")
            else:
                for i, entry in enumerate(result, 1):
                    source = get_source_string(entry.get("sources", "Unknown"))
                    lines.append(f"\n#{i} - Source: {source}")
                    lines.append(f"-------------------------------------")
                    sha1 = entry.get("sha1")
                    if sha1:
                        print(f"    [*] Checking weakpass.com for hash #{i}...", end=" ", flush=True)
                        cracked = weakpass_lookup(sha1)
                        if cracked:
                            print(f"Found: {cracked}")
                            lines.append(f"Password   : {cracked}")
                        else:
                            print("Not found")
                            if entry.get("password"):
                                lines.append(f"Password   : {entry['password']}")
                    elif entry.get("password"):
                        lines.append(f"Password   : {entry['password']}")
                    if sha1:
                        lines.append(f"SHA-1 HASH : {sha1}")

        elif func == "sources":
            lines.append(f"{'=' * 31}")
            if not result:
                lines.append("No sources found.")
            else:
                src_list = result if isinstance(result, list) else [result]
                lines.append(f"Sources found: {len(src_list)}")
                for i, src in enumerate(src_list, 1):
                    lines.append(f"  #{i} - {get_source_string(src)}")

        elif func == "password":
            lines.append(f"{'=' * 31}")
            count = data.get("count", result)
            lines.append(f"Times leaked: {count}")

        elif func == "domain":
            count = len(result) if result else 0
            lines.append(f"Entries              : {count}")
            lines.append(f"{'=' * 31}")
            if not result:
                lines.append("No results found for domain.")
            else:
                for i, entry in enumerate(result, 1):
                    source = get_source_string(entry.get("sources", "Unknown"))
                    lines.append(f"\n#{i} - Source: {source}")
                    lines.append(f"-------------------------------------")
                    if entry.get("email"):
                        lines.append(f"Email      : {entry['email']}")
                    sha1 = entry.get("sha1")
                    if sha1:
                        print(f"    [*] Checking weakpass.com for hash #{i}...", end=" ", flush=True)
                        cracked = weakpass_lookup(sha1)
                        if cracked:
                            print(f"Found: {cracked}")
                            lines.append(f"Password   : {cracked}")
                        else:
                            print("Not found")
                            if entry.get("password"):
                                lines.append(f"Password   : {entry['password']}")
                    elif entry.get("password"):
                        lines.append(f"Password   : {entry['password']}")
                    if sha1:
                        lines.append(f"SHA-1 HASH : {sha1}")

        elif func == "dehash":
            lines.append(f"{'=' * 31}")
            found = data.get("found", False)
            if found:
                lines.append(f"Decrypted  : {data.get('result', 'N/A')}")
            else:
                lines.append("Hash could not be decrypted.")

        else:
            lines.append(f"{'=' * 31}")
            lines.append(json.dumps(data, indent=2))

    else:
        lines.append(f"{'=' * 31}")
        lines.append(json.dumps(data, indent=2))

    return "\n".join(lines)


def main():
    print(BANNER)

    # Handle -h / --help manually for custom layout
    if len(sys.argv) == 1 or "-h" in sys.argv or "--help" in sys.argv:
        print(HELP_TEXT)
        sys.exit(0)

    if "--version" in sys.argv:
        print(f"Breacher v{VERSION}")
        sys.exit(0)

    parser = argparse.ArgumentParser(prog="breacher", add_help=False)
    parser.add_argument("-f", "--func", default="auto", choices=FUNCTIONS)
    parser.add_argument("-u", "--term", required=True)
    parser.add_argument("-w", "--write", default=None)
    parser.add_argument("-l", "--limit", type=int, default=20)
    parser.add_argument("--fuzzy", action="store_true")

    args = parser.parse_args()

    api_key = load_api_key()

    if api_key:
        # Primary source: BreachDirectory
        print(f"[*] Querying BreachDirectory API for: {args.term}")
        try:
            data = query_api(args.func, args.term, api_key)
        except BreachDirectoryError as e:
            # BreachDirectory configured but not working (rate limit, quota,
            # network, etc.) — fall back to ProxyNova for the auto lookup.
            print(f"[ERROR] BreachDirectory request failed: {e}")
            if args.func != "auto":
                print(f"[ERROR] No fallback available for the '{args.func}' function.")
                print("        ProxyNova COMB supports the default email/username lookup (auto) only.")
                sys.exit(1)
            output = proxynova_fallback(args.term, args.limit, fuzzy=args.fuzzy)
        else:
            # Print loading line with entry count before full results
            result = data.get("result") if isinstance(data, dict) else None
            count = len(result) if isinstance(result, list) else "-"
            print(f"[*] Loading results: {count} for {args.term}")
            print(SEP)
            output = format_results(args.func, args.term, data)
    else:
        # No BreachDirectory key configured — fall back to ProxyNova COMB.
        print("[!] BreachDirectory API key not set up in breacher-api.config")

        if args.func != "auto":
            print(f"[ERROR] The '{args.func}' function requires a BreachDirectory API key.")
            print("        The ProxyNova fallback only supports the default email/username")
            print("        lookup (auto). Add your key to breacher-api.config:")
            print("        breachdirectory=<your_api_key>")
            sys.exit(1)

        output = proxynova_fallback(args.term, args.limit, fuzzy=args.fuzzy)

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
