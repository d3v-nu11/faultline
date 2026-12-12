
import ipaddress
import platform
import re

from pathlib import Path


def parse_resolv_conf(output):
    servers = []

    for line in output.splitlines():
        line = re.split(r"[#;]", line, maxsplit=1)[0]
        fields = line.split()

        if len(fields) != 2:
            continue

        if fields[0] != "nameserver":
            continue

        try:
            address = str(ipaddress.ip_address(fields[1]))

            if address not in servers:
                servers.append(address)

        except ValueError:
            continue

    return servers


def get_system_dns(path="/etc/resolv.conf"):
    try:
        output = Path(path).read_text(encoding="utf-8")
        return parse_resolv_conf(output)

    except (OSError, UnicodeError):
        return None


def print_system_dns():
    if platform.system() != "Linux":
        return

    servers = get_system_dns()

    print("\nSystem-wide DNS configuration:")

    if servers is None:
        print("  Resolver information unavailable.")

    elif not servers:
        print("  No nameserver entries in /etc/resolv.conf.")

    else:
        for server in servers:
            print(f"  Resolver: {server}")

        print("  Source: /etc/resolv.conf")
        print("  Scope: System-wide resolver configuration")

    print("  Interface-specific DNS may differ.")
    print()
    return servers
