#!/usr/bin/env python3
"""review_reason.py <record.json> <review.log>: print why a review did not approve.

The record's own blockedReason when it has one; otherwise the blockedReason (or reason) in the last JSON line of the review log
(the review prints its result there); otherwise a line telling the reader to open the log. Used by carry.sh.
"""
import json
import sys

NONE = '(none on the record or in the review log: read the review log)'


def last_json_reason(log_path):
    try:
        lines = open(log_path, errors='replace').read().splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        line = line.strip()
        if not line.startswith('{'):
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict):
            return obj.get('blockedReason') or obj.get('reason')
    return None


def reason(record_path, log_path):
    try:
        rec = json.load(open(record_path))
    except (OSError, ValueError):
        rec = {}
    return str(rec.get('blockedReason') or last_json_reason(log_path) or NONE)[:1500]


if __name__ == '__main__':
    print(reason(sys.argv[1], sys.argv[2]))
