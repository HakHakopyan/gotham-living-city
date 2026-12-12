import json, pathlib
P=pathlib.Path(__file__).parent
nodes=[]; ids={}; V='1.0.0'; prefix='pilot.vehicle.'
def node(name,compiler,params,parts=None):
    n=dict(id=prefix+name,version=V,kind='vehicle' if parts else 'element',compiler=compiler,output='mesh',parameters=params)
    if parts:n['parts']=parts
    assert name not in ids; ids[name]=n;nodes.append(n);return name

def box(name,w,d,h,b=0):
    q=dict(width_cm=w,depth_cm=d,height_cm=h)
    if b:q['bevel_cm']=b
    return node(name,'bevel-box/v1' if b else 'box/v1',q)
def loft(name,axis,segments,stations,power=2):
    q=dict(axis=axis,segments=segments,stations=len(stations),section_power=power)
    for i,(at,u,v,off) in enumerate(stations):
        for k,x in zip(['at_cm','radius_u_cm','radius_v_cm','offset_v_cm'],[at,u,v,off]):q[f'station_{i}_{k}']=x
    return node(name,'loft-profile/v1',q)
def part(role,name,x=0,y=0,z=0,mat=None,repeat=None):
    q=dict(role=role,ref=prefix+name+'@'+V,transform=dict(translation_cm=[x,y,z]))
    if mat:
        slots={'box/v1':['surface'],'bevel-box/v1':['surface','edge'],'loft-profile/v1':['surface','cap']}[ids[name]['compiler']]
        q['slots']={k:mat if isinstance(mat,str) else mat[k] for k in slots}
    if repeat:q['repeat']=dict(count=repeat[0],step_cm=repeat[1])
    return q
def assembly(name,parts):return node(name,'assembly/v1',{},parts)
# Tractor geometry: forward -Y, Z up, rest origin on ground. New candidate sizes, not engineering dimensions.
box('chassis',132,316,32,5);loft('hood',1,12,[(-91,37,48,0),(-75,47,51,0),(72,47,51,0),(91,42,45,0)],3.3)
box('grille',88,5,62,1);box('grille_bar',78,5,4,0);box('bumper',156,17,20,3)
box('floor',128,128,12,2);box('roof',142,148,14,4);box('pillar',7,7,116,1);box('cab_back',125,6,56,1);box('cab_front',125,6,49,1);box('frontglass',113,3,65,0);box('backglass',113,3,59,0)
box('side_sill',8,128,15,1);box('seatproxy',42,45,40,4);box('seatback',42,10,39,2)
loft('pipe',2,12,[(-45,5,5,0),(35,5,5,0),(45,7,7,0)]);loft('lamp',1,16,[(-6,13,13,0),(3,13,13,0),(8,11,11,0)]);box('hitch',44,38,19,3)
body=[part('chassis','chassis',0,0,85,'dark'),part('hood','hood',0,-64,140,{'surface':'ochre_loft_smooth','cap':'ochre'}),part('grille','grille',0,-157,133,'dark'),part('bars','grille_bar',0,-161,108,'ochre_edge',repeat=(11,[0,0,5])),part('bumper','bumper',0,-167,88,'ochre'),part('floor','floor',0,82,103,'ochre'),part('roof','roof',0,82,235,'ochre'),part('back','cab_back',0,145,137,'ochre'),part('front','cab_front',0,19,132,'ochre'),part('frontglass','frontglass',0,18,190,'glass'),part('backglass','backglass',0,146,193,'glass'),part('seat','seatproxy',0,100,130,'leather'),part('seatback','seatback',0,121,160,'leather'),part('exhaust','pipe',-31,-108,201,'steel_smooth'),part('lamp_l','lamp',-58,-158,116,{'surface':'steel_smooth','cap':'amber'}),part('lamp_r','lamp',58,-158,116,{'surface':'steel_smooth','cap':'amber'}),part('hitch','hitch',0,170,75,'dark')]
for j,x in enumerate([-60,60]):
    body += [part(f'pillar{j}{k}','pillar',x,y,171,'ochre') for k,y in enumerate([20,144])]
    body += [part(f'sill{j}','side_sill',x,82,112,'ochre')]
assembly('tractor_body',body)
# Door local hinge origin at front edge, +Y extends to rear. Both doors share identical mesh.
box('door_panel',6,111,53,1);box('door_frame_v',6,5,65,0);box('door_frame_h',6,111,5,0);box('door_glass',2,101,55,0);box('door_handle',9,14,5,1)
assembly('tractor_door',[part('panel','door_panel',0,55,28,'ochre'),part('glass','door_glass',0,55,84,'glass'),part('front','door_frame_v',0,3,84,'ochre'),part('rear','door_frame_v',0,108,84,'ochre'),part('upper','door_frame_h',0,55,116,'ochre'),part('lower','door_frame_h',0,55,53,'ochre'),part('handle','door_handle',0,96,55,'steel')])
# Belt static silhouette prototype: long top/bottom and rounded ends. End cylinders dark with visible outboard wheel faces.
box('belt_straight',46,222,10,2);loft('belt_end',0,20,[(-23,37,37,0),(23,37,37,0)]);box('tread',48,10,4,0)
assembly('tractor_belt',[part('upper','belt_straight',0,0,67,'track'),part('lower','belt_straight',0,0,5,'track'),part('front','belt_end',0,-111,36,'track_smooth'),part('rear','belt_end',0,111,36,'track_smooth'),part('tread_top','tread',0,-105,74,'track_edge',repeat=(22,[0,10,0])),part('tread_bottom','tread',0,-105,0,'track_edge',repeat=(22,[0,10,0]))])
loft('big_roller',0,20,[(-6,29,29,0),(6,29,29,0)]);loft('hub',0,16,[(-3,12,12,0),(3,12,12,0)])
assembly('tractor_roller',[part('rim','big_roller',0,0,0,{'surface':'steel_smooth','cap':'ochre'}),part('hub_l','hub',-8,0,0,'dark'),part('hub_r','hub',8,0,0,'dark')])
loft('small_roller',0,16,[(-5,17,17,0),(5,17,17,0)])
assembly('tractor_small_roller',[part('rim','small_roller',0,0,0,{'surface':'steel_smooth','cap':'ochre'}),part('hub_l','hub',-7,0,0,'dark'),part('hub_r','hub',7,0,0,'dark')])
# Whole diagnostic view assembles parts; production must retain separate GLBs.
tract=[part('body','tractor_body'),part('door_l','tractor_door',-64,22,116),part('door_r','tractor_door',64,22,116)]
for j,x in enumerate([-86,86]):
    tract+=[part(f'belt{j}','tractor_belt',x,0,2)]
    for k,y in enumerate([-111,111]):tract+=[part(f'roller{j}{k}','tractor_roller',x+(-1 if j==0 else 1)*23,y,38)]
    for k,y in enumerate([-70,-23,23,70]):tract+=[part(f'small{j}{k}','tractor_small_roller',x+(-1 if j==0 else 1)*23,y,22)]
assembly('tractor_closed',tract)
# Motorcycle neutral mechanical pilot from parent board only. No own approved leaf sheet.
loft('bike_tire',0,24,[(-6,27,27,0),(-4,30,30,0),(4,30,30,0),(6,27,27,0)]);loft('bike_rim',0,20,[(-7,23,23,0),(7,23,23,0)]);loft('bike_hub',0,16,[(-9,8,8,0),(9,8,8,0)])
assembly('bike_wheel',[part('tire','bike_tire',0,0,0,'rubber_loft_smooth'),part('rim','bike_rim',0,0,0,{'surface':'steel_smooth','cap':'dark'}),part('hub','bike_hub',0,0,0,'steel_smooth')])
loft('bike_tank',1,16,[(-29,9,10,0),(-15,16,15,0),(15,17,14,0),(28,8,8,0)],2.3);loft('bike_engine',0,12,[(-16,18,17,0),(16,18,17,0)],2.5)
box('bike_seat',27,53,10,4);box('bike_frame_rail',7,112,9,2);box('bike_frame_upright',9,9,38,2);box('bike_peg',46,8,7,2);box('bike_exhaust',6,95,6,2);box('bike_fender',15,38,7,2)
assembly('bike_body',[part('frame_l','bike_frame_rail',-12,0,47,'dark'),part('frame_r','bike_frame_rail',12,0,47,'dark'),part('upright','bike_frame_upright',0,-30,65,'dark'),part('tank','bike_tank',0,-22,82,{'surface':'wine_loft_smooth','cap':'wine'}),part('engine','bike_engine',0,-1,50,{'surface':'steel_smooth','cap':'steel'}),part('seat','bike_seat',0,30,83,'leather'),part('pegs','bike_peg',0,7,43,'dark'),part('exhaust','bike_exhaust',17,12,36,'steel'),part('rear_fender','bike_fender',0,70,62,'wine')])
# Steering local origin near headstock; fork descends forward using loft offset in longitudinal Y.
loft('fork_leg',2,12,[(-62,4,4,-21),(-30,4,4,-11),(0,4,4,0)]);box('bar',62,5,6,1);box('grip',14,7,7,2);loft('bike_lamp',1,16,[(-9,10,10,0),(2,10,10,0),(7,7,7,0)])
assembly('bike_steering',[part('fork_l','fork_leg',-10,0,0,'steel_smooth'),part('fork_r','fork_leg',10,0,0,'steel_smooth'),part('bar','bar',0,0,10,'steel'),part('grip_l','grip',-25,0,10,'rubber'),part('grip_r','grip',25,0,10,'rubber'),part('lamp','bike_lamp',0,-8,-10,{'surface':'steel_smooth','cap':'amber'}),part('fender','bike_fender',0,-21,-27,'wine')])
assembly('motorcycle_closed',[part('body','bike_body'),part('rear','bike_wheel',0,68,30),part('front','bike_wheel',0,-78,30),part('steering','bike_steering',0,-57,92)])
roots=['tractor_body','tractor_door','tractor_belt','tractor_roller','tractor_small_roller','bike_body','bike_wheel','bike_steering','tractor_closed','motorcycle_closed']
cat=dict(schema=2,units='cm',nodes=nodes,roots=[prefix+n+'@'+V for n in roots]);(P/'catalog.json').write_text(json.dumps(cat,separators=(',',':'))+'\n')
def material(color,worn,oxide,rough,metal,wear=.035,dirt=.065,patina=.05):return dict(color=color,worn_color=worn,patina_color=oxide,roughness=rough,metallic=metal,edge_wear=wear,touch_wear=.01,dirt=dirt,patina=patina,contact=.015,relief=.006,expose_metal=.15,edge_width_cm=.65,scratch=0,chip=0,runoff=0)
m={}
for names,params in [(('ochre','ochre_edge','ochre_loft_smooth'),('#9E7135','#D9A85F','#63513F',.68,.14)),(('wine','wine_loft_smooth'),('#583044','#A17677','#403046',.58,.12)),(('dark',),('#272A35','#68626B','#393847',.8,.14)),(('track','track_smooth','track_edge'),('#423D46','#877065','#554B4B',.86,.28)),(('steel','steel_smooth'),('#67616A','#A9A2A0','#45454F',.66,.35)),(('glass',),('#3E465F','#777792','#33384A',.28,.05,0,0,0)),(('rubber','rubber_loft_smooth'),('#22232D','#5B5663','#393642',.92,0)),(('amber',),('#E6B66C','#EBC88C','#B78D62',.44,.05,0,0,0)),(('leather',),('#382A34','#6D5350','#493747',.89,0))]:
    for n in names:m[n]=material(*params)
(P/'appearance.json').write_text(json.dumps(dict(schema=1,kind='vehicle',seed=3403,age_years=12,materials=m),separators=(',',':'))+'\n')
(P/'parts.json').write_text(json.dumps(dict(schema=1,scope='diagnostic_only',units='cm',coordinate='right-handed Z up, forward -Y',tractor=dict(body='tractor_body',door=dict(resource='tractor_door',left=[-64,22,116],right=[64,22,116],axis=[0,0,1],left_degrees=65,right_degrees=-65),belt=dict(resource='tractor_belt',left=[-86,0,2],right=[86,0,2],phase='NOT_IMPLEMENTED'),roller_axis=[1,0,0],driver_seat_anchor=[0,100,150],exhaust_anchor=[-31,-108,246]),motorcycle=dict(body='bike_body',wheel='bike_wheel',radius_cm=30,rear=[0,68,30],front=[0,-78,30],wheel_axis=[1,0,0],steering='bike_steering',steering_anchor=[0,-57,92],seat_anchor=[0,30,88],hand_anchors=[[-25,-57,102],[25,-57,102]],foot_anchors=[[-23,7,43],[23,7,43]],reference_status='BLOCKED_REFERENCE'),motion_status='NOT_IMPLEMENTED'),indent=2)+'\n')
