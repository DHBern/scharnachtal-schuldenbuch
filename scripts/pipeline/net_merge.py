"""net_merge.py: net1.jsonl, net_2.jsonl, net_3.jsonl -> data/relations.jsonl. Certain is what at least two of three passes give with the same kind and direction."""
import json
from collections import Counter
from pathlib import Path
from net import R,X,by
rd=lambda f:{x['id']:x['bez'] for x in map(json.loads,open(f))}
Z=[rd(f) for f in('net1.jsonl','net_2.jsonl','net_3.jsonl')]; st=Counter(); out=[]
key=lambda b:(b['art'],b['von'],b['an'])
ok=lambda i,b:b['von']!=b['an'] and b['art'] in('schuld','gabe','buerge') and all(b[k]=='S' or b[k] in by.get(i,{}) for k in('von','an'))
for i in X:
    runs=[[q for q in z[i] if ok(i,q)] for z in Z if i in z]
    if by.get(i) and len(runs)<2: st['zu wenige Durchgänge']+=1
    for k in dict.fromkeys(key(q) for r in runs for q in r):
        has=[r for r in runs if any(key(q)==k for q in r)]; src=[[q for q in r if key(q)==k] for r in has]; r=dict(id=i,art=k[0],von=k[1],an=k[2])
        ws=Counter(' + '.join(x['w'] for x in q if x.get('w')) for q in src); w=next((w for w,_ in ws.most_common() if w),None)
        if w: r['w']=w
        if w:=next((w for q in src if (w:=', '.join(dict.fromkeys(x['wofuer'] for x in q if x.get('wofuer'))))),None): r['wofuer']=w
        f=Counter(x['fuer'] for q in src for x in q if x.get('fuer') and x['fuer'] not in k and (x['fuer']=='S' or x['fuer'] in by.get(i,{})))
        if f and f.most_common(1)[0][1]*2>len(src): r['fuer']=f.most_common(1)[0][0]
        if len(has)<2 or sum(all(x.get('unsicher') for x in q) for q in src)*2>len(src): r['unsicher']=True
        st[f'{len(has)} von {len(runs)}']+=1; out.append(r)
(Path.home()/'Repos/scharnachtal-schuldenbuch/data/relations.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in out))
print(len(out),st,Counter((r['art'],bool(r.get('unsicher'))) for r in out),'Personen',len({r[k] for r in out for k in('von','an')}))
