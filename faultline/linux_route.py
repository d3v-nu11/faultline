
import os
import re
import ipaddress
import subprocess


def parse_linux_traceroute(output, target):
    hops = []
    reached = False

    for line in output.splitlines():
        match = re.match(r"^\s*(\d+)\s+(.*)$", line)

        if match is None:
            continue

        hop_number = int(match.group(1))
        tokens = match.group(2).split()

        addresses = []
        responses = []
        successful_addresses = []

        current_address = None
        i = 0

        while i < len(tokens):
            token = tokens[i]

            if token == "*":
                responses.append("*")
                i += 1
                continue

            try:
                address = str(ipaddress.IPv4Address(token))

                current_address = address

                if address not in addresses:
                    addresses.append(address)

                i += 1
                continue

            except ValueError:
                pass

            if (
                re.fullmatch(r"\d+(?:\.\d+)?", token)
                and i + 1 < len(tokens)
                and tokens[i + 1] == "ms"
            ):
                response = f"{token} ms"
                i += 2

                annotation = None

                if i < len(tokens) and tokens[i].startswith("!"):
                    annotation = tokens[i]
                    response += f" {annotation}"
                    i += 1

                responses.append(response)

                if current_address and annotation is None:
                    successful_addresses.append(current_address)

                continue

            i += 1

        if len(responses) != 3:
            continue

        if target in successful_addresses:
            reached = True

        hops.append({
            "hop": hop_number,
            "address": addresses[0] if addresses else None,
            "addresses": addresses,
            "responses": responses
        })

    if not hops:
        return None

    return {
        "target": target,
        "reached": reached,
        "hops": hops
    }


def run_traceroute(target, use_icmp=True):
    arguments = ["traceroute", "-4", "-n"]

    if use_icmp:
        arguments.append("-I")

    arguments.extend([
        "-m", "15",
        "-q", "3",
        "-w", "1",
        target
    ])

    try:
        return subprocess.run(
            arguments,
            capture_output=True,
            text=True,
            timeout=60,
            env={**os.environ, "LC_ALL": "C"}
        )

    except (OSError, subprocess.SubprocessError):
        return None


def trace_linux_route(target="1.1.1.1"):
    try:
        target = str(ipaddress.IPv4Address(target))

    except (ValueError, TypeError):
        return None

    method = "ICMP"
    result = run_traceroute(target, use_icmp=True)

    if result is None:
        return None

    if result.returncode != 0:

        error = result.stderr

        if not isinstance(error, str):
            return None

        error = error.lower()

        permission_error = any(
            message in error
            for message in (
                "operation not permitted",
                "permission denied",
                "not have enough privileges"
            )
        )

        if not permission_error:
            return None

        # Fall back to unprivileged UDP traceroute.
        method = "UDP"
        result = run_traceroute(
            target, use_icmp=False
        )

    if result is None or result.returncode != 0:
        return None

    route = parse_linux_traceroute(result.stdout, target)
    if route is not None:
        route["method"] = method
    return route
