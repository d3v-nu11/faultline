import subprocess
import json
import platform

from .linux_adapters import get_linux_adapters
from .linux_configuration import get_linux_dns


def get_windows_adapters():
    command = """
    $ErrorActionPreference = 'Stop'
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

    $adapters = Get-NetIPConfiguration -All | ForEach-Object {
        [PSCustomObject]@{
            name = $_.InterfaceAlias
            index = $_.InterfaceIndex
            description = $_.InterfaceDescription
            status = [string]$_.NetAdapter.Status
            ipv4 = @($_.IPv4Address | Select-Object IPAddress, PrefixLength)
            gateway = @($_.IPv4DefaultGateway.NextHop)
            dns = @($_.DNSServer.ServerAddresses)
        }
    }

    ConvertTo-Json -InputObject @($adapters) -Depth 5 -Compress
    """

    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            encoding="utf-8",
            timeout=30,
            check=True
        )

        return json.loads(result.stdout)

    except (OSError, subprocess.SubprocessError,
            json.JSONDecodeError, UnicodeError):
        return None

def classify_adapter(adapter):
    if adapter.get("description") == "Linux physical network interface":
        return "Likely physical"
    description = (adapter.get("description") or "").lower()

    virtual_keywords = [
        "virtual",
        "virtualbox",
        "hyper-v",
        "vmware",
        "wi-fi direct",
        "loopback",
        "tunnel"
    ]

    for keyword in virtual_keywords:
        if keyword in description:
            return "Virtual"

    physical_keywords = [
        "realtek",
        "intel",
        "broadcom",
        "qualcomm",
        "mediatek"
    ]

    for keyword in physical_keywords:
        if keyword in description:
            return "Likely physical"

    return "Unknown"

def get_primary_adapter(adapters, source_ip):
    if not adapters or not source_ip:
        return None

    matches = []

    for adapter in adapters:
        if adapter.get("status") != "Up":
            continue

        for address in adapter.get("ipv4") or []:
            if address and address.get("IPAddress") == source_ip:
                matches.append(adapter)
                break

    if len(matches) == 1:
        return matches[0]

    return None

def get_adapters():
    operating_system = platform.system()

    if operating_system == "Windows":
        return get_windows_adapters()

    if operating_system == "Linux":
        adapters = get_linux_adapters()

        if adapters is None:
            return None

        for adapter in adapters:
            if adapter.get("status") == "Up":
                adapter["dns"] = get_linux_dns(
                    adapter["name"]
                )

        return adapters

    return None