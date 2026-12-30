import re,sys,os,ctypes as ct
import numpy as np, trimesh
from scipy.ndimage import distance_transform_edt
from skimage.measure import marching_cubes
from fmpy import extract,read_model_description
from fmpy.fmi2 import FMU2Slave
from pathlib import Path
def parse(file):
 lines=[re.sub(r'^\d+\s+','',s.split(';')[0].strip().upper()) for s in Path(file).read_text(encoding='utf-8-sig').splitlines()]
 tools={};pos=np.array([0.,0.,8.]);feed=0;rpm=0;on=False;marks={};moves=[];r=0
 def val(s,k):
  return float(re.search(r'\b'+k+r'([-+]?\d*\.?\d+)',s)[1])
 for i,s in enumerate(lines):
  if s.startswith('LBL '):marks[s.split()[1]]=i
  if s.startswith('CALL LBL '):
   _,_,key,_,n=s.split()
   if key not in marks or marks[key]>=i:raise ValueError(s)
   lines[i:i+1]=lines[marks[key]+1:i]*int(n.split('/')[0])
 for s in lines:
  if not s or s.startswith(('BEGIN PGM','END PGM','LBL ')):continue
  if s.startswith('BLK FORM'):
   a=np.array([val(s,k) for k in 'XYZ'])
   if '0.1 ' in s:lo=a
   else:hi=a
  elif s.startswith('TOOL DEF'):tools[s.split()[2]]=val(s,'R')
  elif s.startswith('TOOL CALL'):
   r=tools[s.split()[2]];rpm=val(s,'S')
   if not 55<=rpm<=5000 or r<=0:raise ValueError(s)
  elif s.startswith('L '):
   dst=pos.copy();rapid=False
   for w in s.split()[1:]:
    if w=='R0':continue
    elif w=='M3':on=True
    elif w in ('M2','M5','M30'):on=False
    elif w=='FMAX':rapid=True
    elif w.startswith('F'):feed=float(w[1:])
    elif re.fullmatch(r'I?[XYZ][-+]?\d*\.?\d+',w):
     k='XYZ'.index(w.lstrip('I')[0]);dst[k]=(pos[k] if w.startswith('I') else 0)+val(w.lstrip('I'),'XYZ'[k])
    else:raise ValueError(w)
   d=np.linalg.norm(dst-pos)
   if d:
    limit=max(abs(dst-pos)/[6000,6000,4000])
    f=d/limit if rapid else min(feed,d/limit)
    if f<=0 or not r:raise ValueError(s)
    moves.append((dst,f,r,rpm if on else 0,d*60/f));pos=dst
  else:raise ValueError(s)
 if not np.allclose(lo[:2],-hi[:2]) or hi[2]!=0:raise ValueError('Center stock XY and set top Z=0')
 return hi-lo,moves
def load(name,params=None):
 file=name+'.fmu';md=read_model_description(file)
 folder=extract(file)
 m=FMU2Slave(guid=md.guid,unzipDirectory=folder,modelIdentifier=name,instanceName=name)
 m.instantiate();m.setupExperiment(startTime=0);m.enterInitializationMode()
 if params:m.setReal([8,9,10,11],params)
 m.exitInitializationMode()
 return m,folder
def surface(a,h,size):
 v,f,*_=marching_cubes(a,0,allow_degenerate=False)
 mesh=trimesh.Trimesh((v[:,::-1]-1.5)*h-size*[.5,.5,1],f,process=False)
 if mesh.volume<0:mesh.invert()
 return mesh
if __name__=='__main__':
 program=os.path.relpath(sys.argv[1] if len(sys.argv)>1 else 'Fir.H').replace(chr(92),'/')
 size,moves=parse(program)
 h=float(sys.argv[2]) if len(sys.argv)>2 else .5
 c,cd=load('Controller');m,md=load('Milling',[*size,h])
 ptr=m.dll.grid;ptr.argtypes=[ct.c_void_p];ptr.restype=ct.POINTER(ct.c_float)
 shape=tuple((np.ceil(size[::-1]/h).astype(int)+4).tolist())
 field=np.ctypeslib.as_array(ptr(m.component),shape)
 if len(sys.argv)>3:
  stock=trimesh.load_mesh(sys.argv[3])
  if not stock.is_volume:raise ValueError('Expected closed solid')
  if (stock.bounds[0]<-size*[.5,.5,1]-1e-5).any() or (stock.bounds[1]>size*[.5,.5,0]+1e-5).any():raise ValueError('Mesh outside BLK FORM')
  stock.apply_translation(size*[.5,.5,1]-h*.5)
  vox=stock.voxelized(h).fill()
  mask=np.zeros(shape,bool)
  idx=np.rint(vox.points/h+2).astype(int)
  mask[tuple(idx.clip(2,np.array(shape[::-1])-3).T[::-1])]=True
  field[:]=(distance_transform_edt(~mask)-distance_transform_edt(mask))*h
 initial=int((field<0).sum())*h**3
 t=0;total=sum(a[-1] for a in moves);track=[[0,0,0,8,moves[0][2],0,0]];frames=[];snap=[];angle=0
 def capture():
  frames.append(np.where((field<0).any(axis=0),shape[0]-1-(field[::-1]<0).argmax(axis=0),0).astype('uint16'))
  if (len(frames)-1)%10==0:snap.append(field[::2,::2,::2].copy())
 capture()
 for dst,f,r,rpm,duration in moves:
  c.setReal([0,1,2,3],[*dst,f])
  end=t+duration
  while end-t>1e-10:
   target=min(end,total*len(frames)/400);dt=target-t
   c.doStep(currentCommunicationPoint=t,communicationStepSize=dt)
   p=c.getReal([4,5,6])
   m.setReal([0,1,2,3,12],[*p,float(rpm>0),r])
   m.doStep(currentCommunicationPoint=t,communicationStepSize=dt)
   angle+=rpm*6*dt;t=target
   track.append([t,*p,r,rpm,angle])
   if t>=total*len(frames)/400-1e-9:capture()
  assert np.allclose(p,dst), (p,dst)
 mesh=surface(field,h,size)
 stats=dict(blocks=len(moves),seconds=t,initial_mm3=initial,removed_mm3=m.getReal([7])[0],mesh_mm3=mesh.volume,closed=mesh.is_volume,pitch=h)
 print(stats)
 np.savez_compressed('run.npz',program=program,track=track,frames=frames,snap=snap,h=h,size=size,vertices=mesh.vertices,faces=mesh.faces)
 for obj,folder in [(c,cd),(m,md)]:
  obj.terminate();obj.freeInstance()
  import shutil
  shutil.rmtree(folder)


