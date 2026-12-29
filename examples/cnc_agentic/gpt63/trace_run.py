from pathlib import Path
import numpy as np,sys,json
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'claude'))
from cncsim.cosim import simulate,tool_table
p=root/'claude/programs'
r=simulate(p/'xmas_tree.h',tools=tool_table(p/'tools.json'),voxel=.4,dt=.02)
idx=np.flatnonzero(r['rapidInMaterial'])
def row(j):
 i=int(r['programLine'][j]);return {**{k:float(r[k][j]) for k in ['t','x','y','z','rapid','rapidInMaterial','spindleLoad','removedVolume','programLine','feed']},'text':r['blocks'][i-1],'delta_mm3':float(r['removedVolume'][j]-r['removedVolume'][j-1])}
print(json.dumps(dict(steps=len(r['t']),seconds=r['t'][-1],removed_mm3=r['removedVolume'][-1],collision_steps=int(r['collision'].sum()),peak=row(r['spindleLoad'].argmax()),mean5_max=np.convolve(r['spindleLoad'],np.ones(5)/5,'same').max(),above100_seconds=.02*int((r['spindleLoad']>100).sum()),rapid_indices=idx.tolist(),events=[[row(k) for k in range(j-2,j+3)] for j in idx]),indent=2))
