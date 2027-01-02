```
██████╗ ██████╗ ███████╗ █████╗  ██████╗██╗  ██╗███████╗██████╗
██╔══██╗██╔══██╗██╔════╝██╔══██╗██╔════╝██║  ██║██╔════╝██╔══██╗
██████╔╝██████╔╝█████╗  ███████║██║     ███████║█████╗  ██████╔╝
██╔══██╗██╔══██╗██╔══╝  ██╔══██║██║     ██╔══██║██╔══╝  ██╔══██╗
██████╔╝██║  ██║███████╗██║  ██║╚██████╗██║  ██║███████╗██║  ██║
╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝
-----------------------------------------------------------------
Breach data lookup tool — BreachDirectory API with ProxyNova COMB fallback
Author: Kristian Daae-Johansen (IamPhasm)
-----------------------------------------------------------------
```

**Breacher** is a command-line tool for looking up breached credentials using the [BreachDirectory API](https://rapidapi.com/rohan-patra/api/breachdirectory) on RapidAPI. It automatically attempts to crack SHA-1 hashes using [weakpass.com](https://weakpass.com) for each result.

If the BreachDirectory API is unavailable — no key configured, **or** the request fails (rate limit / quota / network error) — Breacher automatically falls back to the **keyless [ProxyNova COMB API](https://www.proxynova.com/tools/comb/)** for email/username lookups, returning cleartext `email:password` pairs. So the tool stays useful without a key, and when your key is rate-limited.

---

## Features

- **Email / username lookup** — find all breached passwords and sources tied to an email or username
- **Password lookup** — check how many times a given password has been leaked
- **Source lookup** — list all breach sources for an email or username
- **Domain lookup** — find all breached credentials for a domain *(requires Ultra plan)*
- **Hash dehash** — attempt to decrypt a given hash via BreachDirectory
- **Auto hash cracking** — for every SHA-1 hash in results, automatically queries [weakpass.com](https://weakpass.com/api) to retrieve the plaintext password
- **ProxyNova fallback** — when no BreachDirectory key is set up, automatically uses the keyless ProxyNova COMB API for email/username lookups *(auto lookup only)*
- **File output** — save results to a file with `-w`

---

## Dependencies

Install required Python package:

```bash
pip install requests
```

Python 3.7+ required.

---

## Setup

1. Get a free API key from [RapidAPI — BreachDirectory](https://rapidapi.com/rohan-patra/api/breachdirectory)

2. Add your key to `breacher-api.config` (create from the example):

```bash
cp breacher-api.config.example breacher-api.config
```

Edit `breacher-api.config`:
```
breachdirectory=YOUR_API_KEY_HERE
```

> **No key?** You can skip this step entirely. If the key is missing or left as the
> placeholder, Breacher falls back to the keyless ProxyNova COMB API for email/username
> lookups. The `sources`, `password`, `domain` and `dehash` functions still require a
> BreachDirectory key.

---

## Usage

```
python breacher.py -u <email / password> [-f <function>] [-w <output file>]
```

| Function | Command |
|---|---|
| Check Email | `python breacher.py -u <email>` |
| Check Password | `python breacher.py -u <password> -f password` |
| Check breaches/sources | `python breacher.py -u <email or password> -f sources` |
| Check Domain *(Ultra plan)* | `python breacher.py -u <yourdomain.com> -f domain` |
| Write results to file | `python breacher.py -u <email> -w results.txt` |
| Limit fallback results | `python breacher.py -u <email> -l <number>` |
| Raw fuzzy fallback results | `python breacher.py -u <email> --fuzzy` |
| Show help | `python breacher.py -h` |
| Show version | `python breacher.py --version` |

### Examples

```bash
# Look up an email (default: auto function)
python breacher.py -u example@email.com

# Check how many times a password was leaked
python breacher.py -u "password123" -f password

# Look up breach sources for an email
python breacher.py -u example@email.com -f sources

# Look up a domain and save results to file
python breacher.py -u example.com -f domain -w results.txt
```

### Example output

```
[*] Querying BreachDirectory API for: example@email.com
[*] Loading results: 3 for example@email.com
-----------------------------------------------------------------

#1 - Source: MyHeritage.com
-------------------------------------
Password   : sdfsdf (cracked)
SHA-1 HASH : 185bc6e94635ed4bd35423221b7f451a87e8c8d6

#2 - Source: Canva.com
-------------------------------------
Password   : hunter2 (cracked)
SHA-1 HASH : f3bbbd66a63d4bf1747940578ec3d0103530e21d
```

---

## API Plans

| Feature | Free | Ultra |
|---|---|---|
| Email lookup | ✅ | ✅ |
| Password check | ✅ | ✅ |
| Source lookup | ✅ | ✅ |
| Domain lookup | ❌ | ✅ |

Get your API key: [rapidapi.com/rohan-patra/api/breachdirectory](https://rapidapi.com/rohan-patra/api/breachdirectory)

---

## ProxyNova COMB fallback

Breacher automatically queries the keyless
[ProxyNova COMB API](https://www.proxynova.com/tools/comb/) instead of BreachDirectory when:

- **No key is set up** in `breacher-api.config` (missing file, missing key, or placeholder), or
- **The BreachDirectory request fails** — rate limit (HTTP 429), quota exceeded, HTTP error, timeout, or connection error.

COMB ("Compilation of Many Breaches") returns cleartext `email:password` pairs.

- Applies to the default email/username lookup (`auto`) only. For other functions there is no fallback; they report the error and exit.
- No API key required.
- Use `-l / --limit` to control how many results are returned (default: 20).
- ProxyNova provides no breach sources or hashes, so those fields are not shown.

**Fuzzy matching:** COMB matches loosely — it returns any account sharing the local part
(e.g. `johnsmith` matches `johnsmith@gmail.com` *and* `johnsmith@earthlink.net`), and when
the exact account has no records it floods the results with unrelated accounts that only
share the domain (e.g. every `@gmail.com`). By default Breacher filters the results down to
**exact account matches**, so a lookup with no records reports "No breached credentials
found" rather than dumping noise. Pass `--fuzzy` to see the raw, unfiltered COMB results.
COMB serves only the first 100 results, so `--limit` is capped at 100.

```
[!] BreachDirectory API key not set up in breacher-api.config
[*] Falling back to ProxyNova COMB API for: example@email.com
[*] Loading results: 3 of 120 for example@email.com
-----------------------------------------------------------------
Total matches        : 120
Showing              : 3
===============================

#1 - Source: ProxyNova (COMB)
-------------------------------------
Email      : example@email.com
Password   : hunter2
```
