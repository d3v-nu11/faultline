from .subnet import analyse_subnet
from .configuration import assess_configuration

def collect_evidence(
    gateway_ok,
    internet_ok,
    dns_ok,
    performance_results,
    route
):
    evidence = {
        "gateway_reachable": gateway_ok,
        "external_tcp": internet_ok,
        "dns_resolution": dns_ok,
        "icmp_reachable": [],
        "icmp_no_reply": [],
        "icmp_packet_loss": [],
        "icmp_unavailable": [],
        "route_reached": None
    }

    for name, result in (performance_results or {}).items():

        if result is None:
            evidence["icmp_unavailable"].append(name)
            continue

        if result["received"] > 0:
            evidence["icmp_reachable"].append(name)
        else:
            evidence["icmp_no_reply"].append(name)

        if result["packet_loss"] > 0:
            evidence["icmp_packet_loss"].append(name)

    if route is not None:
        evidence["route_reached"] = route.get("reached")

    return evidence

def collect_configuration_evidence(adapter, dhcp=None):
    evidence = {
        "adapter_available": False,
        "adapter_name": None,
        "adapter_connected": None,
        "valid_ipv4": None,
        "link_local_only": None,
        "dhcp_enabled": None,
        "gateway_configured": None,
        "dns_configured": None,
        "findings": []
    }

    if not adapter:
        return evidence

    evidence["adapter_available"] = True
    evidence["adapter_name"] = adapter.get("name")

    status = adapter.get("status")

    if status == "Up":
        evidence["adapter_connected"] = True

    elif status == "Disconnected":
        evidence["adapter_connected"] = False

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

    if addresses is not None:
        evidence["valid_ipv4"] = bool(subnets)

    if subnets:
        evidence["link_local_only"] = all(
            subnet["link_local"] for subnet in subnets
        )

    if dhcp:
        evidence["dhcp_enabled"] = dhcp.get("dhcp_enabled")

    gateway = adapter.get("gateway")
    dns = adapter.get("dns")

    if gateway is not None:
        evidence["gateway_configured"] = any(gateway)

    if dns is not None:
        evidence["dns_configured"] = any(dns)

    evidence["findings"] = assess_configuration(
        adapter, dhcp
    )

    return evidence

def classify_fault(connectivity, configuration):
    gateway = connectivity.get("gateway_reachable")
    internet = connectivity.get("external_tcp")
    dns = connectivity.get("dns_resolution")

    reachable = connectivity.get("icmp_reachable", [])
    packet_loss = connectivity.get("icmp_packet_loss", [])
    route_reached = connectivity.get("route_reached")

    external_reachable = (
        internet is True
        or bool(reachable)
        or route_reached is True
    )

    report = {
        "classification": "Inconclusive",
        "confidence": "Insufficient evidence",
        "evidence": [],
        "alternatives": [],
        "recommendations": []
    }

    # Possible DHCP failure
    if (
        configuration.get("adapter_connected") is True
        and configuration.get("dhcp_enabled") is True
        and configuration.get("link_local_only") is True
        and not external_reachable
    ):
        report["classification"] = "Possible DHCP failure"
        report["confidence"] = "Strong supporting evidence"

        report["evidence"] = [
            "Network adapter is connected.",
            "DHCP is enabled.",
            "Only link-local IPv4 addresses detected."
        ]

        report["alternatives"] = [
            "DHCP server unavailable.",
            "Incorrect VLAN configuration.",
            "DHCP traffic blocked or misconfigured."
        ]

        report["recommendations"] = [
            "Inspect configuration using ipconfig /all.",
            "Check DHCP server availability.",
            "Verify switch port and VLAN configuration."
        ]

    # Possible DNS failure
    elif external_reachable and dns is False:
        report["classification"] = "Possible DNS failure"
        report["confidence"] = "Strong supporting evidence"

        report["evidence"] = [
            "External IP connectivity demonstrated.",
            "Hostname resolution failed."
        ]

        report["alternatives"] = [
            "Configured DNS server unavailable.",
            "DNS filtering.",
            "Domain-specific resolution failure."
        ]

        report["recommendations"] = [
            "Inspect configured DNS servers.",
            "Run nslookup example.com.",
            "Run nslookup example.com 1.1.1.1."
        ]

    # External TCP failure despite other connectivity
    elif internet is False and external_reachable:
        report["classification"] = "Possible TCP connectivity issue"
        report["confidence"] = "Moderate supporting evidence"

        report["evidence"] = [
            "External TCP connection failed.",
            "Other external connectivity tests succeeded."
        ]

        report["alternatives"] = [
            "Endpoint-specific failure.",
            "Firewall filtering.",
            "TCP port restrictions."
        ]

        report["recommendations"] = [
            "Test additional TCP destinations.",
            "Review firewall configuration."
        ]

    # Possible upstream connectivity failure
    elif (
        gateway is True
        and internet is False
        and not external_reachable
    ):
        report["classification"] = "Possible upstream connectivity issue"
        report["confidence"] = "Moderate supporting evidence"

        report["evidence"] = [
            "Default gateway responded.",
            "External TCP connection failed.",
            "No successful external IP probes recorded."
        ]

        report["alternatives"] = [
            "ISP connectivity problem.",
            "Router WAN configuration issue.",
            "External traffic filtering."
        ]

        report["recommendations"] = [
            "Inspect router WAN status.",
            "Test additional external destinations."
        ]

    # Gateway ICMP restriction
    elif gateway is False and external_reachable:
        report["classification"] = "Possible gateway ICMP restriction"
        report["confidence"] = "Moderate supporting evidence"

        report["evidence"] = [
            "Gateway did not respond to ICMP.",
            "External IP connectivity demonstrated."
        ]

        report["alternatives"] = [
            "Gateway ICMP filtering.",
            "ICMP rate limiting.",
            "Traffic using an alternative route."
        ]

        report["recommendations"] = [
            "Check gateway ICMP policy.",
            "Inspect the local routing table."
        ]

    # Performance degradation
    elif packet_loss:
        report["classification"] = "ICMP packet loss detected"
        report["confidence"] = "Observed"

        report["evidence"] = [
            f"Packet loss recorded for {name}."
            for name in packet_loss
        ]

        report["alternatives"] = [
            "Network congestion.",
            "ICMP rate limiting.",
            "Destination-specific packet loss."
        ]

        report["recommendations"] = [
            "Repeat tests with additional samples.",
            "Compare local and external packet loss."
        ]

    # Healthy network
    elif (
        gateway is True
        and internet is True
        and dns is True
        and route_reached is True
        and len(reachable) >= 3
        and not connectivity.get("icmp_unavailable")
        and not connectivity.get("icmp_no_reply")
        and configuration.get("adapter_connected") is True
        and configuration.get("valid_ipv4") is True
        and configuration.get("link_local_only") is False
        and configuration.get("gateway_configured") is True
        and (
            configuration.get("dns_configured") is True
            or configuration.get("system_dns_configured") is True
        )
    ):
        report["classification"] = "No faults detected"
        report["confidence"] = "Strong supporting evidence"

        report["evidence"] = [
            "Valid IPv4 configuration.",
            "Default gateway reachable.",
            "External TCP connection successful.",
            "DNS resolution successful.",
            "Multiple external destinations reachable.",
            "Traceroute reached its destination.",
            "No observed ICMP packet loss."
        ]

    return report

def analyse_findings(connectivity, configuration):
    report = classify_fault(connectivity, configuration)

    additional = []
    evidence_notes = []

    external_reachable = (
        connectivity.get("external_tcp") is True
        or bool(connectivity.get("icmp_reachable"))
        or connectivity.get("route_reached") is True
    )

    # Identify additional connectivity findings
    if connectivity.get("gateway_reachable") is False:
        if external_reachable:
            additional.append(
                "Gateway did not respond despite external connectivity."
            )
        else:
            additional.append(
                "No gateway ICMP response recorded."
            )

    if connectivity.get("external_tcp") is False:
        additional.append(
            "External TCP connection failed."
        )

    if connectivity.get("dns_resolution") is False:
        additional.append(
            "Hostname resolution failed."
        )

    # Identify packet loss independently
    for target in connectivity.get("icmp_packet_loss") or []:
        additional.append(
            f"ICMP packet loss detected for {target}."
        )

    # Identify unavailable measurements
    for target in connectivity.get("icmp_unavailable") or []:
        evidence_notes.append(
            f"Performance data unavailable for {target}."
        )

    # Investigate apparent evidence inconsistencies
    if (
        configuration.get("link_local_only") is True
        and external_reachable
    ):
        evidence_notes.append(
            "Only link-local addresses detected on the selected "
            "adapter, but external connectivity succeeded. "
            "Check alternative interfaces and routing."
        )

    if (
        configuration.get("gateway_configured") is False
        and external_reachable
    ):
        evidence_notes.append(
            "No IPv4 default gateway detected on the selected "
            "adapter, despite successful external connectivity."
        )

    if (
        configuration.get("dns_configured") is False
        and connectivity.get("dns_resolution") is True
    ):
        evidence_notes.append(
            "Name resolution succeeded without detected DNS "
            "servers on the selected adapter. Cached results "
            "or another interface may explain this."
        )

    if (
        configuration.get("dns_configured") is None
        and configuration.get("system_dns_configured") is True
    ):
        evidence_notes.append(
            "System resolver entries detected; interface-specific DNS "
            "configuration remains unavailable."
        )

    report["additional_findings"] = additional
    report["evidence_notes"] = evidence_notes

    return report