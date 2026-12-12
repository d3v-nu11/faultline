import os
import re
import ipaddress
import subprocess

from uuid import UUID


def run_command(arguments):
    try:
        result = subprocess.run(
            arguments,
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
            env={**os.environ, "LC_ALL": "C"}
        )

        return result.stdout.strip()

    except (OSError, subprocess.SubprocessError):
        return None


def parse_dns_servers(output):
    if not output:
        return None

    servers = []

    for value in re.split(r"[\s,]+", output):

        try:
            address = str(ipaddress.ip_address(value))

            if address not in servers:
                servers.append(address)

        except ValueError:
            continue

    return servers or None


def get_linux_dns(interface):
    output = run_command([
        "nmcli",
        "--escape", "no",
        "-g", "IP4.DNS,IP6.DNS",
        "device", "show", interface
    ])

    servers = parse_dns_servers(output)

    if servers:
        return servers

    # Fall back to systemd-resolved
    output = run_command([
        "resolvectl", "dns", interface
    ])

    if not output:
        return None

    match = re.match(
        r"^Link\s+\d+\s+\([^)]*\):\s*(.*)$",
        output,
        re.DOTALL
    )

    if match is None:
        return None

    return parse_dns_servers(match.group(1))


def get_active_profiles():
    output = run_command([
        "nmcli",
        "-t",
        "--escape", "no",
        "-f", "UUID,DEVICE",
        "connection", "show", "--active"
    ])

    if output is None:
        return {}

    profiles = {}

    for line in output.splitlines():
        identifier, separator, device = line.partition(":")

        if not separator or not device:
            continue

        try:
            identifier = str(UUID(identifier))
        except ValueError:
            continue

        profiles.setdefault(device, set()).add(identifier)

    return {
        device: next(iter(identifiers))
        for device, identifiers in profiles.items()
        if len(identifiers) == 1
    }


def parse_dhcp_method(output):
    if not output:
        return None

    method = output.strip().lower()

    if method == "auto":
        return True

    if method in (
        "manual", "disabled", "link-local", "shared"
    ):
        return False

    return None


def parse_dhcp_server(output):
    if not output:
        return None

    matches = re.findall(
        r"\bdhcp_server_identifier\s*=\s*"
        r"(\d+\.\d+\.\d+\.\d+)\b",
        output
    )

    servers = set()

    for match in matches:
        try:
            servers.add(str(ipaddress.IPv4Address(match)))
        except ValueError:
            continue

    if len(servers) != 1:
        return None

    return next(iter(servers))


def get_linux_dhcp(adapter, active_profiles):
    name = adapter["name"]

    record = {
        "index": adapter["index"],
        "description": adapter["description"],
        "dhcp_enabled": None,
        "dhcp_server": None,
        "lease_obtained": None,
        "lease_expires": None,
        "mac_address": None
    }

    identifier = active_profiles.get(name)

    if identifier is None:
        return record

    method = run_command([
        "nmcli",
        "-g", "ipv4.method",
        "connection", "show", "uuid", identifier
    ])

    record["dhcp_enabled"] = parse_dhcp_method(method)

    if record["dhcp_enabled"] is True:
        options = run_command([
            "nmcli",
            "--escape", "no",
            "-g", "DHCP4.OPTION",
            "device", "show", name
        ])

        record["dhcp_server"] = parse_dhcp_server(options)

    return record