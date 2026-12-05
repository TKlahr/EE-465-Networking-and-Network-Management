import subprocess
import csv
import os
from collections import defaultdict
from datetime import datetime

INTERFACE = "eth0"
LOG_FILE = "network_log.csv"
DOMAINS = {"sonoma.edu", "www.sonoma.edu"}

# Terminal colors
RESET = "\033[0m"
GREEN = "\033[92m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
MAGENTA = "\033[95m"
BLUE = "\033[94m"

# Initialize counters
http_count = 0
frame_counts = defaultdict(int)

# TShark command
command = [
    "tshark",
    "-i", INTERFACE,
    "-n",
    "-l",
    "-T", "fields",
    "-E", "separator=/t",
    "-E", "occurrence=a",
    "-e", "frame.time_epoch",
    "-e", "eth.src",
    "-e", "ip.src",
    "-e", "ipv6.src",
    "-e", "http.request",
    "-e", "http.host"
]

# Start TShark
process = subprocess.Popen(
    command,
    stdout=subprocess.PIPE,
    text=True,
    bufsize=1
)

# Check whether the log file needs a header
new_file = (
    not os.path.exists(LOG_FILE)
    or os.path.getsize(LOG_FILE) == 0
)

print(f"{GREEN}Network Traffic Monitor{RESET}")
print(f"Monitoring interface: {INTERFACE}")
print("Waiting for HTTP requests to sonoma.edu...")
print("Press Ctrl+C to stop.\n")

try:
    with open(LOG_FILE, "a", newline="") as log:

        writer = csv.writer(log)

        if new_file:
            writer.writerow([
                "Date and Time",
                "Client IP",
                "Client MAC",
                "Domain",
                "HTTP Request Count",
                "Ethernet Frame Count"
            ])
            log.flush()

        for line in process.stdout:

            fields = line.rstrip("\r\n").split("\t")

            if len(fields) != 6:
                continue

            epoch, mac, ipv4, ipv6, request, hosts = fields

            if not mac:
                continue

            mac = mac.lower()

            # Count every captured frame from this MAC
            frame_counts[mac] += 1

            # Ignore frames without an HTTP request
            if not request:
                continue

            ip = ipv4 or ipv6

            for host in hosts.split(","):

                domain = host.strip().lower()
                domain = domain.split(":")[0].rstrip(".")

                if domain not in DOMAINS:
                    continue

                # Increment matching HTTP request count
                http_count += 1

                timestamp = datetime.fromtimestamp(
                    float(epoch)
                ).strftime("%Y-%m-%d %H:%M:%S")

                # Display colored terminal output
                print("-" * 50)
                print(f"{CYAN}Date and Time: {timestamp}{RESET}")
                print(f"{GREEN}Client IP: {ip}{RESET}")
                print(f"{YELLOW}Client MAC: {mac}{RESET}")
                print(f"{MAGENTA}Domain: {domain}{RESET}")
                print(f"{BLUE}HTTP Request Count: {http_count}{RESET}")
                print(
                    f"{YELLOW}Ethernet Frame Count: "
                    f"{frame_counts[mac]}{RESET}"
                )
                print("-" * 50, flush=True)

                # Save request information to CSV
                writer.writerow([
                    timestamp,
                    ip,
                    mac,
                    domain,
                    http_count,
                    frame_counts[mac]
                ])

                log.flush()

except KeyboardInterrupt:
    print("\nMonitoring stopped.")

finally:
    if process.poll() is None:
        process.terminate()

    process.wait()
    print(f"Total HTTP requests: {http_count}")
    print(f"Log file: {LOG_FILE}")
