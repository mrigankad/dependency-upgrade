#!/usr/bin/env python3
"""Validate an upgrade plan JSON, or classify a raw npm outdated JSON file.

Usage:
    python -I check_upgrade_plan.py plan.json       validate an upgrade plan
    python -I check_upgrade_plan.py outdated.json   output of: npm outdated --json

The shape decides the mode. A plan has an "upgrades" list. A raw npm outdated file
maps each package name to an object with "current" and "latest".

Plan mode checks the status, the rollback, and each upgrade: required fields, kind
matching the version jump, changelog read for minor and major, breaking notes for
major, tests passed, evidence, lockfile diff, PR, advisory id format, no duplicate
package, and at most one major per PR.

Outdated mode classifies each package as patch, minor or major from current and
latest. Each major is a WARN: it needs its own PR and changelog. A 0.x minor is a
WARN too, because 0.x minors often break.

Exit code is always 0. The report prints OK, WARN and FAIL lines and a score.
Score: OK counts 1, WARN counts 0.5, FAIL counts 0, divided by all checks.
"""
import argparse
import json
import re
import sys

SEMVER_RE = re.compile(r"^[v=]?(\d+)\.(\d+)\.(\d+)")
ADVISORY_RE = re.compile(r"^(GHSA(-[a-z0-9]{4}){3}|CVE-\d{4}-\d{4,})$")
STATUSES = {"DONE", "DONE_WITH_CONCERNS", "BLOCKED"}
REQUIRED = ["package", "from", "to", "kind", "changelog_read", "tests_passed",
            "evidence", "lockfile_diff", "pr"]
KINDS = {"patch", "minor", "major"}


class Report:
    def __init__(self):
        self.rows = []

    def add(self, status, msg):
        self.rows.append((status, msg))

    def score(self):
        if not self.rows:
            return 0
        ok = sum(1 for s, _ in self.rows if s == "OK")
        warn = sum(1 for s, _ in self.rows if s == "WARN")
        return round(100 * (ok + 0.5 * warn) / len(self.rows))


def parse_semver(text):
    if not isinstance(text, str):
        return None
    m = SEMVER_RE.match(text.strip())
    if not m:
        return None
    return tuple(int(x) for x in m.groups())


def classify(frm, to):
    """Return patch, minor, major, none, or None when a version does not parse."""
    a, b = parse_semver(frm), parse_semver(to)
    if a is None or b is None:
        return None
    if b <= a:
        return "none"
    if b[0] != a[0]:
        return "major"
    if b[1] != a[1]:
        return "minor"
    return "patch"


def check_outdated(data, r):
    counts = {"patch": 0, "minor": 0, "major": 0}
    if not data:
        r.add("OK", "no outdated packages reported")
        return
    for name in sorted(data):
        info = data[name]
        if not isinstance(info, dict) or "latest" not in info:
            r.add("WARN", f"{name}: no 'latest' version reported; check the registry by hand")
            continue
        current = info.get("current")
        kind = classify(current, info["latest"])
        if kind is None:
            r.add("FAIL", f"{name}: cannot parse versions {current!r} and {info['latest']!r}")
            continue
        if kind == "none":
            r.add("OK", f"{name}: already at latest")
            continue
        counts[kind] += 1
        jump = f"{name} {current} -> {info['latest']}"
        if kind == "major":
            r.add("WARN", f"{jump} is a major jump; its own PR, changelog read, breaking notes")
        elif kind == "minor" and parse_semver(current)[0] == 0:
            r.add("WARN", f"{jump} is a 0.x minor; 0.x minors often break, read the changelog")
        else:
            r.add("OK", f"{jump} is a {kind}")
    total = sum(counts.values())
    r.add("OK", f"classified {total} outdated package(s): {counts['patch']} patch, "
                f"{counts['minor']} minor, {counts['major']} major")


def check_plan_header(data, r):
    status = data.get("status")
    if status in STATUSES:
        r.add("OK", f"status is {status}")
    else:
        r.add("FAIL", f"status must be one of DONE, DONE_WITH_CONCERNS, BLOCKED; got {status!r}")
    if status != "DONE" and not str(data.get("reason", "")).strip():
        r.add("FAIL", "status is not DONE but there is no reason")
    elif status != "DONE":
        r.add("OK", "non-DONE status has a reason")
    rollback = str(data.get("rollback", "")).strip()
    if not rollback:
        r.add("FAIL", "top-level rollback is missing")
    elif re.search(r"(?i)^(none|n/a|not needed)\b", rollback):
        r.add("WARN", "rollback says none; state why the change can stay in place")
    else:
        r.add("OK", "rollback step present")
    if str(data.get("repo", "")).strip():
        r.add("OK", "repo named")
    else:
        r.add("WARN", "repo not named")


def check_upgrade(index, item, status, r):
    name = item.get("package") if isinstance(item, dict) else None
    label = name or f"entry {index}"
    if not isinstance(item, dict):
        r.add("FAIL", f"{label}: upgrade entry is not an object")
        return None
    missing = [k for k in REQUIRED if k not in item or item[k] in (None, "")]
    if missing:
        r.add("FAIL", f"{label}: missing field(s) {', '.join(missing)}")
    kind = item.get("kind")
    if kind not in KINDS:
        r.add("FAIL", f"{label}: kind must be patch, minor or major; got {kind!r}")
    computed = classify(item.get("from"), item.get("to"))
    if computed is None:
        r.add("WARN", f"{label}: versions do not parse as semver; kind cannot be checked")
    elif computed != kind and computed != "none":
        r.add("FAIL", f"{label}: kind says {kind} but the version jump is {computed}")
    else:
        r.add("OK", f"{label}: kind matches the version jump")
    if kind in ("minor", "major"):
        if item.get("changelog_read") is True:
            r.add("OK", f"{label}: changelog read for a {kind}")
        elif kind == "major":
            r.add("FAIL", f"{label}: major bump without a changelog read")
        else:
            r.add("WARN", f"{label}: minor bump without a changelog read")
    if kind == "major":
        notes = str(item.get("breaking_notes", "")).strip()
        if notes:
            r.add("OK", f"{label}: breaking notes written for the major")
        else:
            r.add("FAIL", f"{label}: major bump has no breaking notes")
    tests = item.get("tests_passed")
    if tests is True:
        r.add("OK", f"{label}: tests passed")
    elif tests is False:
        if status == "DONE":
            r.add("FAIL", f"{label}: tests failed but the plan status is DONE")
        else:
            r.add("WARN", f"{label}: tests failed; held and recorded in the status")
    evidence = str(item.get("evidence", ""))
    if evidence and re.search(r"(?i)\b(npm|pip|pytest|yarn|pnpm|build|test)\b", evidence):
        r.add("OK", f"{label}: evidence names a command")
    elif evidence:
        r.add("WARN", f"{label}: evidence does not name a test or build command")
    if str(item.get("lockfile_diff", "")).strip():
        r.add("OK", f"{label}: lockfile diff recorded")
    else:
        r.add("WARN", f"{label}: no lockfile diff recorded")
    if not str(item.get("pr", "")).strip():
        r.add("WARN", f"{label}: no PR yet")
    advisory = str(item.get("advisory", "")).strip()
    if advisory and not ADVISORY_RE.match(advisory):
        r.add("WARN", f"{label}: advisory {advisory!r} is not a GHSA or CVE id")
    return name, kind, str(item.get("pr", "")).strip()


def check_plan(data, r):
    check_plan_header(data, r)
    status = data.get("status")
    upgrades = data.get("upgrades")
    if not isinstance(upgrades, list) or not upgrades:
        r.add("WARN", "no upgrades listed")
        return
    seen = set()
    majors_per_pr = {}
    for i, item in enumerate(upgrades):
        result = check_upgrade(i, item, status, r)
        if not result:
            continue
        name, kind, pr = result
        if name in seen:
            r.add("FAIL", f"{name} is listed twice")
        seen.add(name)
        if kind == "major":
            key = pr or f"(no pr, entry {i})"
            majors_per_pr[key] = majors_per_pr.get(key, 0) + 1
    for pr, count in majors_per_pr.items():
        if count > 1:
            r.add("FAIL", f"PR {pr} carries {count} major bumps; one major per PR")
    if majors_per_pr and all(c == 1 for c in majors_per_pr.values()):
        r.add("OK", "each major bump has its own PR")


def lint(data):
    r = Report()
    if not isinstance(data, dict):
        r.add("FAIL", "top level JSON must be an object")
        return r
    if "upgrades" in data:
        check_plan(data, r)
    elif all(isinstance(v, dict) for v in data.values()) and (
            not data or any("latest" in v or "current" in v for v in data.values())):
        check_outdated(data, r)
    else:
        r.add("FAIL", "unrecognised JSON: expected an upgrade plan or npm outdated --json output")
    return r


def main():
    parser = argparse.ArgumentParser(description="Validate an upgrade plan or classify npm outdated JSON.")
    parser.add_argument("path", help="plan JSON or npm outdated --json file")
    args = parser.parse_args()
    try:
        with open(args.path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        print(f"FAIL cannot read JSON from {args.path}: {exc}")
        print("Score: 0/100")
        return 0
    report = lint(data)
    for status, msg in report.rows:
        print(f"{status:<4} {msg}")
    print(f"Score: {report.score()}/100")
    return 0


if __name__ == "__main__":
    sys.exit(main())
