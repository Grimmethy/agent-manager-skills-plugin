# agent-manager-skills-plugin: skills/system-optimization/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## files

- `skills/system-optimization/scripts/idle_drains.sh` -- Moves background drain processes to idle IO class and nice 10, with a dry run option.
- `skills/system-optimization/scripts/io_snap.py` -- A Python script that snapshots I/O pressure, per-disk load, and top processes by bytes, syscalls, and CPU seconds.
- `skills/system-optimization/scripts/process_starts.py` -- A Python script that watches /proc for 30 seconds to count new processes by parent and family tree.
<!-- wiki-index:end -->
