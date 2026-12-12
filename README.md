# Faultline

**Evidence-based network diagnostics for Windows and Linux.**

Faultline is a Python command-line utility that collects network configuration, tests connectivity, measures ICMP latency and loss, traces routes, and combines the results into a qualified diagnostic assessment. It is intended for troubleshooting networks you own or are authorised to test.

## At a glance

| | |
| --- | --- |
| Release | **1.0.0** (public release candidate; not yet published) |
| Runtime | Python 3.12+; no third-party Python runtime dependencies |
| Licence | MIT |
| Validated environments | Windows 11 and Ubuntu 24.04 under WSL 2 (v0.8/v0.9 live validation) |
| Native Linux | Provisional; hardware validation pending |
| Automated tests | 235 discovered; final hosted CI matrix pending |

Faultline is designed to distinguish an observed network problem from unavailable or ambiguous evidence. It does not make changes to your network or automatically repair faults. Its classifications are rule-based assessments, not proof of root cause.

## Features

- IPv4 adapter discovery, subnet calculations, gateway and DHCP information where available.
- Gateway ICMP, external TCP and DNS checks, plus three public ICMP measurement targets.
- Route tracing with unprivileged UDP fallback on Linux when ICMP permissions are denied.
- Evidence-based classifications, confidence descriptions and alternative explanations.
- JSON, text and standalone HTML reports; investigation history and comparisons.
- Optional privacy filtering for saved reports. This is not anonymity or a security guarantee.

## Quick start

Python 3.12 or newer is the intended runtime. No third-party Python packages are needed. From the extracted source directory:

```sh
python main.py --help
python main.py --quick
python main.py --full
```

On Linux, use `python3` if `python` is unavailable. On Ubuntu, install the required OS tools if missing:

```sh
sudo apt update
sudo apt install python3 iproute2 iputils-ping traceroute
```

NetworkManager and systemd-resolved are optional discovery sources on Linux. Do not install or enable a different network manager solely for Faultline. Normal diagnostic execution does not require root. Windows uses built-in PowerShell networking commands, ping and tracert.

### Install as a terminal command

From the source checkout, with your Python virtual environment activated:

```sh
python -m pip install .
faultline --version
faultline --quick
```

Alternatively, run `python -m faultline --quick`. The distribution metadata name is `faultline-diagnostics`; the installed command is `faultline`. Install from this checkout (not a similarly named online package). The build may download setuptools, but there are no third-party Python runtime dependencies. No PyPI publication or package-name reservation is implied.

To build an installable wheel:

```sh
python -m pip wheel --no-deps . -w dist
```

The wheel contains the `faultline` package only, not local reports, tests or legacy root-level compatibility modules. Installed and portable builds default to `~/.faultline/reports/`; the source checkout retains its existing `reports/` directory. Set `FAULTLINE_REPORT_DIR` to share history explicitly. Do not commit `build/`, `dist/` or `*.egg-info/` build artifacts.

### Portable distribution

Build a single Python application archive from the source:

```sh
python tools/build_portable.py dist/faultline.pyz
python dist/faultline.pyz --version
python dist/faultline.pyz --quick
```

The `.pyz` can be copied to another computer with Python and the appropriate OS utilities. It is not a native executable, wheel, or PyPI package. The builder refuses to overwrite an existing archive; remove an obsolete archive yourself or specify a new output name. Source installations continue to use `reports/` next to the source; installed and portable builds use `~/.faultline/reports/` by default. Set `FAULTLINE_REPORT_DIR` to an explicit path to share or redirect history.

## Commands

| Command (after `python main.py`) | Purpose |
| --- | --- |
| `--quick` | Gateway, TCP and DNS checks |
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

`--export` accepts `json`, `text`, `html`, or `all`; JSON is always saved when exporting. `--private` requires saving/exporting. History operations are local and do not run diagnostic probes. A successful process exit means the command completed, not that the network is healthy.

## Examples and technical documentation

- [Synthetic HTML report](examples/example-private.html) (download/open locally to see the report styling).
- [Synthetic JSON report](examples/example-private.json).
- [Architecture and evidence model](docs/ARCHITECTURE.md).
- [Testing, privacy and limitations](docs/VALIDATION.md).
- [Changelog](docs/CHANGELOG.md).
- [Contributing](CONTRIBUTING.md) and [security reporting](SECURITY.md).

The example is generated from invented measurements, not a real user's network.

## Privacy and scope

Private export reduces identifying information in saved reports, but terminal output is not redacted and local reports are not encrypted. Review all outputs before sharing. Diagnostic probes go to the fixed public targets documented in [validation and limitations](docs/VALIDATION.md). Use Faultline only on networks you own or are authorised to test.

## Development

```sh
python -m unittest discover -s tests -v
```

Tests exercise parsers, mocked diagnostic logic, reporting, privacy, history and portable distribution. The repository includes a GitHub Actions workflow for Windows and Ubuntu, including source tests, portable build checks and installation smoke tests. The implementation is in `faultline/`; root modules are compatibility aliases. Update `faultline/cli.py` when changing the version. CI does not prove live-network functionality or native hardware compatibility.

## Licence

Faultline is licensed under the [MIT License](LICENSE). Copyright (c) 2026 d3v-nu11.
