# Breacher - Changelog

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
