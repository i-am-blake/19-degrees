"""/season: for each reference beach on the NSW and Gold Coast, when the sea is warm enough for bull sharks (then and now)
and how much rain fell this week on the river behind it. The season comes from src/season.json (season19.py, monthly);
the rain is read by the page from /data/rain-watch.json (rainwatch19.py, daily), so it stays current between weekly builds."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))

def build(write, page):
    S = json.load(open(os.path.join(HERE, "season.json"), encoding="utf-8"))
    to = max(v["data_to"] for v in S.values())
    body = CSS + """  <p class="lead"><b>Shark season and rain at your beach.</b> Pick a beach to see when the sea is warm enough for bull sharks, then and now, and how much rain fell this week on the river behind it.</p>
  <div class="seas">
   <div class="chips" id="pick" role="group" aria-label="Beach"></div>
   <div class="srgrid">
    <section class="pan" aria-labelledby="h-cal"><h2 id="h-cal">Season calendar</h2><div class="big" id="c-big"></div><p class="sub" id="c-sub"></p>
     <div class="cal" id="c-cal" role="img"></div><div class="facts" id="c-facts"></div>
     <p class="sub">Bull sharks mostly stay out of water colder than 19°C. Warm water doesn't mean a shark is there; it means the season is open.</p></section>
    <section class="pan" aria-labelledby="h-rain"><h2 id="h-rain">Rain watch</h2><div class="big" id="r-big">Loading this week's rain…</div><p class="sub" id="r-sub"></p>
     <div class="bars" id="r-bars" role="img" hidden></div><div id="r-status"></div><div class="facts" id="r-facts"></div>
     <p class="sub">The 100 mm mark comes from the Gold Coast, where bull shark catches rose 1 to 8 days after that much rain fell across the catchment (Werry et al. 2018). It hasn't been tested at the other beaches.</p></section>
   </div>
  </div>
  <noscript><p class="note">This page needs JavaScript to show each beach.</p></noscript>
  <h2>How this is worked out</h2>
  <p>Sea: NOAA OISST v2.1 daily sea surface temperature, the 0.25° ocean cell nearest each beach, to __TO__. The season is the part of the year when the sea is 19°C or warmer, counted July to June. The start and end dates are ten-year averages, so any one year can run earlier or later. This is not a forecast. Rain: Bureau of Meteorology Water Data Online, daily totals to 9 am from gauges inside each river's catchment that reported in the last three days, averaged. Weeks over 100 mm: GHCN-Daily gauges in the same catchment, 2000 to 2025.</p>
  <p>More: <a href="/fathom/">The record, coast by coast</a> · <a href="/questions/when-is-shark-season-in-sydney">When is shark season in Sydney?</a> · <a href="/questions/is-it-safe-to-swim-after-heavy-rain">Is it safe to swim after heavy rain?</a></p>
  <p class="note">Context, not safety advice. Follow lifesavers, beach signs and local authorities. For current alerts in NSW, see <a href="https://www.sharksmart.nsw.gov.au/">SharkSmart</a>.</p>
  <script>
(function(){const C=__J__;let R={};const $=i=>document.getElementById(i);
const M=["Jul","Aug","Sep","Oct","Nov","Dec","Jan","Feb","Mar","Apr","May","Jun"],N=matchMedia("(max-width:480px)").matches;
const doy=s=>{let x=(new Date(s+" 2001")-new Date(2001,6,1))/864e5;if(x<0)x+=365;return x};
const fd=s=>new Date(s+"T12:00").toLocaleDateString("en-AU",{day:"numeric",month:"short"});
function span(p){if(!p.days)return"";if(p.all_year)return'<i style="left:0;width:100%"></i>';const a=doy(p.start),b=doy(p.end);
 return b>=a?`<i style="left:${a/365*100}%;width:${(b-a+1)/365*100}%"></i>`:`<i style="left:0;width:${(b+1)/365*100}%"></i><i style="left:${a/365*100}%;width:${(365-a)/365*100}%"></i>`}
const rng=p=>!p.days?"never":p.all_year?"all year":`${p.start} to ${p.end}`,the=n=>n==="Gold Coast"?"the Gold Coast":n;
let cur="Sydney";
function rain(n){const r=R[n];if(!r){$("r-big").textContent="Rain not available right now";$("r-sub").textContent="";return}
 const wk=r.events_per_year_2000_25!=null?`<div class="f"><div class="lab">Weeks over 100 mm</div><div class="v">${r.events_per_year_2000_25}<small>a year</small></div><div class="asof">average, 2000–25</div></div>`:"";
 $("r-facts").innerHTML=wk;
 if(!r.last8){$("r-big").textContent="No daily gauge here yet";$("r-sub").textContent=`None of the rain gauges in the ${r.river} catchment reports to the Bureau every day.`;$("r-bars").hidden=true;$("r-status").innerHTML="";return}
 const mx=Math.max(20,...r.last8),L=new Date(r.latest+"T12:00");$("r-bars").hidden=false;
 $("r-big").innerHTML=`<em>${Math.round(r.week_total)} mm</em> this week`;
 $("r-sub").textContent=`${r.current===1?"One rain gauge":"Average of "+r.current+" rain gauges"} in the ${r.river} catchment (${r.area_km2.toLocaleString()} km²), 7 days to 9 am ${fd(r.latest)}.${r.current<3?" With so few gauges reporting daily, a storm can be missed.":""}`;
 $("r-bars").innerHTML=r.last8.map((v,i)=>{const d=new Date(L-(7-i)*864e5);return`<div class="b"><em>${v>=1?Math.round(v):""}</em><i style="height:${Math.max(2,v/mx*90)}px"></i><span>${d.getDate()}</span></div>`}).join("");
 $("r-bars").setAttribute("aria-label","Daily rain, last 8 days: "+r.last8.map(v=>Math.round(v)+" mm").join(", "));
 $("r-status").innerHTML=r.week_total>=100?`<div class="status wait"><div><b>100 mm or more this week</b><span>On the Gold Coast, bull shark catches rose for 1 to 8 days after a week like this.</span></div></div>`:
  `<div class="status ok"><div><b>Below the 100 mm mark</b><span>${Math.round(100-r.week_total)} mm short of it.</span></div></div>`}
function show(n){cur=n;document.querySelectorAll("#pick button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.n===n));
 const c=C[n],t=c.then,w=c.now,dd=w.days-t.days;
 $("c-big").innerHTML=w.all_year?`Warm enough <em>all year</em>`:!w.days?`Not warm enough yet`:`<em>${w.start}</em> to <em>${w.end}</em>`;
 $("c-sub").textContent=w.all_year&&t.all_year?`The sea off ${the(n)} stays at 19°C or warmer all year, and did in the 1980s too.`:
  `The sea off ${the(n)} is at 19°C or warmer for ${w.days} days in a typical year now (seasons ${w.yrs}), ${dd>0?dd+" more than":dd<0?(-dd)+" fewer than":"the same as"} in ${t.yrs} (${rng(t)}).`;
 $("c-cal").innerHTML=`<div class="lane then"><span class="lab">${t.yrs}</span><div class="track">${span(t)}</div></div><div class="lane now"><span class="lab">${w.yrs}</span><div class="track">${span(w)}</div></div><div class="lane"><span></span><div class="m">${M.map(m=>"<span>"+m[0]+"</span>").join("")}</div></div>`;
 $("c-cal").setAttribute("aria-label",`19°C season off ${n}: ${rng(t)} in ${t.yrs}, ${rng(w)} in ${w.yrs}`);
 $("c-facts").innerHTML=`<div class="f"><div class="lab">Change a decade since 1982</div><div class="v">${c.p<0.05?(c.per_decade>0?"+":"")+c.per_decade+"<small>days</small>":"no clear change"}</div></div>`;
 rain(n)}
const P=$("pick");Object.keys(C).forEach(n=>{const b=document.createElement("button");b.type="button";b.textContent=n;b.dataset.n=n;b.onclick=()=>show(n);P.append(b)});
show(cur);
fetch("/data/rain-watch.json").then(r=>r.json()).then(j=>{R=j.beaches||{};rain(cur)}).catch(()=>rain(cur));})();
  </script>
"""
    body = body.replace("__J__", json.dumps(S, ensure_ascii=False)).replace("__TO__", f"{int(to[8:10])} {['January','February','March','April','May','June','July','August','September','October','November','December'][int(to[5:7]) - 1]} {to[:4]}")
    return [write("season", page("season", "Season Watch", "Tools", body,
                  desc="When the sea off ten NSW and Gold Coast beaches is warm enough for bull sharks, compared with the 1980s, and this week's rain in the river behind each beach."))]

CSS = """  <style>
.seas{display:grid;gap:18px;margin:16px 0 28px;--then:#5E7F95}
.seas .chips{display:flex;flex-wrap:wrap;gap:8px}
.seas .chips button{background:transparent;color:var(--ink);border:1px solid var(--rule);font:600 14px var(--f-body);padding:8px 14px;border-radius:999px;cursor:pointer;min-height:44px}
.seas .chips button[aria-pressed="true"]{background:var(--warm);color:#041A2C;border-color:var(--warm)}
.srgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}@media (max-width:820px){.srgrid{grid-template-columns:1fr}}
.seas .pan{background:rgba(11,44,70,.45);border:1px solid var(--rule);padding:clamp(18px,3vw,28px);display:grid;gap:16px;align-content:start;min-width:0}
.seas .pan h2{font:500 11px var(--f-data);letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin:0}
.seas .big{font:800 clamp(26px,3.6vw,36px)/1.1 var(--f-display);text-wrap:balance}.seas .big em{font-style:normal;color:var(--warm)}
.seas .sub{font-size:15px;color:var(--muted);margin:0}
.seas .cal{display:grid;gap:10px}.seas .lane{display:grid;grid-template-columns:4.6em 1fr;gap:10px;align-items:center}.seas .lane>*{min-width:0}
.seas .lane .lab{font:500 11px var(--f-data);color:var(--muted)}
.seas .track{position:relative;height:22px;border-radius:6px;background:rgba(232,241,242,.07);overflow:hidden}.seas .track i{position:absolute;top:0;bottom:0;border-radius:6px}
.seas .lane.then i{background:var(--then)}.seas .lane.now i{background:var(--warm)}
.seas .m{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));font:500 10px var(--f-data);color:var(--muted)}.seas .m span{overflow:hidden;white-space:nowrap}
.seas .facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:14px;border-top:1px solid var(--rule);padding-top:14px}.seas .facts:empty{display:none}
.seas .f .lab{font:500 10.5px var(--f-data);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.seas .f .v{font:700 22px/1.2 var(--f-display)}.seas .f .v small{font:500 13px var(--f-body);color:var(--muted);margin-left:3px}.seas .asof{font-size:12px;color:var(--muted)}
.seas .bars{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:6px;align-items:end;height:130px}
.seas .bars .b{display:flex;flex-direction:column;justify-content:flex-end;gap:4px;height:100%;text-align:center}
.seas .bars .b i{display:block;background:var(--cold);border-radius:4px 4px 0 0;min-height:2px}
.seas .bars .b span,.seas .bars .b em{font:500 10px var(--f-data);font-style:normal;color:var(--muted)}.seas .bars .b em{color:var(--ink)}
.seas .status{border-radius:12px;padding:12px 14px;display:flex;gap:10px}.seas .status.ok{background:rgba(90,180,229,.12);border:1px solid rgba(90,180,229,.35)}
.seas .status.wait{background:rgba(240,160,75,.15);border:1px solid rgba(240,160,75,.5)}.seas .status b{font:800 18px/1.2 var(--f-display)}
.seas .status span{color:var(--muted);font-size:14px;display:block;margin-top:2px}
  </style>
"""
