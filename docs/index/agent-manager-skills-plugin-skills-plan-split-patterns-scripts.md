# agent-manager-skills-plugin: skills/plan-split-patterns/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## model

- `skills/plan-split-patterns/scripts/model_limits.js` -- A JavaScript script that analyzes model build records to extract file usage and task size metrics.
- `skills/plan-split-patterns/scripts/model_limits_table.py` -- A Python script that computes first-pass success rates per model grouped by task characteristics.

## other

- `skills/plan-split-patterns/scripts/analyze.py` -- It is a Python script that analyzes split records and writes one row per record to SPLIT_OUT/rows.json.
- `skills/plan-split-patterns/scripts/hub_cost.py` -- It prints a table of piece names, stages, approval times, wait times, and counts of drafts, blocks, and requeues.
- `skills/plan-split-patterns/scripts/probe.py` -- It reads JSON task records from a queue directory, deduplicates by id, counts keys, and saves them to a pickle file.
- `skills/plan-split-patterns/scripts/size_check.py` -- A Python script that checks draft items for size and naming constraints before they are typed into Feature Forge.
- `skills/plan-split-patterns/scripts/tables.py` -- It is a Python script that processes JSON data to generate split rate statistics by feature and outputs them to a text file.
- `skills/plan-split-patterns/scripts/test_size_check.py` -- A Python test file verifying the named_files function against simulated repository layouts without touching live repositories.
<!-- wiki-index:end -->
