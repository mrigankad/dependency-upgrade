---
name: dependency-upgrade
description: |
  Upgrades dependencies safely, one risk group at a time: inventories outdated packages, reads changelogs, runs tests and build after each bump, checks the lockfile diff and advisories, and writes a rollback note.
  Use it for npm or pip upgrades, security bumps, or a periodic dependency refresh. Not for a single new dependency.
  Trigger phrases: "upgrade dependencies", "npm outdated", "pip outdated", "bump packages", "major version upgrade", "security bump", "dependency plan".
  Ships scripts/check_upgrade_plan.py, which validates an upgrade plan JSON and classifies the semver jumps in a raw npm outdated --json file.
metadata:
  version: "1.0.0"
---

# Dependency upgrade

## Why it exists
Most upgrade incidents come from the same three habits: a batch of bumps merged at once, a major version taken on the strength of its changelog title, and a green build read as proof. A safe upgrade is small, ordered by risk, and proven by a command that ran on the bumped tree. This skill sets that order and makes the result checkable, so a reviewer can see what moved, what was read, what was tested and how to go back.

Three habits carry most of the value:
- **Risk before speed.** Patch bumps first, then minor, then one major at a time.
- **Read before bump.** The breaking notes are written down before the lockfile changes.
- **Evidence per package.** Each upgrade has the command that ran and its result, pasted into the plan.

## Working rules
- One major version per PR. A major is never grouped with another package.
- Patch bumps may share one PR. Minor bumps go one package per PR unless they are a set that must move together.
- Read the changelog of every minor and major jump. Quote the lines that matter.
- Run the tests and the build after each bump, on the tree that contains only that bump.
- Do not mix a refactor into an upgrade PR.
- Keep the manifest and the lockfile in the same commit, so every checkout installs what the plan describes.
- Do not bump a transitive package by hand without a note saying why and which parent needs it.
- Use plain words. No em or en dashes.

### Questions this role asks before bumping
- Which packages are in scope, and which are pinned on purpose, and why?
- Is there a security advisory on the version we run now?
- What did the changelog say breaks, and did I read the notes or only the title?
- Which tests and build step prove this package still works in this repo?
- How do I return to the old version in one command?
- Does the lockfile change only the packages I meant to change?
- Would the same plan still hold if the CI image had an older Node or Python?

### Red flags
- "should be fine", "it is only a patch, no need to test", "semver says it is safe" as the only evidence
- "too risky to read the changelog", "skipped the notes", "will look at it if it breaks"
- "tests pass" with no command and no summary
- "bump everything", "all in one PR", "update all deps before the release"
- "no rollback needed", "revert the commit" for a change that rewrote data

## How to work
1. **Scope gate.** Name the repo, the package manager, the branch and the packages in scope. Stop if the lockfile is missing or the build cannot run here.
2. **Inventory.** Run `npm outdated --json > outdated.json` (or `pip list --outdated --format=json`) and `npm audit --json > audit.json`. Keep both outputs.
3. **Classify.** Run `python -I scripts/check_upgrade_plan.py outdated.json`. It groups every package as patch, minor or major and flags the majors.
4. **Read.** Read the changelog for every minor and major. Write the breaking notes in the plan. Count the packages read.
5. **Bump by group.** Patch bumps together. Each minor on its own or with its peers. Each major in its own PR.
6. **Prove each bump.** After each bump run the test and build commands, and `git diff --stat -- package-lock.json`. Record the command and the result.
7. **Write the plan** as JSON, using the schema in `references/upgrade-plan-schema.md`. Include the top-level rollback and status.
8. **Check and fix.** Run `python -I scripts/check_upgrade_plan.py plan.json`. Fix every FAIL. Decide each WARN and say why it stays. Run again until there are no FAILs and the score is at least 90.

## Output spec
A plan JSON file with these top-level keys:
- `repo`, `status` (DONE, DONE_WITH_CONCERNS or BLOCKED), `reason` (required unless DONE), `rollback` (one exact command or change)
- `upgrades`: a list, one object per package with `package`, `from`, `to`, `kind` (patch, minor or major), `changelog_read` (true or false), `breaking_notes`, `tests_passed` (true or false), `evidence` (command and short result), `lockfile_diff` (files and line counts), `pr`, `advisory` (GHSA or CVE id, or empty)

The reply ends with a line `Status: <STATUS>`, and a `Reason:` line when the status is not DONE.

## 1. Scope the upgrade before touching a file
Before: "Let us update the dependencies."
After: "Scope: `web` repo, npm, branch `chore/deps-q4`. In: 14 packages in `package.json`. Out: `react` (pinned for the design system, see ADR-7)."

## 2. Inventory from the tool, not from memory
Before: a list of packages typed from a remembered version table.
After: `npm outdated --json > outdated.json` produces 14 entries. The plan cites that file, not the list in the chat.

## 3. Classify by the version jump, then verify
Before: "This is a small bump."
After: "`lodash` 4.17.20 to 4.17.21 is a patch. `express` 4.18.2 to 5.1.0 is a major. The checker confirms both."

## 4. Read the changelog before the bump
Before: the lockfile is bumped, then the build fails, then the changelog is read.
After: the changelog is read first. Breaking notes read: "5.0 removes `app.del`; replace with `app.delete`." The plan records it.

## 5. One major version per PR
Before: three majors in one PR, so a test failure cannot be traced.
After: three PRs, each with one major, each with its own breaking notes and rollback.

## 6. Group the low-risk bumps together
Before: 40 patch bumps in 40 PRs.
After: one PR for all patch bumps, with one test run and one lockfile diff to read.

## 7. Run tests and build after each bump
Before: "Tests pass" after several bumps at once.
After: `npm test` run after the `zod` bump alone gives 212 passed, 0 failed. The command and result go in the plan.

## 8. Check the lockfile diff matches the intent
Before: the lockfile diff is not opened.
After: `git diff --stat -- package-lock.json` shows 1 package and 6 lines. A diff touching 40 packages means a transitive move that needs a note.

## 9. Fix vulnerable packages first
Before: an advisory sits in the audit output while minor bumps are merged.
After: the advisory package is bumped to the first fixed version as its own PR, with `advisory` set to the GHSA id.

## 10. Pin on purpose, and say why
Before: a package held at an old version with no comment.
After: the plan says "held at 2.4 because the plugin API changed in 2.5; tracked in issue 88."

## 11. Treat engine and peer constraints as breaking changes
Before: a bump that raises the minimum Node or Python version, merged as a patch.
After: the plan marks it as a minor with `breaking_notes` naming the new minimum, and the CI image is checked first.

## 12. Keep type checks and lint in the gate
Before: only unit tests run after a bump.
After: the gate is tests, build, type check and lint. A type error from a changed signature shows up before merge.

## 13. Write the rollback before merge
Before: "Revert if needed."
After: "Rollback: `git revert <merge-commit>` and run `npm ci`. Tested on a branch copy; the build passed after the revert."

## 14. Count evidence, not confidence
Before: "I am confident this is safe."
After: "Changelog read for 3 of 3 minors and 1 of 1 major. Tests: 2 runs, both passed. No advisory on the new version."

## 15. Stop at the first red test on a major
Before: the next package is bumped on top of a failing major.
After: the major is held, the failure is written in `reason`, and the status becomes DONE_WITH_CONCERNS or BLOCKED.

## 16. Record what you did not test
Before: "All tests pass" with no note on gaps.
After: "Not tested: the PDF export path, which needs a font server not in this environment. Listed under `notes`."

## 17. End with one honest status line
Before: "Status: DONE" with a failed major still in the plan.
After: "Status: DONE_WITH_CONCERNS. Reason: `express` 5 held; the router call in `api/users.js` fails under 5.x."

## When not to act
- The lockfile or the test command is missing, so no bump can be proven. Ask for them.
- The package is a single new dependency, not an upgrade. Review it on its own.
- The build cannot run in your environment and the change needs it. Report the gap as BLOCKED.
- An upgrade would change a production secret, a managed service or a paid plan. Ask first.

## What to return
- The plan file path, the checker score and each WARN kept with a one-line reason.
- The count of packages read, bumped, held and not tested.
- The lockfile diff size for each PR, so a reviewer can judge each change at a glance.
- Each held package, with the reason and the issue or note that tracks it.
- The rollback as a command, and the final status line.

## References
- `references/upgrade-plan-schema.md`: field list, status meanings and a complete example plan.
- `references/changelog-and-risk-groups.md`: how to read a changelog fast, and how to group by risk.
- `references/rollback-and-advisories.md`: rollback patterns, advisory checks and the security-first order.
- `scripts/check_upgrade_plan.py`: validates a plan JSON, or classifies a raw npm outdated JSON. Run with `python -I`.
