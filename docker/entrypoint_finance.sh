#!/bin/sh
# Finance Space: accounts come from the ATLAS_USERS_JSON secret (password hashes only), the model key from
# OPENROUTER_API_KEY. The index is rebuilt from the bundled corpus on every start (free Spaces have no disk).
set -e
if [ -z "$ATLAS_USERS_JSON" ]; then echo "ATLAS_USERS_JSON secret is missing; refusing to start without accounts"; exit 1; fi
mkdir -p data/finance
printf '%s' "$ATLAS_USERS_JSON" > data/finance/users.json
chmod 600 data/finance/users.json
echo "building the index (several minutes on the free CPU tier)..."
python -m atlas --config configs/space.toml ingest
echo "index ready; starting the server"
exec python -m atlas --config configs/space.toml serve --host 0.0.0.0 --port "$PORT"