
import os
import re
import subprocess
import statistics


def parse_linux_ping(output, target, count):
    if type(count) is not int or not 1 <= count <= 20:
        return None

    summary = re.search(
        r"(\d+)\s+packets transmitted,\s+"
        r"(\d+)\s+(?:packets\s+)?received",
        output
    )

    if summary is None:
        return None

    sent = int(summary.group(1))
    received = int(summary.group(2))

    if sent != count or not 0 <= received <= sent:
        return None

    matches = re.findall(
        r"icmp_seq=(\d+)[^\r\n]*?ttl=\d+"
        r"[^\r\n]*?time([=<])(\d+(?:\.\d+)?)\s*ms",
        output,
        re.IGNORECASE
    )

    samples = []
    sequences = set()

    for sequence, operator, value in matches:
        if sequence in sequences:
            continue

        sequences.add(sequence)
        latency = float(value)

        if operator == "<":
            latency /= 2

        samples.append(latency)

    if len(samples) != received:
        return None

    lost = sent - received

    jitter = None

    if len(samples) > 1:
        differences = [
            abs(samples[i] - samples[i - 1])
            for i in range(1, len(samples))
        ]

        jitter = round(statistics.mean(differences), 2)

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


def measure_linux_latency(target="1.1.1.1", count=5):
    if type(count) is not int or not 1 <= count <= 20:
        return None

    deadline = count + 2

    try:
        result = subprocess.run(
            [
                "ping",
                "-4",
                "-n",
                "-c", str(count),
                "-W", "1",
                "-w", str(deadline),
                "--",
                target
            ],
            capture_output=True,
            text=True,
            timeout=deadline + 3,
            env={**os.environ, "LC_ALL": "C"}
        )

        if result.returncode not in (0, 1):
            return None

        return parse_linux_ping(
            result.stdout,
            target,
            count
        )

    except (OSError, subprocess.SubprocessError):
        return None
