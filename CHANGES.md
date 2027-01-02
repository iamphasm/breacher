# Breacher - Changelog

## v2.2 (2027-01-02)
- Fix: ProxyNova fallback flooded results with unrelated accounts. COMB does fuzzy substring matching and falls back to whole-domain matches (e.g. every @gmail.com) when the exact account has no records
- Results are now filtered to exact account matches by default; a lookup with no records reports "No breached credentials found" instead of dumping noise
- Added --fuzzy flag to show the raw, unfiltered COMB results
- Fix: clamp ProxyNova start/limit to COMB's first-100-results cap (limit <= 100 and start + limit <= 100), which previously caused an HTTP 400 that aborted the lookup

## v2.1 (2027-01-02)
- Fallback now also triggers when BreachDirectory is configured but the request fails (rate limit/429, quota, HTTP error, timeout, connection error), not only when the key is missing
- query_api() now raises BreachDirectoryError instead of exiting, so main() can fall back to ProxyNova
- Error-triggered fallback applies to the auto lookup only; other functions report that no fallback is available and exit
- Refactored the ProxyNova fallback into a shared proxynova_fallback() helper used by both the no-key and request-failure paths

## v2.0 (2027-01-02)
- Added ProxyNova COMB API (api.proxynova.com/comb) as an automatic fallback
- Fallback triggers only when no BreachDirectory key is set up in breacher-api.config (missing file, missing key, or placeholder value)
- Fallback is keyless and applies to the default email/username lookup (auto) only
- sources/password/domain/dehash now print a clear "requires a BreachDirectory key" message when no key is configured (instead of exiting on a missing config)
- ProxyNova results show cleartext email:password pairs (no weakpass hash-cracking needed)
- Added -l/--limit flag to control the number of ProxyNova fallback results (default: 20)
- load_api_key() now returns None instead of exiting when the key is absent, enabling the fallback
- Updated banner subtitle, -h help and README to document the fallback
- Fix: weakpass.com timeout increased from 10s to 30s — was silently failing and falling back to masked password
- Added live status output per entry: "[*] Checking weakpass.com for hash #N... Found: <password>"
- Cleartext passwords now display correctly when weakpass finds a match
- Fix: VERSION constant corrected to "1.6.1" (was still reporting "1.6" via --version)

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
