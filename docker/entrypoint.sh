#!/bin/sh
# Builds the synthetic demo corpus and index on first start, then serves. Set ATLAS_API_TOKENS (and
# ATLAS_REQUIRE_AUTH=1) before exposing this to anyone: without tokens the group header is trusted.
set -e
if [ ! -f data/.ready ]; then
  python -m atlas --config "$ATLAS_CONFIG" gen-corpus > /dev/null
  python -m atlas --config "$ATLAS_CONFIG" ingest > /dev/null
  touch data/.ready
fi
exec python -m atlas --config "$ATLAS_CONFIG" serve --host 0.0.0.0 --port "$PORT"