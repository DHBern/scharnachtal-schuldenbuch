"""net.py OUT: who owes and who gives, per entry; Opus 5.6, run twice independently (net1.jsonl, net2.jsonl)."""
import json,sys,threading,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from extract import T,ids,ask
R=json.load(open(Path.home()/'Repos/scharnachtal-schuldenbuch/data/register.json'))
X={x['id']:x for x in map(json.loads,open('x.jsonl'))}
by={}
for p in R['persons']:
    for i,s in p['m']: by.setdefault(i,{}).setdefault(p['id'],(p,s))
def show(r):
    f=next((s['folio'] for s in r['sides'] if s['side']=='right'),''); o=[f"\n##### Doppelseite {r['key']}, Blatt {f or '?'}"]; side=None; K={}
    for i,s,e in ids(r):
        if s['side']!=side: side=s['side']; o.append(f"== {'links' if side=='left' else 'rechts'}")
        ps=by.get(i,{}); 
        o.append(f"-- {i} · Personen: "+('; '.join(f"{k} = {p['name']}"+(f" («{w}»)" if w else ' (nur als er/im)') for k,(p,w) in ps.items()) or 'keine'))
        o+=[l['t'] for l in e['lines']]
    return '\n'.join(o)
if __name__=='__main__':
    out=Path(sys.argv[1]); P=Path('net.md').read_text(); lock=threading.Lock()
    done={json.loads(l)['id'] for l in out.open()} if out.exists() else set(); J=[]
    for v in ('336','337'):
        V=[r for r in T if r['key'][:3]==v and any(i in by and i not in done for i,_,_ in ids(r))]; J+=[V[i:i+6] for i in range(0,len(V),6)]
    def one(b):
        t0=time.time(); a=ask(P+'\n'.join(map(show,b))); want=[i for r in b for i,_,_ in ids(r)]; got={x['id']:x for x in a or []}
        with lock,out.open('a') as f:
            for i in want:
                if i in got and i not in done: f.write(json.dumps(got[i],ensure_ascii=False)+'\n')
        print(b[0]['key'],len(want),'fehlend',[i for i in want if i not in got],round(time.time()-t0),'s',flush=True)
    with ThreadPoolExecutor(8) as ex: list(ex.map(one,J))
    print('FERTIG',flush=True)
