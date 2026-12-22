import time,zmq,json,struct,msgpack,math
from pathlib import Path
s=zmq.Context().socket(zmq.SUB)
s.setsockopt(zmq.SUBSCRIBE,b'rt/lowstate')
s.connect('tcp://127.0.0.1:16660')
last=0
while True:
    _,data=s.recv_multipart()
    now=time.monotonic()
    if now-last<.05:continue
    last=now
    raw=bytes(msgpack.unpackb(data,raw=False).get('wireless_remote',[]))
    result={'at':now,'status':'无有效遥控报文'}
    if len(raw)==40 and raw[:2]==bytes([254,239]):
        keys,lx,rx,ry,trigger,ly=struct.unpack_from('<H5f',raw,2)
        if all(math.isfinite(x) and abs(x)<=1.1 for x in (lx,ly,rx,ry)):
            result.update(status='待校准 LX LY RX RY',axes=[round(x,2) for x in (lx,ly,rx,ry)],keys=keys)
    tmp=Path('rc.tmp')
    tmp.write_text(json.dumps(result))
    tmp.replace('rc.json')
