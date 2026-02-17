# Random IPv4 Web Host Finder

This script randomly probes **public IPv4 addresses** to discover hosts that respond on **HTTP (port 80)** and optionally **HTTPS (port 443)**.
For each reachable host, it records the IP address, HTTP status code, and HTML page title.

It is designed to be **threaded, safe, and configurable**, while avoiding private, reserved, and special-purpose IP ranges.

---

## Features

- Generates **random public IPv4 addresses**
- Skips all **reserved, private, loopback, multicast, and documentation ranges**
- Concurrent scanning using **multiple worker threads**
- Optional **HTTPS probing**
- Extracts and stores:
  - IP address
  - HTTP status code
  - Page `<title>`
- Writes results to a **tab-separated output file**
- Prints a clean summary table to stdout
- Graceful shutdown with daemon threads
- Configurable logging verbosity

---

## Requirements

Python 3.9+

Dependencies:
```
pip install requests beautifulsoup4
```

---

## Usage

```
python finder.py [options]
```

### Available Options

| Flag | Description | Default |
|----|----|----|
| `--threads` | Number of worker threads | `10` |
| `--ip` | Number of responsive IPs to find | `5` |
| `--timeout` | Per-request timeout (seconds) | `3.0` |
| `--output` | Output file path | `found_sites.txt` |
| `--https` | Also probe HTTPS (443) | disabled |
| `--verbose` | Enable debug logging | disabled |

### Example

```
python finder.py --threads 20 --ip 10 --https --verbose
```

---

## Output

### File Output

Each discovered site is appended to the output file as:

```
<ip_address>    <http_status>    <page_title>
```

Example:

```
93.184.216.34    200    Example Domain
```

### Terminal Output

At completion, a formatted table is printed:

```
IP                 Status   Title
----------------------------------------------------------------------
93.184.216.34      200      Example Domain
```

---

## How It Works

1. Random IPv4 addresses are generated.
2. Each address is checked against a list of **reserved and non-routable networks**.
3. Worker threads attempt HTTP (and optionally HTTPS) requests.
4. On a successful response:
   - The page title is parsed
   - The result is stored in a shared, thread-safe list
5. Once the target number of sites is found:
   - All workers stop
   - Results are written to disk
   - Execution time is logged

---

## Safety & Design Notes

- **No private or special IP ranges** are scanned
- Requests include a configurable timeout
- Exceptions are handled explicitly (no bare `except`)
- Thread synchronization prevents race conditions
- Daemon threads allow clean Ctrl+C exit
- Intended for **educational, research, and curiosity-driven exploration**

---

## Summary of Recent Improvements

- Fixed global argument shadowing
- Added thread-safe access to shared results
- Replaced bare exceptions with specific handlers
- Added request timeouts
- Implemented proper reserved IP filtering
- Improved output structure and formatting
- Added configurable CLI flags
- Logged total execution time

---

## Disclaimer

This tool performs unsolicited HTTP requests to random public IP addresses.
Use responsibly and in accordance with applicable laws, acceptable use policies, and ethical guidelines.
