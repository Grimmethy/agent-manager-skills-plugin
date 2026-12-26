# agent-manager-skills-plugin: skills/am-loop-builder/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## files

- `skills/am-loop-builder/scripts/mutate.py` -- A Python script that applies text mutations to a file, runs a test command, and reports which mutations survived.
- `skills/am-loop-builder/scripts/post-verdict.sh` -- Posts a branch verdict to a dashboard API and waits up to 900 seconds for it to be recorded.
- `skills/am-loop-builder/scripts/test_mutate.py` -- A Python test file that verifies the mutation script's output, exit codes, and file restoration behavior.
- `skills/am-loop-builder/scripts/verify-branch.sh` -- It is a bash script that compares changed files in a git branch against a local worktree and reports differences.
<!-- wiki-index:end -->
