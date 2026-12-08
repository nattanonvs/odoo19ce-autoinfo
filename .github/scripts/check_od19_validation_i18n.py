#!/usr/bin/env python3
"""OD19 Validation & i18n Guard (Phase P7).

Blocks the language / validation regressions defined by
``docs/od19_language_standard_20261202.md`` (rules T1-T3, fix list P0/P2)
and ``docs/od19_validation_feedback_standard_20261202.md`` (P6/P7).

Rules
-----
R1  Bilingual inline label : a translatable attribute (string/name/help) that
                             mixes Thai and English inline in one literal       [error]
R2  Hardcoded Thai label   : Thai text inside ``string=`` / ``name=`` / ``help=`` [warn]
R3  Thai msgid             : Thai inside ``_()`` / ``_t()`` / ``_lt()`` literals  [error]
R4  Raw Thai error         : Thai in ``raise UserError(...)`` / ``ValidationError(...)``
                             that is not wrapped in ``_()``                       [error]

R1/R3/R4 fail the build (exit 1). R2 is advisory (see ``WARNING_RULES``).

Existing technical debt must not block a change: in CI only the **added lines**
of the diff are checked (``--base``). Use ``--all`` for a manual full audit.

Usage
-----
    # CI (pull request / push): check only lines added by the diff
    python .github/scripts/check_od19_validation_i18n.py --base origin/19.0

    # Manual full audit of the whole tree (report is still non-zero on hits)
    python .github/scripts/check_od19_validation_i18n.py --all

Exit code: ``0`` = clean, ``1`` = violations found, ``2`` = usage error.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

THAI = re.compile(r"[\u0e00-\u0e7f]")
BILINGUAL = re.compile(r"\s/\s")

# A single string literal, then any number of adjacent literals (implicit
# concatenation, possibly across lines). Matching the whole sequence lets the
# guard see multi-line ``_(...)`` calls and ``string=`` values that split a
# message over several string literals — a blind spot of line-by-line scanning.
_LITERAL = r'"(?:[^"\\]|\\.)*"'
_LITERAL_SEQ = rf"{_LITERAL}(?:\s*{_LITERAL})*"

ATTR = re.compile(
    rf"""\b(string|name|help)\s*=\s*({_LITERAL_SEQ})""", re.S
)
TRANSLATE_CALL = re.compile(
    rf"""(?<![A-Za-z0-9_])_(?:t|lt)?\(\s*({_LITERAL_SEQ})""", re.S
)
RAISE_CALL = re.compile(
    rf"""raise\s+(?:UserError|ValidationError)\s*\(\s*(?:_\(\s*)?({_LITERAL_SEQ})""",
    re.S,
)

_ONE_LITERAL = re.compile(r'"((?:[^"\\]|\\.)*)"', re.S)

SCANNED_SUFFIXES = (".py", ".xml", ".js")
DEFAULT_ROOTS = ("custom_addons",)
ALLOWLIST_MARKER = "od19-i18n-allow"

# R2 (Thai ``string=`` labels) is repo-wide legacy debt: only ~18% of the 132
# modules ship an ``i18n/th.po`` yet, and the P6/P7 DoD targets *validation
# messages* (R3/R4) plus bilingual inline labels (R1, Language Standard §8.2).
# R2 is therefore reported as an advisory warning and never fails the build.
WARNING_RULES = frozenset({"R2"})

RULE_LABEL = {
    "R1": "bilingual inline label (must be EN msgid + th.po)",
    "R2": "hardcoded Thai label (must be EN msgid + th.po)",
    "R3": "Thai msgid (msgid must be English)",
    "R4": "raw Thai error message (wrap in _() with an EN msgid)",
}


def load_allowlist(path: Path) -> list[re.Pattern]:
    patterns: list[re.Pattern] = []
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line and not line.startswith("#"):
                patterns.append(re.compile(line))
    return patterns


def is_allowlisted(text: str, allow: list[re.Pattern]) -> bool:
    if ALLOWLIST_MARKER in text:
        return True
    return any(p.search(text) for p in allow)


def _join_literals(raw: str) -> str:
    """Join implicitly-concatenated string literals into one value."""
    return "".join(m.group(1) for m in _ONE_LITERAL.finditer(raw))


def scan_source_findings(text: str) -> list[tuple[str, int, str]]:
    """Return ``(rule, lineno, detail)`` findings for a whole source file.

    The file is scanned as one block (not line by line) so that messages split
    over several implicitly-concatenated string literals — e.g. a multi-line
    ``_(...)`` call — are matched as a single unit.
    """
    findings: list[tuple[str, int, str]] = []

    def lineno_at(offset: int) -> int:
        return text.count("\n", 0, offset) + 1

    for match in ATTR.finditer(text):
        value = _join_literals(match.group(2))
        rule = None
        if BILINGUAL.search(value):
            rule = "R1"
        elif THAI.search(value):
            rule = "R2"
        if rule:
            findings.append((rule, lineno_at(match.start()), f'string="{value}"'))

    for match in TRANSLATE_CALL.finditer(text):
        literal = _join_literals(match.group(1))
        if THAI.search(literal):
            findings.append(("R3", lineno_at(match.start()), literal))

    for match in RAISE_CALL.finditer(text):
        literal = _join_literals(match.group(1))
        # _("...") literals are handled by R3, so skip them here.
        if THAI.search(literal) and not TRANSLATE_CALL.search(match.group(0)):
            findings.append(("R4", lineno_at(match.start()), literal))

    return findings


def _line_text(lines: list[str], lineno: int) -> str:
    return lines[lineno - 1] if 1 <= lineno <= len(lines) else ""


def scan_source(
    path: str,
    text: str,
    allow: list[re.Pattern],
    out: list[tuple[str, str]],
    only_lines: set[int] | None = None,
) -> None:
    """Scan ``text`` and append findings to ``out``.

    ``only_lines`` restricts reporting to specific 1-based line numbers (used
    by the CI diff mode to check only added lines).
    """
    lines = text.splitlines()
    for rule, lineno, detail in scan_source_findings(text):
        if only_lines is not None and lineno not in only_lines:
            continue
        if is_allowlisted(_line_text(lines, lineno), allow):
            continue
        out.append((rule, f"{path}:{lineno}: [{rule}] {RULE_LABEL[rule]}\n    {detail}"))


def iter_files(roots: list[str]) -> list[Path]:
    files: list[Path] = []
    for root in roots:
        base = Path(root)
        if base.is_file():
            files.append(base)
        elif base.is_dir():
            for suffix in SCANNED_SUFFIXES:
                files.extend(sorted(base.rglob(f"*{suffix}")))
    return files


def added_lines_from_git(base: str, head: str, roots: list[str]) -> list[tuple[str, int, str]]:
    """Return ``(path, lineno, text)`` for every line added by the diff."""
    cmd = ["git", "diff", "--unified=0", "--no-color", f"{base}...{head}"]
    if roots:
        cmd += ["--", *[f"{r}/**" for r in roots]]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise SystemExit(f"git diff failed ({proc.returncode}): {proc.stderr.strip()}")

    added: list[tuple[str, int, str]] = []
    path = None
    lineno = 0
    for line in proc.stdout.splitlines():
        if line.startswith("+++ b/"):
            path = line[len("+++ b/"):]
            continue
        if line.startswith("@@"):
            match = re.search(r"\+(\d+)", line)
            lineno = int(match.group(1)) if match else 0
            continue
        if path is None or not line.startswith("+"):
            continue
        text = line[1:]
        added.append((path, lineno, text))
        lineno += 1
    return added


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="git ref to diff against (CI mode)")
    parser.add_argument("--head", default="HEAD", help="git ref to diff to (default HEAD)")
    parser.add_argument("--all", action="store_true", help="scan the whole tree")
    parser.add_argument("--root", action="append", default=None, help="root(s) to scan with --all")
    parser.add_argument(
        "--allowlist",
        default=".github/validation_i18n_allowlist.txt",
        help="optional regex allowlist file",
    )
    args = parser.parse_args(argv)

    if not args.base and not args.all:
        parser.error("provide --base <ref> (CI) or --all (full audit)")

    allow = load_allowlist(Path(args.allowlist))
    findings: list[tuple[str, str]] = []

    if args.all:
        roots = args.root or list(DEFAULT_ROOTS)
        for path in iter_files(roots):
            if path.suffix not in SCANNED_SUFFIXES:
                continue
            scan_source(
                str(path),
                path.read_text(encoding="utf-8", errors="replace"),
                allow,
                findings,
            )
        heading = "full-tree audit"
    else:
        roots = args.root or []
        added_by_path: dict[str, set[int]] = {}
        for path, lineno, _text in added_lines_from_git(args.base, args.head, roots):
            if not path.endswith(SCANNED_SUFFIXES):
                continue
            added_by_path.setdefault(path, set()).add(lineno)
        for path, linenos in added_by_path.items():
            file = Path(path)
            if not file.is_file():
                continue
            scan_source(
                path,
                file.read_text(encoding="utf-8", errors="replace"),
                allow,
                findings,
                only_lines=linenos,
            )
        heading = f"added lines only (base {args.base})"

    errors = [msg for rule, msg in findings if rule not in WARNING_RULES]
    warnings = [msg for rule, msg in findings if rule in WARNING_RULES]

    if warnings:
        print(f"OD19 guard warnings — {len(warnings)} advisory finding(s), scope: {heading}\n")
        for item in warnings:
            print(item)
        print(
            "\n(Advisory only: Thai labels are legacy debt, tracked by the Language "
            "Standard migration; they do not fail the build.)\n"
        )

    if errors:
        print(f"OD19 Validation/i18n guard failed — {len(errors)} error(s), scope: {heading}\n")
        for item in errors:
            print(item)
        print(
            "\nFix: use an English msgid and add the Thai translation to i18n/th.po "
            "(see docs/od19_language_standard_20261202.md). "
            f"Add '{ALLOWLIST_MARKER}' to intentionally allow a line."
        )
        return 1

    print(f"OD19 Validation/i18n guard passed — scope: {heading}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
