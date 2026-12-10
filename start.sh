#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"

if [ -x ".venv/bin/python" ]; then
    exec .venv/bin/python anzhi_hub.py "$@"
fi

if command -v python3 >/dev/null 2>&1; then
    exec python3 anzhi_hub.py "$@"
fi

echo "[安之 AI 海外社媒工作台] 需要先安装 Python 3.10+。" >&2
exit 1
