"""extract.py: text.jsonl -> x.jsonl, one record per entry; Opus 5.6 on batches of openings of one volume."""
import json,re,subprocess,sys,threading,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
M='claude-opus-5-6'; SKIP={'336_001','336_002','336_003','336_004','337_001','337_002'}
T=[r for r in map(json.loads,open('text.jsonl')) if r['key'] not in SKIP and any(s['entries'] for s in r['sides'])]
def ids(r): 
    for s in r['sides']:
        for i,e in enumerate(s['entries'],1): yield f"{r['key']}_{s['side'][0].upper()}{i}",s,e
def show(r):
    f=next((s['folio'] for s in r['sides'] if s['side']=='right'),''); o=[f"\n##### Doppelseite {r['key']}, Blatt {f or '?'}"]; side=None
    for i,s,e in ids(r):
        if s['side']!=side: side=s['side']; o.append(f"== {'links' if side=='left' else 'rechts'}")
        o.append(f"-- {i} ({dict(struck='durchgestrichen, also erledigt',index='Verzeichnis').get(e['state'],'nicht durchgestrichen')})"); o+=[l['t'] for l in e['lines']]
    return '\n'.join(o)
def ask(prompt,effort='medium',timeout=1500):
    for _ in range(2):
        try:
            r=subprocess.run(['claude','-p','--model',M,'--effort',effort,'--tools','','--strict-mcp-config','--setting-sources','','--no-session-persistence','--system-prompt','Du erschliesst spätmittelalterliche Rechnungsquellen.','--output-format','json'],input=prompt,capture_output=True,text=True,timeout=timeout); j=json.loads(r.stdout)
            if j.get('is_error') or M not in j.get('modelUsage',{}): print('FAIL',str(j.get('result'))[:200],flush=True); continue
            t=j['result']; return json.loads(t[min(i for i in (t.find('['),t.find('{')) if i>=0):max(t.rfind(']'),t.rfind('}'))+1])
        except Exception as e: print('retry',type(e).__name__,str(e)[:150],flush=True)
if __name__=='__main__':
    out=Path('x.jsonl'); done={json.loads(l)['id'] for l in out.open()} if out.exists() else set(); P=Path('extract.md').read_text(); lock=threading.Lock(); J=[]
    for v in ('336','337'):
        V=[r for r in T if r['key'][:3]==v and any(i not in done for i,_,_ in ids(r))]; J+=[V[i:i+7] for i in range(0,len(V),7)]
    def one(b):
        t0=time.time(); a=ask(P+'\n'.join(map(show,b))); want=[i for r in b for i,_,_ in ids(r)]
        got={x['id']:x for x in a or []}; miss=[i for i in want if i not in got]
        with lock,out.open('a') as f:
            for i in want:
                if i in got: f.write(json.dumps(got[i],ensure_ascii=False)+'\n')
        print(b[0]['key'],b[-1]['key'],len(want),'Einträge, fehlend',miss,'fremd',[i for i in got if i not in want],round(time.time()-t0),'s',flush=True)
    with ThreadPoolExecutor(8) as ex: list(ex.map(one,J))
