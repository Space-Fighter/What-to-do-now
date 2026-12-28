"""Draws every slide in headless Edge/Chrome, reports text that doesn't fit, and picks each slide's text size.
python check.py <deck folder> [--shots <folder>] [ids...]"""
import json
import os
import subprocess
import sys
import tempfile
import shutil
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from render import find_browser

BASE = """*{margin:0}body{font:32px/1.2 sans-serif}body>section{width:1920px!important;height:1080px!important;overflow:hidden!important;box-sizing:border-box!important;position:relative;isolation:isolate}
aside{display:none!important}h1{font-size:96px;font-weight:600}h2{font-size:64px;font-weight:600}h3{font-size:44px;font-weight:600}p,li,h1,h2,h3,td,th{overflow-wrap:break-word;text-wrap:pretty}
table{border-collapse:separate;border-spacing:0;border:solid #ffffff33;border-width:2px 0 0 2px}th,td{padding:.35em .6em;text-align:left;border:solid #ffffff33;border-width:0 2px 2px 0}
x-shape{display:block;border-radius:50%;box-sizing:border-box}svg.cx{position:absolute;left:0;top:0;pointer-events:none}"""
JS = r"""
const NS='http://www.w3.org/2000/svg';
document.querySelectorAll('section').forEach(s=>{ // lines are drawn by the real deck; draw a likeness
 const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','cx');svg.setAttribute('width',1920);svg.setAttribute('height',1080);
 s.querySelectorAll('x-connector').forEach(c=>{const g=k=>+c.getAttribute(k);let[x1,y1,x2,y2]=['x1','y1','x2','y2'].map(g),r=c.getAttribute('route'),t=c.getAttribute('turn')||'';
  let p=r=='hv'?[[x1,y1],[x2,y1],[x2,y2]]:r=='vh'?[[x1,y1],[x1,y2],[x2,y2]]:r=='elbow'?(t[0]=='v'?[[x1,y1],[x1,(y1+y2)/2],[x2,(y1+y2)/2],[x2,y2]]:[[x1,y1],[(x1+x2)/2,y1],[(x1+x2)/2,y2],[x2,y2]]):[[x1,y1],[x2,y2]];
  const e=document.createElementNS(NS,'polyline');e.setAttribute('points',p.map(q=>q.join()).join(' '));e.setAttribute('fill','none');e.setAttribute('stroke',c.style.color);e.setAttribute('stroke-width',4);if(c.style.borderStyle=='dashed')e.setAttribute('stroke-dasharray','12 8');svg.append(e);
  if(c.getAttribute('head')!='none'){const[a,b]=p.slice(-2),d=Math.atan2(b[1]-a[1],b[0]-a[0]),h=document.createElementNS(NS,'polygon');h.setAttribute('points',[[0,0],[-18,-9],[-18,9]].map(([x,y])=>[b[0]+x*Math.cos(d)-y*Math.sin(d),b[1]+x*Math.sin(d)+y*Math.cos(d)].join()).join(' '));h.setAttribute('fill',c.style.color);svg.append(h)}
 });s.append(svg)});
function problems(s){const R=s.getBoundingClientRect(),out=[];const B=e=>{const r=e.getBoundingClientRect();return{l:r.left-R.left,t:r.top-R.top,r:r.right-R.left,b:r.bottom-R.top}};
 const foot=s.querySelector('.foot'),limit=foot?B(foot).t-8:1012;
 s.querySelectorAll('.col,.grid,.panel,.tb,.node,.t,.lb,img').forEach(e=>{const b=B(e);if(b.b>limit+1)out.push('too low by '+Math.round(b.b-limit)+': '+(e.innerText||e.alt||'').slice(0,40));if(b.r>1826)out.push('too wide by '+Math.round(b.r-1824)+': '+(e.innerText||'').slice(0,40))});
 s.querySelectorAll('.node,pre').forEach(e=>{if(e.scrollHeight>e.clientHeight+2||e.scrollWidth>e.clientWidth+2)out.push('words don\'t fit the box: '+e.innerText.slice(0,40))});
 if(foot&&B(foot).b>1066)out.push('footer takes two lines');
 const h=s.querySelector('h2'),sb=s.querySelector('.chap .sub');if(sb&&B(h).b>B(sb).t)out.push('chapter title touches the text');s.querySelectorAll('a').forEach(a=>{if(getComputedStyle(a).color=='rgb(0, 0, 238)')out.push('link has no colour: '+a.innerText)});
 if(h&&!s.classList.contains('chap')&&B(h).b>150)out.push('title takes two lines');
 // pinned texts must not touch each other or a box
 const pins=[...s.querySelectorAll('p.t,p.lb,p.node,p.zt,div.cols')].filter(e=>getComputedStyle(e).position=='absolute').map(e=>[e,B(e)]);
 for(let i=0;i<pins.length;i++)for(let j=i+1;j<pins.length;j++){const[a,p]=pins[i],[b,q]=pins[j];const inside=(x,y)=>x.l<=y.l+1&&x.r>=y.r-1&&x.t<=y.t+1&&x.b>=y.b-1;
  const ox=Math.min(p.r,q.r)-Math.max(p.l,q.l),oy=Math.min(p.b,q.b)-Math.max(p.t,q.t);if(ox>3&&oy>3&&!(a.classList.contains('node')&&!a.innerText.trim())&&!(b.classList.contains('node')&&!b.innerText.trim())&&!inside(p,q))out.push('overlap: '+a.innerText.slice(0,28)+' / '+b.innerText.slice(0,28))}
 return[...new Set(out)]}
async function run(){await document.fonts.ready;const res={};document.querySelectorAll('section').forEach(s=>{if(FIT){for(const z of[28,26,24]){s.classList.remove('s28','s26','s24');s.classList.add('s'+z);var p=problems(s);res[s.id]=[z,p];if(!p.length)break}}else res[s.id]=[+s.className.match(/s(2\d)/)[1],problems(s)]});
 const o=document.createElement('script');o.type='text/plain';o.id='result';o.textContent='RESULT'+JSON.stringify(res)+'END';document.body.append(o)}
"""


def page(deck, ids, fit, pics, only=None):
    index = json.load(open(os.path.join(deck, "project", "deck.json"), encoding="utf-8"))
    fonts = "".join(f'<link rel="stylesheet" href="{f["href"]}">' for f in index["faces"].values())
    css = open(os.path.join(deck, "project", "deck.css"), encoding="utf-8").read()
    body = "".join(open(os.path.join(deck, "project", "slides", i + ".html"), encoding="utf-8").read() for i in ids)
    import re
    body = re.sub(r'<img src="[^"]*" data-name="([^"]+)"', lambda m: f'<img src="file:///{pics}/{m[1]}.png"', body)
    return f'<!doctype html><meta charset="utf-8">{fonts}<style>{BASE}{css}</style><body>{body}<script>const FIT={str(fit).lower()};{JS}addEventListener("load",run)</script>'


def browse(html, args):
    d = tempfile.mkdtemp(prefix="deck-")
    f = os.path.join(d, "p.html")
    open(f, "w", encoding="utf-8").write(html)
    r = subprocess.run([find_browser(), "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--allow-file-access-from-files", f"--user-data-dir={d}/u", "--virtual-time-budget=15000", *args, "file:///" + f.replace("\\", "/")], capture_output=True, timeout=100)
    shutil.rmtree(d, ignore_errors=True)
    return r.stdout.decode("utf-8", "replace")


def main():
    deck = sys.argv[1]
    shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
    pics = os.path.join(os.path.dirname(deck.rstrip("/\\")), "pics").replace("\\", "/")
    order = json.load(open(os.path.join(deck, "project", "deck.json"), encoding="utf-8"))["order"]
    if not shots:
        dom = browse(page(deck, order, True, pics), ["--dump-dom"])
        res = json.loads(__import__("html").unescape(dom.split("RESULT{", 1)[1].split("}END")[0].join("{}")))
        json.dump({k: v[0] for k, v in res.items() if v[0] != 28}, open(os.path.join(HERE, "sizes.json"), "w"), indent=0)
        for k, (z, p) in res.items():
            for x in p:
                print(f"{k} ({z}px) {x}")
        print("sizes:", {z: sum(1 for v in res.values() if v[0] == z) for z in (28, 26, 24)})
        return
    os.makedirs(shots, exist_ok=True)
    ids = [a for a in sys.argv[sys.argv.index("--shots") + 2:]] or order
    groups = [ids[i:i + 6] for i in range(0, len(ids), 6)]
    def one(g):
        out = os.path.join(shots, f"{order.index(g[0][0]) + 1:03d}.png")
        html = page(deck, g[1], False, pics).replace("<style>", "<style>body{display:grid;grid-template-columns:1920px 1920px;gap:20px;background:#555;width:3860px}", 1)
        browse(html, [f"--screenshot={out}", "--window-size=3860,3280"])
        return out
    with ThreadPoolExecutor(3) as ex:
        print(*ex.map(one, [((g[0],), g) for g in groups]), sep="\n")


main()
