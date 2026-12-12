from copy import deepcopy


PUBLIC_TARGETS = {
    "Cloudflare": "1.1.1.1",
    "Google": "8.8.8.8",
    "Quad9": "9.9.9.9"
}

SAFE_CLASSIFICATIONS = {
    "No faults detected",
    "Inconclusive",
    "Possible DHCP failure",
    "Possible DNS failure",
    "Possible TCP connectivity issue",
    "Possible upstream connectivity issue",
    "Possible gateway ICMP restriction",
    "ICMP packet loss detected"
}

SAFE_CONFIDENCE = {
    "Strong supporting evidence",
    "Moderate supporting evidence",
    "Insufficient evidence",
    "Observed"
}


def create_private_report(record):
    private = {
        key: deepcopy(record.get(key))
        for key in (
            "schema_version",
            "investigation_id",
            "created_at",
            "faultline_version",
            "mode"
        )
    }

    private["privacy_mode"] = True

    # Remove device identification
    system = record.get("system") or {}

    operating_system = system.get("os")

    private["system"] = {
        "os": operating_system
        if operating_system in ("Windows", "Linux", "Darwin")
        else "Redacted"
    }

    environment = system.get("environment")
    if environment in ("Windows", "WSL", "Linux (non-WSL detected)"):
        private["system"]["environment"] = environment

    # Retain configuration flags only
    configuration = record.get("configuration")

    private["configuration"] = None

    if configuration is not None:
        private["configuration"] = {
            key: configuration.get(key)
            for key in (
                "adapter_available",
                "adapter_connected",
                "valid_ipv4",
                "link_local_only",
                "dhcp_enabled",
                "gateway_configured",
                "dns_configured",
                "system_dns_configured"
            )
            if type(configuration.get(key)) is bool
        }

    # Retain connectivity outcomes
    connectivity = record.get("connectivity")

    private["connectivity"] = None

    if connectivity is not None:
        private["connectivity"] = {
            key: connectivity.get(key)
            for key in (
                "gateway_reachable",
                "external_tcp",
                "dns_resolution",
                "route_reached"
            )
            if type(connectivity.get(key)) is bool
        }

    # Retain measurements for known public destinations
    performance = record.get("performance")

    private["performance"] = None

    if performance is not None:
        private["performance"] = {}

        for name, result in performance.items():

            if name not in PUBLIC_TARGETS:
                continue

            if result is None:
                private["performance"][name] = None
                continue

            if result.get("target") != PUBLIC_TARGETS[name]:
                continue

            measurements = {
                key: result.get(key)
                for key in (
                    "sent",
                    "received",
                    "packet_loss",
                    "average",
                    "minimum",
                    "maximum",
                    "jitter"
                )
                if type(result.get(key)) in (int, float)
                or result.get(key) is None
            }

            measurements["target"] = PUBLIC_TARGETS[name]

            private["performance"][name] = measurements

    # Remove addresses from routing evidence
    route = record.get("route")

    private["route"] = None

    if route is not None:
        private["route"] = {
            "hop_count": len(route.get("hops") or []),
            "reached": route.get("reached")
            if type(route.get("reached")) is bool
            else None
        }

        method = route.get("method")
        if method in ("ICMP", "UDP"):
            private["route"]["method"] = method

    # Retain recognised diagnostic conclusions
    diagnosis = record.get("diagnosis")

    private["diagnosis"] = None

    if diagnosis is not None:
        classification = diagnosis.get("classification")
        confidence = diagnosis.get("confidence")

        private["diagnosis"] = {
            "classification": classification
            if classification in SAFE_CLASSIFICATIONS
            else "Inconclusive",

            "confidence": confidence
            if confidence in SAFE_CONFIDENCE
            else "Insufficient evidence",

            "evidence": [
                "Detailed evidence removed by privacy mode."
            ]
        }

    return private