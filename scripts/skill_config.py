#!/usr/bin/env python3
"""skill_config.py (installed as `skill-config`): machine values for skill placeholders.

Skills in this repo name no machine, path, host or business (principle P-22). Where a step needs one it writes a
placeholder such as {REPOS} or {DASHBOARD}, and each machine fills it from ONE file outside the repo:
--config, else $SKILLS_CONFIG, else ~/.config/agent-manager-skills/config.toml (format: config.example.toml), table [placeholders].
A placeholder is {NAME} with NAME in capitals, digits and _ (starting with a capital); ${NAME} (shell) is never one.

  skill-config get NAME          print one value (exit 1: unknown name)
  skill-config show              NAME=value for every value
  skill-config env               export SKILL_<NAME>='value' lines, for: eval "$(skill-config env)"
  skill-config render FILE|-     the text with every known placeholder filled (unknown ones are kept and listed on stderr, exit 1)
  skill-config check FILE...     list the placeholders these files use that this machine's config lacks (exit 1 if any)
  skill-config install           link ~/.local/bin/skill-config to this script and create the config from the example if missing
Exit 2: the config file is missing or invalid. Python scripts import it: from skill_config import value; value('REPOS'),
or value('REPOS', missing='{REPOS}') to keep importing on a machine without config.
Standard library only.
"""
import argparse
import os
import re
import shlex
import shutil
import sys
import tomllib
from pathlib import Path

PLACEHOLDER = re.compile(r'(?<!\$)\{([A-Z][A-Z0-9_]*)\}')
DEFAULT = os.path.join('~', '.config', 'agent-manager-skills', 'config.toml')
HERE = Path(__file__).resolve().parent


class ConfigError(Exception):
    """The config is missing or invalid (exit 2)."""


def config_path(cli_path=None, env=None):
    env = os.environ if env is None else env
    return os.path.expanduser(cli_path or env.get('SKILLS_CONFIG') or DEFAULT)


def load(path=None, env=None):
    """-> {NAME: value} from [placeholders]. Raises ConfigError when the file is missing, invalid or holds a bad name."""
    p = config_path(path, env)
    try:
        with open(p, 'rb') as fh:
            data = tomllib.load(fh)
    except FileNotFoundError:
        raise ConfigError(f'config not found: {p} (run: skill-config install, then fill it)')
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise ConfigError(f'config {p} is not readable TOML: {e}')
    table = data.get('placeholders')
    if not isinstance(table, dict):
        raise ConfigError(f'config {p} has no [placeholders] table')
    out = {}
    for name, val in table.items():
        if not PLACEHOLDER.fullmatch('{' + name + '}') or not isinstance(val, str):
            raise ConfigError(f'config {p}: {name!r} must be a NAME in capitals with a text value')
        out[name] = val
    return out


def value(name, path=None, env=None, missing=None):
    """One value for a script; KeyError names the missing placeholder and ConfigError a missing config.
    With missing= (a skill script passes its own placeholder text, for example missing='{AM_REPO}') a machine with no config or
    no such name gets that text instead of an error, so the script still imports (tests, a fresh machine) and a path built from it
    names the placeholder to fill."""
    try:
        values = load(path, env)
    except ConfigError:
        if missing is not None:
            return missing
        raise
    if name not in values:
        if missing is not None:
            return missing
        raise KeyError(f'{name} is not in the skills config ({config_path(path, env)})')
    return values[name]


_REQUIRED = object()


def table_value(table, name, path=None, env=None, missing=_REQUIRED):
    """One value from any table of the config (value() reads only [placeholders]). Without missing= an absent name raises KeyError;
    with missing= (even None) that is returned instead. A missing or unreadable config counts as absent."""
    try:
        with open(config_path(path, env), 'rb') as fh:
            data = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        data = {}
    section = data.get(table)
    if isinstance(section, dict) and name in section:
        return section[name]
    if missing is _REQUIRED:
        raise KeyError(f'[{table}] {name} is not in the skills config')
    return missing


def used(text):
    return sorted(set(PLACEHOLDER.findall(text)))


def render(text, values):
    """-> (filled text, [unknown names])."""
    unknown = sorted({n for n in PLACEHOLDER.findall(text) if n not in values})
    return PLACEHOLDER.sub(lambda m: values.get(m.group(1), m.group(0)), text), unknown


def install(env=None, here=HERE):
    """Link ~/.local/bin/skill-config to this script and copy the example config when none exists. Returns messages; raises ConfigError on a foreign link."""
    env = os.environ if env is None else env
    home = Path(env.get('HOME') or os.path.expanduser('~'))
    script = here / 'skill_config.py'
    link = home / '.local' / 'bin' / 'skill-config'
    msgs = []
    if link.is_symlink() or link.exists():
        if not (link.is_symlink() and Path(os.path.realpath(link)) == script.resolve()):
            raise ConfigError(f'{link} exists and is not a link to {script}; nothing changed')
        msgs.append(f'{link} already links to {script}')
    else:
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(script)
        msgs.append(f'linked {link} -> {script}')
    cfg = Path(env['SKILLS_CONFIG']).expanduser() if env.get('SKILLS_CONFIG') else home / '.config' / 'agent-manager-skills' / 'config.toml'
    if cfg.exists():
        msgs.append(f'config kept: {cfg}')
    else:
        cfg.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(here.parent / 'config.example.toml', cfg)
        msgs.append(f'created {cfg} from config.example.toml: fill in this machine\'s values')
    return msgs


def read_input(name):
    return sys.stdin.read() if name == '-' else Path(name).read_text()


def main(argv=None, env=None):
    ap = argparse.ArgumentParser(prog='skill-config', description='Machine values for skill placeholders.')
    ap.add_argument('--config')
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('get').add_argument('name')
    sub.add_parser('show')
    sub.add_parser('env')
    sub.add_parser('render').add_argument('file')
    sub.add_parser('check').add_argument('files', nargs='+')
    sub.add_parser('install')
    args = ap.parse_args(argv)
    try:
        if args.cmd == 'install':
            for m in install(env):
                print(m)
            return 0
        values = load(args.config, env)
        if args.cmd == 'get':
            if args.name not in values:
                print(f'skill-config: unknown placeholder {args.name}; known: {", ".join(sorted(values))}', file=sys.stderr)
                return 1
            print(values[args.name])
        elif args.cmd == 'show':
            for k in sorted(values):
                print(f'{k}={values[k]}')
        elif args.cmd == 'env':
            for k in sorted(values):
                print(f'export SKILL_{k}={shlex.quote(values[k])}')
        elif args.cmd == 'render':
            text, unknown = render(read_input(args.file), values)
            sys.stdout.write(text)
            if unknown:
                print(f'skill-config: not in this machine\'s config: {", ".join(unknown)}', file=sys.stderr)
                return 1
        elif args.cmd == 'check':
            missing = {}
            for f in args.files:
                for n in used(Path(f).read_text()):
                    if n not in values:
                        missing.setdefault(n, []).append(f)
            for n, files in sorted(missing.items()):
                print(f'{n}: used by {", ".join(files)}')
            return 1 if missing else 0
    except ConfigError as e:
        print(f'skill-config: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
