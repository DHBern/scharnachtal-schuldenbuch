"""cands.py: candidates for every person and place of reg_raw.json from vernetzte-vormoderne and the HLS,
graded by Opus 5.6 -> links_raw.json. Only what is graded «sicher» and names an authority becomes an id later."""
import json,sys,re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from extract import ask
VV=Path.home()/'Desktop/claude-workspace/_work/vv-schuld'; sys.path.insert(0,str(VV))
from vv.common import fold,name_key,read_jsonl
from rapidfuzz import fuzz
R=json.load(open('reg_raw.json')); HLS=json.load(open('hls1400.json')); J={r['jid']:r for r in read_jsonl(VV/'links/persons.jsonl')}; JP=read_jsonl(VV/'links/places.jsonl'); REC={}
for k in ('persons','places'):
    for f in (VV/'data/norm').glob(f'*/{k}.jsonl'):
        for r in read_jsonl(f): REC[r['id']]=r
def years_ok(j):
    y=j['years']; rs=[REC[m] for m in j['members'] if m in REC]; b=[r['birth'] for r in rs if r.get('birth')]; d=[r['death'] for r in rs if r.get('death')]
    if y and (y[0]>1475 or y[1]<1380): return False
    num=lambda v:int(re.search(r'\d{4}',str(v))[0]) if re.search(r'\d{4}',str(v)) else None
    if b and num(b[0]) and num(b[0])>1425: return False
    if d and num(d[0]) and num(d[0])<1410: return False
    return True
by=defaultdict(set)
for j in J.values():
    if not years_ok(j): continue
    for m in j['members']:
        for f in REC.get(m,{}).get('forms',[]): 
            a,b=name_key(f); 
            if a: by[a.split()[-1]].add((j['jid'],b))
hby=defaultdict(list)
for h in HLS:
    if h['cat'] in('bio','fam'):
        a=name_key(h['title'])[0] if h['cat']=='bio' else fold(re.sub(r'^(von|de|vom|zum|im) ','',h['title'])); 
        if a: hby[a.split()[-1]].append(h)
KURZ={'heini':'heinrich','heinzmann':'heinrich','hensli':'hans','hans':'hans','johann':'hans','cuni':'konrad','kuno':'konrad','cuno':'konrad','kunz':'konrad','kunzmann':'konrad','ruedi':'rudolf','ulli':'ulrich','ueli':'ulrich','klaus':'niklaus','clewi':'niklaus','nikolaus':'niklaus','otto':'otto','ott':'otto','franz':'franz','peter':'peter','petermann':'peter','entz':'anton','anton':'anton','antoni':'anton'}
K={fold(a):fold(b) for a,b in KURZ.items()}; cf=lambda s:K.get(s,s)
def jline(j):
    rs=[REC[m] for m in j['members'] if m in REC]; return dict(k=j['jid'],label=j['label'],jahre=j['years'],leben=[next((r['birth'] for r in rs if r.get('birth')),None),next((r['death'] for r in rs if r.get('death')),None)],quellen=j['sources'],formen=sorted({f for r in rs for f in r['forms']})[:4],orte=sorted({p for r in rs for p in r.get('places') or []})[:4],rollen=sorted({x for r in rs for x in r.get('roles') or []})[:4],beruf=next((r['occupation'] for r in rs if r.get('occupation')),None),ids=j['ids'])
def pc(p):
    s=name_key(p.get('sort') or p['name']); last,first=s if s[0] else name_key(p['name']); last=(last.split() or [''])[-1]; first=cf(first)
    if len(last)<4: return []
    keys=[k for k in by if k==last or (len(k)>4 and len(last)>4 and fuzz.ratio(k,last)>=88)]; out=[]
    for k in keys:
        for jid,f in by[k]:
            f=cf(f)
            if not first or not f or f==first or fuzz.ratio(f,first)>=85: out.append(jid)
    out=sorted(set(out),key=lambda j:(-len(J[j]['sources']),-('hls' in J[j]['ids'])))[:10]; c=[jline(J[j]) for j in out]; have={x['ids'].get('hls') for x in c}
    for k in hby:
        if k==last or (len(k)>4 and fuzz.ratio(k,last)>=90):
            for h in hby[k]:
                if h['id'] in have: continue
                f=cf(name_key(h['title'])[1]) if h['cat']=='bio' else ''
                if h['cat']=='fam' or not first or f==first: c.append(dict(k='HLS'+h['id'],label=h['title'],art='Familie' if h['cat']=='fam' else 'Person',leben=[h['b'],h['d']],text=h['text'][:500]))
    return c[:14]
pj=defaultdict(set)
for i,j in enumerate(JP):
    for m in j['members']:
        for f in REC.get(m,{}).get('forms',[]): pj[fold(f)].add(i)
def oc(o):
    n=fold(re.sub(r'\(.*?\)','',o['name'])); I=pj.get(n,set())|pj.get(fold(o['name'].split()[0]) if len(o['name'].split()[0])>4 else '',set()); c=[]
    for i in I:
        j=JP[i]; rs=[REC[m] for m in j['members'] if m in REC]
        if o.get('lat') and j.get('lat') and (abs(j['lat']-o['lat'])>.12 or abs(j['lon']-o['lon'])>.17): continue
        c.append(dict(k=j['jid'],label=j['label'],lat=j['lat'],lon=j['lon'],quellen=j['sources'],formen=sorted({f for r in rs for f in r['forms']})[:4],ids=j['ids'],n=len(j['members'])))
    c.sort(key=lambda x:(-('hls' in x['ids']),x['lat'] is None,-x['n'])); return c[:6]
Q="""Personen aus dem Schuldenbuch eines Herrn von Scharnachtal (Oberhofen am Thunersee, Einträge 1416–1431, StABE DQ 336/337), dazu je Person Kandidaten aus dem Personenverzeichnis «Vernetzte Vormoderne» (Register von Rechtsquellen, Königsfelden, Missiven u. a.) und dem Historischen Lexikon der Schweiz. Beurteile jeden Kandidaten:

sicher: Name, Zeit und ein weiteres Merkmal (Amt, Verwandtschaft, Herkunft, Stand) stimmen überein, und kein anderer Träger des Namens kommt in Frage.
wahrscheinlich: Name und Zeit stimmen, Raum oder Stand passen, aber ein Namensvetter ist denkbar.
möglich: Name passt, Zeit nicht ausgeschlossen, sonst nichts.
Kandidaten, die nicht passen (andere Zeit, anderer Raum ohne Bezug, anderer Vorname, gelebt erst nach 1431 oder vor 1416 gestorben), lass weg. Ein Familienartikel (art Familie) ist kein Personenkandidat; nimm ihn mit grad "familie" auf, wenn die Person zu dieser Familie gehört. Ist jemand nur mit dem Familiennamen genannt, höchstens «möglich».

Antwort nur als JSON-Liste, nur Personen mit mindestens einem Treffer: [{"nr": 12, "treffer": [{"k": "Schlüssel des Kandidaten", "grad": "sicher | wahrscheinlich | möglich | familie", "warum": "ein kurzer Satz"}]}]

"""
if __name__=='__main__':
    P=[dict(nr=i,name=p['name'],taetigkeit=p.get('taetigkeit'),ort=p.get('ort'),notiz=p.get('notiz'),nennungen=len(p['m']),kandidaten=c) for i,p in enumerate(R['persons']) if (c:=pc(p))]
    print(len(P),'Personen mit Kandidaten von',len(R['persons'])); B=[P[i:i+20] for i in range(0,len(P),20)]
    with ThreadPoolExecutor(8) as ex: A=list(ex.map(lambda b:ask(Q+'\n'.join(json.dumps({k:v for k,v in x.items() if v},ensure_ascii=False) for x in b),'medium',1200),B))
    print('leer:',sum(a is None for a in A)); H={'HLS'+h['id']:h for h in HLS}; L={}
    for a in A:
        for x in a or []:
            for t in x['treffer']:
                if t['k'] in J or t['k'] in H: L.setdefault(x['nr'],[]).append(t)
                else: print('fremder Schlüssel',t['k'])
    json.dump(dict(persons=L,places={i:oc(o) for i,o in enumerate(R['places'])}),open('links_raw.json','w'),ensure_ascii=False,indent=1)
    from collections import Counter; print(Counter(t['grad'] for v in L.values() for t in v))
