# Skills Roles

This directory holds the source of truth for role definitions and parent-child relationships between skills.

## Files

| File | Purpose |
|------|---------|
| `ROLES.md` | The role hierarchy: each skill's id, role name, parents, and automation state. |
| `validate_roles.py` | Python script that validates the hierarchy (exit 0 = valid). |
| `README.md` | This file. |

## How to add a new skill to the hierarchy

1. Create the skill directory under `skills/<id>/` with a `SKILL.md`.
2. Add an entry to `ROLES.md` following the schema documented there.
3. Run `python3 skills/roles/validate_roles.py` to confirm the hierarchy is valid.
4. Ensure the change is reviewed by the owner before merging.

## How to change a parent relationship

1. Edit the `parents` array in `ROLES.md`.
2. Run `python3 skills/roles/validate_roles.py` to confirm no circular dependencies or broken references.
3. Ensure the change is reviewed by the owner before merging.

## Review requirement

**Changes to `ROLES.md` require owner review.** The validator enforces schema integrity but does not replace human judgment about whether a parent relationship is correct. Always have the owner review role changes before merging.

## Validation

`validate_roles.py` enforces three rules:

1. Every parent ID references an existing skill directory under `skills/`.
2. No circular dependencies in the parent chain.
3. Each skill referenced in `ROLES.md` has a `SKILL.md` file.

Run it before merging:

```bash
python3 skills/roles/validate_roles.py
```

If it exits non-zero, fix the reported errors before proceeding.
