#!/usr/bin/env python3
"""Append ONE investigated discard to the labelled-case ledger the grill-bot is calibrated on.

usage: append_case.py --project <label> --branch <agent/...> --sha <40 hex> --root-cause <class> [--signal <name> ...]
                      [--owner-decision discard|merge|other] [--bot-verdict merge|discard|none] [--evidence "one or two sentences"]
                      [--investigator "claude-code session"] [--ledger PATH] [--dry-run]

The ledger is JSON Lines: one case per (project, branch, sha); a later row for the same key replaces the meaning of the earlier one
(readers take the last). It only appends to that one file. It never touches a branch, a task record or a queue."""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402

DEFAULT_LEDGER = (value('REPOS', missing='{REPOS}') + '/feature-forge/features/'
                  'grill-bot-auto-grill-that-answers-as-the-owner/discard-cases.jsonl')
# The classes the first investigations found. A new class is allowed (use --allow-new-class) but must be named once here first.
ROOT_CAUSES = {
    'redo-hub-retired-partial': 'a Redo hub was retired after a blocked piece; only an early piece (often an unused helper) was left on a branch',
    'inert-addition': 'the branch adds code nothing calls',
    'failed-check-stale': 'a touched test or ratchet check fails on the branch and the branch is far behind main',
    'duplicate-of-sibling': 'another open branch solves the same problem',
    'rival-conflict': 'it conflicts with another open branch on the same files',
    'claimed-test-missing': 'the commit or task claims a test that the diff does not contain',
    'superseded-by-merged': 'the same change already merged through another branch',
    'partial-multi-site-policy': 'a policy meant for several sites is applied at only some of them',
    'new-test-failure': 'a covering test fails on the branch and not on the base (a regression the branch introduces)',
    'other': 'none of the above; say why in the evidence',
}
DECISIONS = ('discard', 'merge', 'other')
BOT = ('merge', 'discard', 'none')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--project', required=True)
    ap.add_argument('--branch', required=True)
    ap.add_argument('--sha', required=True)
    ap.add_argument('--root-cause', required=True)
    ap.add_argument('--signal', action='append', default=[])
    ap.add_argument('--owner-decision', default='discard')
    ap.add_argument('--bot-verdict', default='none')
    ap.add_argument('--evidence', default='')
    ap.add_argument('--investigator', default='claude-code session')
    ap.add_argument('--ledger', default=DEFAULT_LEDGER)
    ap.add_argument('--allow-new-class', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    if len(a.sha) != 40 or any(c not in '0123456789abcdef' for c in a.sha):
        sys.exit('--sha must be the 40-character head sha')
    if a.root_cause not in ROOT_CAUSES and not a.allow_new_class:
        sys.exit('unknown root cause %r; known: %s (add the class to ROOT_CAUSES first, then pass --allow-new-class once)' % (a.root_cause, ', '.join(ROOT_CAUSES)))
    if a.owner_decision not in DECISIONS or a.bot_verdict not in BOT:
        sys.exit('bad --owner-decision or --bot-verdict')
    if not a.evidence.strip():
        sys.exit('--evidence is required: the sentence that makes the label checkable')
    row = {'id': '%s|%s|%s' % (a.project, a.branch, a.sha[:12]), 'project': a.project, 'branch': a.branch, 'sha': a.sha,
           'root_cause': a.root_cause, 'signals': sorted(set(a.signal)), 'owner_decision': a.owner_decision,
           'bot_verdict': a.bot_verdict, 'evidence': a.evidence.strip(), 'source': 'investigate-discard',
           'investigator': a.investigator, 'at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
    if a.dry_run:
        print(json.dumps(row, indent=1))
        return
    os.makedirs(os.path.dirname(a.ledger), exist_ok=True)
    with open(a.ledger, 'a', encoding='utf-8') as handle:
        handle.write(json.dumps(row) + '\n')
        handle.flush()
    print('appended', row['id'], '->', a.ledger)


if __name__ == '__main__':
    main()
