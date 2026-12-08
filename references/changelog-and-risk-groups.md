# Changelog reading and risk groups

## Reading a changelog in ten minutes
Open the changelog between the current version and the target, not just the latest entry. Read in this order:

1. **The headline and the migration guide.** Majors usually have a dedicated upgrade document. Read it first.
2. **Words that signal breakage.** Search the notes for `BREAKING`, `removed`, `deprecated`, `renamed`, `no longer`, `default changed`, `requires`, `minimum`, `drop support`, `ESM only`, `CommonJS`, `async`, `throws`, `strict`.
3. **Engine and peer changes.** New minimum Node, Python, browser or peer package versions. These break CI images and builds, not only code.
4. **Type changes.** Changed exports, changed return types, stricter defaults. A type checker run catches many of these.
5. **Security notes.** Lines mentioning a fix for a vulnerability, with an advisory id.

Record what you read as a short list: "Read 1.4.0 to 2.1.0: 2 removed APIs (`load`, `parseSync`), 1 default changed (`strict: true`), Node 18 minimum." If you read only the title, say so in the plan and treat the upgrade as unread.

## Mapping breaks to this repo
A changelog entry matters only when this repo uses the thing it changed. For each breaking note, search the repo:

```sh
grep -rn "parseSync\|\.load(" src/ tests/
```

Write the hit count next to the note. Zero hits and a clear test run is a result. Zero hits and no test run is not.

## Risk groups
Group the outdated list before touching anything.

| Group | Typical content | How many per PR | Gate |
| --- | --- | --- | --- |
| Security patch | fix for an advisory, same major | one PR, any count | tests, build, advisory id in plan |
| Patch | `x.y.Z` changes, bug fixes | many, in one PR | tests, build, lockfile diff |
| Minor | `x.Y.0` changes, new features | one per package or one tight set | changelog read, tests, build |
| 0.x minor | breaking changes are normal here | one per package | changelog read, tests, build, type check |
| Major | `X.0.0` changes | one per PR | changelog read, migration guide, breaking notes, tests, build, rollback |
| Engine or peer bump | new minimum runtime | one per PR, with CI image change | CI image built first |
| Tooling | compiler, bundler, test runner | one per PR | build output diffed against the old build |

Order of work: security patches first, then patches, then minors, then majors in order of how much code they touch. Start the major with the smallest surface, so the first success is cheap and the lessons carry over.

## Tooling bumps need a different check
A bundler or compiler bump can succeed and still change the output. For these, build on the old and new versions, then compare:

```sh
npm run build && cp -r dist dist-old
npm install -D esbuild@0.21.5 && npm run build
diff -rq dist-old dist
```

A small expected diff is fine. An unexpected one is a finding to explain in the plan.

## Packages with no changelog
Some packages publish no changelog. Use the release notes on the hosting page, the commit list between the two tags, or the diff of the public types. Write which source you used. If none exists, mark `changelog_read` false and explain in `breaking_notes`. A minor without notes is a WARN; a major without notes is a FAIL.

## When a major is too big for one PR
Split it by surface, not by file count. For example: first the config and build changes, then the runtime calls, then the tests. Each step must still pass the gate. Keep one entry per package in the plan. List the step PRs in `pr` (for example `#301, #302, #303`), describe the steps in the top-level `notes`, and make sure the entry's tests ran after the last step. The checker reads the whole `pr` string as one PR, so the split stays one major.
