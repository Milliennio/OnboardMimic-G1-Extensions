#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/project-env.sh"
pico="$OM_ROOT/OnboardMimic/onboardmimic/inputs/pico"
capture="$pico/runs/live"
mkdir -p "$capture"
chmod 0750 "$capture"

exec sudo -S -p '' /usr/bin/docker --config "$OM_ROOT/config/docker" run \
  --detach --rm --init --runtime runc \
  --name onboardmimic-pico-yzp \
  --user "$(id -u):$(id -g)" \
  --network bridge --publish G1_IP_HERE:63901:63901/tcp \
  --cap-drop ALL --security-opt no-new-privileges \
  --log-opt max-size=10m --log-opt max-file=2 \
  --env HOME=/capture --env PICO_CAPTURE_SECONDS=0 --env PICO_RECORD=0 \
  --mount "type=bind,src=$pico/devices.json,dst=/config/devices.json,readonly" \
  --mount "type=bind,src=$capture,dst=/capture" \
  onboardmimic-pico-receiver:yzp-v0.2.0 bash /app/container_capture.sh
