---
name: gpu-crash-recovery
description: What to do when a GPU falls off the bus or the model server restarts in a loop - find the cause, switch off the lanes on that card, stop what keeps calling the model server, keep reviews and filing going without it, and bring it back. Use when nvidia-smi cannot open a card, the model server's restart count climbs, reviews fail with connection refused, the machine is swapping or out of memory, or the owner says "the GPU crashed", "the model server keeps dying", "the 3090 is down".
parents: [Operator]
---

# GPU crash recovery

## Purpose
Owner, 2026-12-17: when a GPU fails, "the whole process gets cleared": every lane that runs on it is turned off, the CPU is wiped of what keeps loading the model, and it should happen automatically (the automatic part is the Feature Forge/queue task filed 2026-12-17, GPU-failure handling; this skill is the hand version until it is merged and live). The night it happened a dead card made the model server load a 35B model on the processor and get killed for memory about every two minutes (75+ restarts); reviews failed, the machine choked, and the browser extension and the dashboard stack were lost too. The owner suspects one cause can take down more than the card.

## Steps
1. **Confirm it is the card, read-only.** `nvidia-smi` ("Unable to determine the device handle" or no device), `journalctl -k | grep -i -E "NVRM|Xid"` (Xid 79 = fell off the bus, Xid 154 = node reboot required), `lspci -nnk | grep -A3 -i nvidia` (a card bound to vfio-pci is a passthrough by design, not a failure), the model server's restart count (`systemctl show <unit> -p NRestarts`) and its journal (`journalctl -u <unit>`: a model loaded with 0 B on the GPU and CPU buffers of many GB). Read memory with `free -g` and the kernel log for OOM kills. Never call the model server to test it. [automated by: queue task 'a lane stops claiming at once when its GPU fails' and the GPU-failure handling carry, filed 2026-12-17]
2. **Switch off the lanes on that card.** `POST /api/instances/<lane>/enabled {"enabled": false}` on the dashboard (the running task finishes first). The review lane (review-runner) has no off switch (friction filed): stop its daemons by exact pid after checking the command line. Do not touch lanes on another card.
3. **Stop what keeps calling the model server**, by exact pid after reading each command line: `ss -tnp` to port 11434 shows the clients; the watchdog respawns model-calling daemons, so a pid kill is temporary and the lasting stop is the service stop, which is the owner's (`! pkexec systemctl stop <unit>`). Free memory should recover to many GB; check it.
4. **Keep reviews going without the card.** Any cloud lane that is on takes queued reviews itself. For a hand carry set `CARRY_REVIEW_OLLAMA_URL` and `CARRY_REVIEW_MODEL` (carry.sh) to the cloud gateway so the review is real (check the votes line says real votes). With `AGENT_MANAGER_LANE_DOES_REVIEW=true` every lane can review as an ordinary task.
5. **Keep filing without the UI when the browser is gone.** A crash like this can also cost the browser connection. Owner exception 2026-12-17: while no browser is connected, Feature Forge entries and items may be filed through the routes the page calls: `POST /api/features` (needs `checked_for_duplicates` {slugs, tasks, reason}) and `POST /api/features/<slug>/checklist/items` {title, body, premium, deps}. Search first; still no Grill, Release or File. Say so in the report. Concerns: `POST /api/concerns`. Check `list_connected_browsers` first: a browser signed in under another account does not show.
6. **Get the card back (owner steps).** A card that fell off the bus needs a reboot. An unattended reboot can stop at the login screen; the dashboard stack, plugins and the passthrough VM do not start by themselves. After the reboot follow `session-startup`. A power-cycle without the owner present depends on BIOS wake or a smart plug (not set up as of 2026-12-17).
7. **After it is back**, in this order: model server healthy (`NRestarts` steady), switch the lanes on one at a time (owner's yes for cloud lanes), remove any temporary settings (for example a closed-port wording URL), restart lanes when idle, and file what got in the way (friction-report).
   [stays manual: the reboot and the sign-in are the owner's]

## Scripts
(none yet; the automatic handling is a queue task.)

## Learned
- 2026-12-17 (session 94ddf622): first run. Root cause was found by reading the model server's journal and the kernel log, not by blaming load; the cheapest early sign was reviews failing with connection refused and the model server's restart count rising.
- 2026-12-17: a worker that needs a model only for wording (the invisible-information sweep) can run with a closed-port local URL, so it takes no lease and loads nothing; check which workers can run template-only before switching them on during an outage.
- 2026-12-29 (session d770a02d): the card fell off the bus twice in one hour while headless browser tests ran on the same machine; one kernel line named the browser process. A match in time, not proof, but do not start a headless browser on a machine whose card runs the local model unless the card's device files are hidden from it. Look at the kernel log for Xid lines FIRST when the disk is suddenly 90%+ busy: a dead card makes the model server read the whole model into main memory again and again, which looks like a disk fault.
- 2026-12-29: compare the card's link width with what it can do (`current_link_width` against `max_link_width` under `/sys/bus/pci/devices/<address>/`): 1 lane of 16 points at the slot, riser or adapter, and is the owner's to look at.

## Automated
(none yet)
- 2026-12-29 (session 73162fd0): "low memory, slow disk, please restart" can BE a lost card: read `journalctl -k -b -1` for Xid 79 before the start-up loads the model again (launch.sh pre-warms the 35B). It had failed 15 minutes before the first restart and nobody looked, so it failed again 38 minutes after it.
- 2026-12-29 (session 73162fd0): boxed.sh hides processes, NOT the graphics card: a headless browser test in it can open /dev/nvidia0, and both card failures of that day happened while such a test ran. Until the fix is merged run no browser test (playwright, CHROMIUM_EXECUTABLE) on a machine whose card runs the local model. Read the process name in the Xid line: it names the program that was using the card.
- 2026-12-29 (session 73162fd0): a card watch that ends IS the alarm: read its output and tell the owner at once, never answer such a notice with nothing. After a second drop on the same day keep the card idle (its lane off, no launch.sh, which pre-warms the model on it) until the owner has looked at it: loading the model again gave a third drop within 15 minutes.
