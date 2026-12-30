from shapely.geometry import Polygon,box
import numpy as np,json
side=[(0,66),(7,56),(17,48),(33,40),(15,40),(13,37),(16,30),(25,23),(42,14),(20,14),(17,11),(18,4),(25,-3),(36,-10),(52,-17),(40,-21),(16,-24),(11,-27),(9,-34),(9,-45),(12,-52),(17,-54),(53,-54),(53,-69)]
outer=Polygon(side+[(-x,y) for x,y in reversed(side)]).buffer(-1.6).buffer(4.9).buffer(-3.3).simplify(.025)
inside=outer.buffer(-4).buffer(-3.32).buffer(3.32).simplify(.02)
wall=outer-inside
lines=['BEGIN PGM FIR MM ; SIMULATION ONLY','BLK FORM 0.1 Z X-55 Y-75 Z-26','BLK FORM 0.2 X+55 Y+75 Z+0']
from pathlib import Path
tools=json.loads(Path(__file__).with_name('tools.json').read_text())
def mark(n,label):
 lines[-1]+=' ; '+label
def tool(i):
 t=tools[str(i)]
 r=t['radius_mm']
 lines.extend([f"TOOL DEF {i} L{t['length_mm']:+} R+{r}",f"TOOL CALL {i} Z S{t['rpm']}"])
def move(x,y,f):lines.append(f'L X{x:+.3f} Y{y:+.3f} R0 F{f}')
def path(coords,z,f=1250):
 x,y=coords[0]
 lines.extend(['L Z+4 R0 FMAX',f'L X{x:+.3f} Y{y:+.3f} R0 FMAX M3',f'L Z{z:+.3f} R0 F400'])
 for x,y in coords[1:]:move(x,y,f)
 lines.append('L Z+4 R0 FMAX')
def loops(area):
 while not area.is_empty:
  for a in getattr(area,'geoms',[area]):
   if a.area>.001:
    for s in [a.exterior,*a.interiors]:yield list(s.simplify(.045).coords)
  area=area.buffer(-4.3)
def clear(area,rest=()):
 paths=list(loops(area))
 for z in [-7,-13,-19]:
  for lp in reversed(paths):path(lp,z)
  for lp in rest:path(lp,z)
def finish(g,start,points):
 a=np.array(g.exterior.coords)[:-1]
 def nearest(p):return np.argmin(((a-p)**2).sum(1))
 a=np.roll(a,-nearest(start),0)
 if nearest(points[0][0])>nearest(points[-1][0]):a=np.r_[a[:1],a[:0:-1]]
 lines.extend(['L Z+4 R0 FMAX',f'L X{a[0,0]:+.3f} Y{a[0,1]:+.3f} R0 FMAX M3','L Z-19 R0 F380'])
 j=1
 for p,n,l in points:
  k=nearest(p);assert k>=j,(k,j,p)
  for x,y in a[j:k+1]:move(x,y,680)
  mark(n,l);j=k+1
 for x,y in a[j:]:move(x,y,680)
 move(*a[0],680)
 lines.append('L Z+4 R0 FMAX')
if __name__=='__main__':
 tool(1)
 lines.append('L Z+35 R0 FMAX')
 mark(36,'APPROACH')
 path([(39,-97),(39,97),(9,97),(9,-97),(-21,-97),(-21,97),(-40,97),(-40,-97)],-1,1600)
 lines.append('L Z+40 R0 FMAX M5')
 mark(461,'FACE')
 tool(2)
 pocket=inside.buffer(-3.22)
 path([(0,-60),(0,-31)],-19)
 mark(569,'ENTRY')
 clear(pocket.intersection(box(-60,-32,60,75)),[[(0,17),(0,22)]])
 mark(1403,'CROWN POCKET')
 clear(pocket.intersection(box(-60,-75,60,-30)))
 mark(1668,'STEM AND FOOT')
 border=outer.buffer(3.22)
 hull=border.convex_hull
 space=box(-59,-79,59,79)
 clear(space-hull,[[(s*x,y) for x,y in [(20,67),(33,63),(43,54),(47,35),(51,10)]] for s in [-1,1]])
 mark(2510,'PERIMETER')
 for sign,n in [(-1,2700),(1,2910)]:
  half=box(-60 if sign<0 else -1,-76,1 if sign<0 else 60,76)
  clear((hull.buffer(2)-border).intersection(half),[[(sign*x,y) for x,y in lp] for lp in [[(22,33),(24,33)],[(35,3),(41,0)],[(20,-13),(23,-13)],[(24,-38),(32,-38)]]])
  mark(n,'BRANCH RELIEF')
 for a in [border,pocket]:path(list(a.exterior.coords),-19)
 lines.append('L Z+35 R0 FMAX M5')
 mark(3336,'REST MILLING')
 tool(3)
 finish(inside.buffer(-2.5),(-3,-34),[((-4,-54),3405,'INNER STEM'),((-45,-62),3420,'LEFT SLOT'),((45,-62),3450,'RIGHT SLOT'),((3,-35),3475,'INNER STEM'),((27,17),3540,'RIGHT BOUGHS'),((0,52),3690,'TIP'),((-13,22),3780,'UPPER BOUGH'),((-34,-15),3870,'LOWER BOUGH')])
 mark(3940,'INNER RETURN')
 finish(outer.buffer(2.5),(-55,-67),[((-55,-54),4000,'LEFT FOOT'),((-13,-31),4040,'LEFT STEM'),((-52,-17),4060,'LEFT BOUGH'),((0,68),4110,'TIP'),((42,12),4200,'RIGHT BOUGH'),((13,-34),4330,'RIGHT STEM'),((54,-68),4400,'RIGHT FOOT'),((-49,-71),4585,'FRONT EDGE')])
 mark(4604,'OUTER RETURN')
 finish(inside.buffer(-2.5),(-45,-61),[((-4,-33),4790,'STEM SPRING PASS'),((-32,-15),4845,'LEFT SPRING PASS'),((-21,16),4950,'MIDDLE SPRING PASS'),((0,52),5040,'TIP SPRING PASS'),((29,17),5110,'RIGHT SPRING PASS'),((34,-16),5190,'LOWER SPRING PASS'),((45,-61),5330,'SLOT SPRING PASS')])
 mark(5370,'RETURN')
 lines.append('L Z+60 R0 FMAX M5')
 mark(5430,'RETRACT')
 lines.append('END PGM FIR MM')
 with open('Fir.H','w',encoding='ascii',newline='\r\n') as program:program.writelines(f'{i} {l}\n' for i,l in enumerate(lines))
 print(len(lines),inside.area,wall.area)
