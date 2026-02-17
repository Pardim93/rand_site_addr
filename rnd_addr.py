import random
import socket
import struct
import threading
import logging
import argparse
import ipaddress
import time

import requests
import bs4

# ---------------------------------------------------------------------------
# Reserved ranges to skip (RFC 1918, loopback, link-local, etc.)
# ---------------------------------------------------------------------------

RESERVED_NETWORKS = [
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("198.18.0.0/15"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("240.0.0.0/4"),
    ipaddress.ip_network("255.255.255.255/32"),
]

# ---------------------------------------------------------------------------
# Shared state
# ---------------------------------------------------------------------------

found_site_event = threading.Event()
sites = []          # list of {"ip": ..., "title": ..., "status": ...}
sites_lock = threading.Lock()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def is_reserved(addr):
    ip = ipaddress.ip_address(addr)
    return any(ip in net for net in RESERVED_NETWORKS)

def random_public_ip():
    while True:
        addr = socket.inet_ntoa(struct.pack(">I", random.randint(1, 0xFFFFFFFF)))
        if not is_reserved(addr):
            return addr

def fetch_title(html_text):
    try:
        soup = bs4.BeautifulSoup(html_text, features="html.parser")
        return soup.title.text.strip() if soup.title else "(no title)"
    except Exception:
        return "(parse error)"

def write_found_sites(output_file):
    with open(output_file, "a") as fh:
        for entry in sites:
            fh.write("{}\t{}\t{}\n".format(entry["ip"], entry["status"], entry["title"]))
    logging.info("Results written to %s", output_file)

# ---------------------------------------------------------------------------
# Worker
# ---------------------------------------------------------------------------

def search_addr(target_count, timeout, try_https):
    while not found_site_event.is_set():
        addr = random_public_ip()

        schemes = ["http", "https"] if try_https else ["http"]

        for scheme in schemes:
            if found_site_event.is_set():
                break
            url = "{}://{}".format(scheme, addr)
            try:
                r = requests.get(url, timeout=timeout, allow_redirects=True)
                title = fetch_title(r.text)
                entry = {"ip": addr, "title": title, "status": r.status_code}
                logging.info("FOUND  %-16s  [%d]  %s", addr, r.status_code, title)

                with sites_lock:
                    if len(sites) < target_count:   # prevent overshoot
                        sites.append(entry)
                        if len(sites) >= target_count:
                            found_site_event.set()
                break   # HTTP worked — no need to try HTTPS

            except requests.exceptions.Timeout:
                logging.debug("TIMEOUT  %s", url)
            except requests.exceptions.ConnectionError:
                logging.debug("REFUSED  %s", url)
            except Exception as exc:
                logging.debug("ERROR    %s  %s", url, exc)

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Find random publicly accessible IPv4 hosts (port 80/443).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--threads",  default=10,    type=int,   help="Number of worker threads")
    parser.add_argument("--ip",       default=5,     type=int,   help="Number of IPs to find")
    parser.add_argument("--timeout",  default=3.0,   type=float, help="Per-request timeout (seconds)")
    parser.add_argument("--output",   default="found_sites.txt", help="Output file")
    parser.add_argument("--https",    action="store_true",       help="Also probe HTTPS")
    parser.add_argument("--verbose",  action="store_true",       help="Show debug log lines")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="[%(levelname)-8s] (%(threadName)-12s) %(message)s",
    )

    logging.info(
        "Starting -- target: %d IPs | threads: %d | timeout: %.1fs | HTTPS: %s",
        args.ip, args.threads, args.timeout, args.https,
    )

    start = time.monotonic()

    for i in range(args.threads):
        t = threading.Thread(
            target=search_addr,
            args=(args.ip, args.timeout, args.https),
            name="worker-{}".format(i + 1),
            daemon=True,    # exits cleanly if main thread dies
        )
        t.start()

    found_site_event.wait()

    elapsed = time.monotonic() - start
    logging.info("Done! Found %d site(s) in %.1f seconds.", len(sites), elapsed)
    write_found_sites(args.output)

    print("\n{:<18} {:<8} {}".format("IP", "Status", "Title"))
    print("-" * 70)
    for entry in sites:
        print("{:<18} {:<8} {}".format(entry["ip"], entry["status"], entry["title"]))

if __name__ == "__main__":
    main()
