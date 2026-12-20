# agent-manager-skills-plugin: skills/check-merge-ready-task/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## files

- `skills/check-merge-ready-task/scripts/gather.py` -- A Python script that fetches task status and prints check results as PASS, FAIL, or NOTE lines.
- `skills/check-merge-ready-task/scripts/hubcheck.py` -- A Python module that checks HUB branch commits against their reviewed records by comparing diffs commit by commit.
- `skills/check-merge-ready-task/scripts/record_merge_review.py` -- It stores reviewed merge commit evidence as JSON in a state directory after validating approval status and diff integrity.
- `skills/check-merge-ready-task/scripts/test_hubcheck.py` -- A Python test file defining a Hub helper class and unittest cases for hubcheck.py.
<!-- wiki-index:end -->
