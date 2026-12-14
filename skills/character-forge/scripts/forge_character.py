#!/usr/bin/env python3
'''Fill a CharacterForge entry with pictures, through the forges' own APIs.

  forge_character.py check <slug>                      what is on the card, what would mislead a render, free slots
  forge_character.py batch <slug> --name N --style S   queue one picture per role in PromptForge's render queue
        [--roles a,b] [--shots file.json] [--negative words] [--drop words] [--dry-run]
  forge_character.py label <slug>                      after a run, name each shot's picture on the entry

A shots file is a list of {"role", "label", "words"}: one picture each, so a named need (an emote, a pose) gets its own
slot and keeps its name.

`batch` only queues. Rendering starts when the owner runs the queue (it takes the GPU). Every picture is linked to the
entry for the owner to rank; nothing here rejects or deletes one.
CHARACTERFORGE_URL and PROMPTFORGE_URL say where the forges are.
'''
import argparse
import hashlib
import json
import os
import re
import sys
import urllib.parse
import urllib.request

# CharacterForge keeps at most this many pictures per role.
SLOTS = 10
ROLES = {
    'neutral-reference': 'standing, facing viewer, full body, neutral pose',
    'pose': 'standing, one hand on hip, full body',
    'action': '(waving:1.3), full body',
    'expression': 'portrait, head and shoulders, (laughing:1.3)',
    'outfit': 'standing, full body, wearing a scarf',
    'cameo-variant': 'sitting, full body',
    'storyboard-still': 'sitting at a desk, reading a paper',
    'other': 'portrait, head and shoulders, facing viewer',
}
QUALITY = 'masterpiece, best quality'
NEGATIVE = 'text, watermark, signature, multiple views, cropped, nude, naked, nsfw, blood'
# Phrases an image model draws literally: (pattern, what goes wrong, what to say instead).
TRAPS = (
    (r'\b(one|two|three|four|five|\d+) heads? tall\b', 'drawn as several heads', 'big head, small body'),
    (r'\b(character sheet|turnaround|reference sheet|multiple views)\b', 'drawn as several copies', 'full body'),
)


def base(name, default):
    return (os.environ.get(name) or default).rstrip('/')


def call(url, body=None, method=None):
    request = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode('utf-8'),
                                     headers={'Content-Type': 'application/json'}, method=method)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def traps(card):
    words = card.get('keywords') or ''
    return [(m.group(0), why, instead) for pattern, why, instead in TRAPS for m in re.finditer(pattern, words, re.I)]


def counts(images):
    found = {role: 0 for role in ROLES}
    for image in images:
        if image.get('role') in found:
            found[image['role']] += 1
    return found


def seed(slug, role, batch):
    return int(hashlib.sha256(f'{slug}|{role}|{batch}'.encode('utf-8')).hexdigest()[:8], 16)


def job(card, slug, role, batch, style, model, negative='', drop='', words=None, label=None):
    '''One queued picture. `drop` lists card phrases to leave out of this render (the card is not changed).'''
    skip = {w.strip().lower() for w in drop.split(',') if w.strip()}
    keywords = ', '.join(w.strip() for w in (card.get('keywords') or '').split(',')
                         if w.strip() and w.strip().lower() not in skip)
    return {
        'requester': f'character-forge-{slug}', 'purpose': f'{batch}: {label or role}', 'commercial': False, 'priority': 'normal',
        'needed_by': None, 'model': model['model'], 'width': 896, 'height': 1152,
        # The shot's own words go first, or the card's description drowns them.
        'positive': f'{QUALITY}, {words or ROLES[role]}, {keywords}, {style}',
        'negative': ', '.join(x for x in (NEGATIVE, card.get('negative_add') or '', negative) if x),
        'steps': int(model['steps']), 'cfg': float(model['cfg']), 'seeds': [seed(slug, label or role, batch)],
        'destination': {'kind': 'characterforge', 'slug': slug, 'role': role},
    }


def plan(card, slug, images, wanted, batch, style, model, negative='', drop='', waiting=()):
    '''Jobs for the wanted shots while their role has a free slot, and the shots left out. `waiting` lists roles already queued.

    A shot is a role name, or {"role", "label", "words"}.'''
    shots = [{'role': s} if isinstance(s, str) else s for s in wanted]
    unknown = [s.get('role') for s in shots if s.get('role') not in ROLES]
    if unknown:
        raise ValueError('unknown role: ' + ', '.join(str(r) for r in unknown))
    have = counts(images)
    for role in waiting:
        if role in have:
            have[role] += 1
    jobs, full = [], []
    for shot in shots:
        role = shot['role']
        if have[role] >= SLOTS:
            full.append(shot.get('label') or role)
            continue
        have[role] += 1
        jobs.append(job(card, slug, role, batch, style, model, negative, drop, shot.get('words'), shot.get('label')))
    return jobs, full


def queued_jobs(queue, slug, api):
    return api(f'{queue}/api/jobs?requester=character-forge-{slug}').get('jobs', [])


def labels(jobs, images):
    '''(image id, label) for every rendered picture still wearing its job number as its name.'''
    named = {j['id']: j.get('purpose', '').split(': ', 1)[-1] for j in jobs}
    found = []
    for image in images:
        source = image.get('source') if isinstance(image.get('source'), dict) else {}
        label = named.get(source.get('job'))
        if label and str(image.get('tag', '')).startswith('job-'):
            found.append((image['id'], label))
    return found


def main(argv=None, api=call):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('check', 'batch', 'label'))
    parser.add_argument('slug')
    parser.add_argument('--name', default='test batch')
    parser.add_argument('--style', default='')
    parser.add_argument('--roles', default=','.join(ROLES))
    parser.add_argument('--shots', default='')
    parser.add_argument('--negative', default='')
    parser.add_argument('--drop', default='')
    parser.add_argument('--model', default='divingIllustrious_nijiMutedColorVAE.safetensors')
    parser.add_argument('--steps', default='8')
    parser.add_argument('--cfg', default='4.5')
    parser.add_argument('--dry-run', action='store_true')
    a = parser.parse_args(argv)
    forge = base('CHARACTERFORGE_URL', 'http://localhost:7433')
    slug = urllib.parse.quote(a.slug, safe='')
    card = api(f'{forge}/api/characters/{slug}')
    images = api(f'{forge}/api/characters/{slug}/images').get('images', [])
    queue = base('PROMPTFORGE_URL', 'http://localhost:7430')
    if a.command == 'label':
        for image_id, label in labels(queued_jobs(queue, a.slug, api), images):
            api(f'{forge}/api/characters/{slug}/images/{image_id}', {'tag': label}, 'PATCH')
            print('labelled', label)
        return 0
    if a.command == 'check':
        print('keywords:', card.get('keywords') or '(none: this card cannot be rendered)')
        for found, why, instead in traps(card):
            print(f'trap: "{found}" is {why}; try "{instead}"')
        print('free slots:', ', '.join(f'{r} {SLOTS - n}' for r, n in counts(images).items()))
        return 0
    if not a.style.strip():
        raise ValueError('batch needs --style: say what the pictures should look like')
    if traps(card):
        raise ValueError('fix the card first (see check): ' + ', '.join(t[0] for t in traps(card)))
    if a.shots:
        with open(a.shots, encoding='utf-8') as handle:
            wanted = json.load(handle)
    else:
        wanted = [r.strip() for r in a.roles.split(',') if r.strip()]
    waiting = [j.get('destination', {}).get('role') for j in queued_jobs(queue, a.slug, api)
               if j.get('state') in ('queued', 'held', 'running')]
    jobs, full = plan(card, a.slug, images, wanted, a.name, a.style, {'model': a.model, 'steps': a.steps, 'cfg': a.cfg},
                      a.negative, a.drop, waiting)
    if full:
        print('no free slot, not queued:', ', '.join(full))
    for spec in jobs:
        if a.dry_run:
            print(json.dumps(spec))
        else:
            print('queued', api(f'{queue}/api/jobs', spec)['job']['id'], spec['destination']['role'])
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError) as error:
        print(f'error: {error}', file=sys.stderr)
        sys.exit(1)
