---
name: character-forge
description: Take a character in CharacterForge from a bare or half-made card to an entry full of pictures that can be used - check the card, agree a look, queue a test batch, then fill the slots. Use when the owner says "fill out this character", "populate the CharacterForge entry", "character creation", "render test images for X", or a character needs an avatar, emotes or reference art.
parents: [ceo]
---

# Character forge creation

## Purpose
Owner, 2026-12-14: "The goal here is to fully populate [the] character forge entry with images we can use. Character Forge Creation is going to need to be a skill. There are systems in place already and we need an easy way to handle them." The systems are CharacterForge (the card and its picture slots, ten per role), PromptForge (the render queue) and fill-forge-slots (the whole-library batch). This skill is the one-character path through them.

## Steps
1. **Find the entry.** Search CharacterForge before making a new one; a character has one entry. [stays manual: whether two names are one character]
2. **Check the card.** `forge_character.py check <slug>`. The keywords are what gets drawn: fix phrases an image model reads literally, and look for words that fight the wanted style. Change the card only with the owner's yes, and keep a copy of the old one. [automated by: character-creation-from-the-characterforge-entry-check-the-card-queue-a-test-batch-fill-the-slots: card check]
3. **Agree the look.** Name the style in words and compare with the art already on the entry. Say what the old art gets wrong and why before rendering more. [stays manual: the owner's taste]
4. **Queue a test batch.** `forge_character.py batch <slug> --name "test 1" --style "..." --negative "..."`: one picture per role, linked to the entry. Use `--drop` for card words that fight the style in this test. [automated by: character-creation-from-the-characterforge-entry-check-the-card-queue-a-test-batch-fill-the-slots: test batch button]
5. **Run the queue.** Rendering takes the GPU from the local models (lanes and the chat bot go quiet), so the owner says when. Run it from PromptForge's job queue. [stays manual: owner's GPU call]
6. **The owner looks.** Show a contact sheet and the entry. Change one thing at a time between tests and record what each change did under Learned. [stays manual: owner review]
7. **Fill the slots.** When the look is agreed, write it on the card, then queue the remaining slots, or use fill-forge-slots for many entries. Its never-reject, never-delete rule holds: the owner ranks and removes, which also frees slots held by old art. [automated by: character-creation-from-the-characterforge-entry-check-the-card-queue-a-test-batch-fill-the-slots: fill entry]
8. **Use the pictures.** Avatar, emotes and posts come from the owner's picks. Uploading anywhere needs the owner's yes, and anything sold needs the model's licence cleared first. [stays manual: outward-facing]

## Scripts
`scripts/forge_character.py` (`check`, `batch`, `label`; `--dry-run` shows the jobs without queuing). To fill an entry, or when certain pictures are wanted (emotes, poses), write a shots file (`[{"role", "label", "words"}]`) and pass `--shots`; after the run, `label <slug>` puts each shot's name on its picture. Set `CHARACTERFORGE_URL` when the forge does not answer on localhost.

## Learned
- 2026-12-14 (session 448952a0): "two heads tall", meant as chibi proportions, is the likely reason most of one character's art had two or three heads. Say "big head, small body".
- 2026-12-14 (session 448952a0): the forge's neutral preset is watercolor and it excludes cel shading and sharp digital lineart, so a flat sticker character rendered through it comes out painted. Name the style per batch.
- 2026-12-14 (session 448952a0): a card save (`POST /api/characters`) writes every known field from the request, so a partial body empties the rest. Read the whole card, change it, send it all back, and compare with the copy you kept.
- 2026-12-14 (session 448952a0): when the owner names existing art as the look: put it on the entry as approved, set it as the entry image and write the card's words from it. Words only approximate it (PromptForge has no reference-picture option).
- 2026-12-14 (session 448952a0): to clear an entry the owner asks to empty: copy its images folder first, remove each through the forge, and remove queued jobs that still carry the old words.
- 2026-12-14 (session 448952a0): a generic cast is a kind "group" entry with member entries (`group` field), a trade is an archetype in its faction with a form; objects (vehicles, equipment) go to ObjectForge and render to its images folder. The human form's keywords say "realistic proportions": drop it (`--drop`) for a chibi style. Pose words for people do not fit trees or animals: write the shots per kind.
- 2026-12-14 (session 448952a0): character cards and images are gitignored in the characterforge repo (no history, no second copy). After creating or rewriting cards, copy characters/ to {REPOS}/_content-backup/characterforge-characters/ until a real save system exists.
- 2026-12-26 (session 269144034009): a character a Discord member offers: collect all they said and posted by paging the channel for their messages, view pictures by loading the attachment addresses in one browser page (nothing saved; an SVG needs its text put in a blob first), and read their documents only for lines naming the character. Write the card in two parts, "from <member>" and "suggested, not agreed yet", name the member as owner, and say that our pictures are proposals: this member's document forbids unapproved art. Files: {WORK}/prof-ocarny-2026-12-26 (make.py for the card, mk2.py for a full suite of shots, ten per role).
- 2026-12-26: 'same as the other characters' = all ten slots of the eight roles, queued with `--shots`; mark the test pictures urgent so they render first in the same run. The listing `/api/characters` has the search fields; the answer ids come from data/questions.json (a list of sections).
- 2026-12-26 (session 269144034009): "crowned crane" and "crest" are drawn as a royal crown, and a bow tie brings a shirt: use "golden mohawk, fan of thin golden spikes on top of head" and put crown, tiara, hat, shirt, clothes in the negative. Side effects seen: "dandelion" also draws dandelions in the scene and "fan" draws a hand fan; leave both words out. Handed props (screwdriver, earbuds) are often ignored.
- 2026-12-27 (session 269144034009): "delete the bottom N of each category": sort as the page does (rank first, then file name; the API's own order differs), print the keep list, then DELETE each through the forge. Only a category the owner dragged has a rank, so say which categories went by file order. Deleted pictures stay in the trash one day; the render gallery keeps its own copy of every picture, so space is only half freed until those go too.
- 2026-12-27 (session 269144034009): ask for the member's own drawing BEFORE the first batch: 80 pictures missed the throat pouch and the crown shape that one reference showed. `gdk-pixbuf-thumbnailer -s 800 in.svg out.png` draws an SVG for viewing.
- 2026-12-27 (session 269144034009): before a "bottom N" prune, show the owner a sheet of what STAYS. File order puts the oldest test pictures first, so a prune by page order kept the first tests (no crown, two with a royal crown) and dropped the better later ones.
- 2026-12-27 (session 269144034009): grey crowned crane crown: "crowned" draws a royal crown, "fan" and "mohawk" a flat comb, "spiky hair" hair. "big round yellow dandelion puff on top of head" gave the right shape in a portrait; keep hats off it, and put "dandelion field, flower field" in the negative or it plants a meadow. The card's negative words apply to every shot: leave out the clothing words for outfit shots.
- 2026-12-27 (owner): by default leave a couple of old pictures per category between runs as references; for the owner this is a preference, not a rule. For members on the website it is a rule: at least 2 of the 10 in a category always stay filled, so nobody wipes a character again and again.

## Automated
(none yet)
