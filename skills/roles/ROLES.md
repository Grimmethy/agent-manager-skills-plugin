# Roles and Parents

Source of truth for role definitions and parent-child relationships between skills.

Each entry describes one skill in the hierarchy: its id, the role name, its parent skills (skills that this role serves or reports to), and its automation state.

## Schema

Every entry has these fields:

| Field     | Type            | Description                                                              |
|-----------|-----------------|--------------------------------------------------------------------------|
| `id`      | string          | Unique identifier matching the skill directory name (e.g. `ceo`).        |
| `role`    | string          | Human-readable role name (e.g. `CEO`, `Local Agent`).                    |
| `parents` | array of string | List of parent skill IDs this role is subordinate to. Empty for roots.   |
| `state`   | string          | Automation state: `draft`, `ready`, or `deprecated`.                     |

## Entries

```yaml
- id: ceo
  role: CEO
  parents: []
  state: ready

- id: game-developer
  role: Game Developer
  parents: [ceo]
  state: draft

- id: game-building
  role: Game Building
  parents: [game-developer]
  state: draft

- id: act-as-local-agent
  role: Local Agent
  parents: [ceo]
  state: ready

- id: principles
  role: Principles
  parents: [ceo]
  state: ready

- id: post-op
  role: Post-op
  parents: [ceo, dev-manager]
  state: draft

- id: developer
  role: Developer
  parents: [ceo]
  state: draft

- id: feature-request-handler
  role: Feature Request Handler
  parents: [developer]
  state: draft

- id: failure-reading
  role: Failure Reading
  parents: [developer, dev-manager]
  state: draft

- id: dev-manager
  role: Dev Manager
  parents: [ceo]
  state: draft

- id: grill-topic
  role: Grill
  parents: [ceo]
  state: draft

- id: marketing
  role: Marketing
  parents: [ceo]
  state: draft

- id: chat-handler
  role: Chat Handler
  parents: [ceo]
  state: draft

- id: character-forge
  role: Character Forge
  parents: [ceo]
  state: draft

- id: image-generation-handler
  role: Image Generation Handler
  parents: [ceo]
  state: draft

- id: goal-checker
  role: Goal Checker
  parents: [ceo]
  state: draft

- id: chat-manager
  role: Chat Manager
  parents: []
  state: draft

- id: unblocker
  role: Unblocker
  parents: [dev-manager]
  state: draft

- id: student
  role: Student
  parents: []
  state: draft

- id: teacher
  role: Teacher
  parents: []
  state: draft

- id: accountant
  role: Accountant
  parents: [ceo]
  state: draft

- id: course-replay-pull
  role: Course Replay Pull
  parents: [student]
  state: draft

- id: ui-cleanup
  role: UI Cleanup
  parents: [developer]
  state: draft

- id: pf-user-simulation
  role: User Simulation
  parents: [developer, ceo]
  state: draft

- id: shopkeeper
  role: Shopkeeper
  parents: [ceo]
  state: draft

- id: offer-handling
  role: Offer Handling
  parents: [shopkeeper]
  state: draft

- id: after-sale
  role: After the Sale
  parents: [shopkeeper]
  state: draft

- id: inventory-management
  role: Inventory Management
  parents: [shopkeeper, marketing]
  state: draft

- id: cad-design
  role: CAD Design
  parents: [developer]
  state: draft
```

## Adding a new skill

1. Add an entry to this file following the schema above.
2. Create the skill directory under `skills/<id>/` with a `SKILL.md`.
3. Run `python3 skills/roles/validate_roles.py` to confirm the hierarchy is valid.
4. Ensure the change is reviewed by the owner before merging.

## Changing a parent relationship

1. Edit the `parents` array in this file.
2. Run `python3 skills/roles/validate_roles.py` to confirm no circular dependencies or broken references.
3. Ensure the change is reviewed by the owner before merging.

## Validation

`skills/roles/validate_roles.py` enforces:
- Every parent ID references an existing skill directory under `skills/`.
- No circular dependencies in the parent chain.
- Each skill has a `SKILL.md` file.

Changes to this file require owner review before merging.
