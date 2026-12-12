# Security and privacy

Faultline runs local diagnostics and writes local investigation reports. It is not a security scanner, anonymity tool or encrypted evidence store. Only use it on networks you own or are authorised to test.

## Reporting a vulnerability

If private vulnerability reporting is available on the project's GitHub repository, use that channel. Do not disclose exploit details, real network data or credentials in a public issue. If private reporting is unavailable, open a minimal issue requesting a private reporting channel, without sensitive details.

Include the affected version, OS, reproduction steps using synthetic data, expected impact and any proposed mitigation. Do not test against third-party systems without permission.

## Handling investigation reports

- Ordinary reports can include identifying network details. Private exports remove selected identifiers, but are not anonymous.
- Terminal output is not privacy-filtered. Reports are stored unencrypted and should remain in a directory controlled by your account.
- Treat imported reports as untrusted; structural validation does not prove authenticity.
- Do not upload reports publicly without reviewing the complete contents.

See [validation, privacy and limitations](docs/VALIDATION.md) for the current threat model, implementation safeguards and known limitations. The project has not undergone an independent security audit.
