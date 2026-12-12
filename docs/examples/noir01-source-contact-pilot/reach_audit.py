"""Necessary-condition check only: actual rig rest joint lengths vs actual mesh anchors.
No claim of solved skin pose, clearance, contact orientation, or human approval.
"""
import argparse,json,math,pathlib
import numpy as np

def length(x): return float(np.linalg.norm(x))
def bend(a,b,d):
 c=(a*a+b*b-d*d)/(2*a*b)
 if c < -1 or c > 1: return None
 return 180-math.degrees(math.acos(c))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('capture',type=pathlib.Path);p.add_argument('rest',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args()
 cap=json.loads(a.capture.read_text());rig=json.loads(a.rest.read_text());j={k:np.array(v) for k,v in rig['rest_positions_m'].items()};assert not cap['failures']
 # Seat-to-pelvis clearance and foot/palm target offsets are explicit estimates.
 # No leg/arm rescaling or stretching. Two-bone reach intervals only.
 seat_clearance=.12; wrist_back=.085; wrist_up=.018; sole_to_ball=.025
 body_offset=np.array([0,seat_clearance,.015]);angles=[]
 for pitch_deg in range(0,31):
  theta=math.radians(pitch_deg);r=np.array([[1,0,0],[0,math.cos(theta),-math.sin(theta)],[0,math.sin(theta),math.cos(theta)]])
  distances={};bends={};feasible=True
  for side,key in [('l','left'),('r','right')]:
   al=length(j['lowerarm_'+side]-j['upperarm_'+side]);bl=length(j['hand_'+side]-j['lowerarm_'+side]);ll=length(j['calf_'+side]-j['thigh_'+side]);ml=length(j['foot_'+side]-j['calf_'+side]);
   for row in cap['samples']:
    q={k:np.array(v) for k,v in row['anchors'].items()};pelvis=q['seat']+body_offset
    shoulder=pelvis+r@(j['upperarm_'+side]-j['pelvis']);hip=pelvis+j['thigh_'+side]-j['pelvis']
    wrist=q['grip_'+key]+np.array([0,wrist_up,-wrist_back]);ankle=q['foot_'+key]+j['foot_'+side]-j['ball_'+side]+np.array([0,sole_to_ball,0]);
    for tag,seg1,seg2,dist in [(key+'_arm',al,bl,length(wrist-shoulder)),(key+'_leg',ll,ml,length(ankle-hip))]:
     ang=bend(seg1,seg2,dist);distances.setdefault(tag,[]).append(dist)
     if ang is None:feasible=False;continue
     bends.setdefault(tag,[]).append(ang)
     if not 10<=ang<=150:feasible=False
  if feasible: angles.append((pitch_deg,distances,bends))
 if not angles:raise SystemExit('No feasible two-bone distance solution for stated assumptions')
 mid=angles[len(angles)//2]
 out={'scope':'necessary-condition reach only, not a rider fit','source_rig_sha256':rig['sha256'],'source_bike_sha256':cap['source_sha256'],'samples':len(cap['samples']),'feasible_pitch_deg':[x[0] for x in angles],'selected_pitch_deg':mid[0], 'distance_range_m':{k:[min(v),max(v)] for k,v in mid[1].items()},'bend_range_deg':{k:[min(v),max(v)] for k,v in mid[2].items()},'assumptions_m':{'seat_to_pelvis':seat_clearance,'wrist_backward':wrist_back,'wrist_up':wrist_up,'sole_to_ball':sole_to_ball,'pelvis_forward':.015},'not_run':['actual skinned pose in Godot','finger grip','foot orientation','seat compression','intersections/clearance','mount/dismount','dynamic road simulation']}
 a.out.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
