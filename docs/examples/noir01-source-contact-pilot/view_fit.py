import json
from pathlib import Path
import numpy as np
import vtk
from scipy.spatial.transform import Rotation
from rig_motion import Rig,GLB
from refine_grip import HandFit
from validate_grip import poly
r=Rig('rider-neutral.glb');b=GLB('vinish-noir-candidate.glb');fits=[HandFit(r,b,s) for s in (1,-1)];params=json.load(open('grip-params.json'))['parameters']
for angle in (-15,0,15):
 for version in ('before','after'):
    r.pose(b,angle)
    if version=='after':
        for f in fits:f.apply(b,angle,np.array(params[f.s]))
    ren=vtk.vtkRenderer();ren.SetBackground(.075,.085,.11);win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.AddRenderer(ren);win.SetSize(900,600);win.SetMultiSamples(0)
    def actor(p,idx,color):
        m=vtk.vtkPolyDataMapper();m.SetInputData(poly(p,idx));a=vtk.vtkActor();a.SetMapper(m);a.GetProperty().SetColor(*color);a.GetProperty().SetAmbient(.25);a.GetProperty().SetDiffuse(.75);ren.AddActor(a)
    t=b.world['Fork'].copy();t[:3,:3]=t[:3,:3]@Rotation.from_rotvec([0,np.deg2rad(angle),0]).as_matrix()
    for name in b.nodes:
        if 'mesh' not in b.nodes[name]:continue
        w=b.world[name]
        if name=='Fork':w=t
        elif b.parent.get(name)=='Fork':w=t@b.local[name]
        for label,(mat,attrs) in b.surfaces(name).items():
            v=attrs['POSITION'].reshape(-1,3)@w[:3,:3].T+w[:3,3];color=mat.get('pbrMetallicRoughness',{}).get('baseColorFactor',[.5,.5,.5,1])[:3];actor(v,np.arange(len(v)).reshape(-1,3),color)
    for name in ('Eyebrows','Eyes','SuperHero_Male'):
        p,i=r.skin(name);actor(p,i,(.7,.64,.56))
    cam=ren.GetActiveCamera();cam.SetPosition(1.05,1.52,.98);cam.SetFocalPoint(0,1.06,.1);cam.SetViewUp(0,1,0);cam.ParallelProjectionOn();cam.SetParallelScale(.47);ren.ResetCameraClippingRange();win.Render();cap=vtk.vtkWindowToImageFilter();cap.SetInput(win);cap.Update();wr=vtk.vtkPNGWriter();wr.SetFileName(f'{angle}_{version}.png');wr.SetInputConnection(cap.GetOutputPort());wr.Write();win.Finalize()
