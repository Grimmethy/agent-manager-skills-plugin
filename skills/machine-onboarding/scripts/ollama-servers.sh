#!/usr/bin/env bash
# Runs ON the new machine (as root or a user who can install Ollama).
# Installs Ollama if missing, pulls the model once, and starts N Ollama servers on 127.0.0.1:<BASE>.., one model copy each,
# so each becomes its own lane (the arbiter serializes calls per endpoint URL; separate servers = parallel lanes).
# Listens on 127.0.0.1 only: wok reaches it through tunnel.sh (rented) or, for a tailnet machine, set BIND to its tailnet IP.
#
#   ollama-servers.sh [N=1] [MODEL=ornith:35b] [BASE=11435] [BIND=127.0.0.1]
# N: about one server per 22 GB of GPU memory for ornith:35b at num_ctx 49152 (q8 KV cache). Re-running restarts the servers.
set -euo pipefail
N="${1:-1}"; MODEL="${2:-ornith:35b}"; BASE="${3:-11435}"; BIND="${4:-127.0.0.1}"
MODELS_DIR="${OLLAMA_MODELS_DIR:-$HOME/ollama-models}"; LOG_DIR="$HOME/ollama-logs"
mkdir -p "$MODELS_DIR" "$LOG_DIR"

echo "== GPU"
if command -v nvidia-smi >/dev/null; then nvidia-smi --query-gpu=name,memory.total --format=csv || true
elif command -v rocm-smi >/dev/null; then rocm-smi --showproductname --showmeminfo vram || true
elif command -v amd-smi >/dev/null; then amd-smi static --asic --vram || true
else echo "no GPU tool found (Ollama bundles its own libs, continuing)"; fi

echo "== Ollama"
command -v ollama >/dev/null || curl -fsSL https://ollama.com/install.sh | sh
systemctl disable --now ollama 2>/dev/null || true   # the installer's own :11434 service; we run our own servers
ollama --version

pkill -f "ollama serve" 2>/dev/null || true; sleep 2
for i in $(seq 0 $((N - 1))); do
  port=$((BASE + i))
  ( export OLLAMA_MODELS="$MODELS_DIR" OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 \
           OLLAMA_NUM_PARALLEL=1 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_KEEP_ALIVE=-1 OLLAMA_HOST="$BIND:$port"
    nohup ollama serve >"$LOG_DIR/ollama-$port.log" 2>&1 & )
done
sleep 5
OLLAMA_HOST="$BIND:$BASE" ollama pull "$MODEL"

ok=0
for i in $(seq 0 $((N - 1))); do
  port=$((BASE + i))
  if curl -fsS "http://$BIND:$port/api/tags" | grep -q "\"$MODEL\""; then echo "  $port ok"; ok=$((ok + 1)); else echo "  $port MISSING (see $LOG_DIR/ollama-$port.log)"; fi
done
echo "== $ok/$N servers ready. The model loads on the first call (the lane dry run), not here."
