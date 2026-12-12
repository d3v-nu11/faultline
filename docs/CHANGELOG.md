# Changelog

## v1.0.0 — public release candidate

- Adopt the MIT licence and include it in wheel and portable distributions.
- Replace known personal test identifiers with synthetic fixture values.
- Add contribution and security-reporting guidance and update public-facing documentation.
- Synchronise the CLI and dynamically derived package version to 1.0.0.
- No new diagnostic capabilities are claimed for this release; hosted CI and native Linux hardware validation remain pending.

## v0.9.0

- Add source and portable-archive installation instructions, command reference, architecture and validation notes.
- Add Windows/Ubuntu GitHub Actions test matrix (Python 3.12–3.14).
- Add standard-library portable `.pyz` build tool with explicit source allowlist.
- Add `FAULTLINE_REPORT_DIR` override shared by report writers and history readers.
- Preserve source report directory; portable archive defaults to the user's home directory.
- Add five regression tests for portable packaging and report storage.
- Include a synthetic privacy-filtered investigation example.

- Add installable Python package and command-line entry point.
- Publish completed reports without overwriting existing reports; clean up temporary files on handled write failures.
- Bound JSON input and reject malformed record structures, duplicate keys, non-finite numbers and unsafe control characters.
- Add regression tests for failure handling and legacy report compatibility.

- Escape unsafe terminal text in history, comparison, report paths and report error messages.
- Reject non-regular report files before reading; add a restrictive HTML content security policy and referrer policy.
- Add security and private-export regression checks; document the remaining trust and filesystem limitations.

- Validate Windows ping sent/received/lost totals against parsed reply samples; report inconsistent output as unavailable.
- Distinguish unrecognisable gateway ping output from completed tests with no echo replies.
- Reject ambiguous Windows gateways and non-IPv4 performance/route targets; escape DHCP discovery errors.
- Add diagnostic quality regression tests and a pre-publication checklist.

## v0.8.0

- Linux networking backends and WSL detection; virtual adapter identification.
- Linux parallel performance testing and permission-aware UDP route fallback.
- System-wide DNS reporting, unavailable evidence handling, comparison context warnings.
- 187 passing tests on Windows and WSL; native Linux hardware validation deferred.
