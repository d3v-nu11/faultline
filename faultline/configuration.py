from .subnet import analyse_subnet


def assess_configuration(adapter, dhcp=None):
    if not adapter:
        return ["Network adapter information unavailable."]

    status = adapter.get("status")

    if status == "Disconnected":
        return ["Adapter disconnected. Assessment skipped."]

    if status != "Up":
        return ["Adapter operational status unavailable."]

    findings = []
    subnets = []

    addresses = adapter.get("ipv4")

    for address in addresses or []:
        if not address:
            continue

        subnet = analyse_subnet(
            address.get("IPAddress"),
            address.get("PrefixLength")
        )

        if subnet is not None:
            subnets.append(subnet)

    if addresses is None:
        findings.append(
            "IPv4 configuration information unavailable."
        )

    elif not subnets:
        findings.append(
            "No valid IPv4 configuration detected."
        )

    elif all(subnet["link_local"] for subnet in subnets):

        if dhcp and dhcp.get("dhcp_enabled") is True:
            findings.append(
                "Possible DHCP failure: only link-local "
                "IPv4 addresses detected."
            )
        else:
            findings.append(
                "Only link-local IPv4 addresses detected."
            )

    gateway = adapter.get("gateway")
    dns = adapter.get("dns")

    if gateway is None:
        findings.append(
            "Default gateway information unavailable."
        )

    elif not any(gateway):
        findings.append(
            "No IPv4 default gateway configured."
        )

    if dns is None:
        findings.append(
            "DNS configuration information unavailable."
        )

    elif not any(dns):
        findings.append(
            "No DNS servers detected."
        )

    if not findings:
        findings.append(
            "No configuration faults detected by the current checks."
        )

    return findings