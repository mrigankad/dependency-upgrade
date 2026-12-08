# Upgrade plan schema

The plan is one JSON file per upgrade run. The checker reads it with `python -I scripts/check_upgrade_plan.py plan.json`.

## Top level

| Key | Type | Required | Meaning |
| --- | --- | --- | --- |
| `repo` | string | yes | Repository name, as the team knows it. |
| `status` | string | yes | `DONE`, `DONE_WITH_CONCERNS` or `BLOCKED`. |
| `reason` | string | when status is not DONE | One or two sentences: what is held, what is blocked, and why. |
| `rollback` | string | yes | One exact action: a revert command, a lockfile restore or a pin. |
| `upgrades` | list | yes | One object per package, see below. |
| `notes` | string | no | Anything not tested, or context a reviewer needs. |

## Status meanings
- **DONE**: every package in the plan was bumped, every test and build command passed, every minor and major had its changelog read. No open concern.
- **DONE_WITH_CONCERNS**: the plan is merged or ready, but at least one package was held, one path was not tested, or one follow-up exists. The reason says which.
- **BLOCKED**: a bump cannot be proven or cannot run here. The reason names the missing thing: a lockfile, a test command, a font server, access.

A DONE status with a failed test is a contradiction. The checker fails it.

## Upgrade entry

| Field | Type | Required | Example |
| --- | --- | --- | --- |
| `package` | string | yes | `zod` |
| `from` | string | yes | `3.22.4` |
| `to` | string | yes | `3.25.0` |
| `kind` | string | yes | `minor` (patch, minor or major; must match the version jump) |
| `changelog_read` | boolean | yes | `true` after the notes were read |
| `breaking_notes` | string | major: yes | `none that affect our schemas` |
| `tests_passed` | boolean | yes | `true` only after the command ran on this bump alone |
| `evidence` | string | yes | `` `npm test` 212 passed, 0 failed `` |
| `lockfile_diff` | string | yes | `package-lock.json +9 -9, 2 packages` |
| `pr` | string | yes | `#208` |
| `advisory` | string | no | `GHSA-xxxx-xxxx-xxxx` or `CVE-2024-12345`, or empty |

## Complete example

```json
{
  "repo": "example-shop-web",
  "status": "DONE_WITH_CONCERNS",
  "reason": "express held at 4.21.2; the 5.x router change needs a code pass, tracked in issue 88.",
  "rollback": "git revert <merge-commit-of-pr-209> then run npm ci",
  "upgrades": [
    {
      "package": "zod",
      "from": "3.22.4",
      "to": "3.25.0",
      "kind": "minor",
      "changelog_read": true,
      "breaking_notes": "none that affect our schemas; new optional helpers only",
      "tests_passed": true,
      "evidence": "`npm test -- schemas` 64 passed, 0 failed; `npm run build` exit 0",
      "lockfile_diff": "package-lock.json +9 -9, 2 packages",
      "pr": "#208",
      "advisory": ""
    }
  ]
}
```

## Notes for writing the evidence field
- Name the command exactly as it ran. `npm test` and `npm run test:unit` are different proofs.
- Include the summary line the tool printed: passed and failed counts, exit code.
- If the command printed a warning that matters, put it in `breaking_notes` or `notes`.

## Generating the outdated input
```sh
npm outdated --json > outdated.json
python -I scripts/check_upgrade_plan.py outdated.json
```
`npm outdated` exits with code 1 when anything is outdated. That is expected. Keep the file, not the exit code.
