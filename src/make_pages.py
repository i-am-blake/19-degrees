"""Build the Sources and methods, Legal and Privacy pages from the built index.html, reusing its logo and wave
(like make_404.py) so they always match. Usage: python3 -I make_pages.py <index.html> <out_dir> [folder=branch ...]
Writes sources.html (from sources.json, plus any new data-branch README not yet in it), legal.html and privacy.html."""
import html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

src, out = sys.argv[1:3]
DATA_DIRS = sys.argv[3:]  # "folder=branch-name" pairs, e.g. ocean=ocean-data imos=imos-data
t = open(src, encoding="utf-8").read()

def a(label, url):
    return f'<a href="{html.escape(url)}" target="_blank" rel="noopener">{label}</a>'

import shell19
shell19.load(t)
CSS = shell19.CSS
DESC = {
 "sources": "Every data source and published study behind 19 Degrees, with its license, what it is used for, and the method notes behind each result.",
 "legal": "Terms of use for 19 Degrees: general information only, not safety or medical advice; how the text, code and data may be reused; corrections and liability.",
 "privacy": "What 19 Degrees collects: no cookies, no ads and no tracking across sites; aggregate visit counts; and how a message sent through the contact form is used.",
 "work-with-us": "Case study: how one person built and runs 19 Degrees, an open evidence base that joins public data, tests claims in the open and rebuilds itself every week. Available for projects with aquariums, universities and agencies.",
 "about": "Who runs 19 Degrees, how it is funded, how each claim is tested and graded, and how to challenge or correct a result.",
 "funders": "Fund independent, open research on sharks and a warming ocean: what your support pays for, how funders are thanked, and the independence policy.",
}
def page(slug, title, kicker, body, h1=None):
    return shell19.page(slug + ".html", title, kicker, body, h1, desc=DESC[slug])

def table(rows):
    head = "<tr><th>Data</th><th>From</th><th>Used for</th><th>License</th></tr>"
    return '<div class="tbl"><table>' + head + "".join(f"<tr><td>{d}</td><td>{f}</td><td>{u}</td><td>{l}</td></tr>" for d, f, u, l in rows) + "</table></div>"

MERGED = {"c2": "c16", "c37": "c6"}
def claim_links(h):
    """Claim numbers in the Used for column link to the claim's own page."""
    return re.sub(r"\bC(\d+)\b", lambda m: f'<a href="/claims/{MERGED.get("c" + m.group(1), "c" + m.group(1))}">C{m.group(1)}</a>', h)
REG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sources.json"), encoding="utf-8"))

def cell(e):
    return a(html.escape(e["name"]), e["url"]) if e.get("url") else html.escape(e["name"])

def auto_rows():
    """Data saved by a fetch job with a README_*.txt that sources.json doesn't cover yet, listed from the README."""
    covered = set(REG.get("hide", [])) | {r for g in REG["groups"] for e in g["sources"] for r in e.get("readme", [])}
    rows = []
    for spec in DATA_DIRS:
        folder, label = spec.split("=", 1)
        if not os.path.isdir(folder): continue
        for f in sorted(os.listdir(folder)):
            key = label + "/" + f
            if re.fullmatch(r"README(_\w+)?\.txt", f) and key not in covered:
                txt = re.sub(r"\s+", " ", open(os.path.join(folder, f), encoding="utf-8", errors="replace").read()).strip()
                lic = re.search(r"\b(CC BY[\w .-]*?\d\.\d|CC BY|CC0|public domain|Open Government Licence)\b", txt, re.I)
                title = re.split(r"[,(.]", txt, maxsplit=1)[0][:90]
                rows.append((html.escape(title), html.escape(txt[:240] + ("…" if len(txt) > 240 else "")), "Recently added", html.escape(lic.group(1) if lic else "See source")))
                print("make_pages: listed new source automatically:", key)
    return rows

METHODS = [
 "Sea temperature is the monthly HadISST average for the 1° patch of open sea nearest each bite or beach, about 110 km across. It describes the season, not the water a person was in, and runs a little warmer than water at the beach.",
 "Many bull shark bites, especially before 2000, happened in harbors and rivers, where the water can be warmer than the open-sea patch it is measured against.",
 "The look ahead to 2050 adds each beach's 1980–2025 warming trend to its 2016–2025 average month. It is a simple extrapolation, not a climate model; claim C3 uses 27 climate models instead.",
 "Fewer people swim in cold water, but white sharks still bite there, so people are in the water when bull sharks are not.",
]
_D = json.loads(re.search(r'id="n19-data">(.*?)</script>', t, re.S).group(1))
_M = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
_ym = lambda v: (_M[int(v[5:7]) - 1] + " " + v[:4]) if isinstance(v, str) else (_M[v["month"] - 1] + " " + str(v["year"]))
CURRENT = f'Updated {_D["built"]}. Monthly sea temperature to {_ym(_D["sst_last"])}; shark database to {_ym(_D["asid_last"])}. Today\'s beach readings refresh daily. Temperatures are in °C; 19°C is 66°F.'
src_body = '  <p class="lead">Everything on 19 Degrees is built from public data and published research. Each source keeps its own license. All code is on ' + a("GitHub", "https://github.com/i-am-blake/19-degrees") + ", so every result can be rerun.</p>\n  <p>" + CURRENT + "</p>\n"
for g in REG["groups"]:
    rows = [(cell(e), html.escape(e.get("from", "")), claim_links(html.escape(e.get("used_for", ""))), html.escape(e.get("license", ""))) for e in g["sources"]]
    src_body += f"  <h2>{html.escape(g['group'])}</h2>\n  {table(rows)}\n"
_auto = auto_rows()
if _auto:
    src_body += f"  <h2>Recently added</h2>\n  {table(_auto)}\n"
src_body += "  <h2>Method notes</h2>\n  <ul>" + "".join(f"<li>{m}</li>" for m in METHODS) + "</ul>\n"
src_body += "  <p>Naming a source doesn't mean it endorses this site. See the " + '<a href="/legal.html">legal page</a>' + ".</p>\n"

LEGAL = [
 ("License", "Code: " + a("Apache License 2.0", "https://github.com/i-am-blake/19-degrees/blob/main/LICENSE") + ". Text, charts and images: " + a("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/") + '; credit "19 Degrees". Data keeps its own license, listed on the <a href="/sources.html">sources page</a>. The 19 Degrees name and logo are not licensed for reuse.'),
 ("General information only", "19 Degrees is an independent educational project. It summarizes public data and published research and may contain errors or be out of date. It is general information only, not safety, medical, legal or professional advice, and is provided \"as is\" without warranty of any kind."),
 ("Not a guide to whether or where to swim", "Don't rely on this site to decide whether or where to swim. Follow lifesavers, beach signs and local authorities. Results describe how often bites came under past conditions; they are not forecasts, and conditions don't cause bites on their own. In an emergency, call your local emergency number: 000 in Australia, 911 in the US and Canada, 999 in the UK, 112 across Europe and on most mobile phones worldwide."),
 ("First aid", "First-aid information summarizes published research. It is not a substitute for first-aid training or for help from emergency services."),
 ("No affiliation or endorsement", "19 Degrees is not affiliated with, sponsored by or endorsed by any organization, data provider, government agency, research group or company named on the site. Naming a source, citing a study or linking a page does not mean that organization has reviewed or approved this site."),
 ("Third-party data", "Results depend on data published by others, which can change, be corrected or contain errors. Bites reported in the news after the database's latest month are marked unconfirmed until the database covers them."),
 ("Products", "Product information summarizes published independent tests, which are linked. It is not the author's own testing, and it is not an endorsement or a criticism of any maker or product."),
 ("Links to other sites", "Links to other sites are provided for reference. The author does not control and is not responsible for their content, accuracy or availability."),
 ("Classroom materials", "Classroom sheets are intended for use under a teacher's or parent's supervision."),
 ("Support and donations", "Support sent through " + a("Ko-fi", "https://ko-fi.com/19degrees") + " is a personal gift to the project's author to help keep it running. 19 Degrees is not a registered charity, gifts are not tax-deductible, and nothing is given in return."),
 ("Corrections, copyright and privacy requests", 'Report an error, a copyright concern, or a privacy concern (for example, from someone connected to a bite) through the <a href="/#contact">contact form</a>. Reports are reviewed and the page is corrected or the material removed where appropriate.'),
 ("Limitation of liability", "To the extent the law allows, the author accepts no liability for any loss or harm arising from use of this site, its data, its downloads or anything built from them. Nothing here limits rights that cannot be limited by law."),
 ("Governing law", "These terms are governed by the laws of the State of Washington, USA. Nothing here takes away consumer protections that the law where you live gives you."),
]
leg_body = ""
leg_body += "".join(f"  <h2>{h}</h2>\n  <p>{p}</p>\n" for h, p in LEGAL)
leg_body += "  <p>Last updated 5 November 2026.</p>\n"

PRIV = [
 ("What this site collects", "No cookies, no ads and no tracking across sites. Visits and clicks are counted with " + a("GoatCounter", "https://www.goatcounter.com/") + ", which keeps aggregate counts and stores no personal data. Clicking Donate opens " + a("Ko-fi", "https://ko-fi.com/") + "'s tip form on the page; only then does Ko-fi load, under its own privacy policy, and it may set cookies."),
 ("The contact form", "The form sends your name, email address and message to the author through " + a("Web3Forms", "https://web3forms.com/") + ", which passes it on to the author's email. They are used only to reply and are never sold or shared. Messages are kept for up to two years, so a conversation can be followed up, and then deleted. Ask through the form to have yours deleted sooner."),
 ("Hosting", "The site is served through " + a("Cloudflare", "https://www.cloudflare.com/privacypolicy/") + " and " + a("GitHub Pages", "https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement") + ", which may keep server logs for security."),
 ("Other sites", "Links such as Ko-fi, social media and data sources take you to other sites with their own privacy policies."),
 ("Children", "Under 13? Ask a parent, guardian or teacher to use the contact form for you."),
]
pri_body = '  <p class="lead">19 Degrees collects as little as possible.</p>\n' + "".join(f"  <h2>{h}</h2>\n  <p>{p}</p>\n" for h, p in PRIV) + "  <p>Last updated 5 November 2026.</p>\n"


# Funders and partners: a page for grant makers, partners and supporters. Counts come from the built index.html.
def tile(label):
    m = re.search(r'<span class="lab">' + label + r'</span><span class="big"[^>]*>(\d+)<', t)
    return m.group(1) if m else "?"
m_open = re.search(r"Pick one of the (?:<[^>]+>)?(\d+)", t)
m_done = re.search(r'(\d+) / (\d+)</span> claims with a first look or a result', t)
n_claims, n_sources, n_products = tile("Testable claims"), tile("Data sources joined"), tile("Products checked")
n_open = m_open.group(1) if m_open else "?"
n_done = m_done.group(1) if m_done else "?"
m_wait = re.search(r'(\d+) / \d+</span> claims waiting for data', t)
n_wait = m_wait.group(1) if m_wait else "?"
pct = round(100 * int(n_done) / int(n_claims)) if n_done.isdigit() and n_claims.isdigit() else 0
# Supporters who asked to be named (edit src/supporters.json: ["Name", ...]); the list only shows once it has names
try:
    _sup = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "supporters.json"), encoding="utf-8"))
except (OSError, ValueError):
    _sup = []
SUPP = ('  <p class="thanks"><b>Thank you to our supporters:</b> ' + ", ".join(html.escape(n) for n in _sup) + ".</p>\n") if _sup else ""
KOFI = "https://ko-fi.com/19degrees"
CONTACT = "/#contact"
FUND_CSS = """<style>.hero-cta{display:flex;flex-wrap:wrap;gap:12px;margin:24px 0 8px}
.btn{display:inline-flex;align-items:center;min-height:48px;padding:0 22px;font:700 16px/1 var(--f-body);text-decoration:none;border:1.5px solid var(--warm)}
.btn.pri{background:var(--warm);color:#041A2C}.btn.pri:hover{background:#F6B970;color:#041A2C}.btn.sec{color:var(--ink)}.btn.sec:hover{background:rgba(240,160,75,.12);color:var(--ink)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:32px 0 8px}
.stats div{border:1px solid var(--rule);padding:14px 16px;display:flex;flex-direction:column;gap:4px}
.stats b{font:800 34px/1 var(--f-display);color:var(--ink)}.stats span{font:500 12px/1.4 var(--f-data);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:12px;margin-top:12px}
.cards div{border:1px solid var(--rule);padding:18px;display:flex;flex-direction:column;gap:8px}
.cards h3{font:700 18px/1.3 var(--f-display);margin:0;color:var(--ink)}.cards p{margin:0;font-size:15px;flex:1}.cards a{font-weight:600}
.cards .tag{font:500 11px/1.4 var(--f-data);letter-spacing:.1em;text-transform:uppercase;color:var(--warm)}
.rules{list-style:none;padding:0;display:grid;gap:10px}.rules li{border-left:3px solid var(--warm);padding:4px 0 4px 14px}
.goal{margin:28px 0 0}.goal .track{height:14px;background:rgba(232,241,242,.12);margin:8px 0 6px}.goal .fill{height:100%;background:var(--warm)}.goal p{margin:0;font-size:15px;max-width:none}.goal b{color:var(--ink)}
.tiers{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:12px;margin-top:12px}.tiers div{border-top:3px solid var(--warm);background:rgba(232,241,242,.04);padding:16px}.tiers h3{font:700 17px/1.3 var(--f-display);margin:0 0 6px;color:var(--ink)}.tiers p{margin:0;font-size:15px}
.story{display:grid;gap:4px;border-left:3px solid var(--cold);padding:4px 0 4px 18px;margin-top:12px}.story p{margin:0}
.status{border:1px solid var(--rule);padding:18px 20px;margin-top:12px}.status p{margin:0 0 8px}.status p:last-child{margin:0}</style>"""
OPPS = [
 ("Fund a claim", f"{n_wait} of the {n_claims} claims are still waiting for data or a test. Fund one, and it gets tested in the open, with the method set before the result is known."),
 ("Open a dataset", "Some claims can't be tested because the data isn't public or costs money. Fund the request, license or cleaning that opens one up for everyone."),
 ("Sponsor the schools program", "Free classroom sheets for three age ranges. Fund testing with teachers and new lessons built on real data."),
 ("Underwrite independent review", "Pay qualified scientists to check methods and results, so mistakes are found and published, not hidden."),
]
PRICE = {'Fund a claim': 'From $3,000', 'Open a dataset': 'From $2,500', 'Sponsor the schools program': '$3,500 per age range', 'Underwrite independent review': '$500 a review · $5,000 a year'}
WAYS = [
 ("Give once", "Like buying a coffee: quick, any size, and it adds up. Every contribution goes to the research.", KOFI, "Support on Ko-fi →", True),
 ("Give in someone's honor", "Add their name in the Ko-fi message, for an ocean lover, a surfer or a lifeguard.", KOFI, "Give in their honor →", True),
 ("Partner as an organization", "Foundations, councils, universities and companies can fund one of the projects above.", CONTACT, "Talk about a partnership →", False),
 ("Share data", "Agencies and researchers can contribute the data that lets an open claim be tested.", "/research#h-data", "How sharing works →", False),
]
def link(u, txt, ext):
    return f'<a href="{u}"' + (' target="_blank" rel="noopener"' if ext else "") + f">{txt}</a>"
fund_body = FUND_CSS + f"""
  <p class="lead">As the ocean warms, the places and seasons where people and sharks meet are shifting. Councils are choosing safety measures, families are deciding where to swim, and scientists are racing to keep up, often without the data to know what actually works. 19 Degrees tests those questions in the open and publishes every answer, including the surprising ones. Your support turns open questions into answers anyone can use.</p>
  <div class="hero-cta"><a class="btn pri" href="{KOFI}" target="_blank" rel="noopener">Support the research</a><a class="btn sec" href="/19-degrees-summary.pdf">Download the summary (PDF)</a></div>
  <div class="goal"><p><b>The goal: an answer for every claim.</b> {n_done} of {n_claims} claims have a first look or a result. <span style="white-space:nowrap">Help answer the next {n_wait}.</span></p><div class="track" role="img" aria-label="{n_done} of {n_claims} claims answered so far"><div class="fill" style="width:{pct}%"></div></div></div>
  <div class="stats"><div><b>Open</b><span>Code, data and methods</span></div><div><b>{n_sources}</b><span>Data sources joined</span></div><div><b>{n_products}</b><span>Safety products checked</span></div><div><b>Weekly</b><span>Data updates</span></div></div>
  <h2>Why it matters now</h2>
  <p>Shark and ocean-temperature research is spread across agencies, universities and countries, in datasets that rarely meet. As the water warms, the places and seasons where people and sharks overlap are changing faster than any one study can follow. 19 Degrees joins the evidence in one open place: what it says, what it doesn't say yet, and what data is missing. All code is open source (Apache 2.0) and all content can be reused with credit (CC BY 4.0).</p>
  <h2>Why this exists</h2>
  <div class="story"><p>Blake Erickson is a freediver and surfer who has been obsessed with sharks since he was a little kid. Years in the water taught him how much the ocean gives, and how much it needs looking after. He started 19 Degrees to give something back: an honest, open picture of how a warming sea is changing life for the people who use it and the sharks that live in it.</p></div>
  <h2>What you can fund</h2>
  <div class="cards">""" + "".join(f'<div><span class="tag">{PRICE[h]}</span><h3>{h}</h3><p>{d}</p>{link(CONTACT, "Fund this →", False)}</div>' for h, d in OPPS) + """</div>
  <p>Prices cover research time, data and outside experts. Larger partnerships combining several projects start at $15,000. Any amount helps on <a href="https://ko-fi.com/19degrees" target="_blank" rel="noopener">Ko-fi</a>.</p>
  <h2>Ways to give</h2>
  <div class="cards">""" + "".join(f"<div><h3>{h}</h3><p>{d}</p>{link(u, l, e)}</div>" for h, d, u, l, e in WAYS) + """</div>
  <h2>How funders are thanked</h2>
  <div class="tiers"><div><h3>Supporter</h3><p>Any gift. Thanked by name on this page, if you choose.</p></div><div><h3>Claim sponsor</h3><p>Fund a claim or a dataset. Credited on that claim and in its result.</p></div><div><h3>Project partner</h3><p>Fund one or more of the projects above. Listed here as a partner, with a report when the work is done.</p></div></div>
  <p>Thanks never buys influence. Every level follows the independence policy below.</p>
""" + SUPP + f"""  <h2 id="h-independence">Independence policy</h2>
  <ul class="rules">
    <li><b>Money never touches results.</b> Funders get no say over methods, results, grades or wording. A result that goes against a funder's interest is published the same way as any other.</li>
    <li><b>Everyone is tested the same way.</b> Funding is accepted from foundations, institutions, companies and individuals. Any funder's product or position is tested and graded exactly like everyone else's.</li>
    <li><b>Funding is public.</b> Funders of claims and projects are listed with what their money paid for.</li>
    <li><b>Neutral on contested measures.</b> 19 Degrees reports what the evidence shows on nets, drumlines and other measures, and takes no side.</li>
  </ul>
  <h2>Status and transparency</h2>
  <div class="status">
    <p>19 Degrees is an independent project. It is not a registered charity, so contributions are not tax-deductible.</p>
    <p>19 Degrees is open to working with a fiscal sponsor. If your organization offers fiscal sponsorship, <a href="/#contact">get in touch</a>.</p>
  </div>
  <p style="margin-top:32px">Want something like 19 Degrees built for your organization? See <a href="/work-with-us">how it was built</a>.</p>
  <p style="margin-top:12px">Questions about funding? Use the <a href="/#contact">contact form</a> and choose "Funding or partnership". The author replies to every message.</p>
"""


# Work with the author: a case study of how 19 Degrees was built, for organizations that want something like it. Counts come from the built index.html.
BUILT = [
 ("Data pipeline", "Joins shark-bite records, sea temperature, shark tracking, rainfall and coastal population into one dataset. It downloads everything again each week, keeps saved copies so an outage never stops an update, and asks each server politely so it is never blocked."),
 ("Evidence framework", f"{n_claims} testable claims, each with what would support it and what would rule it out, written down before the test. Grades follow fixed rules, and results that go against a claim are published the same way."),
 ("Checks before publishing", "Every number written into the text is checked against the data before anything goes live. When new data changes a result, publishing stops until the words are fixed."),
 ("Product and design", "A story for the public, a safety scorecard, answers to the questions people search, a season and rain tool for ten beaches, and classroom sheets for three age ranges, all built from the same data."),
 ("Reach", "Pages written for the questions people actually type into search engines and AI assistants, tracked monthly in 11 countries, plus open downloads for researchers."),
]
OFFER = [
 ("Aquariums and zoos", "Turn your research or monitoring data into a visitor-facing story or exhibit that stays current on its own."),
 ("Universities and research groups", "An open home for a lab's data and findings: a public site, downloads, and claims tested in the open."),
 ("Councils and agencies", "An independent read of the published evidence behind a program, using the same rules for every measure."),
 ("Education programs", "Classroom materials built from live data, set to the right level for each age range."),
]
work_body = FUND_CSS + f"""
  <p class="lead">Shark and ocean research is scattered across agencies, universities and countries. 19 Degrees brings it together in one open place, tests what the data supports, and keeps the answers current. The author designed, built and runs all of it.</p>
  <div class="hero-cta"><a class="btn pri" href="{CONTACT}">Talk about a project</a><a class="btn sec" href="/research">See the evidence</a></div>
  <div class="stats"><div><b>{n_sources}</b><span>Data sources joined</span></div><div><b>{n_claims}</b><span>Testable claims</span></div><div><b>{n_products}</b><span>Safety products checked</span></div><div><b>Weekly</b><span>Rebuilt and checked</span></div></div>
  <h2>The problem</h2>
  <p>Bite records sit in one database, tracking data in another and sea temperatures somewhere else. Findings go stale as soon as new bites are recorded, and the public mostly sees headlines. Councils, schools and swimmers had no single place that measured everything the same way.</p>
  <h2>What was built</h2>
  <div class="cards">""" + "".join(f"<div><h3>{h}</h3><p>{d}</p></div>" for h, d in BUILT) + f"""</div>
  <h2>How it works</h2>
  <ol>
    <li>Start from what people ask, not from whatever data is at hand.</li>
    <li>Write the claim, and what would prove it wrong, before running the test.</li>
    <li>Join the public data and run the test.</li>
    <li>Check every number in the text against the data.</li>
    <li>Publish, then rerun it all each week as new data arrives.</li>
  </ol>
  <h2>About the author</h2>
  <div class="story"><p>Blake Erickson is a product designer and product manager, and an ocean advocate with a lifelong obsession with sharks. As a freediver and surfer, he started 19 Degrees to give the ocean something back. He handles the data, the statistics, the design, the writing and the outreach.</p></div>
  <h2>What the author can build for you</h2>
  <div class="cards">""" + "".join(f"<div><h3>{h}</h3><p>{d}</p>{link(CONTACT, 'Talk about this →', False)}</div>" for h, d in OFFER) + f"""</div>
  <h2>Independence</h2>
  <ul class="rules">
    <li><b>Paid work never changes 19 Degrees.</b> No client gets a say over its methods, results, grades or wording.</li>
    <li><b>Same rules for everyone.</b> A client's product or program is tested and graded exactly like any other.</li>
    <li><b>Disclosed.</b> Any 19 Degrees page that touches a client's work says so.</li>
  </ul>
  <p style="margin-top:32px">To talk about a project, use the <a href="{CONTACT}">contact form</a> and choose "Hiring for a project". The author replies to every message.</p>
"""

about_body = FUND_CSS + f"""  <p class="lead">19 Degrees is an independent, open project that tests what a warming ocean means for sharks and for the people who share the water with them.</p>
  <h2>Who runs it</h2>
  <p>Blake Erickson designed, built and runs 19 Degrees on his own. He is a product designer, a freediver and a surfer, not a marine scientist, which is why every result here is built from published data and published studies, shows its method, and can be checked by anyone.</p>
  <h2>How it is funded</h2>
  <p>By donations from readers. There is no advertising. The <a href="/funders#h-independence">independence policy</a> applies to every contribution: funders get no say over methods, results, grades or wording.</p>
  <h2>How a claim is tested</h2>
  <ul class="rules">
    <li><b>Written down first.</b> Each claim says in advance what result would support it and what would rule it out.</li>
    <li><b>Graded by rule.</b> The same code sets every grade from the data, so a grade changes only when the evidence does. The <a href="/research#h-agenda">grade key</a> lists the rules.</li>
    <li><b>Published either way.</b> Results that go against a claim are published the same way as results that support it.</li>
    <li><b>Checked before it goes live.</b> Every number in the text is checked against the data on each weekly update. If they disagree, the update stops.</li>
  </ul>
  <h2>What it can and can't tell you</h2>
  <p>Most results here come from records of bites, catches and tagged sharks. They show when and where sharks and people have met, not the risk to one swimmer on one day. The site is general information, not safety advice, and it takes no side on nets, drumlines or other contested measures. See the <a href="/legal">terms</a>.</p>
  <h2>Corrections and challenges</h2>
  <p>Think a result is wrong? <a href="https://github.com/i-am-blake/19-degrees/issues/new?template=challenge-result.yml" target="_blank" rel="noopener">Open a challenge on GitHub</a>, where anyone can read it and the reply, or send the claim number and what you found through the <a href="{CONTACT}">contact form</a>. Corrections are credited by name, and every change to a result or a grade is recorded, with the reason, on the <a href="/changes">changes page</a>.</p>
  <h2>Open by default</h2>
  <p>The <a href="/open-data">data</a>, the <a href="https://github.com/i-am-blake/19-degrees">code</a> and the <a href="/sources">sources</a> are public. Code is under Apache 2.0 and text and charts under CC BY 4.0; each source keeps its own license.</p>
"""

os.makedirs(out, exist_ok=True)
for slug, title, kicker, body in (("sources", "Sources and methods", "Data and credits", src_body),
                                  ("legal", "Legal and disclaimer", "Terms of use", leg_body),
                                  ("privacy", "Privacy", "Your data", pri_body),
                                  ("funders", "Fund the research", "Fund the research", fund_body),
                                  ("about", "About 19 Degrees", "About", about_body),
                                  ("work-with-us", "Case study: building 19 Degrees", "Work with the author", work_body)):
    open(os.path.join(out, slug + ".html"), "w", encoding="utf-8").write(page(slug, title, kicker, body, {"funders": "Give every coast answers built on evidence, not fear.", "work-with-us": "An open evidence base, built and run by one person."}.get(slug)))
print("pages: sources.html, legal.html, privacy.html, funders.html, work-with-us.html, about.html")
