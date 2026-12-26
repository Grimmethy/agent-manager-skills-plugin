#!/usr/bin/env python3
"""facts.py FILE: real use and activity for candidate projects. Each line of FILE is `npm NAME` or `gh OWNER/REPO`.

Prints one JSON object per line: downloads a week, last release, and for the GitHub repo stars, last push, language, licence,
archived and fork. A fact that could not be read is null and named in `problems`, never shown as 0. Reads only.
"""
import json
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

FIELDS = ('stargazers_count', 'pushed_at', 'language', 'archived', 'fork')


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'prior-art-facts'})
    with urllib.request.urlopen(req, timeout=20) as res:
        return json.load(res)


def github_name(address):
    m = re.search(r'github\.com[/:]([\w.-]+/[\w.-]+?)(?:\.git)?(?:[/#].*)?$', address or '')
    return m.group(1) if m else None


def github_facts(repo, run=subprocess.run):
    res = run(['gh', 'api', f'repos/{repo}'], capture_output=True, text=True, timeout=30)
    if res.returncode != 0:
        raise OSError(f'gh: {res.stderr.strip()[:80]}')
    data = json.loads(res.stdout)
    out = {k: data.get(k) for k in FIELDS}
    out['license'] = (data.get('license') or {}).get('spdx_id')
    return out


def facts(kind, name, fetch=get, gh=github_facts):
    row = {'kind': kind, 'name': name, 'downloadsWeek': None, 'lastRelease': None, 'repo': name if kind == 'gh' else None, 'problems': []}
    if kind == 'npm':
        try:
            pkg = fetch('https://registry.npmjs.org/' + urllib.parse.quote(name, safe='@'))
            row['lastRelease'] = (pkg.get('time') or {}).get('modified')
            source = pkg.get('repository')
            row['repo'] = github_name(source.get('url') if isinstance(source, dict) else source)
        except (OSError, ValueError) as err:
            row['problems'].append(f'registry: {err}')
        try:
            row['downloadsWeek'] = fetch('https://api.npmjs.org/downloads/point/last-week/' + name).get('downloads')
        except (OSError, ValueError) as err:
            row['problems'].append(f'downloads: {err}')
    if row['repo']:
        try:
            row.update(gh(row['repo']))
        except (OSError, ValueError, subprocess.SubprocessError) as err:
            row['problems'].append(str(err))
    return row


def main(argv):
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    with open(argv[0], encoding='utf-8') as fh:
        for line in fh:
            parts = line.split()
            if len(parts) == 2 and parts[0] in ('npm', 'gh'):
                print(json.dumps(facts(*parts)), flush=True)
            elif parts:
                print(f'skipped: {line.strip()}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
