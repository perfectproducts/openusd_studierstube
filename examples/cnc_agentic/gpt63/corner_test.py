from pathlib import Path
import tempfile,json,sys,math,numpy as np
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'claude'),str(root/'gpt/independent')]
from cncsim.cosim import simulate
from simulate import parse,load
# Run from gpt/independent for the GPT FMU loader.
program="""0 BEGIN PGM CORNER MM
1 BLK FORM 0.1 Z X-30 Y-30 Z-20
2 BLK FORM 0.2 X+30 Y+30 Z+0
3 TOOL DEF 1 L+100 R+5
4 TOOL CALL 1 Z S3000
5 L X+0 Y+0 Z+5 R0 FMAX M3
6 L X+20 Y+0 R0 F2400
7 L X+20 Y+20 R0 F2400
8 L Z+30 R0 FMAX M5
9 END PGM CORNER MM"""
def assess(x,y,t):
 k=np.argmin((x-20)**2+y**2)
 def crossing(v):
  j=np.where(v>=10)[0][0]
  return t[j-1]+(10-v[j-1])*(t[j]-t[j-1])/(v[j]-v[j-1])
 return dict(midpoint_time_s=float(crossing(y)-crossing(x)),sample_gap_mm=float(math.hypot(x[k]-20,y[k])),around_corner=[np.round([t[j],x[j],y[j]],6).tolist() for j in [k-1,k,k+1]])
out={'program':program}
with tempfile.TemporaryDirectory() as td:
 path=Path(td)/'corner.h';path.write_text(program)
 for dt in [.02,.001]:
  r=simulate(path,dt=dt,mill=False)
  out['Claude_'+str(dt)]=assess(r['x'],r['y'],r['t'])
 _,moves=parse(path);m,d=load('Controller');t=0;rows=[]
 for dst,f,r,rpm,duration in moves:
  m.setReal([0,1,2,3],[*dst,f])
  end=t+duration
  while end-t>1e-10:
   dt=min(.001,end-t);m.doStep(currentCommunicationPoint=t,communicationStepSize=dt);t+=dt
   rows.append([*m.getReal([4,5]),t])
 m.terminate();m.freeInstance()
 out['GPT_0.001']=assess(*np.array(rows).T)
print(json.dumps(out,indent=2))
