# agent-manager-skills-plugin: skills/build-loop/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## test

- `skills/build-loop/scripts/test_loop_state.py` -- A Python unittest file testing loop_state.py functions including slug, tick, backfill, and durations.
- `skills/build-loop/scripts/test_merge_branch.py` -- The file contains Python unit tests for a merge branch script, including test cases for refusals and direct merges.
- `skills/build-loop/scripts/test_pidrun.py` -- Tests pidrun start, stop, and stop with reused or missing pid files.
- `skills/build-loop/scripts/test_task_status.py` -- A Python test file that checks how the task status script reports missing configuration or project files.
- `skills/build-loop/scripts/test_task_status_base_branch.py` -- Regression tests verifying compute checks merged branches against the dashboard row's mainBranch.
- `skills/build-loop/scripts/test_wiki_index_pages.py` -- A Python unittest file checking wiki-index blocks in docs/index markdown files.

## other

- `skills/build-loop/scripts/loop_state.py` -- A Python module defining CLI commands and helpers for tracking build-loop task state, timing, and friction in JSON files.
- `skills/build-loop/scripts/merge_branch.py` -- A Python script that merges a branch via an API, using a file lock and verifying the merge succeeded.
- `skills/build-loop/scripts/mutate_strict.py` -- A Python script that runs node tests against code mutations, counts rejections, and checks for state leaks.
- `skills/build-loop/scripts/pidrun.py` -- Manages background processes by exact PID with start, stop, and list commands using JSON pid files.
- `skills/build-loop/scripts/task_status.py` -- A Python script that determines an agent-manager task's pipeline phase by searching project queues and querying a dashboard API.
<!-- wiki-index:end -->
