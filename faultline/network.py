import socket
import subprocess
import platform
import ipaddress
import re

from .linux_network import (
    get_linux_gateway,
    test_linux_gateway
)


def get_windows_gateway():
    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-NetIPConfiguration | "
                "Where-Object IPv4DefaultGateway | "
                "ForEach-Object { "
                "$_.IPv4DefaultGateway.NextHop }"
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=True
        )

        gateways = {str(ipaddress.IPv4Address(line.strip()))
                    for line in result.stdout.splitlines() if line.strip()}
        return next(iter(gateways)) if len(gateways) == 1 else None

    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def get_gateway():
    operating_system = platform.system()

    if operating_system == "Windows":
        return get_windows_gateway()

    if operating_system == "Linux":
        return get_linux_gateway()

    return None


def test_windows_gateway(gateway):
    try:
        result = subprocess.run(
            ["ping", "-4", "-n", "2", "-w", "1000", gateway],
            capture_output=True,
            text=True,
            timeout=8
        )

        output = result.stdout.lower()
        if "ttl=" in output:
            return True
        # Only a recognisable completed ping establishes no echo reply.
        if re.search(r"packets:\s*sent\s*=\s*2,\s*received\s*=", output):
            return False
        return None

    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def test_gateway(gateway):
    if not gateway or not isinstance(gateway, str):
        return None

    try:
        gateway = str(ipaddress.IPv4Address(gateway))

    except ValueError:
        return None

    operating_system = platform.system()

    if operating_system == "Windows":
        return test_windows_gateway(gateway)

    if operating_system == "Linux":
        return test_linux_gateway(gateway)

    return None


def test_internet():
    try:
        with socket.create_connection(
            ("1.1.1.1", 443),
            timeout=3
        ):
            return True

    except OSError:
        return False


def test_dns():
    try:
        address = socket.gethostbyname("example.com")

        return True, address

    except OSError:
        return False, None