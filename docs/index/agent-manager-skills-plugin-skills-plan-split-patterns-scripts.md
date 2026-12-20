# agent-manager-skills-plugin: skills/plan-split-patterns/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## files

- `skills/plan-split-patterns/scripts/analyze.py` -- It is a Python script that analyzes split records and writes one row per record to SPLIT_OUT/rows.json.
- `skills/plan-split-patterns/scripts/hub_cost.py` -- It prints a table of piece names, stages, approval times, wait times, and counts of drafts, blocks, and requeues.
- `skills/plan-split-patterns/scripts/probe.py` -- It reads JSON task records from a queue directory, deduplicates by id, counts keys, and saves them to a pickle file.
- `skills/plan-split-patterns/scripts/size_check.py` -- A Python script that checks draft sizes and validates that each draft body names exactly one source file.
- `skills/plan-split-patterns/scripts/tables.py` -- It is a Python script that processes JSON data to generate split rate statistics by feature and outputs them to a text file.
<!-- wiki-index:end -->
