"""Answers to the questions people search about sharks (data: answers19.json; questions tracked monthly by tracker19.py).
Builds /questions/ (global questions, then regional ones by country, Australia first) and one page per answer at
/questions/<slug>, and the short question blocks on Home and Safety (block(), called by tab_pages.py).
Nothing here repeats a claim's result: an answer gives the short version and links to the claims for the evidence.
Staying current:
  - an answer's label follows its main claim's grade (grade_from). If the claim was regraded since the answer was written
    (written_grade), the answer is held back, with a warning, until its wording is reviewed;
  - answers with bite counts (asid_month) are held back the same way once the shark-incident database moves past that month;
  - outside figures carry a date (fresh.next) by which to check for a newer release; past it, the build warns."""
import datetime, html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, "answers19.json"), encoding="utf-8"))
import shell19
MON = "January February March April May June July August September October November December".split()
esc = lambda x: html.escape(str(x), quote=True)
def text(h): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()
def warn(msg): print(f"::warning::answers: {msg}")

def parse_claims(doc):
    """{cid: {label, grade, cls, title}} from the claim cards in the full page."""
    out = {}
    for m in re.finditer(r'<article class="claim" id="(c\d+)" data-status="\w+">(.*?)</article>', doc, re.S):
        h = re.search(r'<span class="cid">(C\d+)</span><span class="subt">.*?</span><span class="(cstat[^"]*)">(.*?)</span></div><h4>(.*?)</h4>', m.group(2), re.S)
        if h: out[m.group(1)] = dict(label=h.group(1), cls=h.group(2), grade=text(h.group(3)), title=text(h.group(4)))
    return out

def label_for(grade):
    if grade in ("Strong", "Supported"): return "Strong evidence", "fact"
    if grade in ("Early yes", "Leans yes", "Early no", "Leans no"): return "Some evidence", "lean"
    if grade in ("Unclear", "First look"): return "Early evidence", "open"
    if grade == "Ruled out": return "Ruled out", "open"
    return "Not answered yet", "none"

def _ym(v):
    if isinstance(v, dict): return f"{v['year']}-{int(v['month']):02d}"
    return str(v)[:7]

def resolve(claims, D, quiet=False):
    """The answers to show, with their labels and as-of lines; held answers are left out."""
    today = datetime.date.today().isoformat(); asid = _ym(D["asid_last"]) if D.get("asid_last") else None
    built = D.get("built", today)[:10]; b = datetime.date.fromisoformat(built)
    out = []
    for a0 in DATA["answers"]:
        a = dict(a0); f = a.get("fresh") or {}
        c = a.get("grade_from")
        if c:
            if c not in claims: (quiet or warn(f"{a['id']}: claim {c} not found, answer held")); continue
            g = claims[c]["grade"]
            if g != a.get("written_grade"):
                quiet or warn(f"'{a['q']}' held for review: {c} is now '{g}' (was '{a.get('written_grade')}' when the answer was written)"); continue
            a["status"], a["cls"] = label_for(g)
        if a.get("asid_month") and asid and asid != a["asid_month"]:
            quiet or warn(f"'{a['q']}' held for review: its bite counts run to {a['asid_month']}, the database now to {asid}"); continue
        parts = []
        if f.get("auto") == "asid" and a.get("asid_month"): y, m = a["asid_month"].split("-"); parts.append(f"bite records to {MON[int(m) - 1]} {y}")
        if f.get("auto") == "claims": parts.append(f"evidence as of {b.day} {MON[b.month - 1]} {b.year}")
        if f.get("text"): parts.append(f["text"])
        a["asof"] = "; ".join(parts)
        if f.get("next") and f["next"] < today and not quiet: warn(f"'{a['q']}': check for a newer release ({f.get('text', '')}; due {f['next']})")
        if re.search(r"\b(safe to swim|guarantee|proven to protect|prevents? (all|every) )", text(a["a"]), re.I): raise SystemExit(f"answers19: '{a['q']}' overstates the evidence")
        out.append(a)
    if not quiet:
        for src, due in DATA.get("sources_due", {}).items():
            if due < today: warn(f"source {src}: check for a newer release (due {due})")
    tier = lambda c: 0 if c in ("fact", "yes") else 2 if c in ("none", "no") else 1
    return sorted(out, key=lambda a: tier(a["cls"]))  # stable: answered, then partly, then not yet, in search order

def _summary(name):
    """This week's summary from the build folder if it was just made, else the copy kept in src/."""
    for p in (name, os.path.join(HERE, name)):
        try: return json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError): pass
    return {}

def values():
    """Numbers that regional answers quote from data the weekly build refreshes (Hawaii's incident list, California's database)."""
    v = dict(DATA.get("values_fallback", {}))
    h = _summary("hawaii.json"); bm = h.get("by_month")
    if bm and sum(bm):
        i = max(range(12), key=lambda k: bm[k]); r = bm[i] / (sum(bm) / 12)
        v.update(hi_peak=MON[i], hi_peak_n=bm[i], hi_n=sum(bm), hi_first=h.get("first", ""),
                 hi_ratio="about twice" if 1.75 <= r < 2.5 else f"about {r:.1f} times")
    c = _summary("california.json").get("by_month")
    if c and sum(c): v["ca_share"] = f"{round(100 * sum(c[6:10]) / sum(c))}%"
    return v

def _chip(status, cls): return f'<span class="ast {cls}">{esc(status)}</span>'

def block(doc, D, ids, kicker, heading, sub, more):
    """Short cards for Home and Safety, linking to each answer's page. Returns "" if none of them is showing."""
    shown = {a["id"]: a for a in resolve(parse_claims(doc), D, quiet=True)}
    items = [shown[i] for i in ids if i in shown]
    if not items: return ""
    li = "".join(f'<li><a href="/questions/{a.get("long_page") or a["slug"]}"><span class="aq">{esc(a["q"])}</span><span class="aa">{a["a"]}</span>{_chip(a["status"], a["cls"])}</a></li>' for a in items)
    return (f'<div class="asked">{f"<div class=\"kicker\">{kicker}</div>" if kicker else ""}{heading}<p class="sub">{sub}</p>'
            f'<ol class="askl{" three" if len(items) == 3 else ""}">{li}</ol>{more}</div>')

def build(T, D, CLAIMS, write, page, long_date, written_long=(), long_titles={}, out=None):
    VALUES = values()
    A = resolve(CLAIMS, D); by = {a["id"]: a for a in A}
    for a in A:
        if a.get("long") and f"questions/{a['long']}" in written_long: a["long_page"] = a["long"]
    N = DATA["needs"]
    built = D.get("built", datetime.date.today().isoformat())[:10]
    def need(nid):
        n = N.get(nid)
        return f'<p class="need"><b>To answer this:</b> {esc(n["name"])}. {esc(n["who"])}. <span>{esc(n["access"])}.</span></p>' if n else ""
    def claims_ul(a):
        li = "".join(f'<li><a href="/claims/{c}"><b>{CLAIMS[c]["label"]}:</b> {esc(CLAIMS[c]["title"])}</a></li>'
                     for c in a["claims"] if c in CLAIMS)
        return f'<ul class="qclaims">{li}</ul>' if li else ""
    def came_out(c):
        """The claim's own result, from its card: the first sentence and any check that cuts against it."""
        m = re.search(r"<dt>What came out</dt><dd>(.*?)</dd>", CLAIMS[c].get("body", ""), re.S)
        if not m: return ""
        parts = re.split(r"(?<=[.?!])\s+(?=[A-Z])", text(m.group(1)))
        keep = parts[:1] + [x for x in parts[1:] if x.startswith("Check:")]
        return " ".join(keep)
    def evidence(a):
        """Each claim behind the answer, with its grade today and what its test found."""
        li = ""
        for c in a["claims"]:
            if c not in CLAIMS: continue
            g = CLAIMS[c]["grade"]; r = came_out(c)
            li += (f'<li><a href="/claims/{c}"><b>{CLAIMS[c]["label"]}:</b> {esc(CLAIMS[c]["title"])}</a> <span class="{CLAIMS[c]["cls"]}">{esc(g)}</span>'
                   + (f'<span class="qres">{esc(r)}</span>' if r else '<span class="qres">Not tested yet.</span>' if g == "Not yet tested" else "") + "</li>")
        return f'<ul class="qclaims">{li}</ul>' if li else ""
    def numbers(a):
        """A small table of the figures behind a counted answer: from the page's own data where it has them, else from the answer's file."""
        t = a.get("table")
        if a["id"] == "common_au" and D.get("ratio"):
            r = D["ratio"]; w = r["window"]; ym = lambda v: f"{MON[int(v[5:7]) - 1]} {v[:4]}"
            t = {"head": ["", f"{ym(w['start'])} to {ym(w['end'])}"], "rows": [["Coastal drowning deaths", f"{r['drown']:,}"], ["Deaths from shark bites", f"{r['shark']:,}"],
                 ["Drownings for every shark death", f"about {round(r['drown'] / r['shark'])}"]]}
        if not t: return ""
        return ('  <h2>The numbers</h2>\n  <div class="tbl"><table><thead><tr>' + "".join(f"<th>{esc(h)}</th>" for h in t["head"]) + "</tr></thead><tbody>"
                + "".join("<tr>" + "".join(f"<td>{esc(x)}</td>" for x in row) + "</tr>" for row in t["rows"]) + "</tbody></table></div>\n")
    HOW = {"fact": "This is a count from the sources named on this page, not a test. It is updated when they publish new figures, and the line under the answer says what period it covers.",
           "lean": "This answer rests on the claims listed on this page. They have some evidence behind them but are still being tested. If a claim's grade changes, the answer is taken down until it has been reviewed.",
           "open": "The evidence here is early: the data is thin, or the tests don't agree. Read the answer as the best reading so far, not a settled one.",
           "none": "No one has published the data that would answer this. This page says what data would."}
    def related(a):
        """Three other questions: ones that share a claim first, then the same region, then the rest, in search order."""
        key = lambda b: (0 if set(b["claims"]) & set(a["claims"]) else 1, 0 if b.get("region") == a.get("region") else 1)
        rest = sorted((b for b in A if b["id"] != a["id"]), key=key)[:3]
        return "".join(f'<li><a href="/questions/{b.get("long_page") or b["slug"]}">{esc(b["q"])}</a></li>' for b in rest)
    def card(a, n, where_extra=""):
        url = f'/questions/{a.get("long_page") or a["slug"]}'
        ul = "".join(f"<li>{x}</li>" for x in a["detail"])
        ev = "".join(f'<li><a href="/claims/{c}">{CLAIMS[c]["label"]}</a></li>' for c in a["claims"] if c in CLAIMS)
        see = f'<p class="qsrc"><a href="{a["see"][1]}">{esc(a["see"][0])}</a></p>' if a.get("see") else ""
        asof = f'<span class="qasof">{esc(a["asof"][:1].upper() + a["asof"][1:])}</span>' if a.get("asof") else ""
        evb = f'<p class="qev">The evidence, on Research:</p><ul class="qevl">{ev}</ul>' if ev else ""
        return (f'<details class="qa" id="a-{a["id"]}"><summary><span class="qhead"><span class="qn">{n:02d}</span>{_chip(a["status"], a["cls"])}</span><span class="qq">{esc(a["q"])}</span>'
                f'<span class="qans">{a["a"]}</span>{asof}<span class="qtog" aria-hidden="true"><span class="qs">Details</span><span class="qh">Hide</span><svg class="qchev" viewBox="0 0 12 8" width="12" height="8" aria-hidden="true"><path d="M1 1.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span></summary>'
                f'<div class="qbody">{"<ul>" + ul + "</ul>" if ul else ""}{evb}{see}{need(a.get("need"))}{where_extra}'
                f'<p><a class="qmore" href="{url}">Full answer →</a></p></div></details>')
    def local_card(q, n, lang):
        lab = {"yes": ("Counted", "fact"), "part": ("Partly answered", "lean"), "no": ("Not answered yet", "none")}[q[2]]
        ptr = f' <a href="#a-{q[4]}" data-to="a-{q[4]}">See “{esc(by[q[4]]["q"])}” above</a>' if q[4] and q[4] in by and not by[q[4]].get("region") else ""
        orig = (f'<p class="qsrc">Searched as: <span lang="{esc(lang)}">“' + "”, “".join(esc(x) for x in q[1].split(" · ")) + "”</span></p>") if q[1] else ""
        src = f'<p class="qsrc">{esc(q[6])}</p>' if len(q) > 6 and q[6] else ""
        ev = "".join(f'<li><a href="/claims/{c}">{CLAIMS[c]["label"]}</a></li>' for c in (q[7] if len(q) > 7 else []) if c in CLAIMS)
        ev = f'<p class="qev">The evidence, on Research:</p><ul class="qevl">{ev}</ul>' if ev else ""
        body = orig + ev + src + (need(q[5]) if q[2] != "yes" else "")
        say = q[3].format_map(VALUES).rstrip(".")
        return (f'<details class="qa"><summary><span class="qhead"><span class="qn">{n:02d}</span>{_chip(*lab)}</span><span class="qq">{esc(q[0])}</span><span class="qans">{esc(say)}.{ptr}</span>' + ('<span class="qtog" aria-hidden="true"><span class="qs">Details</span><span class="qh">Hide</span><svg class="qchev" viewBox="0 0 12 8" width="12" height="8" aria-hidden="true"><path d="M1 1.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span>' if body else '') + '</summary>'
                + (f'<div class="qbody">{body}</div>' if body else "") + "</details>")
    tier = lambda c: 0 if c in ("fact", "yes") else 2 if c in ("none", "no") else 1
    G = [a for a in A if not a.get("region")]
    glob = "".join(card(a, i + 1) for i, a in enumerate(G))
    regions = []
    for w, g in DATA["local"].items():
        items = [("s", a, tier(a["cls"])) for a in A if a.get("region") == w] + [("l", q, tier(q[2])) for q in g["qs"]]
        items.sort(key=lambda x: x[2])
        lst = "".join(card(x[1], i + 1) if x[0] == "s" else local_card(x[1], i + 1, g.get("lang", "en")) for i, x in enumerate(items))
        regions.append(f'<div class="qlist" data-where="{esc(w)}"{"" if w == "Australia" else " hidden"} lang="{esc(g.get("lang", "en"))}">'
                       + (f'<p class="note">{esc(g["note"])}</p>' if g.get("note") and w != "Australia" else "") + lst + "</div>")
    linked = {a.get("long_page") for a in A}
    more = [(sl, t) for sl, t in long_titles.items() if f"questions/{sl}" in written_long and sl not in linked]
    depth = ('  <h2 id="depth">In depth</h2>\n  <p class="note">Longer answers on the 19°C line and what it means.</p>\n  <ul class="qdepth">'
             + "".join(f'<li><a href="/questions/{sl}">{esc(t)}</a></li>' for sl, t in more) + "</ul>\n") if more else ""
    opts = "".join(f'<option value="{esc(w)}"{" selected" if w == "Australia" else ""}>{esc(w)}</option>' for w in DATA["local"])
    body = (CSS + '  <p class="lead">Answered with the evidence on this site. Each label shows how strong it is.</p>\n'
            '  <p class="note">These are the questions people type into search, in their words. The answers say "bite", the term researchers use.</p>\n'
            '  <h2 id="global">Global</h2>\n  <p class="note">Asked in every country.</p>\n  <div class="qlist">' + glob + "</div>\n"
            '  <h2 id="regional">Regional</h2>\n  <div class="qpick"><label for="qwhere">Asked in</label><select id="qwhere">' + opts + "</select></div>\n  "
            + "".join(regions) + "\n" + depth + JS
            + '  <p class="note">General information only, not safety, medical or professional advice. Follow lifesavers, beach signs and local authorities. Spotted an error? <a href="/#contact">Tell us</a>.</p>\n')
    written = [write("questions/index", page("questions/", "What are people asking about sharks online?", "Questions", body,
                     desc="Answers to the questions people search about sharks, worldwide and by country: how many shark attacks a year, whether they're rare or increasing, shark season, rain, nets and more."))]
    for a in A:
        if a.get("long_page"): continue
        secs = ""
        secs += numbers(a)
        if a["detail"]: secs += "  <h2>What we know</h2>\n  <ul>" + "".join(f"<li>{x}</li>" for x in a["detail"]) + "</ul>\n"
        if a["claims"]: secs += "  <h2>The evidence</h2>\n  <p>Each claim behind this answer, its grade today and what its test found. The full data, method and limits are on each claim's page.</p>\n  " + evidence(a) + "\n"
        secs += f'  <h2>How sure is this?</h2>\n  <p>{_chip(a["status"], a["cls"])} {HOW[a["cls"]]}</p>\n'
        if a.get("see"): secs += f'  <p><a href="{a["see"][1]}">{esc(a["see"][0])}</a></p>\n'
        if a.get("need"): secs += "  <h2>Still to find out</h2>\n  " + need(a["need"]) + "\n"
        if a.get("src"): secs += f"  <h2>Sources</h2>\n  <p>{esc(a['src'])}</p>\n"
        secs += f'  <h2>Cite this</h2>\n  <p class="note">19 Degrees ({built[:4]}). {esc(a["q"])} https://19-degrees.org/questions/{a["slug"]} (updated {built}). Free to reuse with credit (CC BY 4.0).</p>\n'
        secs += shell19.share_row(f"questions/{a['slug']}", f"{a['q']} {text(a['a'])}", "Share this answer")
        secs += f'  <h2>Related questions</h2>\n  <ul>{related(a)}</ul>\n  <p><a href="/questions/">All the questions →</a></p>\n'
        body = (f'  <p class="answer">{a["a"]}</p>\n  <p class="meta">{esc(a["status"])}' + (f' · {esc(a["asof"])}' if a.get("asof") else "") + "</p>\n" + secs
                + '  <p class="note">General information only, not safety, medical or professional advice. Follow lifesavers, beach signs and local authorities. Spotted an error? <a href="/#contact">Tell us</a>.</p>\n')
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": a["q"], "description": text(a["a"])[:300], "dateModified": D.get("built", "")[:10],
              "author": {"@type": "Organization", "@id": "https://19-degrees.org/#org", "name": "19 Degrees"}, "publisher": {"@id": "https://19-degrees.org/#org"},
              "mainEntityOfPage": f"https://19-degrees.org/questions/{a['slug']}"}
        written.append(write(f"questions/{a['slug']}", page(f"questions/{a['slug']}", a["q"], "Questions", body, desc=text(a["a"])[:300], jsonld=ld, crumbs=[("Questions", "/questions/")])))
    if out:  # plain versions for search engines and AI assistants: every answer as data, and a short guide to the site
        url = lambda a: f"https://19-degrees.org/questions/{a.get('long_page') or a['slug']}"
        rows = [{"question": a["q"], "answer": text(a["a"]), "evidence": a["status"], "scope": a.get("region", "Global"), "as_of": a.get("asof", ""),
                 "claims": [f"https://19-degrees.org/claims/{c}" for c in a["claims"] if c in CLAIMS], "sources": a.get("src", ""), "url": url(a)} for a in A]
        os.makedirs(os.path.join(out, "questions"), exist_ok=True)
        json.dump({"about": "Answers to the questions people search about sharks, from 19 Degrees (https://19-degrees.org). Free to reuse with credit (CC BY 4.0).",
                   "updated": built, "answers": rows}, open(os.path.join(out, "questions", "answers.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        lines = ["# 19 Degrees", "", "> A free, open site that tests claims about sharks, sea temperature and safety against public data, and updates itself every week. "
                 "Bull shark bites in Australia happen where the sea is 19°C or warmer; the site tracks that line as the ocean warms.", "",
                 f"Updated {built}. Content is free to reuse with credit (CC BY 4.0); cite the page you use. Every answer links to the claims that test it, with data, method and limits.", "",
                 "## Questions people search, answered", ""]
        lines += [f"- [{a['q']}]({url(a)}): {text(a['a'])} (Evidence: {a['status']}{'; ' + a['region'] if a.get('region') else ''})" for a in A]
        lines += ["", "## Main pages", "", "- [All questions](https://19-degrees.org/questions/): global and by country",
                  "- [Research](https://19-degrees.org/research): every claim, its grade, data, method and history",
                  "- [Story](https://19-degrees.org/story): the 19°C line explained with charts",
                  "- [Safety](https://19-degrees.org/safety): what the evidence says about shark safety products and programs",
                  "- [Open data](https://19-degrees.org/data/): the data files behind the charts", "- [Season Watch](https://19-degrees.org/season): the 19°C season and this week's rain at ten beaches",
                  "- [Incidents](https://19-degrees.org/incidents/): news-reported incidents in context, without names", "- [Sources](https://19-degrees.org/sources): every data source and its license",
                  "- [Answers as data](https://19-degrees.org/questions/answers.json)", ""]
        open(os.path.join(out, "llms.txt"), "w", encoding="utf-8").write("\n".join(lines))
    return written

CSS = """  <style>
.qlist{display:grid;gap:10px;margin:12px 0 28px}.qlist[hidden]{display:none}.qa{border:1px solid var(--rule);background:rgba(11,44,70,.45)}
.qa>summary{list-style:none;cursor:pointer;padding:16px 18px;display:grid;gap:8px}.qa>summary::-webkit-details-marker{display:none}
.qhead{display:flex;align-items:center;gap:12px}.qn{font:500 12px var(--f-data);color:var(--muted)}
.qq{font:700 19px/1.25 var(--f-display);color:var(--ink)}.qans{color:#C9DCE3;line-height:1.55}
.qasof{font-size:13px;line-height:1.5;color:var(--muted)}
.qtog{justify-self:start;display:inline-flex;align-items:center;gap:8px;margin-top:2px;padding:6px 12px 6px 14px;border:1px solid var(--rule);border-radius:999px;font-size:14px;font-weight:600;color:var(--ink)}
.qa>summary:hover .qtog,.qa>summary:focus-visible .qtog{border-color:#3395BE;background:rgba(51,149,190,.18)}
.qh{display:none}.qa[open] .qs{display:none}.qa[open] .qh{display:inline}
.qchev{display:block;flex:none;transition:transform .15s}
.qa[open] .qchev{transform:rotate(180deg)}.qbody{padding:0 18px 16px;display:grid;gap:8px;color:#C9DCE3;font-size:15px}
.qbody ul{margin:0;padding-left:20px}.qbody .qevl{padding:0;margin:0}.qev,.qsrc{margin:0;color:var(--muted)}.qevl{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:6px 14px}
.need{margin:0;color:var(--muted)}.need b{color:var(--ink)}.qmore{color:var(--cold);font-weight:600}
.ast{display:inline-block;font:500 11px/1.6 var(--f-data);letter-spacing:.06em;text-transform:uppercase;border:1px solid;border-radius:999px;padding:1px 9px}
.ast.fact{color:#7FD1AE}.ast.lean{color:var(--warm)}.ast.open{color:var(--cold)}.ast.none{color:var(--muted)}

.qdepth{margin:8px 0 28px;padding-left:20px;display:grid;gap:8px}.qdepth a{color:var(--cold);font-weight:600}
.qpick{display:flex;flex-direction:column;gap:6px;margin:8px 0 14px;max-width:360px}.qpick label{font-weight:700}
.qpick select{min-height:48px;padding:0 40px 0 14px;border-radius:10px;border:1.5px solid var(--rule);background:#0B2C46 url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='9'%3E%3Cpath d='M1 1l6 6 6-6' fill='none' stroke='%23E8F1F2' stroke-width='2'/%3E%3C/svg%3E") no-repeat right 14px center;color:var(--ink);font:inherit;font-size:16px;appearance:none;-webkit-appearance:none}
  </style>
"""
JS = """  <script>
(function(){var s=document.getElementById("qwhere");if(!s)return;
function show(w){document.querySelectorAll(".qlist[data-where]").forEach(function(d){d.hidden=d.getAttribute("data-where")!==w});try{localStorage.setItem("qwhere",w)}catch(e){}}
var v=null;try{v=localStorage.getItem("qwhere")}catch(e){}if(v&&document.querySelector('.qlist[data-where="'+v+'"]')){s.value=v;show(v)}
s.addEventListener("change",function(){show(s.value)});
function open(){var d=location.hash&&document.getElementById(location.hash.slice(1));if(d&&d.tagName==="DETAILS"){d.open=true}}
addEventListener("hashchange",open);open();
document.addEventListener("click",function(e){var l=e.target.closest&&e.target.closest("a[data-to]");if(l){var d=document.getElementById(l.getAttribute("data-to"));if(d)d.open=true}});})();
  </script>
"""
