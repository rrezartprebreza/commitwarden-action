<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/rrezartprebreza/commitwarden/main/docs/logo-dark.svg">
    <img src="https://raw.githubusercontent.com/rrezartprebreza/commitwarden/main/docs/logo-light.svg" alt="commitwarden" width="360">
  </picture>
</p>

# commitwarden secret scan

[![Marketplace](https://img.shields.io/badge/GitHub%20Marketplace-commitwarden%20secret%20scan-2ea043?logo=github)](https://github.com/marketplace/actions/commitwarden-secret-scan)
[![Release](https://img.shields.io/github/v/release/rrezartprebreza/commitwarden-action)](https://github.com/rrezartprebreza/commitwarden-action/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A GitHub Action that finds leaked API keys, tokens and passwords in your repository, and
fails the build before they spread. It runs [commitwarden](https://github.com/rrezartprebreza/commitwarden):
a small, dependency-free secret scanner that never prints a secret in full.

- **Annotates pull requests:** each finding shows up as an error on the exact line in the diff.
- **Writes a job summary** with a table of findings (redacted).
- **20 detection rules:** AWS, GitHub, GitLab, Slack, Stripe, Google, SendGrid, Twilio, npm,
  PyPI, OpenAI, Anthropic, JWTs, private keys, passwords in URLs, bearer tokens and generic
  `SECRET_KEY=…` assignments, with filtering for placeholders like `your_api_key_here`.
- **Scans history** too, including secrets that were committed and later deleted.

## Usage

```yaml
name: Secret scan
on: [push, pull_request]

permissions:
  contents: read

jobs:
  commitwarden:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: rrezartprebreza/commitwarden-action@v1
```

### Scan the full history

```yaml
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0            # history needs every commit
      - uses: rrezartprebreza/commitwarden-action@v1
        with:
          mode: history
```

### Adopting it in a repository that already has findings

Record today's findings as a baseline, commit it, and fail only on new secrets:

```bash
pipx install commitwarden
commitwarden --all --json > .commitwarden-baseline.json
```

```yaml
      - uses: rrezartprebreza/commitwarden-action@v1
        with:
          baseline: .commitwarden-baseline.json
```

Or report without failing while you clean up:

```yaml
      - uses: rrezartprebreza/commitwarden-action@v1
        with:
          fail-on-findings: false
```

## Inputs

| Input | Default | Description |
|---|---|---|
| `mode` | `all` | `all` scans every file in the checkout; `history` scans every commit (set `fetch-depth: 0`); `staged` scans the git index. |
| `baseline` | | Path to a baseline of accepted fingerprints (`commitwarden --json` output, or `{"fingerprints": [...]}`). |
| `no-entropy` | `false` | `true` keeps only exact provider formats and skips the entropy-based rules. |
| `max-commits` | | With `mode: history`, only the newest N commits. |
| `fail-on-findings` | `true` | `false` reports findings without failing the job. |
| `version` | `0.1.1` | commitwarden version from PyPI, or `latest`. |
| `python-version` | `3.12` | Python used to run commitwarden. |
| `working-directory` | `.` | The git repository to scan. |

## Outputs

| Output | Description |
|---|---|
| `findings` | Number of secrets found, after the baseline. |

```yaml
      - uses: rrezartprebreza/commitwarden-action@v1
        id: secrets
        with:
          fail-on-findings: false
      - if: steps.secrets.outputs.findings != '0'
        run: echo "Found ${{ steps.secrets.outputs.findings }} secret(s)"
```

## Result

| Exit | Meaning |
|---|---|
| Success | No secrets found (or `fail-on-findings: false`). |
| Failure | Secrets found, or the scan could not run (for example a missing baseline file). |

A broken setup never passes silently as a clean scan.

## Suppressing false positives

The action reads the same configuration as the CLI:

- `# commitwarden:allow` at the end of a line,
- path patterns in `.commitwardenignore` (gitignore syntax),
- a baseline file.

See the [commitwarden README](https://github.com/rrezartprebreza/commitwarden#suppressing-false-positives).

## Privacy

The action installs commitwarden from PyPI. The scan itself makes no network calls and
sends nothing anywhere; findings appear only in your workflow's log, annotations and
summary, with secrets redacted.

## License

[MIT](LICENSE)
