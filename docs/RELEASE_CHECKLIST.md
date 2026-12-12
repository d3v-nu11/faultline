# Release checklist

Complete these checks before publishing v1.0.0. A local tag does not publish a release.

## Local validation

- Run `python -m unittest discover -s tests -v` on Windows and Ubuntu WSL. Record actual results and skipped tests, rather than counting skipped tests as passes.
- Run a full diagnostic on an authorised network in both environments. Native Linux hardware validation remains deferred; label support accordingly.
- Save and inspect a private investigation in all three formats. Check history, show and comparison. Privacy mode does not anonymise or encrypt data.
- Rebuild the portable archive using a fresh destination and run `--version` and `--help`.
- Reinstall from the current checkout using `python -m pip install .` and test `faultline --version` outside the checkout.
- Confirm the package metadata, CLI version, changelog and Git tag agree when releasing.

## Repository hygiene

Review `git status --short`, `git diff --stat`, `git diff`, and `git ls-files` before staging. Never include actual investigation reports, virtual environments, personal configuration, credentials, or build outputs. Ensure `.gitignore` covers `reports/`, `.venv/`, `__pycache__/`, `*.pyc`, `.env`, `.env.*`, `build/`, `dist/`, `*.egg-info/`, and `*.pyz`. Only synthetic example reports are intended for public sharing. Review Git history as well as the current tree for accidentally committed private content. Ignoring a file does not remove it from history.

## Before public release

- Choose a software licence and confirm the right to distribute all included material; add the licence text and package metadata as appropriate.
- Verify repository visibility and intended author attribution.
- Run the hosted GitHub Actions matrix and record its actual results.
- Review README claims against verified capabilities. Do not claim native Linux support is fully tested until it is.
- Publish source, wheel or portable artifact only after confirming that it contains no real investigations or local configuration. No PyPI publication is required.

## Public snapshot procedure

- Commit the reviewed release candidate in the private development repository.
- Export the committed tree using `git archive`, not a copy of the working directory. The archive excludes Git history and untracked files.
- Extract into a new, empty directory. Verify the actual exported files and scan their contents again for sensitive data before creating any public repository.
- Initialise a separate Git repository in the clean directory. Keep the original repository, tags and history private; do not attach its remote to the public repository.
- Create the GitHub repository with private visibility initially. Verify the intended public author name and email, then push only the new snapshot repository.
- Run the hosted CI workflow, review its logs for sensitive information and confirm all expected jobs succeed before switching visibility and tagging the public release.
- Build the wheel and portable archive from the final release source and verify their contents and version. Publish only reviewed artifacts.
