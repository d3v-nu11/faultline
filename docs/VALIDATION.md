# Validation, privacy and limitations

## Reproduce local checks

1. Run `python -m unittest discover -s tests -q` (use `python3` if needed).
2. Run `python main.py --version` and `python main.py --help`.
3. Run `python main.py --full` on a network you are authorised to test.
4. Save a private investigation and verify its JSON, text and HTML contents locally.
5. Check `--history`, `--show` and `--compare` against saved IDs.
6. Build the portable application and run `--version`, `--help` and `--history`.
7. Install the package with `python -m pip install .` inside a virtual environment and run `faultline --version`, `python -m faultline --help` and `faultline --history` from outside the checkout.

The source baseline v0.8.0 passed 187 automated tests on Windows 11 and Ubuntu WSL, and live runs demonstrated the core workflow, exports and comparison. The v0.9 development updates add portable distribution, report-directory and package-layout tests. The wheel has been built and installed in an isolated Linux virtual environment and on Windows; the installed command has passed live Windows quick diagnostics. At that stage, native Ubuntu hardware validation and hosted CI results were still outstanding.

### v0.9.0 validation to date

- Windows 11: 235 tests discovered, 233 passed and two skipped; full live diagnostics completed.
- Reconstructed development source on Linux (Python 3.13): 235 tests passed.
- Earlier v0.9 updates demonstrated Windows portable archive execution, wheel installation, private report exports and history.
- Final v0.9.0 regression: Windows 233 passed, two skipped; Ubuntu WSL 235 passed. The Windows 0.9.0 wheel installed and reported the expected version. Hosted CI and native Linux hardware validation were still outstanding at that stage.

### v1.0.0 public release — 12 December 2026

- Known personal test identifiers were replaced with synthetic fixture values. Windows regression after this change: 233 passed, two skipped.
- The MIT licence was added to the source and distribution builders.
- Final local v1.0.0 Windows regression: 235 discovered, 233 passed, two skipped, zero failures. The CLI reported version 1.0.0.
- The clean public repository's initial release commit (`a4e9611`) completed all six hosted GitHub Actions jobs successfully (Windows and Ubuntu, each with Python 3.12, 3.13 and 3.14). The workflow includes source tests, portable-build checks and installed-command smoke tests. See [CI results](https://github.com/d3v-nu11/faultline/actions).
- The published portable archive ran successfully on Windows and reported v1.0.0. The downloaded wheel and portable archive both matched their original SHA-256 checksums. Checksums establish integrity against the published list, not independent publisher authenticity. The release assets are not signed or accompanied by build attestations.
- Native Linux live hardware validation remains outstanding. Hosted Linux CI is not a substitute for live-network testing on native hardware.
- The project has not undergone an independent security audit.

## Privacy and network behaviour

Faultline performs active, low-volume diagnostic probes. The fixed public measurement targets are Cloudflare (1.1.1.1), Google (8.8.8.8) and Quad9 (9.9.9.9); the TCP test connects to 1.1.1.1:443, DNS resolves example.com through the system resolver, and route tracing targets 1.1.1.1. Source-address discovery also uses a UDP socket directed to 1.1.1.1:80; this does not send an application payload. The selected local gateway may receive ICMP probes. Network providers and destinations can observe these probes. Faultline does not intentionally send investigation reports to a remote service.

Private export removes many device and network identifiers using an allowlist, but retains metadata such as investigation ID, time, tool version, OS/environment, selected diagnostic flags and measurements. Terminal output is not redacted. Review every report before sharing. Ordinary exports may contain hostnames, IP addresses, route addresses and configuration details. Keep `reports/`, `~/.faultline/reports/` and any custom report directory out of public repositories. Files are stored locally without application-level encryption.

Use the optional `FAULTLINE_REPORT_DIR` environment variable to choose a directory you control. It is read for both saves and history operations. Example in PowerShell:

```powershell
$env:FAULTLINE_REPORT_DIR = "$HOME\faultline-reports"
python main.py --history
Remove-Item Env:FAULTLINE_REPORT_DIR
```

Example on Linux:

```sh
export FAULTLINE_REPORT_DIR="$HOME/faultline-reports"
python3 main.py --history
unset FAULTLINE_REPORT_DIR
```

## Report security checks

- Report loading rejects non-regular files, including symbolic links and named pipes. This is a pre-read check, not a race-proof filesystem sandbox; use a report directory controlled by your account.
- History and comparison output escapes terminal control characters, hidden Unicode formatting and embedded line breaks in single-line fields. The full report display retains multiline text and is not a guarantee against misleading report content.
- HTML exports escape interpolated values and include a restrictive content security policy that disables scripts, external resource loads and form submissions in browsers that enforce the policy. Inline CSS is permitted for the standalone report layout.
- Additional regression tests exercise these protections and the private-export allowlist with unknown nested fields and mismatched target addresses. Privacy mode retains generated metadata and selected measurements; it is not anonymisation, encryption or proof of authenticity. Never assume a report from someone else is genuine merely because it passes validation.
- Symbolic-link and FIFO tests are conditional on host support; Windows may skip them. No elevated privileges are required to run Faultline itself.

## Known limitations

- Native Linux hardware has not yet been validated; NetworkManager DHCP discovery does not cover all Linux network managers. Lease timestamps may be unavailable.
- IPv4-focused connectivity and route tests do not establish IPv6 health. Complex routes, VPNs, policy routing and multiple gateways may yield incomplete evidence.
- Windows ping parsing assumes English output. Performance measurements require consistent sent, received and lost totals and matching echo reply samples; inconsistent or unrecognisable output is unavailable, not assumed packet loss. Multiple distinct default gateways are treated as ambiguous. Some Linux command variants may differ from the tested iproute2/iputils/traceroute implementations.
- ICMP filtering, firewalls, routing asymmetry and rate limiting can affect observations. Silent intermediate hops alone are not proof of packet loss.
- Few samples cannot characterise long-term connection quality. Concurrent Linux probes and sequential Windows probes are not directly controlled equivalents.
- Report privacy checks are not a comprehensive security audit. JSON loading rejects oversized (over 4 MiB), deeply nested, malformed, duplicate-key and non-finite-number records, as well as certain control characters and invalid section types. This is not full semantic schema validation; treat imported reports as untrusted data.
- Reports are written to a temporary file and published using a same-directory hard link only after the file is flushed. Existing reports are not overwritten. The report directory must support hard links (e.g. NTFS or ext4); unsupported filesystems fail rather than fall back to a non-atomic write. An abrupt process termination can leave a temporary file; multiple export formats are not a single transaction, and power-loss durability is not guaranteed. Use a report directory you control.
- No automatic network repair is performed. A diagnostic classification is not proof of root cause.
