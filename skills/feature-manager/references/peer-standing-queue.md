# Standing queue and standing answers for a peer terminal (owner 2026-12-17: "Add the standing queue/answers to the skill and send it over")

Purpose: cut the peer terminal's idle time. It used to wait for the manager's next check-in after every question or finished piece (7 and 17 minute gaps seen). Give it this once; refresh the queue when it changes. Machine values are placeholders (P-22).

## Standing queue (work down it; when blocked on a merge or an answer, START THE NEXT ITEM, do not wait)
1. Finish the piece in progress (state it in the reply file).
2. Items waiting for a screen or wiring (merged logic modules with no screen): profession selector and colours, toggles, host control, approvals and Stop, context panel (screen half), hand-offs list, accounts screen. Each at 375 px, one item at a time, one repo per item.
3. Chat-restore: open or restore an archived chat (route plus button) as its own item on the chat-restore entry, then build it.
4. Wiki-link callers that live in the peer's repos (chat plugin context panel resolves links through the wikilink command): only after the wiki-link command's own fixes have merged; never edit the wikilink crate.
5. Mini row mount and other one-line fixes on the chat-layout entry.
6. When the list is empty: say so in one line in the reply file and pick the next unticked multi-chat item whose merged part has no screen; report which.

## Standing answers (take these without asking; say in the reply file which you used)
- A fact you can read in the code or the repo: answer it yourself.
- Which entry an item goes on: the closest existing entry (one repo per entry); say which and why. Search first (principle P-14).
- Reuse the existing route, module or entry; never build a second path (for example Stop all loops over the per-chat stop route).
- Friction: file it at once after the search, non-premium unless a step cannot be done; name any workaround you used.
- After a hand carry is pushed: record a hold verdict at once; the merge loop (or the manager through the readiness script) merges; you never merge.
- Tests: fakes only, run boxed, targeted files when the machine load is high; no real stop, kill, delete or restart under test.
- Live checks: at 375 px, list, confirm and cancel only; no real destructive action unless the owner asks.
- Static dashboard code: a page reload is enough; a plugin change needs the plugin restarted by the manager.
- A choice between a smaller and a bigger piece: the smaller one, merged on its own (the owner wants fewer hubs).

## Not yours (ask the manager, with the facts and your recommendation)
Money, permanent deletion, outward-facing steps, product or design choices, anything in review, merge, gate or permission code (principle P-21), and any limit, cap or timeout nobody asked for.
