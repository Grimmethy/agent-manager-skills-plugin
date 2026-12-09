#!/usr/bin/env bash
# Before driving a UI: find native browser dialogs in its source. A prompt(), confirm() or alert() freezes every
# further extension command until a person dismisses it. Usage: dialog_audit.sh <dir-or-file> [more paths]
set -u
[ $# -ge 1 ] || { echo "usage: dialog_audit.sh <path>..."; exit 2; }
hits=$(grep -rnE --include='*.html' --include='*.js' --include='*.mjs' --include='*.jsx' --include='*.ts' --include='*.tsx' \
  --exclude-dir=node_modules --exclude-dir=.venv --exclude-dir=.git '(^|[^.\w])(window\.)?(prompt|confirm|alert)\(' "$@" 2>/dev/null | grep -v -E '^\S+:[0-9]+:\s*(//|\*)' || true)
if [ -z "$hits" ]; then echo "no native dialogs found"; else echo "NATIVE DIALOGS (each one will block the extension):"; echo "$hits" | cut -c1-200; fi
