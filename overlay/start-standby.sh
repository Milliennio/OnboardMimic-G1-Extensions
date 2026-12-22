#!/usr/bin/env bash
set -euo pipefail
cd /home/unitree/yzp/onboardmimic
trap 'echo "启动检查失败，行号 $LINENO" >&2' ERR
exec 9>.standby.lock
flock -n 9
ip -4 addr show wlan0 | grep -q 'inet G1_IP_REGEX_HERE/'
systemctl --user link --runtime "$PWD"/config/planner-service-preview/onboardmimic-{bridge,console-connect,state-primary,state-relay,state-standby}.service "$PWD"/vr3pt-retest/service-preview/onboardmimic{,-console}.service
systemctl --user daemon-reload
systemctl --user start onboardmimic.service onboardmimic-console.service
for n in {1..20}; do
    if curl -fs -o /dev/null http://127.0.0.1:8769/api/controller; then break; fi
    sleep 1
done
status() {
    curl -fsS http://127.0.0.1:8769/api/controller | python3 -c 'import sys,json
a=json.load(sys.stdin)
print(a["state"],a["input_mode"],"tracking",a["vr3pt"]["tracking_ready"],"body",a["pico_pose_ready"])
sys.exit(0 if a["state"]=="stopped" else 1)'
}
status
sudo -S -v
docker_cmd=(sudo -n /usr/bin/docker --config "$PWD/config/docker")
running() {
    "${docker_cmd[@]}" inspect -f '{{.State.Running}}' "$1" 2>/dev/null | grep -qx true
}
running onboardmimic-pico-yzp || bash start-pico-receive.sh
running onboardmimic-vr3pt-receiver || bash vr3pt-candidate/reports/read-three-points.sh --detach
systemctl is-active --quiet xr-thor-robot-camera.service
start_unit() {
    if ! systemctl --user is-active --quiet "$1"; then
        systemd-run --user --unit="$1" --working-directory="$PWD/quick-g1" "$PWD/OnboardMimic/.venv/bin/python" -Bu "$2"
    fi
}
start_unit om-vision vision.py
start_unit om-quick-observe observe.py
if ! systemctl --user is-active --quiet om-radio-input; then
    systemd-run --user --collect --unit=om-radio-input --working-directory="$PWD/quick-g1" "$PWD/quick-g1/link-ee4d1e3b/radio" || echo "Radio unavailable"
fi
sleep 3
running onboardmimic-pico-yzp
running onboardmimic-vr3pt-receiver
for unit in onboardmimic onboardmimic-console om-vision om-quick-observe; do
    systemctl --user is-active "$unit"
done
for port in 63901 13579; do
    ss -Hltn "sport = :$port" | grep ":$port "
done
OnboardMimic/.venv/bin/python -B - <<'PY'
import zmq
s=zmq.Context.instance().socket(zmq.SUB)
s.setsockopt(zmq.SUBSCRIBE,b'')
s.connect('tcp://127.0.0.1:55555')
if not s.poll(4000) or not s.recv().startswith(bytes([255,216])):
    raise SystemExit("No TeleImager JPEG on 55555")
print("RGB JPEG OK")
PY
status
echo "Standby ready. Keep this SSH session open."
