import socket,struct,threading,time,sys,zmq,gi
gi.require_version('Gst','1.0')
from gi.repository import Gst
Gst.init(None)
def read(f,n):
    b=f.read(n)
    if len(b)!=n: raise EOFError
    return b
def message(f):
    size=struct.unpack('>I',read(f,4))[0]
    if not 8<=size<=8192: raise ValueError(size)
    b=read(f,size)
    n=struct.unpack_from('<I',b)[0]
    if n>64 or n+8>size: raise ValueError(n)
    name=b[4:4+n].rstrip(bytes(1))
    data=b[8+n:]
    if len(data)!=struct.unpack_from('<I',b,4+n)[0]: raise ValueError('size')
    return name,data
def stream(peer,conf,stop):
    w,h,fps,rate,h265,mode,port=conf
    if not (320<=w<=3840 and 240<=h<=1280 and w*h<=4500000 and port==12345): raise ValueError(conf)
    codec='265' if h265 else '264'
    fps=max(1,min(30,fps))
    rate=max(2000000,min(rate,8000000))
    pipe=Gst.parse_launch(f'appsrc name=src is-live=true format=time do-timestamp=true caps=image/jpeg,framerate={fps}/1 ! jpegdec ! videoconvert ! video/x-raw,format=I420 ! tee name=t compositor name=m sink_1::xpos={w//2} ! video/x-raw,width={w},height={h},framerate={fps}/1 ! nvvidconv ! video/x-raw(memory:NVMM),format=NV12 ! nvv4l2h{codec}enc insert-sps-pps=true idrinterval=15 bitrate={rate} ! h{codec}parse ! video/x-h{codec},stream-format=byte-stream,alignment=au ! appsink name=dst sync=false max-buffers=2 drop=true '+ ' '.join(f't. ! queue max-size-buffers=2 leaky=downstream ! videoscale ! video/x-raw,width={w//2},height={h},pixel-aspect-ratio=1/1 ! m.sink_{i}' for i in range(2)))
    src=pipe.get_by_name('src')
    dst=pipe.get_by_name('dst')
    sub=zmq.Context.instance().socket(zmq.SUB)
    sub.setsockopt(zmq.CONFLATE,1)
    sub.setsockopt(zmq.SUBSCRIBE,b'')
    sub.connect('tcp://127.0.0.1:55555')
    conn=None
    try:
        if peer:
            for i in range(12):
                try:
                    conn=socket.create_connection((peer,port),.6)
                    break
                except OSError:
                    if stop.wait(.15):return
            if not conn:raise TimeoutError('PICO video port')
        pipe.set_state(Gst.State.PLAYING)
        deadline=time.monotonic()+6
        count=0
        while not stop.is_set():
            if not sub.poll(1200):raise TimeoutError('camera')
            data=sub.recv()
            src.emit('push-buffer',Gst.Buffer.new_wrapped(data))
            sample=dst.emit('try-pull-sample',15000000)
            err=pipe.get_bus().pop_filtered(Gst.MessageType.ERROR)
            if err:raise RuntimeError(err.parse_error())
            if time.monotonic()>deadline:raise TimeoutError('encoder')
            if not sample:continue
            deadline=time.monotonic()+2
            buf=sample.get_buffer()
            payload=buf.extract_dup(0,buf.get_size())
            packet=struct.pack('>I',len(payload))+payload
            if conn:conn.sendall(packet)
            count+=1
            if count==1:print('encoded',conf,len(packet),payload[:6],flush=True)
            if not peer and count>=8:return
    finally:
        if conn:conn.close()
        pipe.set_state(Gst.State.NULL)
        sub.close(0)
if __name__=='__main__':
    if '--test' in sys.argv:
        stream(None,(1280,480,30,4000000,0,0,12345),threading.Event())
        print('8 frames OK')
        sys.exit()
    stop=threading.Event()
    worker=None
    with socket.create_server(('G1_IP_HERE',13579)) as server:
        while True:
            c,(ip,_)=server.accept()
            with c:
                if ip!='PICO_IP_HERE':continue
                c.settimeout(20)
                try:
                    with c.makefile('rb') as f:
                        while True:
                            name,data=message(f)
                            print(name,len(data),flush=True)
                            if name not in (b'OPEN_CAMERA',b'CLOSE_CAMERA'):continue
                            stop.set()
                            if worker:worker.join(3)
                            if name==b'OPEN_CAMERA' and data[:2]==bytes.fromhex('cafe') and not (worker and worker.is_alive()):
                                conf=struct.unpack_from('<7i',data,3)
                                stop=threading.Event()
                                worker=threading.Thread(target=stream,args=(ip,conf,stop),daemon=True)
                                worker.start()
                except (EOFError,ValueError,OSError,struct.error) as exc:print(type(exc).__name__,flush=True)
