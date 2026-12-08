<p align="center"><img src="assets/logo.png" width="88" alt="dependency-upgrade logo"></p>
<h1 align="center">dependency-upgrade</h1>
<p align="center">Upgrades dependencies safely: changelogs read, grouped by risk, one major per PR, tests run after each step.</p>
<p align="center"><a href="https://github.com/mrigankad/dependency-upgrade/releases"><img src="https://img.shields.io/github/v/release/mrigankad/dependency-upgrade?color=111111&label=release" alt="release"></a> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-111111" alt="MIT"></a> <img src="https://img.shields.io/badge/python-3.8%2B-111111?logo=python&logoColor=white" alt="python"> <img src="https://img.shields.io/badge/Claude%20Code-skill-111111?logo=anthropic&logoColor=white" alt="Claude Code skill"></p>
<p align="center"><img src="assets/hero.png" alt="dependency-upgrade"></p>
## What it does
Upgrades dependencies safely, one risk group at a time: inventories outdated packages, reads changelogs, runs tests and build after each bump, checks the lockfile diff and advisories, and writes a rollback note. Use it for npm or pip upgrades, security bumps, or a periodic dependency refresh. Not for a single new dependency. Trigger phrases: "upgrade dependencies", "npm outdated", "pip outdated", "bump packages", "major version upgrade", "security bump", "dependency plan". Ships scripts/check_upgrade_plan.py, which validates an upgrade plan JSON and classifies the semver jumps in a raw npm outdated --json file.

## How it works
1. **Scope gate.** Name the repo, the package manager, the branch and the packages in scope. Stop if the lockfile is missing or the build cannot run here.
2. **Inventory.** Run `npm outdated --json > outdated.json` (or `pip list --outdated --format=json`) and `npm audit --json > audit.json`. Keep both outputs.
3. **Classify.** Run `python -I scripts/check_upgrade_plan.py outdated.json`. It groups every package as patch, minor or major and flags the majors.
4. **Read.** Read the changelog for every minor and major. Write the breaking notes in the plan. Count the packages read.
5. **Bump by group.** Patch bumps together. Each minor on its own or with its peers. Each major in its own PR.
6. **Prove each bump.** After each bump run the test and build commands, and `git diff --stat -- package-lock.json`. Record the command and the result.
7. **Write the plan** as JSON, using the schema in `references/upgrade-plan-schema.md`. Include the top-level rollback and status.
8. **Check and fix.** Run `python -I scripts/check_upgrade_plan.py plan.json`. Fix every FAIL. Decide each WARN and say why it stays. Run again until there are no FAILs and the score is at least 90.

## Install
```sh
git clone https://github.com/mrigankad/dependency-upgrade ~/.claude/skills/dependency-upgrade
```
Restart Claude Code, then ask for it by name or run `/dependency-upgrade`.

## Check the output
Every run ends with a checker pass. You can also run it yourself, no dependencies:
```sh
python scripts/check_upgrade_plan.py scripts/examples/outdated.bad.json
```

## The rules (17)
| # | Rule |
|---|---|
| 1 | Scope the upgrade before touching a file |
| 2 | Inventory from the tool, not from memory |
| 3 | Classify by the version jump, then verify |
| 4 | Read the changelog before the bump |
| 5 | One major version per PR |
| 6 | Group the low-risk bumps together |
| 7 | Run tests and build after each bump |
| 8 | Check the lockfile diff matches the intent |
| 9 | Fix vulnerable packages first |
| 10 | Pin on purpose, and say why |
| 11 | Treat engine and peer constraints as breaking changes |
| 12 | Keep type checks and lint in the gate |
| 13 | Write the rollback before merge |
| 14 | Count evidence, not confidence |
| 15 | Stop at the first red test on a major |
| 16 | Record what you did not test |
| 17 | End with one honest status line |

Full rules with examples are in [SKILL.md](SKILL.md).

## Repo layout
| Path | What |
|---|---|
| `SKILL.md` | the skill Claude loads |
| `references/changelog-and-risk-groups.md` | changelog and risk groups |
| `references/rollback-and-advisories.md` | rollback and advisories |
| `references/upgrade-plan-schema.md` | upgrade plan schema |
| `scripts/check_upgrade_plan.py` | output checker |

## Part of a set
One of a family of Claude Code skills that ship with a checker and a designed README. See also [humanize](https://github.com/mrigankad/humanize).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
[MIT](LICENSE)
