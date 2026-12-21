"""Build the offline constituency explorer from the audited CSV reports."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_report(name, key):
    with (ROOT / 'reports' / (name + '.csv')).open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    result = {r[key]: r for r in rows}
    if len(rows) != len(result):
        raise ValueError(f"Duplicate {key} in {name}")
    return result


def records():
    seats = read_report('seats', 'seat_id')
    contests = read_report('contests', 'seat_id')
    conflicts = read_report('state_exceptions', 'seat_id')
    states = read_report('states', 'state')
    if not contests.keys() <= seats.keys() or not conflicts.keys() <= seats.keys():
        raise ValueError('Report contains unknown seats')
    desk = read_report('review_queue', 'seat_id')
    reasons = {
        "geography": "state conflict", "close_result": "narrow margin",
        "method_change": "electronic lead reversed", "uncontested": "uncontested",
        "nota_above_second": "NOTA above second", "runner_alias": "runner-up alias",
        "repeated_name": "name used in more than one state",
    }
    if set(desk) != set(seats):
        raise ValueError("Review queue coverage differs from seat register")
    rows = []
    for key, s in seats.items():
        state = s['state']
        code = states[state]['state_id']
        conflict = conflicts.get(key)
        if not key.startswith(code) or (conflict and conflict['lookup_state'] != state):
            raise ValueError(f'State lookup mismatch for {key}')
        r = dict(id=key, state=state, code=code, seat=s['constituency'], winner=s['winner'],
                 party=s['winner_party'], raw=conflict['raw_state'] if conflict else None,
                 margin=None, votes=int(s['votes']))
        signals = [name for field, name in reasons.items() if desk[key][field] == "1"]
        if len(signals) != int(desk[key]["checks_triggered"]):
            raise ValueError(f"Incorrect review reason count for {key}")
        r.update(priority=int(desk[key]["priority"]), signals=signals)
        if s['status'] == 'Uncontested':
            if key in contests or s['margin'] or s['runner_up']:
                raise ValueError('Uncontested seat in rankings')
        else:
            c = contests[key]
            for field in ('margin', 'votes', 'winning_votes', 'runner_votes', 'state'):
                if s[field] != c[field]:
                    raise ValueError(f'Inconsistent {field} for {key}')
            r.update(runner=c['runner_up'], margin=int(c['margin']), evm=int(c['evm_gap']),
                     postal=int(c['postal_gap']), nota=int(c['nota']), win=int(c['winning_votes']),
                     second=int(c['runner_votes']))
            if not r['win'] - r['second'] == r['margin'] == r['evm'] + r['postal']:
                raise ValueError(f'Margin mismatch for {key}')
        rows.append(r)
    for name, control in states.items():
        group = [r for r in rows if r['state'] == name]
        if (len(group) != int(control['seats'])
                or sum(r['raw'] is not None for r in group) != int(control['label_conflicts'])
                or sum(r['votes'] for r in group) != int(control['recorded_votes'])):
            raise ValueError(f'State totals inconsistent for {name}')
    return sorted(rows, key=lambda r: (r['margin'] is None, r['margin'], r['id']))


HTML = r"""<!doctype html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Constituency explorer · India 2024</title>
<style>
:root{--navy:#142e42;--green:#11685f;--light:#e6f1ec;--paper:#f6f4ec;--line:#dcded7;--text:#526474;--rust:#964321}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);font:15px/1.45 Arial,sans-serif;color:var(--navy);font-variant-numeric:tabular-nums}
main{max-width:1240px;margin:auto;padding:0 35px}
header,.row,.filters,.brand,.name,.legend{display:flex;align-items:center;justify-content:space-between;gap:14px}
header{padding:20px 0;border-bottom:1px solid #cbd1c9}
.brand{font-weight:bold;letter-spacing:1.5px;font-size:12px;text-transform:uppercase}
svg{width:30px;color:var(--green)}
small,p,footer,.muted{color:var(--text);font-size:14px}
h1,h2,h3,p{margin:0}
h1,h2{font:normal clamp(36px,4vw,54px)/1.08 Georgia,serif;letter-spacing:-1.5px}
h1{margin:26px 0 7px}
h2{font-size:32px;letter-spacing:-.8px;margin:4px 0 12px;overflow-wrap:anywhere}
h3{font-size:16px}
button,select,input{font:inherit;color:inherit;cursor:pointer}
button{border:0;background:none;padding:0}
input,select{height:44px;border:1px solid #bdc7c4;background:#fffefa;border-radius:6px;width:100%;padding:0 12px}
input{cursor:text}
button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #2467c5;outline-offset:2px}
.filters{margin:24px 0 15px;display:grid;grid-template-columns:1fr 1.2fr 1fr auto;align-items:end}
label{font-size:13px;font-weight:bold}
label input,label select{margin-top:6px;font-size:15px;font-weight:400}
#reset,#back{font-size:14px;font-weight:bold;color:var(--green);padding:11px}
#reset:hover,#back:hover{text-decoration:underline}
#back{display:none}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:20px}
.kpis button{padding:15px 18px;border-radius:8px;border:1px solid var(--line);background:#fffefa;text-align:left;transition:background .15s}
.kpis button:hover{background:var(--light);border-color:#8baea6}
.kpis button[aria-pressed=true]{background:var(--navy);color:white;border-color:var(--navy)}
.kpis b{font-size:30px;line-height:1.1;letter-spacing:-.8px}
.kpis span{display:block;color:#495e6a;font-size:14px;margin-top:4px}
.kpis button[aria-pressed=true] span{color:#d6e7e6}
.kpis .row:after{content:'';border:1.5px solid #819d95;border-radius:50%;width:12px;height:12px}
.kpis button[aria-pressed=true] .row:after{border-color:#9ed4bc;background:#9ed4bc;box-shadow:inset 0 0 0 3px var(--navy)}
.panels{display:grid;grid-template-columns:1fr 1.3fr;gap:18px;align-items:start}
article,aside{border:1px solid var(--line);border-radius:10px;background:#fffefa;min-width:0}
article{padding:23px 26px}
aside{overflow:hidden}
.head{padding:16px 18px;border-bottom:1px solid var(--line)}
#list{max-height:462px;overflow:auto;padding:3px 0;scrollbar-color:#9eb3ad #fffefa}
#list button{display:flex;align-items:center;justify-content:space-between;width:100%;padding:12px 18px;border-bottom:1px solid #e7e8e1;text-align:left;gap:12px;border-left:4px solid transparent}
#list button:last-child{border-bottom:0}
#list button:focus-visible{outline-offset:-4px}
#list span{display:block}
#list small{display:block;font-size:13px;margin-top:3px}
#list button:hover,#list button[aria-pressed=true]{background:var(--light)}
#list button[aria-pressed=true]{border-left-color:var(--green)}
#list strong{color:var(--green);white-space:nowrap}
.eyebrow{font-size:12px;letter-spacing:1.1px;text-transform:uppercase;color:var(--green);font-weight:bold}
#flag{background:#f8eada;color:var(--rust);padding:4px 9px;border-radius:4px;font-size:12px;font-weight:bold}
#flag.ok{background:var(--light);color:var(--green)}
.person{margin:14px 0}
.name{font-size:14px;margin-bottom:5px}
.name span{overflow-wrap:anywhere}
.name strong{font-size:16px}
.track{background:#f0f0e9;height:9px;border-radius:2px;overflow:hidden}
.track div{height:100%;background:var(--green)}
#bar2{background:#8298a0}
#party{font-size:13px}
.math{display:grid;grid-template-columns:1fr auto 1fr auto 1fr;align-items:center;text-align:center;background:#eef3ef;padding:16px 5px;border-radius:7px;margin-top:18px}
.math b{display:block;font-size:24px;line-height:1.2;margin-bottom:3px;letter-spacing:-.5px}
.math b.neg{color:var(--rust)}
.math div:last-child b{color:var(--green)}
#explain{margin-top:11px}
.audit{padding-top:14px;margin-top:17px;border-top:1px solid var(--line)}
.audit p{margin-top:5px}
#ballot{margin-top:10px;font-size:13px}
#none{padding:28px}
footer{margin:20px 0 30px;line-height:1.6;font-size:13px}
footer p{margin-bottom:8px;font-size:13px}
[hidden]{display:none!important}
@media(max-width:980px){.filters{grid-template-columns:1fr 1fr}main{padding:0 22px}.panels{grid-template-columns:1fr 1.25fr}.kpis button{padding:12px}.math b{font-size:19px}.math small{font-size:12px}article{padding:18px}#list button{padding:10px 12px}.kpis span{font-size:13px}}
@media(max-width:770px){.panels,.filters{grid-template-columns:1fr}.filters{grid-template-columns:1fr}.filters label:first-child{grid-column:auto}label{min-width:0}.kpis{grid-template-columns:repeat(2,1fr);gap:8px}#list{max-height:240px}#back{display:inline-block;padding-left:0}header{flex-wrap:wrap;gap:6px}.head{padding:12px 15px}.kpis b{font-size:25px}.brand{font-size:11px}.brand svg{width:23px}main{padding:0 15px}h1{margin-top:20px}}
@media(max-width:420px){.name{font-size:13px}.math b{font-size:16px}.math small{font-size:11px}.kpis button{padding:10px}.kpis span{font-size:12px}h2{font-size:27px}article{padding:15px}.eyebrow{font-size:11px}#reset{padding:11px 0}}
</style>
</head>
<body>
<main>
<header><div class="brand">
<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><path d="M3 18v10h26V18M10 18h12"/><path d="M7 13 17 3l9 9-6 6M13 11l3 3 5-5"/></svg>
India · General election 2024</div>
<small>Parliamentary results &nbsp; / &nbsp; Data review</small></header>
<h1>Constituency explorer</h1>
<p>Choose a review below, then select a seat to check its margin and state label.</p>
<div class="filters">
<label>State or union territory<select id="state"><option value="">All states and territories</option></select></label>
<label>Find a constituency<input type="search" id="query" placeholder="Seat, ID, winner or party"></label>
<label>Editorial queue<select id="priority"><option value="">All priorities</option><option value="1">P1 · Outcome review</option><option value="2">P2 · Label and identity</option><option value="3">P3 · Routine check</option></select></label>
<button id="reset">Reset filters</button>
</div>
<div class="kpis" role="group" aria-label="Filter results by review">
<button aria-pressed="true"><div class="row"><b></b></div><span>All seats</span></button>
<button aria-pressed="false"><div class="row"><b></b></div><span>State label conflicts</span></button>
<button aria-pressed="false"><div class="row"><b></b></div><span>Margins below 5,000</span></button>
<button aria-pressed="false"><div class="row"><b></b></div><span>EVM lead reversals</span></button>
</div>
<div class="panels">
<aside id="register">
<div class="row head"><h3 id="count" aria-live="polite"></h3><small>Smallest margin first</small></div>
<div id="list"></div>
</aside>
<div>
<article id="none" hidden><h3>No matching constituencies</h3><p>Change the review or reset the filters to see every seat.</p></article>
<article id="detail" aria-live="polite">
<div class="row"><div class="eyebrow" id="code"></div><div id="flag"></div></div>
<h2 id="seat"></h2>
<div class="eyebrow" id="status"></div>
<div class="person">
<div class="name"><span id="winner"></span><strong id="win"></strong></div>
<div id="track1" class="track"><div id="bar1"></div></div>
<small id="party"></small></div>
<div id="contest">
<div class="person">
<div class="name"><span id="runner"></span><strong id="second"></strong></div>
<div class="track"><div id="bar2"></div></div>
<small>Runner-up</small>
</div>
<div class="math">
<div><b id="evm"></b><small>EVM gap</small></div>+
<div><b id="postal"></b><small>Postal gap</small></div>=
<div><b id="margin"></b><small>Final margin</small></div>
</div>
<p id="explain"></p>
<p id="ballot"></p>
</div>
<p id="unopposed" hidden>This seat counts towards the total. It has no runner-up or winning margin and is excluded from contested-seat rankings.</p>
<div class="audit"><h3>State label check</h3><p id="evidence"></p></div>
<div class="audit"><h3 id="desk"></h3><p id="signals"></p>
<p>Official verification is pending. This view shows internal checks on the repository snapshot.</p></div>
<button id="back">↑ Back to seats</button>
</article>
</div>
</div>
<footer>
<p><b>How to read the results.</b> Bars show each candidate’s share of recorded votes. Gaps compare the final winner with the runner-up. A negative electronic voting machine (EVM) gap indicates a reversal after postal votes are included. None of the Above (NOTA) counts in vote totals and is excluded from candidate ranks.</p>
<b>Source and limits.</b> This offline review uses the repository’s seat register, contest margins, state totals and state exceptions. The state filter uses the ID lookup. Original labels are preserved for review. Extraction history is undocumented. Verify against the Election Commission of India before publication. Vote counts alone cannot establish turnout.
</footer>
</main>
<script>
'use strict';
const data=PAYLOAD;
const get=id=>document.getElementById(id);
const put=(id,text)=>get(id).textContent=text;
const fmt=n=>n.toLocaleString('en-US');
const gap=n=>(n<0?'−':n>0?'+':'')+fmt(Math.abs(n));
const tests=[()=>true,r=>r.raw!==null,r=>r.margin!==null&&r.margin<5000,r=>r.evm<0];
const tabs=Array.from(document.querySelectorAll('.kpis button'));
for(const state of [...new Set(data.map(r=>r.state))].sort()) get('state').add(new Option(state,state));
let mode=0;
function detail(r,button){
 const previous=get('list').querySelector('[aria-pressed=true]');
 if(previous) previous.setAttribute('aria-pressed','false');
 button.setAttribute('aria-pressed','true');
 put('code',r.state+' · '+r.id);
 put('seat',r.seat);
 put('desk','Review priority '+r.priority+' of 3');
 put('signals',r.signals.length?'Review '+r.signals.join(', ')+'.':'Routine review. None of the seven screening rules fired.');
 put('flag',r.raw?'Label conflict':'Label agrees');
 get('flag').classList.toggle('ok',!r.raw);
 put('winner',r.winner);
 put('party',r.party);
 const contested=r.margin!==null;
 get('contest').hidden=!contested;
 get('unopposed').hidden=contested;
 get('track1').hidden=!contested;
 put('status',contested?'Winner':'Uncontested');
 put('win',contested?fmt(r.win):'');
 if(contested){
   put('runner',r.runner);
   put('second',fmt(r.second));
   get('bar1').style.width=100*r.win/r.votes+'%';
   get('bar2').style.width=100*r.second/r.votes+'%';
   for(const key of ['evm','postal']){
     put(key,gap(r[key]));
     get(key).classList.toggle('neg',r[key]<0);
   }
   put('margin',fmt(r.margin));
   put('explain',r.evm<0?
     'The winner trailed by '+fmt(-r.evm)+' electronic '+(r.evm===-1?'vote':'votes')+'. A postal advantage of '+fmt(r.postal)+' votes reversed the lead.':
     'The winner led on electronic votes. The combined margin was '+fmt(r.margin)+' votes.');
   put('ballot',fmt(r.votes)+' votes recorded, including '+fmt(r.nota)+' for NOTA.'+
     (r.nota>r.second?' NOTA exceeded the runner-up’s vote count.':''));
 }
 put('evidence',r.raw?'The source lists '+r.raw+'. State ID '+r.code+' maps to '+r.state+'. Verify this discrepancy before reporting.':
 'The source label and the lookup for '+r.code+' both identify '+r.state+'.');
}
function refresh(){
 const q=get('query').value.toLowerCase().trim();
 const group=data.filter(r=>(!get('priority').value||r.priority===Number(get('priority').value))&&(!get('state').value||r.state===get('state').value)&&
  [r.id,r.seat,r.party,r.winner].some(v=>v.toLowerCase().includes(q)));
 tabs.forEach((button,i)=>{
   button.setAttribute('aria-pressed',i===mode);
   button.querySelector('b').textContent=fmt(group.filter(tests[i]).length);
 });
 const rows=group.filter(tests[mode]);
 put('count',fmt(rows.length)+(rows.length===1?' seat':' seats'));
 get('detail').hidden=!rows.length;
 get('none').hidden=!!rows.length;
 const list=get('list');
 list.replaceChildren();
 list.scrollTop=0;
 for(const r of rows){
   const b=document.createElement('button');
   b.setAttribute('aria-pressed','false');
   const text=document.createElement('span'),state=document.createElement('small'),margin=document.createElement('strong');
   text.textContent=r.seat;
   state.textContent=r.state+' · '+r.id;
   margin.textContent=r.margin===null?'Uncontested':fmt(r.margin);
   text.append(state);
   b.append(text,margin);
   b.onclick=()=>{
     detail(r,b);
     if(matchMedia('(max-width:770px)').matches) get('detail').scrollIntoView({block:'start'});
   };
   list.append(b);
 }
 if(rows.length)detail(rows[0],list.firstElementChild);
}
tabs.forEach((b,i)=>b.onclick=()=>{mode=i;refresh()});
get('query').oninput=refresh;
get('state').onchange=refresh;
get('priority').onchange=refresh;
get('reset').onclick=()=>{get('query').value='';get('state').value='';get('priority').value='';mode=0;refresh()};
get('back').onclick=()=>get('register').scrollIntoView();
refresh();
</script>
</body>
</html>
"""


if __name__ == '__main__':
    payload = json.dumps(records(), separators=(',', ':'), ensure_ascii=False).replace('<', r'\u003c')
    (ROOT / 'dashboard.html').write_text(HTML.replace('PAYLOAD', payload), encoding='utf-8')
