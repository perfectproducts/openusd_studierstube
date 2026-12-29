"""Isolated test of the two supplied milling DLLs, no controller, no project edits."""
from pathlib import Path
from fmpy import read_model_description,extract
from fmpy.fmi2 import FMU2Slave
from tempfile import TemporaryDirectory
import math,json
root=Path(__file__).resolve().parents[2]
def run(name,h,n,offset):
 claude=name=='Claude'
 path=root/('claude/fmu/dist/CNC_Milling_SDF.fmu' if claude else 'gpt/independent/Milling.fmu')
 md=read_model_description(str(path));refs={v.name:v.valueReference for v in md.modelVariables}
 with TemporaryDirectory() as td:
  extract(str(path),unzipdir=td)
  m=FMU2Slave(guid=md.guid,unzipDirectory=td,modelIdentifier=md.coSimulation.modelIdentifier,instanceName='probe')
  def put(**kw):m.setReal([refs[k] for k in kw],list(kw.values()))
  m.instantiate();m.setupExperiment(startTime=0);m.enterInitializationMode()
  if claude:put(stockMinX=-30,stockMaxX=30,stockMinY=-30,stockMaxY=30,stockMinZ=-20,stockMaxZ=0,voxelSize=h,toolRadius=5,cuttingLength=20,spindleSpeed=3000)
  else:put(width=60,length=60,thickness=20,pitch=h,radius=5,enabled=1)
  m.exitInitializationMode()
  key=refs['removedVolume' if claude else 'removed_mm3']
  t=0
  def step(x,z,dt):
   nonlocal t
   put(x=x,y=offset,z=z)
   m.doStep(currentCommunicationPoint=t,communicationStepSize=dt);t+=dt
   return m.getReal([key])[0]
  step(-40,8,1);assert step(-40,-6,1)==0
  for i in range(1,n+1):v=step(-40+40*i/n,-6,4/n)
  w=step(-40,-6,4)
  m.terminate();m.freeInstance()
  return dict(model=name,pitch=h,segments=n,offset=offset,mm3=v,pct_error=(v/exact-1)*100,recut_mm3=w-v)
exact=(30*10+math.pi*25/2)*6
data=[run(name,h,n,o) for h in (.4,.5) for n,o in [(1,0),(80,0),(80,h/2)] for name in ['Claude','GPT']]
print(json.dumps(dict(exact_mm3=exact,trials=data),indent=2))
