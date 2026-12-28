"""finish.py: text.jsonl, x.jsonl, reg_raw.json, links_raw.json (+ fix.json by hand) -> data/ of the repository."""
import json,re,hashlib,sys
from collections import Counter
from pathlib import Path
import register as G, cands as C
R=Path.home()/'Repos/scharnachtal-schuldenbuch/data'; reg=json.load(open('reg_raw.json')); LR=json.load(open('links_raw.json')) if Path('links_raw.json').exists() else dict(persons={},places={})
FIX=json.load(open('fix.json')) if Path('fix.json').exists() else {}
NOTE={'336_001':'Einband','336_002':'Einbandspiegel','336_003':'loser Notizzettel, modern','336_004':'loser Notizzettel, modern','336_055':'Einband','337_001':'Einband, Archivzettel','337_002':'Einband','337_066':'Einband'}
ART={'zahlung an ihn':'zahlung','zahlung von ihm':'zahlung','schuld an ihn':'guthaben des schreibers','schuld von ihm':'schuld des schreibers'}  # direction of payments was not reliable; the regest says who paid
X={x['id']:{**x,'art':ART.get(x['art'],x['art'])} for x in map(json.loads,open('x.jsonl'))}; VV='https://thodel.github.io/vernetzte-vormoderne/person.html#'; HL='https://hls-dhs-dss.ch/de/articles/%s/'
def link(k,g,why):
    if k.startswith('HLS'):
        h=next(h for h in C.HLS if 'HLS'+h['id']==k); return dict(grade='möglich' if g=='familie' else g,fam=g=='familie',label=h['title']+(' (Familie)' if g=='familie' else ''),src='HLS',why=why,ids=dict(hls=h['id']),url=[['HLS',HL%h['id']]])
    j=C.J[k]; u=[['Vernetzte Vormoderne',VV+k]]+([['HLS',HL%j['ids']['hls']]] if 'hls' in j['ids'] else [])
    return dict(grade=g,label=j['label']+(f" {j['years'][0]}–{j['years'][1]}" if j['years'] else ''),src=', '.join(C.REC[m]['source'].upper() if C.REC[m]['source'] in('ssrq','kf','qsg','sg') else {'thun':'Thuner Missiven','turm':'Turmbücher','bullinger':'Bullinger'}[C.REC[m]['source']] for m in dict((C.REC[m]['source'],m) for m in j['members']).values()),why=why,ids={s:v for s,v in j['ids'].items() if s in('hls','ssrq','gnd','wikidata')},url=u,vv=k,rec=j['members'][0],recname=C.REC[j['members'][0]]['name'])
FO={t['key']:next((s['folio'] for s in t['sides'] if s['side']=='right'),'') for t in map(json.loads,open('text.jsonl'))}; FO.update(FIX.get('blatt',{}))
wo=lambda i:f"DQ {i[:3]} "+(f'Blatt {FO[i[:7]]}' if FO.get(i[:7]) else f'Aufnahme {int(i[4:7])}')
SURE={'Unspunnen':'008459','Thunersee':'008647','Lombardei':'007079','Interlaken':'000336'}  # read by hand
def build(kind,M,pre):
    out=[];seen=Counter()
    for i,r in enumerate(reg[kind]):
        ms=[M[n-1] for n in r['m'] if 0<n<=len(M)]
        if not ms: continue
        r={k:v for k,v in r.items() if k!='m' and v}; base=pre+hashlib.sha1((r['name']+'|'+(r.get('taetigkeit') or r.get('bei') or '')).encode()).hexdigest()[:8]; seen[base]+=1; r['id']=base+('' if seen[base]==1 else f'-{seen[base]}')
        r['notiz']=re.sub(r'\bNr\. ?(\d+)',lambda t:wo(M[int(t[1])-1][0]['id']),r.get('notiz') or '') or None; r['m']=[[x['id'],m.get('s','')] for x,m in ms]; r['n']=len({x['id'] for x,_ in ms}); ys=[y for x,_ in ms if (y:=G.year(x))]; r['y']=[min(ys),max(ys)] if ys else None
        f=Counter(re.sub(r'~~|\^|\[\?\]|[()]','',m.get('s','')).strip() for _,m in ms); r['f']=[a for a,_ in f.most_common() if a]
        if kind=='persons': L=[link(t['k'],t['grad'],t['warum']) for t in LR['persons'].get(str(i),[])]; L.sort(key=lambda l:(l.get('fam',False),['sicher','wahrscheinlich','möglich'].index(l['grade'])))
        else:
            L=[]; want=SURE.get(r['name'])
            for c in LR['places'].get(str(i),[]):
                nm=max((C.fuzz.ratio(C.fold(re.split(' am | bei | im | [(]',r['name'])[0]),C.fold(f)) for f in [c['label'],*c['formen']]),default=0)
                near=c['lat'] is not None and r.get('lat') and abs(c['lat']-r['lat'])<.03 and abs(c['lon']-r['lon'])<.04
                if want: g='sicher' if c['ids'].get('hls')==want else None
                else: g='sicher' if near and 'hls' in c['ids'] and r.get('sicher')=='sicher' and r.get('art')=='ort' else 'wahrscheinlich' if near else None
                if not g or nm<80 or any(l['grade']=='sicher' for l in L): continue
                L.append(dict(grade=g,label=c['label'] if g!='sicher' else r['name'],src=', '.join({'ssrq':'SSRQ','kf':'Königsfelden','qsg':'QSG','sg':'SG Missiven','thun':'Thuner Missiven','turm':'Turmbücher','bullinger':'Bullinger'}[s] for s in c['quellen']),ids={s:v for s,v in c['ids'].items() if s in('hls','ssrq','gnd','wikidata')},vv=c['k'],url=[['Vernetzte Vormoderne','https://thodel.github.io/vernetzte-vormoderne/karte.html']]+([['HLS',HL%c['ids']['hls']]] if 'hls' in c['ids'] else [])))
            L=[l for l in L if l['grade']=='sicher'] or L[:2]
        r['links']=L or None; r.update(FIX.get(r['id'],{})); out.append({k:v for k,v in r.items() if v is not None})
    out.sort(key=lambda r:(r.get('sort') or r['name']).lower()); return out
P=build('persons',G.PM,'p'); O=build('places',G.OM,'o')
json.dump(dict(persons=P,places=O),open(R/'register.json','w'),ensure_ascii=False,indent=1)
T=[json.loads(l) for l in open('text.jsonl')]; seq={}
with (R/'text.jsonl').open('w') as f:
    for r in T:
        fo=next((s['folio'] for s in r['sides'] if s['side']=='right'),''); r=dict(key=r['key'],blatt=FIX.get('blatt',{}).get(r['key'],int(fo) if fo else None),note=NOTE.get(r['key']),sides=r['sides']); f.write(json.dumps({k:v for k,v in r.items() if v is not None},ensure_ascii=False)+'\n'); seq[r['key']]=r.get('blatt')
with (R/'entries.jsonl').open('w') as f:
    for x in X.values(): f.write(json.dumps({k:v for k,v in x.items() if k not in('personen','orte')},ensure_ascii=False)+'\n')
print('Blätter',seq); print(len(P),'Personen',len(O),'Orte', Counter(l['grade'] for p in P for l in p.get('links',[])),Counter(l['grade'] for p in O for l in p.get('links',[])))
