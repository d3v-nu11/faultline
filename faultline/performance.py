
import subprocess
import re
import statistics
import platform
import ipaddress

from concurrent.futures import ThreadPoolExecutor
from .linux_performance import measure_linux_latency


def measure_latency(target="1.1.1.1", count=5):
    if type(count) is not int or not 1 <= count <= 20:
        raise ValueError(
            "Packet count must be an integer between 1 and 20."
        )

    if not isinstance(target, str):
        return None
    try:
        target = str(ipaddress.IPv4Address(target))
    except ValueError:
        return None

    operating_system = platform.system()

    if operating_system == "Linux":
        return measure_linux_latency(target, count)

    if operating_system != "Windows":
        return None

    try:
        result = subprocess.run(
            [
                "ping",
                "-4",
                "-n", str(count),
                "-w", "1000",
                target
            ],
            capture_output=True,
            text=True,
            timeout=60
        )

        output = result.stdout

        summary = re.search(
            r"Packets:\s*Sent\s*=\s*(\d+),\s*"
            r"Received\s*=\s*(\d+),\s*Lost\s*=\s*(\d+)",
            output
        )

        if summary is None:
            return None

        sent = int(summary.group(1))

        reported_received = int(summary.group(2))
        reported_lost = int(summary.group(3))

        if sent != count or reported_received + reported_lost != sent:
            return None

        matches = re.findall(
            r"time([=<])(\d+)\s*ms[^\r\n]*TTL=",
            output,
            re.IGNORECASE
        )

        samples = []

        for operator, value in matches:
            latency = float(value)

            if operator == "<":
                latency /= 2

            samples.append(latency)

        received = len(samples)

        if received != reported_received:
            return None

        lost = sent - received

        jitter = None

        if len(samples) > 1:
            differences = [
                abs(samples[i] - samples[i - 1])
                for i in range(1, len(samples))
            ]

            jitter = round(
                statistics.mean(differences), 2
            )

        return {
            "target": target,
            "sent": sent,
            "received": received,
            "lost": lost,
            "packet_loss": round(lost / sent * 100, 2),
            "minimum": min(samples) if samples else None,
            "maximum": max(samples) if samples else None,
            "average": round(statistics.mean(samples), 2)
            if samples else None,
            "jitter": jitter,
            "samples": samples
        }

    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def measure_multiple_targets():
    targets = {
        "Cloudflare": "1.1.1.1",
        "Google": "8.8.8.8",
        "Quad9": "9.9.9.9"
    }

    if platform.system() == "Linux":

        with ThreadPoolExecutor(max_workers=3) as executor:

            futures = {
                name: executor.submit(
                    measure_latency, address
                )
                for name, address in targets.items()
            }

            return {
                name: future.result()
                for name, future in futures.items()
            }

    return {
        name: measure_latency(address)
        for name, address in targets.items()
    }


def assess_performance(results):
    if not results:
        return "Insufficient performance data."

    available = [
        result
        for result in results.values()
        if result is not None
    ]

    if not available:
        return "Insufficient performance data."

    if all(
        result["received"] == 0
        for result in available
    ):
        return (
            "No ICMP replies received.\n"
            "Possible connectivity issue or ICMP filtering."
        )

    if any(
        result["packet_loss"] > 0
        for result in available
    ):
        return (
            "ICMP packet loss detected.\n"
            "Recommendation: Investigate affected destinations."
        )

    if len(available) != len(results):
        return (
            "Successful tests passed, "
            "but some data is unavailable."
        )

    return (
        "All performance tests completed "
        "without observed packet loss."
    )
