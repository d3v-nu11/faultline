def compare_investigations(previous, current):
    comparison = {
        "previous_id": previous["investigation_id"],
        "current_id": current["investigation_id"],
        "configuration_changes": [],
        "connectivity_changes": [],
        "performance_changes": [],
        "diagnosis_changes": [],
        "limitations": []
    }

    def compare_fields(section, fields, output_key):
        old = previous.get(section) or {}
        new = current.get(section) or {}

        unavailable = []
        for field in fields:
            before = old.get(field)
            after = new.get(field)

            if before is None or after is None:
                unavailable.append(field)
                continue

            if before != after:
                comparison[output_key].append({
                    "field": field,
                    "previous": before,
                    "current": after
                })

        if unavailable and (old or new):
            comparison["limitations"].append(
                f"{section.capitalize()}: unavailable in one or both "
                f"investigations: {', '.join(unavailable)}."
            )

    compare_fields(
        "configuration",
        [
            "adapter_connected",
            "valid_ipv4",
            "link_local_only",
            "dhcp_enabled",
            "gateway_configured",
            "dns_configured",
            "system_dns_configured"
        ],
        "configuration_changes"
    )

    compare_fields(
        "connectivity",
        [
            "gateway_reachable",
            "external_tcp",
            "dns_resolution",
            "route_reached"
        ],
        "connectivity_changes"
    )

    compare_fields(
        "diagnosis",
        ["classification", "confidence"],
        "diagnosis_changes"
    )

    old_performance = previous.get("performance") or {}
    new_performance = current.get("performance") or {}

    targets = sorted(
        set(old_performance) | set(new_performance)
    )

    for target in targets:
        old = old_performance.get(target)
        new = new_performance.get(target)

        if not old or not new:
            comparison["limitations"].append(
                f"{target}: measurements unavailable "
                "in one or both investigations."
            )
            continue

        if not old.get("target") or (
            old.get("target") != new.get("target")
        ):
            comparison["limitations"].append(
                f"{target}: test destinations do not match."
            )
            continue

        if old.get("sent") != new.get("sent"):
            comparison["limitations"].append(
                f"{target}: different packet sample sizes."
            )

        for metric in (
            "average",
            "minimum",
            "maximum",
            "jitter",
            "packet_loss"
        ):
            before = old.get(metric)
            after = new.get(metric)

            if (
                type(before) not in (int, float)
                or type(after) not in (int, float)
            ):
                continue

            difference = round(after - before, 2)

            if difference == 0:
                continue

            comparison["performance_changes"].append({
                "destination": target,
                "metric": metric,
                "previous": before,
                "current": after,
                "difference": difference,
                "unit": (
                    "percentage points"
                    if metric == "packet_loss"
                    else "ms"
                ),
                "direction": (
                    "increased"
                    if difference > 0
                    else "decreased"
                )
            })

    old_system = previous.get("system") or {}
    new_system = current.get("system") or {}

    for field, label in (("os", "operating systems"),
                         ("environment", "execution environments")):
        before = old_system.get(field)
        after = new_system.get(field)
        if before and after and before != "Redacted" and after != "Redacted":
            if before != after:
                comparison["limitations"].append(
                    f"Investigations used different {label}; "
                    "network paths and measurement methods may differ."
                )
        elif field == "environment":
            comparison["limitations"].append(
                "Execution environment unavailable in one or both reports."
            )

    old_method = (previous.get("route") or {}).get("method")
    new_method = (current.get("route") or {}).get("method")
    if old_method and new_method and old_method != new_method:
        comparison["limitations"].append(
            "Traceroute probe methods differ (ICMP versus UDP)."
        )

    if previous.get("created_at") != current.get("created_at"):
        comparison["limitations"].append(
            "Investigations occurred at different times; changes "
            "do not establish their cause."
        )

    if previous.get("faultline_version") != current.get("faultline_version"):
        comparison["limitations"].append(
            "Faultline versions differ; diagnostic methods may have changed."
        )

    if previous.get("mode") != current.get("mode"):
        comparison["limitations"].append(
            "Investigations used different diagnostic modes."
        )

    if (
        previous.get("privacy_mode")
        or current.get("privacy_mode")
    ):
        comparison["limitations"].append(
            "Privacy redaction may limit comparison."
        )

    if not old_performance or not new_performance:
        comparison["limitations"].append(
            "Complete performance comparison unavailable."
        )

    return comparison