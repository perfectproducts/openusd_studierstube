"""Program-level checks adapted from verify.py, drive.py, audit.py and clearance.py."""
from pathlib import Path
from collections import Counter
import hashlib, itertools, json, shutil, subprocess, sys, tempfile, unittest
import numpy as np
import shapely
from scipy.ndimage import label
from fmpy.validation import validate_fmu
from pxr import Usd, UsdGeom as G
from simulate import parse
from contour import wall

class Program(unittest.TestCase):
 def test_generator(self):
  with tempfile.TemporaryDirectory() as folder:
   subprocess.run([sys.executable,'-B',str(Path('contour.py').resolve())],cwd=folder,check=True)
   data=(Path(folder)/'Fir.H').read_bytes()
   self.assertEqual(data,Path('Fir.H').read_bytes())
   self.assertEqual(hashlib.sha256(data).hexdigest(),'c70f32b0b1f14d1be13639c2734d1e4741331c460e7ef1853e8daf5a6f651ad5')

 def test_asset(self):
  s=Usd.Stage.Open('ABENE.usdc')
  self.assertEqual(s.GetDefaultPrim().GetName(),'VHF680')
  self.assertFalse(s.GetRootLayer().GetExternalReferences())
  paths={Path(a.Get().resolvedPath).resolve() for p in s.Traverse() for a in p.GetAuthoredAttributes() if str(a.GetTypeName())=='asset'}
  self.assertEqual(paths,{Path(f).resolve() for f in ('Controller.fmu','Milling.fmu','Fir.H')})
  self.assertEqual(len(s.GetPrimAtPath('/VHF680/Looks').GetChildren()),11)
  self.assertFalse(any(a.GetNumTimeSamples() for p in s.Traverse() for a in p.GetAuthoredAttributes()))

 def test_fmi(self):
  for f in ('Controller.fmu','Milling.fmu'):
   self.assertEqual(validate_fmu(f),[])

 def test_tools(self):
  size,steps=parse('Fir.H')
  np.testing.assert_equal(size,[110,150,26])
  self.assertEqual(len(steps),4628)
  self.assertEqual({(r,s) for _,_,r,s,_ in steps if s},{(v['radius_mm'],v['rpm']) for v in json.loads(Path('tools.json').read_text()).values()})
  self.assertAlmostEqual(sum(v[-1] for v in steps),1331.4855629,places=5)

 def simulate(self,program):
  with tempfile.TemporaryDirectory() as folder:
   for f in (program,'Controller.fmu','Milling.fmu'):
    shutil.copyfile(f,Path(folder)/f)
   subprocess.run([sys.executable,'-B',str(Path('simulate.py').resolve()),program],cwd=folder,check=True)
   with np.load(Path(folder)/'run.npz') as run:
    import trimesh
    mesh=trimesh.Trimesh(run['vertices'],run['faces'],process=False)
    self.assertTrue(mesh.is_volume)
    return run['frames'][-1,2:-2,2:-2],mesh.volume

 def test_fixture(self):
  heights,v=self.simulate('Test.H')
  self.assertEqual(set(np.unique(heights)),{17,25})
  self.assertAlmostEqual(v,17299.54,delta=1.)

 def test_tree(self):
  heights,v=self.simulate('Fir.H')
  # Top index uses two cells of padding and zero-based counting.
  depth=26-(heights.astype(float)-1)*.5
  self.assertEqual(set(np.unique(depth)),{1.,19.})
  self.assertAlmostEqual(depth.sum()*.25,267136.5)
  self.assertAlmostEqual(v,161869.77,delta=1.)
  mask=depth==1
  self.assertEqual(label(mask)[1],1)
  self.assertEqual(label(~mask)[1],2)
  y,x=np.indices(mask.shape)
  target=shapely.contains_xy(wall,(x+.5)*.5-55,(y+.5)*.5-75)
  self.assertGreater((target&mask).sum()/(target|mask).sum(),.998)

 def test_program_clearances(self):
  s=Usd.Stage.Open('ABENE.usdc')
  _,moves=parse('Fir.H')
  pos=np.vstack([[0,0,8]]+[v[0] for v in moves])
  x,y,z=pos.T
  A={'Table':np.column_stack([-x,-y,0*x+900]),
     'Head':np.column_stack([0*x,0*y,960+z]),
     'Saddle':np.column_stack([0*x,-y,0*x+745.5])}
  P='/VHF680/'
  def prim(n):return s.GetPrimAtPath(P+n)
  def separated(a,b):return float(np.max(np.maximum(a[0]-b[1],b[0]-a[1])))
  c=G.BBoxCache(0,['default','render','proxy'],False,True)
  def bounds(p):
   b=c.ComputeWorldBound(p).ComputeAlignedRange()
   return np.array([b.GetMin(),b.GetMax()])*1000
  offset={n:np.array([a.min(0),a.max(0)])-a[0] for n,a in A.items()}
  D={};groups={};cnt=Counter()
  def add(n,g,b):
   D[n]=np.array(b);groups[n]=g
  radius=0;bottom=1e6;top=0
  for p in s.Traverse():
   if not p.IsA(G.Gprim):continue
   n=str(p.GetPath())[len(P):];g=n.split('/')[0]
   if n.startswith('Head/Cutter/'):
    v=np.array(p.GetAttribute('points').Get())*1000
    radius=max(radius,np.linalg.norm(v[:,:2],axis=1).max())
    bottom=min(bottom,v[:,2].min());top=max(top,v[:,2].max())
    continue
   b=bounds(p)
   if g in offset:b+=offset[g]
   else:g='Fixed'
   add(n,g,b)
  assert radius<=1.000001 and bottom>=-.00001 and top<=48.00001
  R=float(radius)*max(v[2] for v in moves)
  add('Cutter','Tool',[[-R,-R,A['Head'][:,2].min()+bottom],[R,R,A['Head'][:,2].max()+top]])
  stock=np.array([[-55,-75,34],[55,75,60]])+A['Table'][0]
  add('Stock','Work',stock+offset['Table'])
  contacts=[];unresolved=[];pairs=0
  for n,m in itertools.combinations(D,2):
   if groups[n]==groups[m]:continue
   pairs+=1
   a,b=D[n],D[m]
   if separated(a,b)>.001:continue
   ids={n,m}
   if ids=={'Frame/Arm0','Head/Ram'}:
    # Separating plane for the oblique arm and the full ram sweep.
    arm=np.asarray(prim('Frame/Arm0').GetAttribute('points').Get())*1000
    u=np.array([1.,0.,1.])/np.sqrt(2)
    armgap=float(np.min(arm@u)-D['Head/Ram'][1]@u)
    assert armgap>0
    continue
   if 'Stock' in ids and 'Cutter' in ids:kind='FMU cutting'
   elif 'Stock' in ids and (n.startswith('Table/Jaw') or n=='Table/Vise'):
    assert abs(separated(bounds(prim(n)),stock))<.001
    kind='clamp or seat'
   elif 'Cutter' in ids and n.startswith('Head/'):
    gapZ=bounds(prim(n))[0,2]-A['Head'][0,2]-top
    assert gapZ>=-.001
    if gapZ>.001:continue
    kind='tool seat'
   elif abs(separated(a,b))<.001 and (('Head/Ram' in ids and n.startswith('Frame/Guide')) or ('Saddle/Slide' in ids and (n=='Frame/Knee' or n=='Table/Casting'))):kind='guide or bearing'
   else:unresolved.append([n,m]);continue
   contacts.append([n,m,kind])
  assert not unresolved,unresolved
  def zcheck(n):
   z=float(D[n][0,2])
   return {k:round(z-float(D[k][1,2]),4) for k in ['Stock','Table/Jaw0','Table/Jaw2','Table/Vise']}
  gaps={n:zcheck(n) for n in ['Head/ISO40_4','Head/ISO40_0','Head/Quill','Cutter']}
  self.assertAlmostEqual(gaps['Cutter']['Table/Jaw0'],2.5,places=3)
  self.assertAlmostEqual(gaps['Head/ISO40_4']['Stock'],29,places=3)
  # Check numbered rapid blocks with the same absolute coordinates as the program parser.
  start=pos[0];j=0;rapid=0
  for row in Path('Fir.H').read_text(encoding='utf-8-sig').splitlines():
   w=row.split(';')[0].split()
   if w[1]!='L':continue
   dst=start.copy()
   for token in w[2:]:
    if token[0] in 'XYZ':dst['XYZ'.index(token[0])]=float(token[1:])
   if np.array_equal(start,dst):continue
   j+=1;assert np.allclose(dst,pos[j])
   if 'FMAX' in w:
    rapid+=1
    assert min(start[2],dst[2])>0 or (np.array_equal(start[:2],dst[:2]) and dst[2]>start[2])
   else:assert moves[j-1][3]>0
   start=dst
  assert j==len(moves)
  self.assertEqual(rapid,261)

 def test_rated_travel(self):
  s=Usd.Stage.Open('ABENE.usdc')
  def prim(n):return s.GetPrimAtPath('/VHF680/'+n)
  c=G.BBoxCache(0,['default','render','proxy'])
  def bounds(p,world=True):
   b=(c.ComputeWorldBound(p) if world else c.ComputeUntransformedBound(p)).ComputeAlignedRange()
   return np.array([b.GetMin(),b.GetMax()])*1000
  frame={str(p.GetPath()):bounds(p) for p in Usd.PrimRange(prim('Frame')) if p.IsA(G.Gprim)}
  def scan(name,boxes):
   out={}
   for tag,b in boxes.items():
    gaps={p:np.maximum(v[0]-b[1],b[0]-v[1]).max() for p,v in frame.items()}
    if tag=='Saddle':
     assert abs(gaps.pop('/VHF680/Frame/Knee'))<.001
    k=min(gaps,key=gaps.get)
    out[tag]=dict(swept_bounds_mm=b.round(3).tolist(),nearest=k,min_separation_mm=round(float(gaps[k]),3),rear_column_gap_mm=round(float(gaps['/VHF680/Frame/Column']),3))
    assert gaps[k]>.001,(tag,k,gaps[k])
   return out
  def case(x,y):
   return dict(Table=bounds(prim('Table'),False)+x,Saddle=bounds(prim('Saddle'),False)+y)
  full=case([[-400,-255,900],[400,255,900]],[[0,-255,745.5],[0,255,745.5]])
  self.assertEqual(scan('full',full)['Table']['min_separation_mm'],3.5)
