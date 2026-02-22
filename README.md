# Breacher
**Author:** Iam Phasm

A Python CLI tool for querying breach data using predefined APIs.

## Setup

1. Install dependency:
   ```bash
   pip install requests
   ```

2. Copy and configure your API key:
   ```bash
   cp breacher-api.config.example breacher-api.config
   ```
   Edit `breacher-api.config` and replace `<input api key here>` with your RapidAPI key for [BreachDirectory](https://rapidapi.com/rohan-patra/api/breachdirectory).

## Usage

```
breacher -f <func> -u <term> [-w <output_file>]
```

| Flag | Description |
|------|-------------|
| `-f` | Function: `auto`, `sources`, `password`, `domain`, `dehash` |
| `-u` | Search term (email, username, password, domain, or hash) |
| `-w` | Optional: write results to file |

### Functions

| Function | Description |
|----------|-------------|
| `auto` | Returns passwords, SHA-1 hashes, and sources for a username or email |
| `sources` | Returns breach sources for a username or email |
| `password` | Returns how many times a password has been leaked |
| `domain` | Returns breached data for a domain (max 1000 results) |
| `dehash` | Attempts to decrypt a given hash |

### Examples

```bash
# Look up an email
python breacher.py -f auto -u example@email.com

# Check how many times a password was leaked
python breacher.py -f password -u "password123"

# Look up a domain and save results
python breacher.py -f domain -u example.com -w results.txt

# Attempt to dehash a hash
python breacher.py -f dehash -u 5baa61e4c9b93f3f0682250b6cf8331b7ee68fd8
```
