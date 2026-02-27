#!/usr/bin/env python3
# breacher.py - Breach data lookup tool
# Author: Iam Phasm
# Version: 1.0

import argparse
import configparser
import json
import os
import re
import sys
import requests

VERSION = "1.7"
AUTHOR = "Kristian Daae-Johansen (IamPhasm)"
GITHUB_URL = "https://github.com/iamphasm/breacher"
WEAKPASS_URL = "https://weakpass.com/api/v1/search/"
SEP = "-" * 65

BANNER = f"""
██████╗ ██████╗ ███████╗ █████╗  ██████╗██╗  ██╗███████╗██████╗
██╔══██╗██╔══██╗██╔════╝██╔══██╗██╔════╝██║  ██║██╔════╝██╔══██╗
██████╔╝██████╔╝█████╗  ███████║██║     ███████║█████╗  ██████╔╝
██╔══██╗██╔══██╗██╔══╝  ██╔══██║██║     ██╔══██║██╔══╝  ██╔══██╗
██████╔╝██║  ██║███████╗██║  ██║╚██████╗██║  ██║███████╗██║  ██║
╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝
{SEP}
Breach data lookup tool using BreachDirectory API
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
Check version:           python breacher.py --version
{SEP}
"""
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


def get_source_string(sources):
    """Normalize sources field — handles both string and list."""
    if isinstance(sources, list):
        return "".join(sources)
    return str(sources)


HEX_RE = re.compile(r'^[0-9a-fA-F]+$')

HASH_TYPES = {
    32: "MD5/NTLM",
    40: "SHA-1",
    64: "SHA-256",
}


def detect_hash(value):
    """Return hash type label if value looks like a hash, else None."""
    if not value:
        return None
    v = value.strip()
    length = len(v)
    if length in HASH_TYPES and HEX_RE.match(v):
        return HASH_TYPES[length]
    return None


def weakpass_lookup(hash_value):
    """Look up a hash on weakpass.com. Returns (plaintext, hash_type) or (None, None)."""
    try:
        response = requests.get(WEAKPASS_URL + hash_value.strip(), timeout=10)
        if response.status_code == 200:
            data = response.json()
            plaintext = data.get("pass")
            hash_type = data.get("type", "unknown").upper()
            return plaintext, hash_type
        return None, None
    except Exception:
        return None, None


def crack_entry_hashes(entry):
    """
    Try to crack all hashes found in an entry (sha1 field + password field if hash-like).
    Returns (plaintext, hash_type) of first successful crack, or (None, None).
    """
    candidates = []

    sha1 = entry.get("sha1", "").strip()
    if sha1:
        candidates.append(sha1)

    password = entry.get("password", "").strip() if entry.get("password") else ""
    if password and detect_hash(password) and password not in candidates:
        candidates.append(password)

    for candidate in candidates:
        plaintext, hash_type = weakpass_lookup(candidate)
        if plaintext:
            return plaintext, hash_type

    return None, None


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
                    plaintext, hash_type = crack_entry_hashes(entry)
                    password = entry.get("password", "").strip() if entry.get("password") else ""
                    sha1 = entry.get("sha1", "").strip() if entry.get("sha1") else ""
                    if plaintext:
                        lines.append(f"Password   : {plaintext} (cracked via {hash_type})")
                    elif password and not detect_hash(password):
                        lines.append(f"Password   : {password}")
                    if sha1:
                        lines.append(f"SHA-1 HASH : {sha1}")
                    if password and detect_hash(password):
                        lines.append(f"{detect_hash(password):<11}: {password}")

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
                    plaintext, hash_type = crack_entry_hashes(entry)
                    password = entry.get("password", "").strip() if entry.get("password") else ""
                    sha1 = entry.get("sha1", "").strip() if entry.get("sha1") else ""
                    if plaintext:
                        lines.append(f"Password   : {plaintext} (cracked via {hash_type})")
                    elif password and not detect_hash(password):
                        lines.append(f"Password   : {password}")
                    if sha1:
                        lines.append(f"SHA-1 HASH : {sha1}")
                    if password and detect_hash(password):
                        lines.append(f"{detect_hash(password):<11}: {password}")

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

    args = parser.parse_args()

    api_key = load_api_key()

    print(f"[*] Querying BreachDirectory API for: {args.term}")
    data = query_api(args.func, args.term, api_key)

    # Print loading line with entry count before full results
    result = data.get("result") if isinstance(data, dict) else None
    count = len(result) if isinstance(result, list) else "-"
    print(f"[*] Loading results: {count} for {args.term}")
    print(SEP)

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
