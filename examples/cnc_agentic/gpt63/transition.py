from pathlib import Path
import sys,json
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'claude'))
from cncsim.cosim import Fmu,tool_table
p=root/'claude/programs'
c=Fmu('VHF680_Controller',programFile=(p/'xmas_tree.h').resolve())
m=Fmu('CNC_Milling_SDF',voxelSize=.4,**{n:c.get(n) for n in ('stockMinX','stockMinY','stockMinZ','stockMaxX','stockMaxY','stockMaxZ')})
tt=tool_table(p/'tools.json')
src=c.group('x','y','z','toolRadius','toolCornerRadius','toolLength','spindleSpeed')
dst=m.group('x','y','z','toolRadius','toolCornerRadius','toolLength','spindleSpeed')
tool=c.group('toolNumber','programLine'); rapid=c.group('rapid')
rapid_in=m.group('rapid');last=None;v=0;rows=[]
for i in range(24072+80):
 dt=.02 if i<24072 else .001
 t=i*.02 if i<24072 else 481.44+(i-24072)*.001
 c.step(t,dt);vals=c.f.getReal(src);num,line=c.f.getInteger(tool);rap=c.f.getBoolean(rapid)
 m.f.setReal(dst,vals);m.f.setBoolean(rapid_in,rap)
 if last!=num:
  q=tt.get(num,{});m.f.setReal(m.group('cuttingLength','toolPointAngle'),[q.get('cuttingLength',40.),q.get('pointAngle',180.)]);m.f.setInteger(m.group('flutes'),[q.get('flutes',4)]);last=num
 m.step(t,dt)
 if i>=24071:
  w=m.get('removedVolume');rows.append(dict(t=round(t+dt,4),xyz=vals[:3],block=line-7,rapid=rap[0],flag=m.get('rapidInMaterial'),delta=w-v if v else None,total=w));v=w
m.close();c.close();print(json.dumps(rows))
