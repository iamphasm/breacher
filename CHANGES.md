# Breacher - Changelog

## v1.7 (2026-02-23)
- Expanded weakpass hash cracking to support MD5/NTLM (32 chars), SHA-1 (40 chars), SHA-256 (64 chars)
- Added hash type detection: password field is checked for hash patterns and cracked if found
- weakpass_lookup now returns (plaintext, hash_type) — cracked results show which hash type was cracked
- All hash fields present in an entry are shown in output

## v1.6 (2026-02-23)
- Updated banner: separator lines around subtitle/version block
- Updated author name to Kristian Daae-Johansen (IamPhasm)
- Query line changed to: [*] Querying BreachDirectory API for: <email>
- Added loading line: [*] Loading results: <count> for <email>
- Separator printed before results
- Redesigned -h help: function/command table layout with enterprise section

## v1.5 (2026-02-22)
- Added weakpass.com hash cracking for each result entry
- For every SHA-1 hash in results, queries weakpass.com/api/v1/search/<hash>
- If cracked, shows plaintext password marked as "(cracked)" in Password field
- Falls back to breach password if weakpass has no match
- Applies to both auto and domain function results

## v1.4 (2026-02-22)
- Redesigned -h output: custom layout replacing argparse default
- Banner now includes subtitle "Breach data lookup tool using BreachDirectory API"
- Help shows clean usage line and only relevant flags
- Running with no arguments also shows help

## v1.3 (2026-02-22)
- Changed: `-f` flag is now optional, defaults to `auto`
- Standard usage is now: `breacher -u <email>` without needing `-f auto`
- `-f` still available to override with any supported function

## v1.2 (2026-02-22)
- Added ASCII banner displayed on every invocation (including -h)
- Banner shows version, author, and GitHub URL

## v1.1 (2026-02-22)
- Fixed: sources field was displaying as individual characters — now correctly joins string sources
- Improved: redesigned results output with numbered entries, source headers, and separator lines
- Format: `#N - Source: SourceName` with `Password` and `SHA-1 HASH` fields beneath each entry
- Format: header now shows entry count before results

## v1.0 (2026-02-22)
- Initial release
- BreachDirectory API integration (breachdirectory.p.rapidapi.com)
- CLI usage: `breacher -f <func> -u <term> -w <output_file>`
- Supported functions: auto, sources, password, domain, dehash
- API key loaded from `breacher-api.config`
- Optional file output with `-w`
