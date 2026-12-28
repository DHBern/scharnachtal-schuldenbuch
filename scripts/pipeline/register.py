"""register.py: mentions in x.jsonl -> persons and places (Opus 5.6 groups them), reg_raw.json.
One person = one entry; two bearers of a name stay two entries unless the text ties them together."""
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from extract import ask
X=[json.loads(l) for l in open('x.jsonl')]
def year(x): return (x.get('datum') or {}).get('jahr') or ''
PM=[(x,p) for x in X for p in x.get('personen',[])]; OM=[(x,o) for x in X for o in x.get('orte',[])]
def lines(M): return '\n'.join(f"{i} | {m['n']} | «{m.get('s','')}» | {m.get('zusatz','')} | {x['id']} | {year(x)} | {x.get('titel','')}" for i,(x,m) in enumerate(M,1))
HEAD="Schuldenbuch eines Herrn von Scharnachtal, Oberhofen am Thunersee, 1416–1431 (StABE DQ 336 und 337). "
PP=HEAD+"""Unten stehen alle Personennennungen: Nummer | Name | Wortlaut | Zusatz | Eintrag (Band_Aufnahme_Seite+Nr.) | Jahr | Titel des Eintrags. Bilde daraus das Personenregister: fasse die Nennungen derselben Person zusammen. Beide Bände sind vom selben Schreiber und aus denselben Jahren; dieselbe Person kommt in beiden vor. Fasse zusammen, wenn Name, Beruf, Ort oder Geschäft es tragen; bei blossen Vornamen («Hensli», «Peter») nur innerhalb desselben Kontos oder wenn der Zusammenhang eindeutig ist, sonst eigene Einträge. Knechte und Mägde des Hauses mit gleichem Vornamen aus denselben Jahren gelten als dieselbe Person. Jede Nummer kommt genau einmal vor.

Antwort nur als JSON-Liste, alphabetisch nach Familiennamen:
[{"name": "Peter Bremgarter", "sort": "Bremgarter, Peter", "art": "person | gruppe | institution", "taetigkeit": "Beruf, Amt oder Stand, falls genannt", "ort": "Wohn- oder Herkunftsort (heutiger Name), falls genannt", "notiz": "ein Satz: wer das nach dem Buch ist (Verwandtschaft, Geschäft), ohne Wissen von ausserhalb", "m": [Nummern]}]

"""
OP=HEAD+"""Unten stehen alle Ortsnennungen: Nummer | Name | Wortlaut | – | Eintrag | Jahr | Titel. Bilde daraus das Ortsregister, ein Eintrag je Ort. Jede Nummer kommt genau einmal vor. Der Raum ist meist Thunersee, Interlaken, Berner Oberland, Bern.

Antwort nur als JSON-Liste: [{"name": "heutiger Name (Siedlung, Gemeinde, Flur, Gebäude)", "art": "ort | flur | gebäude | gewässer | region", "bei": "Gemeinde oder Lage, falls nicht derselbe Name", "lat": 46.73, "lon": 7.67, "sicher": "sicher | wahrscheinlich | unsicher", "notiz": "nur wenn nötig, ein Satz zur Bestimmung", "m": [Nummern]}]
lat/lon nur, wenn der Ort bestimmt ist (Fluren und Gebäude: Lage des Orts, bei dem sie liegen, sonst weglassen).

"""
if __name__=='__main__':
    with ThreadPoolExecutor(2) as ex:
        a=ex.submit(ask,PP+lines(PM),'high',2400); b=ex.submit(ask,OP+lines(OM),'medium',1500); P,O_=a.result(),b.result()
    for nm,R,M in (('personen',P,PM),('orte',O_,OM)):
        seen=[i for r in R for i in r['m']]; print(nm,len(R),'Einträge,',len(M),'Nennungen, fehlend',sorted(set(range(1,len(M)+1))-set(seen))[:20],'doppelt',len(seen)-len(set(seen)))
    json.dump(dict(persons=P,places=O_),open('reg_raw.json','w'),ensure_ascii=False,indent=1)
