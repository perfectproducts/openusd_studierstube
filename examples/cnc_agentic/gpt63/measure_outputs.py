from pathlib import Path
import usdex.core
from pxr import Usd,UsdGeom as G
import numpy as np, trimesh,shapely as sh,json,zipfile,xml.etree.ElementTree as ET
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path as PlotPath
from shapely.geometry.polygon import orient
base=Path(__file__).resolve().parent
g=base.parent/'independent'; c=base.parents[1]/'claude'; co=c/'out/xmas_tree'
result={}
def piece(file,prim):
 stage=Usd.Stage.Open(str(file)); mesh=G.Mesh(stage.GetPrimAtPath(prim))
 v=np.array(mesh.GetPointsAttr().Get(),float)
 V=(np.c_[v,np.ones(len(v))]@np.array(G.XformCache().GetLocalToWorldTransform(mesh.GetPrim())))[:,:3]*G.GetStageMetersPerUnit(stage)*1000
 counts=np.asarray(mesh.GetFaceVertexCountsAttr().Get()); assert max(counts)==min(counts)
 F=np.asarray(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1,int(counts[0]))
 T=F if F.shape[1]==3 else np.vstack([F[:,[0,1,2]],F[:,[0,2,3]]])
 return trimesh.Trimesh(V,T,process=False)
def section(m,z):
 s=m.section([0,0,1],[0,0,z]);polys=[]
 for p in s.discrete:
  assert np.linalg.norm(p[0]-p[-1])<.001
  polys.append(sh.Polygon(p[:,:2]).buffer(0))
 return sh.symmetric_difference_all(polys)
parts=[piece(co/'final_workpiece.usdc','/Workpiece/Geometry'),piece(g/'Tree.usdc','/VHF680/Final')]
levels=[1.23,9.13,16.83];profiles=[]
for name,m,shift in zip(['Claude','GPT'],parts,[[50,75,0],[0,0,-1]]):
 m.apply_translation(-np.array(shift))
 rings=[section(m,-z) for z in levels]
 result[name]=dict(mesh_mm3=float(m.volume),watertight=bool(m.is_watertight),consistent=bool(m.is_winding_consistent),aligned_bounds=m.bounds.tolist(),areas=[a.area for a in rings],mid_bounds=rings[1].bounds)
 print(name,result[name]);profiles.append(rings)
def iou(a,b):return a.intersection(b).area/a.union(b).area
result['depth_mm']=levels
result['overlap']=[iou(a,b) for a,b in zip(*profiles)]
a,b=[i[1] for i in profiles]
print(result['overlap'],a.geom_type,b.geom_type)
from shapely.affinity import scale
result['width_scaled_mid_iou']=iou(scale(a,1.1,1,origin=(0,0)),b)
print('scaled',result['width_scaled_mid_iou'])
for f in [c/'fmu/dist/VHF680_Controller.fmu',c/'fmu/dist/CNC_Milling_SDF.fmu',g/'Controller.fmu',g/'Milling.fmu']:
 with zipfile.ZipFile(f) as z:
  x=ET.fromstring(z.read('modelDescription.xml'))
  from collections import Counter
  stats=dict(variables=dict(Counter(i.attrib.get('causality','local') for i in x.find('ModelVariables'))),files=z.namelist())
  result[f.name]=stats;print(f.name,stats)
r=np.genfromtxt(co/'telemetry.csv',names=True,delimiter=',')
result['Claude_csv']=dict(rows=len(r),max_load=float(r['spindleLoad'].max()),rapid_flags=int(r['rapidInMaterial'].sum()))
print(result['Claude_csv'])
st=Usd.Stage.Open(str(g/'ABENE_Fir.usdc'));p=st.GetPrimAtPath('/VHF680/Head/Cutter')
m=np.load(g/'motion.npy');rot=p.GetAttribute('xformOp:rotateZ')
result['gpt_positive_phase_frames']=sum(abs((rot.Get(i)-v+180)%360-180)<.001 for i,v in enumerate(m[:,6])).item()
for j in range(3):
 v=np.array(st.GetPrimAtPath(str(p.GetPath())+'/Flute'+str(j)).GetAttribute('points').Get())*1000
 theta=np.unwrap([np.angle(np.mean(q[:,0]+1j*q[:,1])) for h in range(32) for q in [v[np.abs(v[:,2]-h)<.4]]])
 result['flute'+str(j)+'_twist_deg']=float(np.degrees(theta[-1]-theta[0]))
print(result['gpt_positive_phase_frames'],result['flute0_twist_deg'])
(base/'measurements.json').write_text(json.dumps(result,indent=2))
fig,axs=plt.subplots(1,3,figsize=(12,6));fig.patch.set_facecolor('#f5f7fa')
def draw(ax,geo,color):
 for shape in sh.get_parts(geo):
  if shape.geom_type!='Polygon':continue
  pp=orient(shape,sign=1)
  ax.add_patch(PathPatch(PlotPath.make_compound_path(*[PlotPath(np.array(r.coords)) for r in [pp.exterior,*pp.interiors]]),fc=color,ec='none'))
for ax,title,p,col in zip(axs,['Claude','GPT','Both in dark blue'],[a,b,a],['#008a83','#cc6135','#008a83']):
 draw(ax,p,col)
 if ax==axs[2]:draw(ax,b,'#cc6135');draw(ax,a.intersection(b),'#173047')
 ax.set(xlim=(-58,58),ylim=(-77,77),aspect='equal',xticks=[-50,0,50],yticks=[-60,-30,0,30,60]);ax.set_title(title,loc='left',weight='bold',color='#173047')
 ax.tick_params(colors='#53697a');ax.grid(alpha=.12);ax.set_axisbelow(True)
 for edge in ax.spines.values():edge.set_color('#ccd6de')
fig.suptitle('Horizontal section  /  9.13 mm below each wall top',fontsize=17,x=.06,ha='left',color='#173047',weight='bold')
fig.text(.06,.035,'Coordinates in mm. Blank centres aligned without rescaling. Coloured regions show the metal left at this depth.',fontsize=11,color='#334e64')
fig.subplots_adjust(left=.06,right=.98,bottom=.13,top=.82,wspace=.16)
fig.savefig(base/'sections.png',dpi=150)

