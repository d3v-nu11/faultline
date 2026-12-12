from .adapters import (
    get_adapters,
    classify_adapter,
    get_primary_adapter
)

from .dhcp import (
    get_dhcp_configuration,
    get_adapter_dhcp
)

from .subnet import analyse_subnet
from .configuration import assess_configuration


def print_configuration_report(source_ip):
    adapters = get_adapters()

    if not adapters:
        print("Network adapter information unavailable.")
        return None, None

    dhcp_records = get_dhcp_configuration(adapters)

    print("Discovered network adapters:")

    for adapter in adapters:
        classification = classify_adapter(adapter)

        print(
            f"  {adapter['name']} | "
            f"{adapter['status']} | "
            f"{classification}"
        )

    primary = get_primary_adapter(adapters, source_ip)

    if primary is None:
        print("\nPrimary interface could not be determined.")

        candidates = []

        for adapter in adapters:
            if adapter.get("status") != "Up":
                continue

            if classify_adapter(adapter) == "Virtual":
                continue

            dhcp = get_adapter_dhcp(
                dhcp_records, adapter["index"]
            )

            candidates.append((adapter, dhcp))

            print(f"\nCandidate interface: {adapter['name']}")

            for finding in assess_configuration(adapter, dhcp):
                print("  -", finding)

        if len(candidates) == 1:
            print("\nUsing sole candidate for configuration analysis.")
            return candidates[0]

        return None, None

    print("\nPrimary interface:", primary["name"])
    print("Description:", primary["description"])
    print("Interface index:", primary["index"])

    for address in primary.get("ipv4") or []:
        if not address:
            continue

        subnet = analyse_subnet(
            address.get("IPAddress"),
            address.get("PrefixLength")
        )

        if subnet is None:
            continue

        print("\nIPv4 address:", subnet["address"])
        print("CIDR prefix:", subnet["prefix"])
        print("Subnet mask:", subnet["subnet_mask"])
        print("Wildcard mask:", subnet["wildcard_mask"])
        print("Network address:", subnet["network_address"])
        print("Broadcast address:", subnet["broadcast_address"])
        print("First usable host:", subnet["first_host"])
        print("Last usable host:", subnet["last_host"])
        print("Usable hosts:", subnet["usable_hosts"])
        print("Link-local address:", subnet["link_local"])

    dns_servers = [
        server for server in primary.get("dns") or []
        if server
    ]

    if primary.get("dns") is None:
        print("\nInterface DNS servers: Information unavailable")
    else:
        print("\nInterface DNS servers:", ", ".join(dns_servers) or "Not found")

    dhcp = get_adapter_dhcp(
        dhcp_records, primary["index"]
    )

    if dhcp:
        for label, key in (
            ("DHCP enabled", "dhcp_enabled"),
            ("DHCP server", "dhcp_server"),
            ("Lease obtained", "lease_obtained"),
            ("Lease expires", "lease_expires")
        ):
            value = dhcp.get(key)
            print(f"{label}:", "Unavailable" if value is None else value)
    else:
        print("DHCP information unavailable.")

    print("\nConfiguration findings:")

    for finding in assess_configuration(primary, dhcp):
        print("  -", finding)

    return primary, dhcp