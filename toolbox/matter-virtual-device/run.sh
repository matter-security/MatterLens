#!/usr/bin/env bash
set -euo pipefail

device_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$device_dir"

if [[ ! -d node_modules/@matter/main ]]; then
    npm ci
fi

exec npm start -- --storage-path="$device_dir/.matter-storage" "$@"
