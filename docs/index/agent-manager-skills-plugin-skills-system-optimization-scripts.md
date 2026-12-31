# agent-manager-skills-plugin: skills/system-optimization/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## files

- `skills/system-optimization/scripts/disk_who.py` -- Python script that profiles disk I/O by program over 45 seconds using /proc and /sys/block/sda/stat.
- `skills/system-optimization/scripts/idle_drains.sh` -- A bash script moving background drain processes into the idle I/O class with nice 10.
- `skills/system-optimization/scripts/io_snap.py` -- A Python script that snapshots I/O pressure, per-disk load, and top processes by bytes, syscalls, and CPU seconds.
- `skills/system-optimization/scripts/mem_replay.py` -- Python script that replays a memory-pressure journal to summarize hours by state, cause, and free memory.
- `skills/system-optimization/scripts/process_starts.py` -- A Python script that watches /proc for 30 seconds to count new processes by parent and family tree.
- `skills/system-optimization/scripts/warm_records.py` -- Python script that reads queue record folders into the page cache in inode order to warm the disk cache.
<!-- wiki-index:end -->
