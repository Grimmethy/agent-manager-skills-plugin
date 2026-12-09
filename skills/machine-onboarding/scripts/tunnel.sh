#!/usr/bin/env bash
# Runs on wok, for RENTED (short-lived) machines (owner M3: long-lived machines join the tailnet instead).
# Holds one SSH connection forwarding wok 127.0.0.1:<LOCAL_BASE>.. -> machine 127.0.0.1:<REMOTE_BASE>.. (one port per model server),
# and reconnects by itself if the link drops. Stop: pkill -f "machine-onboarding/scripts/tunnel.sh"; pkill -f "<key path>"
#
#   tunnel.sh <user@host> <N> <local-base-port> [remote-base-port=11435] [key=~/.ssh/id_ed25519_<name>]
set -uo pipefail
DEST="${1:?usage: tunnel.sh <user@host> <N> <local-base-port> [remote-base-port] [key]}"
N="${2:?N}"
LOCAL_BASE="${3:?local base port}"
REMOTE_BASE="${4:-11435}"
KEY="${5:-}"
fwd=()
for i in $(seq 0 $((N - 1))); do fwd+=(-L "127.0.0.1:$((LOCAL_BASE + i)):127.0.0.1:$((REMOTE_BASE + i))"); done
keyopt=(); [ -n "$KEY" ] && keyopt=(-i "$KEY")

while true; do
  ssh -N "${keyopt[@]}" -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 -o ServerAliveCountMax=3 \
      -o StrictHostKeyChecking=accept-new "${fwd[@]}" "$DEST"
  echo "$(date -Is) tunnel to $DEST dropped (exit $?), reconnecting in 5 s" >&2
  sleep 5
done
