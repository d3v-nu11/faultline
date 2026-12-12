import subprocess
import json
import platform

from .linux_adapters import get_linux_adapters
from .terminal_ui import safe_terminal_text

from .linux_configuration import (
    get_active_profiles,
    get_linux_dhcp
)


def get_windows_dhcp_configuration():
    command = """
    $ErrorActionPreference = 'Stop'
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

    $configuration = Get-CimInstance Win32_NetworkAdapterConfiguration |
        ForEach-Object {

            $obtained = $null
            $expires = $null

            if ($_.DHCPLeaseObtained) {
                $obtained = $_.DHCPLeaseObtained.ToString('o')
            }

            if ($_.DHCPLeaseExpires) {
                $expires = $_.DHCPLeaseExpires.ToString('o')
            }

            [PSCustomObject]@{
                index = $_.InterfaceIndex
                description = $_.Description
                dhcp_enabled = $_.DHCPEnabled
                dhcp_server = $_.DHCPServer
                lease_obtained = $obtained
                lease_expires = $expires
                mac_address = $_.MACAddress
            }
        }

    ConvertTo-Json -InputObject @($configuration) -Depth 5 -Compress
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
            json.JSONDecodeError, UnicodeError) as error:

        print("DHCP discovery error:", safe_terminal_text(error))

        if isinstance(error, subprocess.CalledProcessError):
            print("PowerShell error:", safe_terminal_text(error.stderr))

        return None

def get_adapter_dhcp(configurations, interface_index):
    if not configurations:
        return None

    matches = []

    for configuration in configurations:
        if configuration.get("index") == interface_index:
            matches.append(configuration)

    if len(matches) == 1:
        return matches[0]

    return None

def get_dhcp_configuration(adapters=None):
    operating_system = platform.system()

    if operating_system == "Windows":
        return get_windows_dhcp_configuration()

    if operating_system == "Linux":

        if adapters is None:
            adapters = get_linux_adapters()

        if adapters is None:
            return None

        profiles = get_active_profiles()

        return [
            get_linux_dhcp(adapter, profiles)
            for adapter in adapters
        ]

    return None