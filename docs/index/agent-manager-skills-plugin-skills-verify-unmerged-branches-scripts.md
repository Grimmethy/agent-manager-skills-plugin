# agent-manager-skills-plugin: skills/verify-unmerged-branches/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## files

- `skills/verify-unmerged-branches/scripts/candcheck.py` -- A Python script that mechanically checks candidate sections added by a branch against a base document.
- `skills/verify-unmerged-branches/scripts/discard_stats.py` -- A Python script computing discard and merge rates per task family from branch-verdict stores and model call statistics.
- `skills/verify-unmerged-branches/scripts/post_verdicts.py` -- Records verdicts from a JSON file, posts them to a dashboard API, and lists unverified branches.
- `skills/verify-unmerged-branches/scripts/todo.py` -- Lists unmerged branches needing a verdict across all projects and writes them to a JSON file.
<!-- wiki-index:end -->
