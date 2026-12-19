"""Exporta as malhas do CAD para o Blender (pecas.npz e pecas.json). Rodar em hardware/cad, com cadquery:
    python ../../site/manual/exportar.py <pasta>"""
import sys,json,numpy as np
sys.path.insert(0,'.')
import build,visualizar as V, cadquery as cq
from parts.common import COLORS
from parts import m2
cfg,pecas,casco,tampa=build.montar('base')
out={};meta=[]
def add(obj,item,shape,cor,tampa_):
    ps=[];ts=[];off=0
    v,t=shape.tessellate(0.03,0.15)
    if not t:return
    k=f'm{len(meta)}'; out[k+'v']=np.array([(p.x,p.y,p.z) for p in v],'f4'); out[k+'t']=np.array(t,'i4')
    b=shape.BoundingBox()
    meta.append(dict(k=k,obj=obj,item=item,cor=cor if isinstance(cor,str) else 'x',rgb=list(COLORS[cor]) if isinstance(cor,str) else list(cor),tampa=tampa_,bb=[round(q,2) for q in(b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax)]))
add('casco','casco',casco,'case',False); add('tampa','tampa',tampa,'case_top',True)
for spec,p in pecas:
    for lb,s,c in p.items: add(p.name,lb,s,c,bool(spec.tampa))
from parts.common import cyl
for f in cfg.fixacoes:
    lo,hi=sorted((f.zh,f.ponta)); s=cyl(2.0,hi-lo,f.x,f.y,lo)
    add('par_'+f.nome,'haste',s,'metal',False)
    add('par_'+f.nome,'cabeca',m2.cabeca(f.x,f.y,f.zh) if f.sentido<0 else cyl(4.0,1.6,f.x,f.y,f.zh-1.6),'metal',False)
np.savez_compressed(sys.argv[1]+'/pecas.npz',**out); json.dump(dict(inner=list(cfg.inner),meta=meta),open(sys.argv[1]+'/pecas.json','w'))
from collections import defaultdict
d=defaultdict(list)
for m in meta: d[m['obj']].append(m)
for o,ms in d.items():
    bb=[min(m['bb'][i] for m in ms) for i in range(3)]+[max(m['bb'][i] for m in ms) for i in range(3,6)]
    print(o,'T' if ms[0]['tampa'] else '-',[round(x) for x in bb],' '.join(sorted({m['item'] for m in ms}))[:230])
