#!/usr/bin/env bash
# Read the live PICO feed in a second SDK client using the existing receiver.
set -euo pipefail
root="/home/unitree/yzp/onboardmimic/vr3pt-candidate"
parent="$(dirname "$root")"
docker=(/usr/bin/docker --config "$parent/config/docker")
options=()
if [[ "${1:-}" == --detach ]]; then
  options+=(--detach)
  shift
fi
test "$(id -u)" -ne 0
test ! -L "$root/capture"
mkdir -m 0700 -p "$root/capture"
exec sudo -S -p '' "${docker[@]}" run "${options[@]}" --rm --init --runtime runc \
  --mount type=bind,src=/home/unitree/yzp/onboardmimic/pico-xy-body-20261216-v1/candidate/receiver.py,dst=/receiver.py,readonly \
  --name onboardmimic-vr3pt-receiver --user "$(id -u):$(id -g)" \
  --env OM_COMPARE_BODY="${OM_COMPARE_BODY:-0}" \
  --label org.onboardmimic.role=vr3pt-candidate \
  --network container:onboardmimic-pico-yzp --cap-drop ALL \
  --security-opt no-new-privileges --env HOME=/capture \
  --log-opt max-size=10m --log-opt max-file=2 \
  --mount "type=bind,src=/home/unitree/yzp/onboardmimic/pico-xy-body-20261216-v1/dual-live/dual.py,dst=/read-three-points.py,readonly" \
  --mount "type=bind,src=$root/capture,dst=/capture" \
  onboardmimic-pico-receiver:yzp-vr3pt-tracking \
  python3 -B -u /read-three-points.py /capture/vr3pt-status.json "$@"
