# Faultline

**Evidence-based network diagnostics for Windows and Linux.**

[![Faultline CI](https://github.com/d3v-nu11/faultline/actions/workflows/faultline-ci.yml/badge.svg?branch=main)](https://github.com/d3v-nu11/faultline/actions/workflows/faultline-ci.yml)

[Download v1.0.0](https://github.com/d3v-nu11/faultline/releases/tag/v1.0.0) · [Documentation](#documentation-and-examples) · [Security policy](SECURITY.md) · [MIT licence](LICENSE)

Faultline is an open-source Python command-line utility for troubleshooting network connectivity and configuration. It combines adapter discovery, connectivity checks, performance measurements and route tracing into a qualified diagnostic assessment, with optional local investigation reports.

Instead of treating every failed probe as a network fault, Faultline distinguishes observed failures from unavailable or ambiguous evidence. For example, a gateway that does not reply to ICMP while external connectivity works may be filtering or rate-limiting ICMP, rather than being offline.

Faultline is read-only with respect to network configuration: it does not automatically repair faults or change network settings. It performs active network probes and can write local reports. Use it only on networks you own or are authorised to test.

## At a glance

| | |
| --- | --- |
| Release | [v1.0.0 — published 12 December 2026](https://github.com/d3v-nu11/faultline/releases/tag/v1.0.0) |
| Python | 3.12 or newer; 3.12, 3.13 and 3.14 tested in CI |
| Runtime dependencies | No third-party Python packages; operating system utilities required |
| Licence | MIT |
| Live validation | Windows 11 and Ubuntu 24.04 under WSL 2, during v0.8/v0.9 development |
| Native Linux | Provisional; live hardware validation outstanding |
| Automated tests | 235 discovered; platform-specific skips may apply |
| Release CI | All six Windows/Ubuntu test matrix jobs succeeded |
| Development | Educational cybersecurity portfolio project |

## Features

- IPv4 adapter discovery, subnet analysis, gateway, DHCP and DNS configuration where available.
- Gateway ICMP, external TCP and DNS resolution checks.
- Latency, jitter and packet loss measurements against three fixed public targets.
- Route tracing, including automatic unprivileged UDP fallback on Linux when ICMP permissions are denied.
- Rule-based fault classifications, supporting evidence, confidence descriptions and alternative explanations.
- Local JSON, plain-text and standalone HTML reports, investigation history and comparisons.
- Optional privacy filtering for saved reports.

Classifications are assessments, not proof of root cause. A successful diagnostic process exit does not establish that the network is healthy.

## Download and quick start

Install Python 3.12 or newer and ensure it is available in your terminal (or activate a virtual environment). On Linux, use `python3` where `python` is unavailable. See [system requirements](#system-requirements) for the OS tools used by Faultline.

### Option 1 — Portable Python archive

Download [faultline-1.0.0.pyz](https://github.com/d3v-nu11/faultline/releases/download/v1.0.0/faultline-1.0.0.pyz) from the official release. From the download directory:

```sh
python faultline-1.0.0.pyz --version
python faultline-1.0.0.pyz --quick
python faultline-1.0.0.pyz --full
```

The archive is not a standalone native executable; it requires Python and the relevant operating system utilities.

### Option 2 — Installable Python package

Download [faultline_diagnostics-1.0.0-py3-none-any.whl](https://github.com/d3v-nu11/faultline/releases/download/v1.0.0/faultline_diagnostics-1.0.0-py3-none-any.whl). With your preferred Python virtual environment activated, run from the download directory:

```sh
python -m pip install --no-deps faultline_diagnostics-1.0.0-py3-none-any.whl
faultline --version
faultline --quick
```

Alternatively, use `python -m faultline --quick`. The distribution name is `faultline-diagnostics`; the installed command is `faultline`. This project is not published to PyPI as part of this release. Do not install similarly named online packages assuming they are this project.

### Option 3 — Run from source

Clone the repository or download the source from the [v1.0.0 release](https://github.com/d3v-nu11/faultline/releases/tag/v1.0.0). From the extracted project directory:

```sh
python main.py --help
python main.py --quick
python main.py --full
```

To install from the source checkout in an activated virtual environment, use `python -m pip install .`. Building from source may download setuptools, which is a build dependency rather than a runtime dependency.

### Verify your download

The release includes [SHA256SUMS.txt](https://github.com/d3v-nu11/faultline/releases/download/v1.0.0/SHA256SUMS.txt). Download it alongside the chosen application file. Before running or installing the file, compare its SHA-256 hash with the corresponding entry in the checksum file.

Windows PowerShell (portable archive example):

```powershell
Get-FileHash .\faultline-1.0.0.pyz -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

Linux (when both application files and the checksum file are present):

```sh
sha256sum -c SHA256SUMS.txt
```

If you downloaded only the portable archive, use `sha256sum faultline-1.0.0.pyz` and compare the matching entry manually; the same method applies to the wheel. Do not use a file if its checksum differs. Checksums verify integrity against the published checksum list; they are not independent proof of publisher identity or security. The v1.0.0 assets are not cryptographically signed or accompanied by build attestations.

## System requirements

- Python 3.12 or newer.
- Windows: built-in PowerShell networking commands, `ping` and `tracert`.
- Linux: `ip` (iproute2), `ping` (iputils) and `traceroute`; NetworkManager and systemd-resolved are optional configuration sources.

On Ubuntu, install missing OS utilities if necessary:

```sh
sudo apt update
sudo apt install python3 iproute2 iputils-ping traceroute
```

Do not install or enable a different network manager solely for Faultline. Normal diagnostic execution does not require root or administrator privileges, although the availability of some probes and configuration data depends on the environment. Linux support is IPv4-focused and native hardware validation is outstanding. macOS is not a supported diagnostic platform.

## Commands

Use these options with `faultline`, `python main.py`, or `python faultline-1.0.0.pyz`.

| Option | Purpose |
| --- | --- |
| `--quick` | Gateway, external TCP and DNS checks |
| `--config` | Interfaces and network configuration |
| `--performance` | ICMP measurements against three targets |
| `--route` | Route trace to 1.1.1.1 |
| `--full` | Full diagnostic workflow (default) |
| `--full --save --export all --private` | Save privacy-filtered JSON, text and HTML |
| `--history` | List stored investigations |
| `--show ID` | View a stored investigation |
| `--compare OLD_ID NEW_ID` | Compare two investigations |
| `--no-color` | Disable coloured output |
| `--version` | Display version |
| `--help` | Display usage instructions |

`--export` accepts `json`, `text`, `html`, or `all`. JSON is always saved when exporting. `--private` requires saving or exporting. History, show and comparison operations read local reports without running diagnostic probes.

## Privacy and network behaviour

**Privacy mode is opt-in, applies only to saved reports and does not provide anonymity.** Terminal output is not redacted. Reports are stored locally without application-level encryption. Ordinary reports may contain hostnames, IP addresses, route addresses and configuration details. Review all output before sharing it.

Faultline performs active, low-volume network diagnostics. The following are the fixed external diagnostic destinations; the selected local gateway may also receive ICMP probes.

| Destination | Purpose |
| --- | --- |
| `1.1.1.1` (Cloudflare) | TCP port 443 connectivity check, ICMP measurements and route tracing; source-address discovery uses a UDP socket directed to port 80 |
| `8.8.8.8` (Google) | ICMP measurements |
| `9.9.9.9` (Quad9) | ICMP measurements |
| `example.com` | IPv4 DNS resolution through the system resolver |

The TCP check establishes a connection; it is not an HTTPS content request. Network providers, DNS infrastructure and diagnostic destinations can observe relevant traffic and infer information about your connection. Faultline does not intentionally upload investigation reports to a remote service.

A privacy-filtered report can be generated with:

```sh
faultline --full --save --export all --private
```

Private exports use an allowlist to remove selected identifying information, while retaining investigation IDs, timestamps, tool version, OS/environment, selected diagnostic outcomes and measurements. They are not guaranteed anonymous, tamper-proof or suitable for unrestricted publication.

### Report storage

| Execution method | Default report directory |
| --- | --- |
| Source checkout (`python main.py`) | `reports/` in the project directory |
| Installed package or portable archive | `~/.faultline/reports/` |

Set the `FAULTLINE_REPORT_DIR` environment variable to select a directory you control. It applies to report saving and history operations. Do not commit report directories to public repositories. The report-writing mechanism requires a filesystem supporting hard links, such as NTFS or ext4.

## Security and responsible use

Faultline is a troubleshooting utility, not a penetration testing framework, anonymity tool or encrypted evidence store. Its implementation includes report input size and structural checks, terminal text escaping in selected outputs, HTML escaping and a restrictive HTML content security policy, privacy allowlisting, and non-overwriting report publication. These safeguards have automated regression coverage but are not a security guarantee.

- The project has not undergone an independent security audit. Automated tests and security scanning cannot prove the absence of vulnerabilities.
- Treat investigation files from other people as untrusted data; valid structure does not prove authenticity. Use a report directory controlled by your account.
- Report suspected vulnerabilities through the process described in [SECURITY.md](SECURITY.md). Do not post sensitive details or real network data in public issues.

## Testing and compatibility

The initial v1.0.0 release commit completed all six [GitHub Actions CI jobs](https://github.com/d3v-nu11/faultline/actions) successfully:

| Python | Windows runner | Ubuntu runner |
| --- | --- | --- |
| 3.12 | Passed | Passed |
| 3.13 | Passed | Passed |
| 3.14 | Passed | Passed |

The test suite discovers 235 tests. Local v1.0.0 validation on Windows passed 233 tests with two platform-specific skips and no failures. Final v0.9.0 validation under Ubuntu WSL passed all 235 tests. The CI workflow runs unit tests, portable-build checks and package installation smoke tests. The released portable archive was downloaded and executed on Windows, and both released application assets matched their original SHA-256 checksums.

These checks do not establish compatibility with every network, Linux distribution or hardware configuration. Native Linux live diagnostics remain unverified.

### Known limitations

- IPv4-focused diagnostics do not establish IPv6 connectivity health.
- Linux DHCP discovery is incomplete across network managers; some resolver and lease information may be unavailable.
- Windows ping parsing assumes English-language output.
- VPNs, complex routes, multiple gateways, firewalls and ICMP filtering can produce ambiguous evidence. Silent intermediate hops are not necessarily packet loss.
- Short performance samples cannot establish long-term quality. Linux concurrent probes and Windows sequential probes are not directly controlled equivalents.
- Reports are unencrypted, privacy filtering is limited and multiple-format export is not a single atomic transaction.

See [validation, privacy and limitations](docs/VALIDATION.md) for the detailed evidence and threat model.

## Project background

Faultline is an educational cybersecurity portfolio project focused on practical network troubleshooting, reproducible testing and evidence-based diagnostic assessments. The source is available for inspection and reproduction. Contributions, reproducible bug reports and constructive feedback are welcome.

## Documentation and examples

- [Synthetic HTML report](examples/example-private.html) — download and open locally to view the report styling.
- [Synthetic JSON report](examples/example-private.json) and [plain-text report](examples/example-private.txt).
- [Architecture and evidence model](docs/ARCHITECTURE.md).
- [Testing, privacy and limitations](docs/VALIDATION.md).
- [Changelog](docs/CHANGELOG.md).
- [Contributing](CONTRIBUTING.md) and [security reporting](SECURITY.md).

Example reports are generated from invented measurements, not a real user's network.

## Development and building

From the source checkout:

```sh
python -m unittest discover -s tests -v
python -m pip wheel --no-deps . -w dist
python tools/build_portable.py dist/faultline.pyz
python dist/faultline.pyz --version
```

The portable builder refuses to overwrite an existing archive. Choose a fresh output filename or remove an obsolete archive before rebuilding. The wheel contains the `faultline` package, not local reports, tests or legacy root-level compatibility modules. The implementation resides in `faultline/`; root modules are compatibility aliases. Version metadata derives from `faultline/cli.py`. Do not commit build outputs, virtual environments, credentials or actual investigations.

## Licence

Faultline is licensed under the [MIT License](LICENSE). Copyright (c) 2026 d3v-nu11.
