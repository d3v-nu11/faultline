import json
import subprocess
import ipaddress


def parse_default_gateway(output):
    try:
        routes = json.loads(output)
    except (ValueError, TypeError):
        return None

    if not isinstance(routes, list):
        return None

    gateways = set()

    for route in routes:
        if not isinstance(route, dict):
            return None

        gateway = route.get("gateway")

        if not gateway:
            return None

        try:
            address = ipaddress.IPv4Address(gateway)
        except (ValueError, TypeError):
            return None

        gateways.add(str(address))

    if len(gateways) != 1:
        return None

    return next(iter(gateways))


def get_linux_gateway():
    try:
        result = subprocess.run(
            ["ip", "-j", "-4", "route", "show", "default"],
            capture_output=True,
            text=True,
            timeout=10,
            check=True
        )

        return parse_default_gateway(result.stdout)

    except (OSError, subprocess.SubprocessError):
        return None

def test_linux_gateway(gateway):
    try:
        address = str(ipaddress.IPv4Address(gateway))

        result = subprocess.run(
            ["ping", "-4", "-n", "-c", "2", "-W", "1", address],
            capture_output=True,
            text=True,
            timeout=8
        )

        if result.returncode == 0:
            return True

        if result.returncode == 1:
            return False

        return None

    except (ValueError, TypeError, OSError,
            subprocess.SubprocessError):
        return None