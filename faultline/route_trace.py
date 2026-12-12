import subprocess
import re
import platform
import ipaddress

from .linux_route import trace_linux_route


def trace_route(target="1.1.1.1"):
    if not isinstance(target, str):
        return None
    try:
        target = str(ipaddress.IPv4Address(target))
    except ValueError:
        return None

    if platform.system() == "Linux":
        return trace_linux_route(target)

    if platform.system() != "Windows":
        return None
    try:
        result = subprocess.run(
            ["tracert", "-4", "-d", "-h", "15", "-w", "500", target],
            capture_output=True,
            text=True,
            timeout=60
        )

        hops = []

        for line in result.stdout.splitlines():
            match = re.match(r"^\s*(\d+)\s+(.*)$", line)

            if not match:
                continue

            hop_number = int(match.group(1))
            details = match.group(2)

            timings = re.findall(
                r"<?\d+\s*ms|\*",
                details
            )

            address = re.search(
                r"\b(?:\d{1,3}\.){3}\d{1,3}\s*$",
                details
            )

            hops.append({
                "hop": hop_number,
                "address": address.group().strip() if address else None,
                "responses": timings
            })

        if not hops:
            return None

        return {
            "target": target,
            "method": "ICMP",
            "reached": any(hop["address"] == target for hop in hops),
            "hops": hops
        }

    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None