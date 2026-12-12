
import json
import subprocess
import ipaddress

from pathlib import Path


VIRTUAL_DRIVERS = {
    "hv_netvsc",
    "virtio_net",
    "vmxnet3",
    "xen-netfront",
    "xen_netfront"
}


def parse_json_list(output):
    try:
        data = json.loads(output)

        if isinstance(data, list):
            return data

    except (ValueError, TypeError):
        pass

    return None


def get_interface_status(interface):
    flags = interface.get("flags") or []
    state = interface.get("operstate", "UNKNOWN")

    if "UP" not in flags:
        return "Disconnected"

    if state == "UP":
        return "Up"

    if state == "UNKNOWN" and "LOWER_UP" in flags:
        return "Up"

    if state in ("DOWN", "LOWERLAYERDOWN", "NOTPRESENT"):
        return "Disconnected"

    return "Unknown"


def get_interface_description(name):
    try:
        path = (
            Path("/sys/class/net") / name
        ).resolve(strict=True)

        if path.is_relative_to("/sys/devices/virtual/net"):
            return "Linux virtual network interface"

        driver = None

        try:
            driver = (
                path / "device" / "driver"
            ).resolve(strict=True).name

        except (OSError, RuntimeError):
            pass

        if driver in VIRTUAL_DRIVERS:
            return f"Linux virtual network interface ({driver})"

        if (path / "device").exists():
            return "Linux physical network interface"

    except (OSError, RuntimeError):
        pass

    return "Linux network interface"


def parse_linux_adapters(address_output, route_output=None):
    interfaces = parse_json_list(address_output)
    routes = parse_json_list(route_output)

    if interfaces is None:
        return None

    adapters = []

    for interface in interfaces:

        if not isinstance(interface, dict):
            continue

        name = interface.get("ifname")
        index = interface.get("ifindex")

        if not isinstance(name, str) or not name:
            continue

        if type(index) is not int:
            continue

        ipv4_addresses = []

        for address in interface.get("addr_info") or []:

            if not isinstance(address, dict):
                continue

            if address.get("family") != "inet":
                continue

            try:
                ip = ipaddress.IPv4Interface(
                    f"{address['local']}/{address['prefixlen']}"
                )

                ipv4_addresses.append({
                    "IPAddress": str(ip.ip),
                    "PrefixLength": ip.network.prefixlen
                })

            except (ValueError, KeyError, TypeError):
                continue

        gateways = None

        if routes is not None:
            gateways = []

            for route in routes:

                if not isinstance(route, dict):
                    continue

                if route.get("dev") != name:
                    continue

                if not route.get("gateway"):
                    continue

                try:
                    gateway = str(
                        ipaddress.IPv4Address(route["gateway"])
                    )

                    if gateway not in gateways:
                        gateways.append(gateway)

                except (ValueError, TypeError):
                    continue

        adapters.append({
            "name": name,
            "index": index,
            "description": get_interface_description(name),
            "status": get_interface_status(interface),
            "ipv4": ipv4_addresses,
            "gateway": gateways,
            "dns": None
        })

    return adapters


def run_ip_command(arguments):
    try:
        result = subprocess.run(
            ["ip", *arguments],
            capture_output=True,
            text=True,
            timeout=10,
            check=True
        )

        return result.stdout

    except (OSError, subprocess.SubprocessError):
        return None


def get_linux_adapters():
    addresses = run_ip_command([
        "-j", "address", "show"
    ])

    if addresses is None:
        return None

    routes = run_ip_command([
        "-j", "-4", "route", "show", "default"
    ])

    return parse_linux_adapters(addresses, routes)
