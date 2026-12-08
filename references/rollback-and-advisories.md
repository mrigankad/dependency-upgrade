# Rollback and advisories

## Advisory check first
Run the audit on the current lockfile before the plan is written. Save the output.

```sh
npm audit --json > audit.json
python -I -c "import json,sys; d=json.load(open('audit.json')); print(d.get('metadata',{}).get('vulnerabilities'))"
```

For pip:

```sh
pip-audit -f json -o pip-audit.json
```

Read each finding for three things: the package, the first fixed version, and whether the vulnerable code path is reachable in this repo. A finding in a dev-only tool is lower priority than one in a request handler. Write the id in the plan's `advisory` field for each bump that fixes it.

If the fixed version is a major, the fix still goes in its own PR. Do not hide a security bump inside a batch of minors.

## Security-first order
1. Bumps that fix a reachable advisory, same major if possible.
2. Remaining patch bumps, grouped.
3. Minor bumps, one per package or one tight set.
4. Majors, one per PR, in order of smallest surface.

If a security fix needs a major and the major is held, say so in `reason` and open an issue that names the advisory. A held advisory makes the status DONE_WITH_CONCERNS at least.

## Rollback patterns
Choose the rollback before the bump, and write it in the plan's top-level `rollback` field as one action.

| Situation | Rollback |
| --- | --- |
| Bump merged, no data touched | `git revert <merge-commit>` then `npm ci` or `pip install -r requirements.txt` |
| Bump deployed, build artifacts changed | redeploy the previous image or build; name its tag |
| Bump changed a stored format (for example a serialised cache or a database driver encoding) | revert the code and run the documented restore, tested on a copy first |
| Major with a runtime flag | set the flag that selects the old code path, then redeploy |
| Only the lockfile moved badly | restore `package-lock.json` from the last good commit, then `npm ci` |

Do not write "revert the commit" for a change that rewrote stored data. Say what the data looks like after the revert, and what restores it.

## Proving the rollback
A rollback that was never run is a guess. For a major, run the revert on a branch copy once and record:
- the command,
- the test or build result after the revert,
- the time it took.

One line is enough: "Rollback run on branch `chore/rb-test`: revert, `npm ci`, `npm test` 212 passed, 2 minutes."

## Pins and holds
A held package is a decision, not an accident. Record in `notes` or `reason`:
- the version held at,
- the reason (incompatible API, failing test, peer constraint),
- the issue that tracks the work,
- the date the hold gets reviewed.

Pins in the manifest should match the plan. A pin in `package.json` that the plan does not mention is a finding.

## Transitive packages
When an advisory is in a package the repo does not list directly, the fix is usually a bump of its parent. Use the audit output to find the parent, then upgrade the parent as the entry. An override or resolution entry in the manifest is a last resort. If you use one, write the reason, the package and the date it can be removed.
