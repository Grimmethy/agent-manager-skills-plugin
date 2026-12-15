#!/usr/bin/env python3
"""skill_usage_log.py: append-only JSONL log of skill update events.

Used by the skill update workflow to record what happened when a skill was
loaded and when an outcome was recorded. Every line is a JSON object with the
fields grill_id, skill, event, status, added_lines, dedup_of, ts. Lines are
never removed.

Usage:
    python3 scripts/skill_usage_log.py append <json-line>
    python3 scripts/skill_usage_log.py pending <skill>
    python3 scripts/skill_usage_log.py summary

The log path is read from the SKILL_USAGE_LOG environment variable. If it is
unset the script exits non-zero without creating any file.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

RECORD_FIELDS = ('grill_id', 'skill', 'event', 'status', 'added_lines',
                 'dedup_of', 'ts')
VALID_EVENTS = {'loaded', 'outcome'}
VALID_STATUSES = {'updated', 'no-new-lessons', 'duplicate', 'skipped'}

ENV_VAR = 'SKILL_USAGE_LOG'


def check_env_var():
    """Return the log path from SKILL_USAGE_LOG or exit non-zero if unset."""
    path = os.environ.get(ENV_VAR)
    if not path:
        print(f'Error: {ENV_VAR} is not set', file=sys.stderr)
        sys.exit(1)
    return path


def validate_record(record):
    """Raise ValueError if record is not a valid usage-log entry."""
    if not isinstance(record, dict):
        raise ValueError('record must be a dict')
    for field in RECORD_FIELDS:
        if field not in record:
            raise ValueError(f'missing field: {field}')
    if not isinstance(record['grill_id'], str):
        raise ValueError('grill_id must be a string')
    if not isinstance(record['skill'], str):
        raise ValueError('skill must be a string')
    if record['event'] not in VALID_EVENTS:
        raise ValueError(f'event must be one of {VALID_EVENTS}, got {record["event"]!r}')
    status = record['status']
    if status.startswith('refused:'):
        if len(status) <= len('refused:'):
            raise ValueError('refused status must have a reason after "refused:"')
    elif status not in VALID_STATUSES:
        raise ValueError(f'status must be one of {VALID_STATUSES | {"refused:<reason>"}}')
    if not isinstance(record['added_lines'], int) or isinstance(record['added_lines'], bool):
        raise ValueError('added_lines must be an int')
    if record['dedup_of'] is not None and not isinstance(record['dedup_of'], str):
        raise ValueError('dedup_of must be a string or null')
    if not isinstance(record['ts'], str):
        raise ValueError('ts must be a string')


def append_record(log_path, record):
    """Append one JSONL line to the log. Never rewrites the file."""
    validate_record(record)
    line = json.dumps(record, sort_keys=True) + '\n'
    with open(log_path, 'a', encoding='utf-8') as f:
        f.write(line)


def _read_records(log_path):
    """Yield every parsed record from the log file."""
    if not os.path.exists(log_path):
        return
    with open(log_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def pending_grills(log_path, skill):
    """Return a dict keyed by grill_id of grills with a loaded record but no outcome.

    For the given skill, scan the log and find every grill_id that has at least
    one record with event='loaded' and no record with event='outcome'. The
    returned dict maps grill_id -> True for each such grill.
    """
    loaded = set()
    completed = set()
    for rec in _read_records(log_path):
        if rec.get('skill') != skill:
            continue
        grill = rec.get('grill_id')
        if rec.get('event') == 'loaded':
            loaded.add(grill)
        elif rec.get('event') == 'outcome':
            completed.add(grill)
    return {grill: True for grill in loaded if grill not in completed}


def summary(log_path):
    """Return per-skill stats: loaded count and newest updated record.

    Returns a dict keyed by skill. Each value is either None (no records for
    that skill) or a dict with:
      - loaded_count: int
      - newest_updated: dict or None (the record with the latest ts among
        records with status='updated', or None if none exist)
    """
    by_skill = {}
    for rec in _read_records(log_path):
        skill = rec.get('skill')
        if skill not in by_skill:
            by_skill[skill] = {'loaded_count': 0, 'newest_updated': None}
        bucket = by_skill[skill]
        if rec.get('event') == 'loaded':
            bucket['loaded_count'] += 1
        if rec.get('status') == 'updated':
            current = bucket['newest_updated']
            if current is None or rec.get('ts', '') > current.get('ts', ''):
                bucket['newest_updated'] = rec
    return by_skill


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Append-only JSONL skill usage log')
    sub = parser.add_subparsers(dest='command')

    p_append = sub.add_parser('append', help='Append one record')
    p_append.add_argument('record', help='JSON object with record fields')
    p_append.set_defaults(func=_cmd_append)

    p_pending = sub.add_parser('pending', help='List grills waiting for outcome')
    p_pending.add_argument('skill', help='Skill name to check')
    p_pending.set_defaults(func=_cmd_pending)

    p_summary = sub.add_parser('summary', help='Per-skill summary')
    p_summary.set_defaults(func=_cmd_summary)

    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 2
    return args.func(args)


def _cmd_append(args):
    log_path = check_env_var()
    try:
        record = json.loads(args.record)
    except json.JSONDecodeError as exc:
        print(f'Error: invalid JSON: {exc}', file=sys.stderr)
        return 1
    append_record(log_path, record)
    return 0


def _cmd_pending(args):
    log_path = check_env_var()
    result = pending_grills(log_path, args.skill)
    for grill_id in sorted(result):
        print(grill_id)
    return 0


def _cmd_summary(args):
    log_path = check_env_var()
    result = summary(log_path)
    for skill in sorted(result):
        bucket = result[skill]
        print(f'{skill}: loaded_count={bucket["loaded_count"]}')
        if bucket['newest_updated'] is not None:
            u = bucket['newest_updated']
            print(f'  newest_updated: grill_id={u["grill_id"]} '
                  f'added_lines={u["added_lines"]} ts={u["ts"]}')
        else:
            print('  newest_updated: (none)')
    return 0


if __name__ == '__main__':
    sys.exit(main() or 0)
