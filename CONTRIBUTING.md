# Contributing

## Changing a check
1. Edit the check in `scripts/check_upgrade_plan.py`. Each check gives one status per item: OK, WARN or FAIL.
2. Update the matching rule in `SKILL.md` (Output spec or rule) and the field table in `references/upgrade-plan-schema.md`.
3. Run the checker on every sample. The good plan and the good outdated sample must score 100. The bad samples must score below 90.

## Adding a field
Add it to `REQUIRED` in the checker only if every plan needs it. Add it to the entry table in `references/upgrade-plan-schema.md` and to the Output spec in `SKILL.md`. Update both samples so they still validate.

## Changing the semver rules
`classify()` decides patch, minor, major, none or unknown from the first three numbers of each version. Pre-release tags are ignored on purpose. If you need them, change `SEMVER_RE` and add a sample.

## Testing
```sh
python -I scripts/check_upgrade_plan.py scripts/examples/upgrade-plan.sample.json
python -I scripts/check_upgrade_plan.py scripts/examples/upgrade-plan.bad.json
python -I scripts/check_upgrade_plan.py scripts/examples/outdated.sample.json
python -I scripts/check_upgrade_plan.py scripts/examples/outdated.bad.json
```

## Style
Plain words. No em or en dashes in skill text, examples or checker messages. Examples are invented and name no company or person.
