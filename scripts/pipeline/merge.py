"""merge.py: reading b with the decisions c -> text.jsonl: per opening the sides, folio, entries, lines."""
import json,re
from cmp import rows,O
load=lambda f:{r['key']:r for r in map(json.loads,open(f))}
B,C,A=load('b.jsonl'),load('c.jsonl'),load('a.jsonl'); OUT=open('text.jsonl','w'); stat=dict(lines=0,decided=0,changed=0,dropped=0)
for k in open('keys.txt').read().split():
    dec={};heads={}
    for l in (C[k]['raw'].splitlines() if k in C else []):
        if m:=re.match(r'\s*E([?\d+]+)\s*\|\s*(open|struck)',l): heads[m[1]]=m[2]
        elif m:=re.match(r'\s*(?:line )?([?\d+]+)\s*\|\s?(.*)',l): dec[m[1]]=m[2].strip()
    cases={c[0] for c in C[k]['cases']} if k in C else set(); used=set(); sides=[];cur=None;u=0
    for t,a,b in rows(B[k]['raw']):
        if t=='side': cur=dict(side=a,folio=re.sub(r'\D','',b or ''),entries=[]);sides.append(cur)
        elif t=='entry': cur['entries'].append(dict(state=a,lines=[]))
        elif t=='line':
            if not cur['entries']: cur['entries'].append(dict(state='open',lines=[]))
            e=cur['entries'][-1]; stat['lines']+=1
            if a in heads and not e['lines']: e['state']=heads[a]
            tx=b.strip(); d=False
            if a in dec:
                used.add(a); stat['decided']+=1
                if dec[a]=='-': stat['dropped']+=1; continue
                stat['changed']+=dec[a]!=tx; tx=dec[a]; d=True
            e['lines'].append(dict(n=[int(x) for x in a.split('+')] if '?' not in a else [],t=tx,**({'d':1} if d else {})))
    for a,tx in dec.items():      # a line only the first reading had
        if a in used or tx=='-' or '?' in a: continue
        n=int(a.split('+')[0]); best=None
        for s in sides:
            for e in s['entries']:
                for i,l in enumerate(e['lines']):
                    if l['n'] and l['n'][0]<n and (best is None or l['n'][0]>best[2]): best=(e,i,l['n'][0])
        if best: best[0]['lines'].insert(best[1]+1,dict(n=[int(x) for x in a.split('+')],t=tx,d=1))
    for s in sides: s['entries']=[e for e in s['entries'] if e['lines']]
    OUT.write(json.dumps(dict(key=k,sides=sides),ensure_ascii=False)+'\n')
print(stat)
