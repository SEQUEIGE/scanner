#!/bin/sh
# Generates homeserver.yaml on first boot, then layers our overrides on top.
# Keeps secrets (the postgres password) out of the repo: the template in
# /homeserver-overrides.yaml is substituted into /data at container start,
# never committed.
set -eu

CONFIG=/data/homeserver.yaml
OVERRIDES_TEMPLATE=/homeserver-overrides.yaml
OVERRIDES=/data/homeserver-overrides.yaml

if [ ! -f "$CONFIG" ]; then
  python -m synapse.app.homeserver \
    --server-name="$SYNAPSE_SERVER_NAME" \
    --config-path="$CONFIG" \
    --generate-config \
    --report-stats=no
fi

sed "s/__POSTGRES_PASSWORD__/${POSTGRES_PASSWORD}/" "$OVERRIDES_TEMPLATE" > "$OVERRIDES"

exec python -m synapse.app.homeserver -c "$CONFIG" -c "$OVERRIDES"
