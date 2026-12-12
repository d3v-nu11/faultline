# Contributing to Faultline

Faultline is an evidence-based, IPv4-focused network diagnostic utility. Contributions that improve diagnostic accuracy, portability, accessibility or reproducible testing are welcome.

## Development

Use Python 3.12 or newer in a virtual environment. From a source checkout, run:

```sh
python -m unittest discover -s tests -v
python -m faultline --help
```

The implementation lives in `faultline/`; root-level modules are compatibility aliases. Add regression tests for changes and keep platform-dependent tests isolated or mocked. Tests must not depend on the contributor's live network, require elevated privileges or modify network settings. For manual checks, use only authorised networks.

## Reporting a bug

Include the Faultline version, OS and environment (e.g. Windows, WSL or native Linux), Python version, command, expected behaviour and an anonymised description of the observed behaviour. Use synthetic examples wherever possible. Do not post full investigation reports, raw terminal output, hostnames, credentials, personal paths or private network topology. Privacy-filtered exports still retain metadata.

## Submitting changes

Keep changes focused, explain the reasoning, add tests and update documentation if behaviour changes. Preserve the distinction between positive, negative and unavailable evidence; never fabricate a measurement. Contributions must be material you have the right to distribute under the repository's MIT licence. See [security reporting](SECURITY.md) for sensitive issues.
