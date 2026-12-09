#!/usr/bin/env bash
# install_push_check.sh [repo]  -- install scripts/push_check.py as the pre-push hook of a git repo (default: the current one).
# Works for any repo (the privacy check is system-wide). The hook calls this checkout's push_check.py by its absolute path.
# Idempotent: our own hook is rewritten; a pre-push hook that is not ours is left alone and the script exits 1.
# Exit 0 installed, 1 refused (a foreign hook), 2 not a git repo.
set -u
repo=${1:-.}
here=$(cd "$(dirname "$0")" && pwd)
marker='# installed by agent-manager-skills-plugin scripts/install_push_check.sh'
top=$(git -C "$repo" rev-parse --show-toplevel 2>/dev/null) || { echo "install_push_check: $repo is not a git repo" >&2; exit 2; }
hooks=$(git -C "$top" rev-parse --git-path hooks)
case "$hooks" in /*) ;; *) hooks="$top/$hooks" ;; esac
hook="$hooks/pre-push"
if [ -e "$hook" ] && ! grep -qF "$marker" "$hook"; then
  echo "install_push_check: $hook exists and is not ours; nothing changed (merge it by hand)" >&2
  exit 1
fi
mkdir -p "$hooks"
cat > "$hook.tmp" <<EOF
#!/usr/bin/env bash
$marker
exec python3 "$here/push_check.py" --repo "\$(git rev-parse --show-toplevel)" --pre-push "\$@"
EOF
chmod +x "$hook.tmp" && mv "$hook.tmp" "$hook"
echo "install_push_check: $hook -> $here/push_check.py"
