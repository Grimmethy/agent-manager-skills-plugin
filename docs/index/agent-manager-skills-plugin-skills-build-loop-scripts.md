# agent-manager-skills-plugin: skills/build-loop/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## test

- `skills/build-loop/scripts/test_loop_state.py` -- A Python unittest file testing loop_state.py functions including slug, tick, backfill, and durations.
- `skills/build-loop/scripts/test_merge_branch.py` -- A Python test file defining unittest cases for a merge branch script.
- `skills/build-loop/scripts/test_pidrun.py` -- Tests pidrun start, stop, and stop with reused or missing pid files.
- `skills/build-loop/scripts/test_task_status.py` -- Tests remote_contains and hub_last_piece using real git repos and mock dashboard records.

## other

- `skills/build-loop/scripts/loop_state.py` -- A Python module defining CLI commands and helpers for tracking build-loop task state, timing, and friction in JSON files.
- `skills/build-loop/scripts/merge_branch.py` -- A Python script that merges a branch via a dashboard API with locking, verification, and logging.
- `skills/build-loop/scripts/mutate_strict.py` -- A Python script that runs node tests against code mutations, counts rejections, and checks for state leaks.
- `skills/build-loop/scripts/pidrun.py` -- Manages background processes by exact PID with start, stop, and list commands using JSON pid files.
- `skills/build-loop/scripts/task_status.py` -- A Python script that determines an agent-manager task's pipeline phase by searching queue directories and querying a dashboard API.
<!-- wiki-index:end -->
