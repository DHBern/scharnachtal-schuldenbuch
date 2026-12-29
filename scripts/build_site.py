"""data/ -> site/data/book.json. No dependencies.

text.jsonl      the reading (Claude Opus 5.6), per opening: sides, folio, entries, lines
entries.jsonl   per entry: title, regest, kind, persons, places, date, amounts
register.json   persons and places with their mentions and links
relations.jsonl who owes and who gives, per entry; S is the writer; «unsicher» where fewer than two of three passes agree or the text leaves the direction open
lines.jsonl     baselines of the line finder (Transkribus) and, where there is one, the transcription of 2019
"""
import html, json, re, unicodedata
from pathlib import Path
R = Path(__file__).resolve().parents[1]; D = R / "data"
rows = lambda f: [json.loads(x) for x in (D / f).open()] if (D / f).exists() else []

# ---- calendar (Julian) ----
def jdn(y, m, d):
    a = (14 - m) // 12; yy = y + 4800 - a; mm = m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - 32083
def from_jdn(j):
    c = j + 32082; d = (4 * c + 3) // 1461; e = c - 1461 * d // 4; m = (5 * e + 2) // 153
    return d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1
def easter(y):
    a, b, c = y % 4, y % 7, y % 19; d = (19 * c + 15) % 30; e = (2 * a + 4 * b - d + 34) % 7
    return jdn(y, (d + e + 114) // 31, (d + e + 114) % 31 + 1)
def day(dt):
    """(iso, how) from feast, relation, weekday and year; None where the text does not fix a day."""
    y, f = dt.get("jahr"), str(dt.get("fest") or "")
    if not y or not f: return None
    if m := re.fullmatch(r"ostern([+-]\d+)?", f): j = easter(y) + int(m[1] or 0)
    elif m := re.fullmatch(r"(\d\d)-(\d\d)", f): j = jdn(y, int(m[1]), int(m[2]))
    else: return None
    b, w = dt.get("bezug") or "am", dt.get("wochentag")
    if b == "vorabend": j -= 1
    elif b in ("vor", "nach"):
        if w is None: return None
        s = -1 if b == "vor" else 1; j += s
        while j % 7 != w: j += s
    elif w is not None and j % 7 != w: return None
    return "%04d-%02d-%02d" % from_jdn(j)

# ---- text ----
plain = lambda t: re.sub(r"~~|\^|\[\?\]|[()]", "", t)
def fold(s):
    s = unicodedata.normalize("NFKD", plain(s).lower())
    return "".join(c for c in s if c.isalnum())
def chars(t):
    """the visible characters with their marks: a(bbreviation expanded) d(eleted) i(nserted) u(ncertain)"""
    out, a, d, i, k = [], False, False, False, 0
    while k < len(t):
        if t.startswith("~~", k): d = not d; k += 2; continue
        if t.startswith("[?]", k):
            for c in reversed(out):
                if c[0].isspace(): break
                c[1].add("u")
            k += 3; continue
        if t.startswith("[...]", k): out.append(["[…]", {"g"} | ({"d"} if d else set())]); k += 5; continue
        c = t[k]; k += 1
        if c == "^": i = not i; continue
        if c == "(": a = True; continue
        if c == ")": a = False; continue
        out.append([c, {x for x, y in (("a", a), ("d", d), ("i", i)) if y}])
    return out
def render(lines, mentions):
    """HTML per line; mentions = [(surface, kind, register id)]"""
    L = [chars(l["t"]) for l in lines]; ent = [[None] * len(l) for l in L]; hit = 0
    for s, kind, rid in sorted(mentions, key=lambda m: -len(m[0])):
        f = fold(s)
        if not f: continue
        seq = [(i, j, x) for i, l in enumerate(L) for j, (c, _) in enumerate(l) for x in fold(c)]
        flat = "".join(x for _, _, x in seq); p = flat.find(f); ok = False
        while p >= 0:
            span = seq[p:p + len(f)]; (i0, j0, _), (i1, j1, _) = span[0], span[-1]
            left = j0 == 0 or not L[i0][j0 - 1][0].isalnum(); right = j1 == len(L[i1]) - 1 or not (L[i1][j1 + 1][0].isalnum() or unicodedata.combining(L[i1][j1 + 1][0][0]))
            if left and all(ent[i][j] is None for i, j, _ in span):
                for i in range(i0, i1 + 1):
                    for j in range(j0 if i == i0 else 0, (j1 if i == i1 else len(L[i]) - 1) + 1): ent[i][j] = (kind, rid)
                j = j1 + 1
                while j < len(L[i1]) and unicodedata.combining(L[i1][j][0][0]): ent[i1][j] = (kind, rid); j += 1
                ok = True; break
            p = flat.find(f, p + 1)
        hit += ok
    out = []
    for l, e in zip(L, ent):
        h, cur, mk = [], None, None
        for (c, m), x in zip(l + [["", None]], e + [None]):
            key = tuple(sorted(m)) if m is not None else None
            if mk is not None and (key != mk or x != cur) and mk: h.append("</span>")
            if x != cur:
                if cur: h.append("</a>")
                if x: h.append(f'<a class="{x[0]}" href="#/{"person" if x[0] == "per" else "ort"}/{x[1]}">')
            if key and (key != mk or x != cur): h.append(f'<span class="{" ".join("m" + q for q in key)}">')
            cur, mk = x, key; h.append(html.escape(c))
        out.append("".join(h))
    return out, hit

def main():
    X = {x["id"]: x for x in rows("entries.jsonl")}; G = {r["key"]: r for r in rows("lines.jsonl")}
    reg = json.loads((D / "register.json").read_text()) if (D / "register.json").exists() else dict(persons=[], places=[])
    of = {}
    for kind, L in (("per", reg["persons"]), ("ort", reg["places"])):
        for r in L:
            for eid, s in r["m"]: of.setdefault(eid, []).append((s, kind, r["id"]))
    O, st = [], dict(entries=0, lines=0, mentions=0, found=0, dated=0, days=0)
    for r in rows("text.jsonl"):
        k = r["key"]; g = G.get(k, dict(w=1, h=1, lines=[])); w = g["w"]; sides = []
        for s in r["sides"]:
            E = []
            for i, e in enumerate(s["entries"], 1):
                eid = f"{k}_{s['side'][0].upper()}{i}"; x = X.get(eid, {}); ms = of.get(eid, []); h, hit = render(e["lines"], ms); dt = x.get("datum") or {}
                iso = day(dt) if dt else None; st["entries"] += 1; st["lines"] += len(h); st["mentions"] += sum(bool(fold(m[0])) for m in ms); st["found"] += hit; st["dated"] += bool(dt.get("jahr")); st["days"] += bool(iso)
                E.append({q: v for q, v in dict(id=eid, st=e["state"], h=h, n=[l["n"] for l in e["lines"]], t=x.get("titel"), r=x.get("regest"), a=x.get("art"), y=dt.get("jahr"), yw=dt.get("jahr_wie"), ds=dt.get("s"), d=iso, b=x.get("betraege"), w=x.get("waren"), g=x.get("gegenkonto"), wo=x.get("worte"),
                    p=list(dict.fromkeys(m[2] for m in ms if m[1] == "per")), o=list(dict.fromkeys(m[2] for m in ms if m[1] == "ort"))).items() if v not in (None, [], "")})
            sides.append(dict(s=s["side"][0].upper(), e=E))
        rows_ = {}
        for n, l in enumerate(g["lines"], 1):
            b = l["b"]
            if len(b) > 4: b = [b[round(i * (len(b) - 1) / 3)] for i in range(4)]  # four points draw the line; all of them are two thirds of the file
            if len(b) >= 2: rows_[n] = [round(v / w * 1e4) for p in [(x, y - 78) for x, y in b] + [(x, y + 28) for x, y in reversed(b)] for v in p]
        O.append(dict(k=k, v=k[:3], p=int(k[4:]), f=r.get("blatt"), note=r.get("note"), sides=sides, rows=rows_, old={n: l["t"] for n, l in enumerate(g["lines"], 1) if l["t"].strip()}))
    A = ["schuld", "gabe", "buerge"]
    net = [[b["id"], A.index(b["art"]), b["von"], b["an"], b.get("w") or 0, b.get("wofuer") or 0, b.get("fuer") or 0, int(bool(b.get("unsicher")))] for b in rows("relations.jsonl")]
    keep = lambda L: [{q: v for q, v in r.items() if v not in (None, [], "")} for r in L]
    (R / "site/data").mkdir(exist_ok=True, parents=True)
    (R / "site/data/book.json").write_text(json.dumps(dict(openings=O, persons=keep(reg["persons"]), places=keep(reg["places"]), net=net), ensure_ascii=False, separators=(",", ":")))
    print(st, "persons", len(reg["persons"]), "places", len(reg["places"]))
if __name__ == "__main__": main()
