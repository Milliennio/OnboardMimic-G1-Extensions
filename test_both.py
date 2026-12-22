from carry import Carry
from types import SimpleNamespace as S
import struct
for l,r in [(2,0),(0,2),(2,2),(1,2)]:
 c=Carry.__new__(Carry); c.reset(); c.clock=lambda:1.
 n=dict(hand=l,hand_ready=bool(l),hand_fault=False,right_hand=r,right_hand_ready=bool(r),right_hand_fault=False,held=False,arm_fault=False,can_capture=True)
 g=S(phase='active',mode_pending=False,input_mode='pose',policy_feedback=(1.,dict(mode='pose',playing=True,carry=n)),alive=lambda:True,robot=S(safe=lambda t:True),telemetry=lambda:{},stationary=lambda t:True,pose_reader=S(snapshot=lambda:dict(ready=True)),vr3pt=None,invalidate_input_lease=lambda:None,lease=S(stop=lambda:None))
 c.hand,c.right_hand=l,r
 assert c.status(g)['can_carry']
 c.action(g,'carry_planner')
 g.begin_mode=lambda m:setattr(g,'input_mode',m)
 c.tick(g,1.)
 n['held']=True;c.tick(g,1.02)
 assert g.input_mode=='planner' and c.arm==1 and not c.blocked
 pre='right_' if r else ''
 c.action(g,'dex3_'+pre+'open')
 c.tick(g,1.04)
 assert not c.blocked
 n[pre+'hand']=1;c.tick(g,1.06)
 assert not c.blocked and c.arm==1
 n[pre+'hand_fault']=True;c.tick(g,1.08)
 assert c.blocked
for mode in ['planner','pose']:
 for side in ['left','right']:
  c.reset();c.button_mode='enabled'
  n.update(hand=0,right_hand=0,hand_ready=True,right_hand_ready=True,hand_fault=False,right_hand_fault=False,held=False)
  g.input_mode=mode
  g.vr3pt=S(phase='off')
  g.vr3pt.tracking=S(button_frame=lambda now,k:dict(at=now,seq=i+1,stamp=i+1,session='session',x=k==side and 1<=i<4,y=k==side and i>=6,verified=True))
  for i in range(20):
   now=1+i*.05
   c.clock=lambda:now
   g.policy_feedback=(now,dict(carry=n,mode=mode,playing=True))
   c.poll_buttons(g,now)
   n.update(hand=c.hand,right_hand=c.right_hand)
   if i==4:assert (c.hand,c.right_hand)==((2,0) if side=='left' else (0,2))
  assert (c.hand,c.right_hand)==((1,0) if side=='left' else (0,1))
print('PASS left/right/both capture, release, fault and buttons')
