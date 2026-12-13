#!/usr/bin/env python3
"""skill_commit.py: commit a session's small edits to one or more skills and push them, so every machine gets them.

Owner 2026-12-09: "if something is learned it should be pushed there [GitHub] instead"; small edits (Learned lines, step pointers,
wording) go straight to the branch, new skills and reshaping a skill stay tasks.

  skill_commit.py NAME... -m "what changed"   (NAME is a skill folder, or claude-md for the shared CLAUDE.md) [--repo R] [--remote origin] [--branch main] [--dry-run]

1. Takes only the changes under skills/<NAME>/ (anything else in the checkout is left as it is). No change: exit 0.
2. Privacy check on every changed text file and file name (scripts/push_check.py rules). A hit: nothing is committed, exit 1.
3. Commits them ("Skill <NAME>: <message>"), brings the branch level with the remote (fetch, then rebase the commit onto it, keeping
   other uncommitted work through --autostash) and pushes. The repo's pre-push hook, when installed, checks the whole tree again.
   A rebase conflict is aborted: the commit stays local, nothing is pushed, exit 1 with the reason.
Prints the pushed commit. Exit 2 when the privacy rules cannot be read or the repo is not usable. Standard library only.
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import push_check  # noqa: E402
import skill_config  # noqa: E402


class Stop(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def git(repo, *args, check=True):
    res = subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True)
    if check and res.returncode != 0:
        raise Stop(2, f'git {" ".join(args)} failed: {res.stderr.strip() or res.stdout.strip()}')
    return res


# Folders that are saved like a skill but do not live under skills/ (owner 2026-12-09: CLAUDE.md is the same on every node).
EXTRA = {'claude-md': 'claude-md'}


def spec(name):
    """The repo folder a NAME stands for: skills/<name>, or one of EXTRA."""
    return EXTRA.get(name, f'skills/{name}')


def changed_paths(repo, names):
    """Paths under each name's folder that differ from HEAD or are untracked (deletions included)."""
    specs = [spec(n) for n in names]
    out = git(repo, 'status', '--porcelain', '-z', '--untracked-files=all', '--', *specs).stdout
    paths = []
    entries = out.split('\0')
    i = 0
    while i < len(entries):
        e = entries[i]
        i += 1
        if not e:
            continue
        status, path = e[:2], e[3:]
        if status[0] in 'RC':
            i += 1  # the rename's source path follows
        paths.append(path)
    return sorted(set(paths))


def privacy_hits(repo, paths, rules):
    hits = []
    for rel in paths:
        hits += push_check.scan_text(rel, rules, rel)
        p = Path(repo) / rel
        if p.is_file():
            data = p.read_bytes()
            if b'\0' not in data:
                hits += push_check.scan_text(data.decode('utf-8', 'replace'), rules, rel)
    return hits


# How long the registry may take to answer, in seconds. The owner names the real value (P-9); this is a placeholder guess.
REGISTRY_TIMEOUT = 10


def registry_settings(config=None, env=None):
    """What this machine needs to report a pushed sha, from [agent_manager] in skill-config. The env names
    AGENT_MANAGER_NODE_URL and AGENT_MANAGER_NODE_TOKEN_FILE win over the config for the node URL and token file.
    None when this machine has no registry set up: nothing is recorded and nothing is said."""
    env = os.environ if env is None else env
    host = skill_config.table_value('agent_manager', 'registry_host', config, env, missing=None)
    node_id = skill_config.table_value('agent_manager', 'node_id', config, env, missing=None)
    if host is None and node_id is None:
        return None
    if host:
        return {'registry_host': True,
                'repo': skill_config.table_value('agent_manager', 'registry_repo', config, env),
                'by': skill_config.table_value('agent_manager', 'by', config, env, missing='skill-commit')}
    if node_id is None:
        raise KeyError('[agent_manager] node_id is not in the skills config')
    url = env.get('AGENT_MANAGER_NODE_URL') or skill_config.table_value('agent_manager', 'node_url', config, env)
    token_file = env.get('AGENT_MANAGER_NODE_TOKEN_FILE') or skill_config.table_value('agent_manager', 'node_token_file', config, env)
    parts = urllib.parse.urlsplit(url)
    return {'registry_host': False, 'node_id': node_id, 'registry': f'{parts.scheme}://{parts.netloc}',
            'token': Path(os.path.expanduser(token_file)).read_text().strip()}


def record_sha(sha, log, config=None, env=None):
    """Tell the registry the pushed skills sha: the registry CLI on the registry host, POST <registry>/skills-sha with this node's
    own token elsewhere. A failure is one warning line; it never raises, so the push's exit code stands."""
    try:
        s = registry_settings(config, env)
        if s is None:
            return
        if s['registry_host']:
            res = subprocess.run(['node', 'src/node-registry.js', 'skills-sha', sha, '--by', s['by']], cwd=s['repo'],
                                 capture_output=True, text=True, timeout=REGISTRY_TIMEOUT)
            if res.returncode != 0:
                raise RuntimeError(f'registry CLI exited {res.returncode}: {res.stderr.strip()}')
        else:
            body = json.dumps({'id': s['node_id'], 'sha': sha}).encode()
            req = urllib.request.Request(s['registry'] + '/skills-sha', data=body, method='POST',
                                         headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {s["token"]}'})
            with urllib.request.urlopen(req, timeout=REGISTRY_TIMEOUT) as resp:
                resp.read()
    except Exception as e:
        log(f'skill_commit: warning: the registry was not told the pushed sha {sha[:12]}: {type(e).__name__}: {str(e).replace(chr(10), " ")[:200]}')


def run(args, log):
    repo = Path(args.repo)
    for n in args.names:
        if not (repo / spec(n)).exists() and not git(repo, 'ls-files', '--', spec(n)).stdout.strip():
            raise Stop(1, f'{n}: no {spec(n)} in {repo}')
    paths = changed_paths(repo, args.names)
    if not paths:
        log('nothing to commit')
        return 0
    try:
        rules = push_check.load_rules(push_check.rules_path(args.rules))
    except push_check.CheckError as e:
        raise Stop(2, f'cannot check privacy: {e}')
    hits = privacy_hits(repo, paths, rules)
    if hits:
        for where, n, c, m in hits:
            log(f'{where}:{n}: [{c}] {push_check.show(c, m)}')
        raise Stop(1, f'{len(hits)} privacy hit(s): nothing committed. Use placeholders (skill-config) instead.')
    title = f'{"Skill " + ", ".join(args.names) if "claude-md" not in args.names else "Shared " + ", ".join(args.names)}: {args.message}'
    if args.dry_run:
        log(f'would commit {len(paths)} path(s) as "{title}" and push to {args.remote}/{args.branch}: {", ".join(paths)}')
        return 0
    git(repo, 'add', '-A', '--', *[spec(n) for n in args.names])
    git(repo, 'commit', '-q', '-m', title, '--', *[spec(n) for n in args.names])
    git(repo, 'fetch', '-q', args.remote, args.branch)
    rebase = git(repo, 'rebase', '-q', '--autostash', f'{args.remote}/{args.branch}', check=False)
    if rebase.returncode != 0:
        git(repo, 'rebase', '--abort', check=False)
        raise Stop(1, f'the remote changed the same lines; the commit stays local, nothing pushed: {rebase.stderr.strip() or rebase.stdout.strip()}')
    push = git(repo, 'push', '-q', args.remote, f'HEAD:{args.branch}', check=False)
    if push.returncode != 0:
        raise Stop(1, f'push refused; the commit stays local: {push.stderr.strip()}')
    sha = git(repo, 'rev-parse', 'HEAD').stdout.strip()
    log(f'pushed {sha[:12]} "{title}" ({len(paths)} path(s))')
    record_sha(sha, log)
    return 0


def main(argv=None, log=print):
    ap = argparse.ArgumentParser(description='Commit and push small edits to skills.')
    ap.add_argument('names', nargs='+')
    ap.add_argument('-m', '--message', required=True)
    ap.add_argument('--repo', default=str(HERE.parent))
    ap.add_argument('--remote', default='origin')
    ap.add_argument('--branch', default='main')
    ap.add_argument('--rules')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_intermixed_args(argv)
    try:
        return run(args, log)
    except Stop as e:
        log(f'skill_commit: {e}')
        return e.code


if __name__ == '__main__':
    sys.exit(main())
