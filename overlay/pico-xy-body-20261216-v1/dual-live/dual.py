"""Receive three XRoboToolkit poses into a local JSON file. No robot SDK."""
import json
import os
from pathlib import Path
import sys
import time

import xrobotoolkit_sdk as sdk
from xrobotoolkit_sdk import _core


def main(path, duration=None):
    os.umask(0o077)
    path = Path(path)
    tmp = path.with_suffix('.pending')
    inputs = {'left': _core.get_left_tracking_sample,
              'right': _core.get_right_tracking_sample, 'head': _core.get_head_tracking_sample}
    streams = {}
    count = dict.fromkeys(inputs, 0)
    verified = dict.fromkeys(inputs, 0)
    from receiver import SDKReader, Monitor, ROLES, write_status
    monitor=Monitor(dict(roles=dict.fromkeys(ROLES,'')))
    reader=SDKReader(sdk)
    sdk.init()
    session = os.urandom(12).hex()
    buttons = None
    right_buttons = None
    observe_body = os.getenv('OM_COMPARE_BODY') == '1'
    body, next_check = None, 0.
    try:
        until = time.monotonic() + duration if duration else float('inf')
        while time.monotonic() < until:
            updated = False
            for role, read in inputs.items():
                stamp, pose, tracked = read()
                if stamp > 0 and stamp != streams.get(role, {}).get('stamp_ns'):
                    streams[role] = dict(stamp_ns=stamp, pose=list(pose),
                                         received_at=time.monotonic(), tracked=tracked)
                    count[role] += 1
                    if role == 'left':
                        buttons = None
                        try:
                            x, y = _core.get_X_button(), _core.get_Y_button()
                            if (type(x) is bool and type(y) is bool and
                                    _core.get_left_tracking_sample()[0] == stamp):
                                buttons = dict(session=session, seq=count[role],
                                               stamp=stamp, x=x, y=y)
                        except Exception as exc:
                            if count[role] % 500 == 1:
                                print('buttons unavailable:', type(exc).__name__)
                    if role == 'right':
                        right_buttons = None
                        try:
                            x, y = _core.get_A_button(), _core.get_B_button()
                            if (type(x) is bool and type(y) is bool and
                                    _core.get_right_tracking_sample()[0] == stamp):
                                right_buttons = dict(session=session, seq=count[role],
                                               stamp=stamp, x=x, y=y)
                        except Exception as exc:
                            if count[role] % 500 == 1:
                                print('right_buttons unavailable:', type(exc).__name__)
                    verified[role] += tracked is True
                    updated = True
            if updated:
                snapshot = dict(schema=1, streams=streams, buttons=buttons, right_buttons=right_buttons)
                if observe_body:
                    now = time.monotonic()
                    if now >= next_check:
                        next_check = now + .5
                        try:
                            body = dict(at=now, available=bool(_core.is_body_data_available()),
                                        stamp=int(_core.get_body_timestamp_ns()))
                        except Exception as exc:
                            body = dict(at=now, error=type(exc).__name__)
                    snapshot['body_probe'] = body
                tmp.write_text(json.dumps(snapshot, allow_nan=False))
                tmp.replace(path)
            try:
                state=monitor.ingest(reader.read(),time.monotonic())
                state.update(receiver_running=True,data_source="sdk",body_sdk=reader.diag)
                write_status(path.with_name("body-live.json"),state)
            except Exception as exc:
                if count["left"] % 100 == 1: print("body error",str(exc))
            time.sleep(.020)
    finally:
        path.unlink(missing_ok=True)
        tmp.unlink(missing_ok=True)
        sdk.close()
    print(json.dumps(dict(updates=count, tracked_samples=verified)))


if __name__ == '__main__':
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else None)
