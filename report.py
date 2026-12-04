"""Turn commitwarden --json output into GitHub annotations, a job summary and outputs.

Usage: report.py FINDINGS_JSON EXIT_CODE FAIL_ON_FINDINGS
Exits with commitwarden's exit code (0 clean, 1 findings, 2 error), or 0 for findings
when FAIL_ON_FINDINGS is "false". Only redacted values ever reach the log.
"""
from __future__ import annotations

import json
import os
import sys


def _escape_data(s: str) -> str:
    return s.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _escape_prop(s: str) -> str:
    return _escape_data(s).replace(":", "%3A").replace(",", "%2C")


def annotation(f: dict) -> str:
    where = f" (commit {f['commit'][:10]})" if f.get("commit") else ""
    msg = (f"{f['rule']}: {f['secret']}  [{f['fingerprint']}]{where}. Rotate this secret, "
           "then remove it, or suppress a false positive with `commitwarden:allow`.")
    return (f"::error file={_escape_prop(f['path'])},line={int(f['line'])},"
            f"title={_escape_prop('commitwarden: ' + f['rule'])}::{_escape_data(msg)}")


def _md(s: str) -> str:
    return s.replace("|", "\\|").replace("`", "'")


def summary(findings: list[dict]) -> str:
    if not findings:
        return "### commitwarden: clean\n\nNo secrets found.\n"
    has_commit = any(f.get("commit") for f in findings)
    head = "| File | Line | Rule | Secret (redacted) | Fingerprint |" + (" Commit |" if has_commit else "")
    sep = "|---|---|---|---|---|" + ("---|" if has_commit else "")
    rows = []
    for f in findings:
        row = (f"| `{_md(f['path'])}` | {int(f['line'])} | `{_md(f['rule'])}` | `{_md(f['secret'])}` "
               f"| `{_md(f['fingerprint'])}` |")
        if has_commit:
            row += f" `{_md(f.get('commit', '')[:10])}` |"
        rows.append(row)
    n = len(findings)
    return (f"### commitwarden: {n} secret{'s' if n != 1 else ''} found\n\n{head}\n{sep}\n"
            + "\n".join(rows)
            + "\n\nTreat each one as leaked: rotate it, then remove it from the code. "
            "See the [README](https://github.com/rrezartprebreza/commitwarden#suppressing-false-positives) "
            "to suppress false positives.\n")


def _append(env_var: str, text: str) -> None:
    path = os.environ.get(env_var)
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(text)


def main(argv: list[str]) -> int:
    out_path, code_s, fail_s = argv[1], argv[2], argv[3]
    code = int(code_s)
    if code not in (0, 1):
        print("::error title=commitwarden::The scan could not run (exit code "
              f"{code}); see the error above.")
        return 2
    try:
        with open(out_path, encoding="utf-8") as fh:
            findings = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"::error title=commitwarden::Could not read the scan results: {exc}")
        return 2

    for f in findings:
        print(annotation(f))
    _append("GITHUB_STEP_SUMMARY", summary(findings))
    _append("GITHUB_OUTPUT", f"findings={len(findings)}\n")
    print(f"commitwarden: {len(findings)} secret(s) found." if findings else "commitwarden: clean.")

    if findings and fail_s.strip().lower() != "false":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
