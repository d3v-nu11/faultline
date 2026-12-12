from .cli import parse_arguments, VERSION
from .system_info import get_os, get_hostname, get_ip_address, get_environment
from .linux_resolver import print_system_dns
from .network import get_gateway, test_gateway, test_internet, test_dns
from .performance import measure_multiple_targets, assess_performance
from .route_trace import trace_route
from .configuration_report import print_configuration_report
from .diagnosis import diagnose

from .advanced_diagnosis import (
    collect_evidence,
    collect_configuration_evidence,
    analyse_findings
)

from .terminal_ui import (
    configure_color,
    print_banner,
    print_section,
    print_status,
    print_performance_table,
    color, safe_terminal_text
)

from .report_commands import (
    save_investigation,
    display_history,
    display_investigation,
    display_comparison
)

def run_connectivity():
    print_section("CONNECTIVITY DIAGNOSTICS")

    gateway = get_gateway()
    print("Default gateway:", gateway or "Not found")

    gateway_ok = test_gateway(gateway)
    print_status("Gateway ICMP response", gateway_ok)

    internet_ok = test_internet()
    print_status("External TCP connectivity", internet_ok)

    dns_ok, dns_address = test_dns()
    print_status("DNS resolution", dns_ok)

    if dns_ok:
        print("  Resolved address:", dns_address)

    return gateway_ok, internet_ok, dns_ok


def run_performance():
    print_section("NETWORK PERFORMANCE")

    print("Testing external destinations...")

    results = measure_multiple_targets()

    print_performance_table(results)

    print_section("PERFORMANCE ASSESSMENT")

    print(assess_performance(results))

    return results


def run_route():
    print_section("NETWORK ROUTE")
    print("Tracing route to 1.1.1.1...")

    route = trace_route()

    if route is None:
        print("Route information unavailable")
        return None

    print("Probe method:", route.get("method", "Unavailable"))

    for hop in route["hops"]:
        address = (
            " / ".join(hop.get("addresses") or [])
            or hop["address"]
            or "No response"
        )
        responses = " / ".join(hop["responses"])

        print(f'{hop["hop"]:>2}. {address:<20} {responses}')

    print("\nDestination reached:", route["reached"])

    return route


def run_configuration(source_ip):
    print_section("NETWORK CONFIGURATION")

    servers = print_system_dns()
    adapter, dhcp = print_configuration_report(source_ip)
    evidence = collect_configuration_evidence(adapter, dhcp)

    if get_os() == "Linux":
        evidence["system_dns_servers"] = servers
        evidence["system_dns_configured"] = (
            None if servers is None else bool(servers)
        )
        evidence["system_dns_source"] = "/etc/resolv.conf"

    return evidence


def print_diagnostic_report(report):
    print("Classification:", report["classification"])
    print("Confidence:", report["confidence"])

    sections = {
        "Supporting evidence": "evidence",
        "Additional findings": "additional_findings",
        "Evidence notes": "evidence_notes",
        "Alternative explanations": "alternatives",
        "Recommended investigation": "recommendations"
    }

    for title, key in sections.items():
        items = report.get(key, [])

        if items:
            print(f"\n{title}:")

            for item in items:
                print("  -", item)


def main():
    args = parse_arguments()

    configure_color(args.no_color)

    try:
        if args.history:
            display_history()
            return 0

        if args.show:
            display_investigation(args.show)
            return 0

        if args.compare:
            display_comparison(*args.compare)
            return 0

    except (OSError, ValueError, KeyError, TypeError) as error:
        print(color(f"Report error: {safe_terminal_text(error)}", "red"))
        return 1

    print_banner(VERSION, args.mode)

    print_section("SYSTEM INFORMATION")

    system = {
        "os": get_os(),
        "environment": get_environment(),
        "hostname": get_hostname(),
        "ip_address": get_ip_address()
    }

    print("Operating system:", system["os"])
    print("Environment:", system["environment"] or "Unavailable")
    print("Hostname:", system["hostname"])
    print("IP address:", system["ip_address"])

    configuration = None
    connectivity = None
    performance = None
    route = None
    report = None

    if args.mode == "quick":
        gateway_ok, internet_ok, dns_ok = run_connectivity()

        print_section("BASIC DIAGNOSIS")

        assessment = diagnose(
            gateway_ok, internet_ok, dns_ok
        )

        print(assessment)

        connectivity = collect_evidence(
            gateway_ok,
            internet_ok,
            dns_ok,
            {},
            None
        )

        report = analyse_findings(connectivity, {})
        report["basic_assessment"] = assessment

        if all(
            result is True
            for result in (gateway_ok, internet_ok, dns_ok)
        ):
            report["classification"] = "No faults detected"
            report["confidence"] = "Moderate supporting evidence"
            report["evidence"] = [
                "Gateway responded.",
                "External TCP connection successful.",
                "DNS resolution successful."
            ]

        report["evidence_notes"].append(
            "Quick mode provides limited diagnostic coverage."
        )

    elif args.mode == "performance":
        performance = run_performance()

    elif args.mode == "route":
        route = run_route()

    elif args.mode == "config":
        configuration = run_configuration(
            system["ip_address"]
        )

    elif args.mode == "full":
        configuration = run_configuration(
            system["ip_address"]
        )

        gateway_ok, internet_ok, dns_ok = run_connectivity()

        performance = run_performance()
        route = run_route()

        connectivity = collect_evidence(
            gateway_ok,
            internet_ok,
            dns_ok,
            performance,
            route
        )

        report = analyse_findings(
            connectivity, configuration
        )

        print_section("FAULTLINE ADVANCED DIAGNOSIS")

        print_diagnostic_report(report)

    if args.save or args.export:
        try:
            save_investigation(
                args,
                system=system,
                configuration=configuration,
                connectivity=connectivity,
                performance=performance,
                route=route,
                diagnosis=report
            )

        except (OSError, ValueError, KeyError, TypeError) as error:
            print(color(f"Report saving failed: {safe_terminal_text(error)}", "red"))
            return 1

    print_section("DIAGNOSTICS COMPLETE")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())