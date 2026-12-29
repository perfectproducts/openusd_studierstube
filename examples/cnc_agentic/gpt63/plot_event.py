from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt,json
d=Path(__file__).parent
rows=[x for x in json.loads((d/'transition.json').read_text()) if 481.46<x['t']<=481.48]
assert len(rows)==20
f,ax=plt.subplots(figsize=(11,4.2));f.patch.set_facecolor('#f5f7fa')
ax.bar(range(1,21),[v['delta'] for v in rows],color=['#cb602e' if v['rapid'] else '#008a83' for v in rows])
ax.set(xlim=(.35,20.65),xticks=[1,4,8,12,16,18,19,20],xlabel='Millisecond ending within the original 20 ms interval',ylabel='Metal removed per step (mm³)')
ax.set_axisbelow(True);ax.grid(axis='y',alpha=.2)
for edge in ax.spines.values():edge.set_color('#ccd6de')
ax.set_title('One warning interval, replayed at 1 ms',loc='left',pad=18,fontsize=16,weight='bold',color='#173047')
ax.text(10,.76,'Feed · block 3168 at the transition',color='#007970',weight='bold')
ax.annotate('Rapid retract · block 3169',xy=(19,.085),xytext=(13,.41),arrowprops=dict(arrowstyle='->',color='#cb602e'),color='#ae491d',weight='bold')
f.tight_layout(pad=1.6);f.savefig(d/'event.png',dpi=125)
