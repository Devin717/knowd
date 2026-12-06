"""Tapsolutely motion-graphics Reel engine.

python3 bot/motion.py spec.json OUTDIR   ->  OUTDIR/<slug>.mp4 (+ cover jpg)

spec = {
  "slug": "2026-12-06_chat-skit", "bpm": 112, "drop_at_scene": 2,
  "scenes": [ {"type": "...", "beats": 8, ...}, ... ]
}
Scene types (all text supports *highlight* and \\n):
  chat      {title, msgs:[{from, text, me?}], gap?, caption?, hook?, overlay?}  group-chat skit (hook shows from frame 1)
  slam      {words:[...], theme?:"blue"|"dark"|"light", emoji?}              kinetic text, one word/line per beat
  tap       {emoji, label, caption, notif, notif_title?}                    phone taps the sticker mascot, notification drops
  checklist {caption, head, sub?, rows:[{t, s, pts?}]}                      phone list checks itself off
  points    {caption, name, start, end, goal}                               kid points counter fills up
  versus    {title, left:{label, items}, right:{label, items}}              old way vs. a tap, rows slam in
  cta       {big?, offer?, offer_sub?}                                      end card
Every scene lasts `beats` beats at `bpm`. Music + SFX are generated in bot/music.py; audio is mandatory.
"""
import html, json, os, re, shutil, subprocess, sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from music import make_track  # noqa: E402

FPS = 30


def t(s):
    s = html.escape(s or "")
    s = re.sub(r"\*(.+?)\*", r'<span class="hl">\1</span>', s)
    return s.replace("\n", "<br>")


CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden;background:#000;font-family:Inter,sans-serif}
.sc{position:absolute;inset:0;overflow:hidden;display:none}
.blue{background:radial-gradient(1300px 1100px at 75% 15%,#3A8DFF 0%,#0A6CFF 45%,#0046C2 100%);color:#fff}
.dark{background:radial-gradient(1200px 1000px at 30% 20%,#1C2742 0%,#0B1220 70%);color:#fff}
.light{background:linear-gradient(180deg,#F7F8FC 0%,#E9EEF8 100%);color:#0B1220}
.white{background:#fff;color:#0B1220}
.hl{color:#0A6CFF}.blue .hl,.dark .hl{color:#9CCBFF}
.cap{position:absolute;left:70px;right:70px;top:230px;font-family:"Inter Display",Inter;font-weight:900;font-size:92px;letter-spacing:-3px;line-height:1;text-align:center}
.pill{position:absolute;left:50%;top:150px;transform:translateX(-50%);background:#0B1220;color:#fff;border-radius:999px;padding:18px 34px;font-weight:700;font-size:34px;white-space:nowrap}
/* chat */
.chathead{position:absolute;top:0;left:0;right:0;height:300px;background:rgba(247,248,252,.96);border-bottom:2px solid #E3E6EE;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;padding-bottom:26px}
.avs{display:flex;margin-bottom:14px}.av{width:84px;height:84px;border-radius:50%;margin:0 -10px;border:5px solid #F7F8FC;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:34px;color:#fff}
.ctitle{font-weight:700;font-size:36px;color:#0B1220}
.msgs{position:absolute;top:430px;left:50px;right:50px}
.m{display:flex;flex-direction:column;align-items:flex-start;margin-bottom:22px;transform-origin:left bottom}
.m.me{align-items:flex-end;transform-origin:right bottom}
.who{font-size:26px;color:#8A90A0;margin:0 0 6px 24px;font-weight:600}
.b{max-width:760px;padding:26px 36px;border-radius:46px;font-size:52px;line-height:1.2;font-weight:500;background:#E9E9EB;color:#0B1220}
.me .b{background:#0A84FF;color:#fff}
.typing{align-self:flex-start;display:inline-flex;gap:12px;padding:30px 36px;border-radius:46px;background:#E9E9EB}
.typing i{width:18px;height:18px;border-radius:50%;background:#8E8E93;display:block}
.overlay{position:absolute;left:60px;right:60px;bottom:330px;text-align:center;font-family:"Inter Display",Inter;font-weight:900;font-size:120px;letter-spacing:-4px;line-height:.95;color:#0B1220;text-shadow:0 0 40px #fff,0 0 80px #fff}
/* slam */
.slam{position:absolute;left:80px;right:80px;top:50%;transform:translateY(-50%)}
.w{font-family:"Inter Display",Inter;font-weight:900;font-size:190px;letter-spacing:-7px;line-height:.95;transform-origin:left center}
.bigemoji{position:absolute;right:70px;bottom:260px;font-size:260px}
/* tap */
.station{position:absolute;left:150px;top:700px;width:780px;height:640px;background:#fff;border-radius:70px;box-shadow:0 50px 100px rgba(20,50,120,.18);display:flex;flex-direction:column;align-items:center;justify-content:center}
.station .e{font-size:300px;line-height:1}
.station .lbl{font-weight:800;font-size:46px;color:#0B1220;margin-top:16px;letter-spacing:-1px}
.mascot{position:absolute;right:-40px;bottom:-40px;width:230px;height:230px;border-radius:50%;background:#0A6CFF;box-shadow:0 18px 40px rgba(10,108,255,.45),inset 0 -10px 0 rgba(0,0,0,.12);border:10px solid #fff}
.eye{position:absolute;top:70px;width:34px;height:48px;border-radius:50%;background:#fff}
.eye i{position:absolute;left:9px;top:16px;width:16px;height:22px;border-radius:50%;background:#0B1220}
.eye.l{left:58px}.eye.r{right:58px}
.mouth{position:absolute;left:78px;top:132px;width:54px;height:26px;border-bottom:8px solid #fff;border-radius:0 0 40px 40px}
.ring{position:absolute;border-radius:50%;border:8px solid #0A6CFF;pointer-events:none}
.check{position:absolute;width:150px;height:150px;border-radius:50%;background:#22C55E;display:flex;align-items:center;justify-content:center;box-shadow:0 14px 30px rgba(34,197,94,.45)}
.check svg{width:90px;height:90px}
.tphone{position:absolute;width:330px;height:680px;border-radius:64px;background:#0B1220;padding:14px;box-shadow:0 40px 80px rgba(0,0,0,.35)}
.tphone .scr{width:100%;height:100%;border-radius:52px;background:linear-gradient(160deg,#2D86FF,#0046C2);display:flex;align-items:center;justify-content:center}
.tphone .scr svg{width:150px;height:150px;opacity:.95}
.notif{position:absolute;left:50px;right:50px;top:60px;background:rgba(255,255,255,.97);border-radius:44px;padding:30px 34px;display:flex;gap:26px;align-items:center;box-shadow:0 30px 70px rgba(10,30,80,.25)}
.notif .ic{width:96px;height:96px;flex:none}
.nt{font-weight:700;font-size:30px;color:#0B1220;display:flex;justify-content:space-between}
.nt span{color:#8A90A0;font-weight:500}
.nb{font-size:36px;color:#0B1220;margin-top:6px;font-weight:600}
/* phone list */
.bphone{position:absolute;left:150px;top:600px;width:780px;border-radius:110px;background:#0B1220;padding:24px;box-shadow:0 60px 120px rgba(10,40,100,.3)}
.bscr{border-radius:90px;background:#F2F2F7;padding:120px 40px 50px;position:relative;color:#0B1220;min-height:1100px}
.notch{position:absolute;top:30px;left:50%;transform:translateX(-50%);width:210px;height:60px;border-radius:40px;background:#0B1220}
.ah{font-weight:800;font-size:60px;letter-spacing:-1.5px}.as{font-size:32px;color:#5B6475;margin:8px 0 34px;font-weight:600}
.row{background:#fff;border-radius:36px;padding:28px;display:flex;align-items:center;gap:26px;margin-bottom:20px;position:relative}
.cb{width:76px;height:76px;border-radius:50%;border:6px solid #D5D9E2;flex:none;display:flex;align-items:center;justify-content:center;position:relative}
.cb .fill{position:absolute;inset:-6px;border-radius:50%;background:#22C55E;display:flex;align-items:center;justify-content:center}
.cb svg{width:44px;height:44px}
.rt{font-weight:700;font-size:38px;letter-spacing:-.5px}.rs{font-size:28px;color:#5B6475;margin-top:4px;font-weight:500}
.pts{margin-left:auto;font-weight:800;font-size:30px;color:#0A6CFF;background:#E6F0FF;border-radius:999px;padding:12px 20px}
.float{position:absolute;right:40px;top:-10px;font-weight:900;font-size:44px;color:#22C55E}
/* points */
.pcard{position:absolute;left:110px;right:110px;top:760px;background:#fff;color:#0B1220;border-radius:70px;padding:70px;box-shadow:0 50px 100px rgba(0,0,0,.25)}
.pnum{font-family:"Inter Display",Inter;font-weight:900;font-size:260px;letter-spacing:-10px;line-height:1;color:#0A6CFF}
.bar{height:44px;border-radius:30px;background:#E6F0FF;margin-top:40px;overflow:hidden}.bar i{display:block;height:100%;background:linear-gradient(90deg,#0A6CFF,#22C55E);border-radius:30px}
.goal{font-size:46px;font-weight:700;margin-top:30px}
.confetti{position:absolute;width:26px;height:40px;border-radius:6px}
/* versus */
.vh{position:absolute;left:80px;right:80px;top:260px;font-family:"Inter Display",Inter;font-weight:900;font-size:120px;letter-spacing:-5px;line-height:.95}
.vgrid{position:absolute;left:60px;right:60px;top:720px;display:grid;grid-template-columns:1fr 1fr;gap:30px}
.vcol{border-radius:56px;padding:50px 40px;min-height:820px}.vbad{background:#fff;color:#0B1220}.vgood{background:#0A6CFF;color:#fff}
.vl{font-weight:900;font-size:52px;margin-bottom:40px;letter-spacing:-1px}
.vi{font-size:42px;font-weight:700;line-height:1.2;margin-bottom:40px;display:flex;gap:18px}
/* cta */
.logo{position:absolute;left:50%;top:330px;width:260px;height:260px;margin-left:-130px}
.ctag{position:absolute;left:0;right:0;top:680px;text-align:center;font-family:"Inter Display",Inter;font-weight:900;font-size:150px;letter-spacing:-6px;line-height:.95}
.ccard{position:absolute;left:90px;right:90px;top:1110px;background:#fff;color:#0B1220;border-radius:60px;padding:56px 60px}
.cbig{font-family:"Inter Display",Inter;font-weight:900;font-size:84px;letter-spacing:-3px;line-height:1}
.csub{font-size:38px;color:#5B6475;margin-top:16px;font-weight:600}
.link{position:absolute;left:50%;top:1580px;transform:translateX(-50%);background:#fff;color:#0A6CFF;border-radius:999px;padding:28px 56px;font-weight:900;font-size:50px;white-space:nowrap}
"""

LOGO = '<svg viewBox="0 0 100 100"><rect width="100" height="100" rx="24" fill="{bg}"/><path d="M71.6 49.8 A24 24 0 1 1 56.2 31.4" fill="none" stroke="{fg}" stroke-width="7" stroke-linecap="round"/><path d="M36 54 L46 64 L76 27" fill="none" stroke="{fg}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
TICK = '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
AVC = ["#FF7A59", "#22C55E", "#A855F7", "#F59E0B", "#0A6CFF"]


def scene_html(i, sc):
    k = sc["type"]
    cap = f'<div class="cap" id="cap{i}">{t(sc["caption"])}</div>' if sc.get("caption") and k != "chat" else ""
    if k == "chat":
        people = []
        for m in sc["msgs"]:
            if not m.get("me") and m["from"] not in people:
                people.append(m["from"])
        avs = "".join(f'<div class="av" style="background:{AVC[j % 5]}">{html.escape(p[0])}</div>' for j, p in enumerate(people[:4]))
        msgs = ""
        for j, m in enumerate(sc["msgs"]):
            who = "" if m.get("me") else f'<div class="who">{html.escape(m["from"])}</div>'
            typing = "" if m.get("me") else f'<div class="typing" id="ty{i}_{j}"><i></i><i></i><i></i></div>'
            msgs += f'<div class="m{" me" if m.get("me") else ""}" id="m{i}_{j}">{who}{typing}<div class="b" id="bb{i}_{j}">{t(m["text"])}</div></div>'
        pill = f'<div class="pill" id="pill{i}" style="top:330px;z-index:3;font-size:30px;padding:12px 28px;background:#E9EEF8;color:#5B6475">{t(sc["caption"])}</div>' if sc.get("caption") else ""
        ov = f'<div class="overlay" id="ov{i}">{t(sc["overlay"])}</div>' if sc.get("overlay") else ""
        if sc.get("hook"):
            ov += f'<div class="overlay" id="hk{i}" style="font-size:96px">{t(sc["hook"])}</div>'
        return (f'<div class="sc white" id="s{i}"><div class="chathead"><div class="avs">{avs}</div><div class="ctitle">{t(sc.get("title","Family 🏠"))}</div></div>'
                f'<div class="msgs" id="msgs{i}">{msgs}</div>{pill}{ov}</div>')
    if k == "slam":
        words = "".join(f'<div class="w" id="w{i}_{j}">{t(w)}</div>' for j, w in enumerate(sc["words"]))
        em = f'<div class="bigemoji" id="em{i}">{sc["emoji"]}</div>' if sc.get("emoji") else ""
        return f'<div class="sc {sc.get("theme","blue")}" id="s{i}"><div class="slam">{words}</div>{em}</div>'
    if k == "tap":
        notif = (f'<div class="notif" id="nf{i}"><div class="ic">{LOGO.format(bg="#0A6CFF", fg="#fff")}</div><div style="flex:1">'
                 f'<div class="nt">{t(sc.get("notif_title","Tapsolutely"))}<span>now</span></div><div class="nb">{t(sc["notif"])}</div></div></div>')
        return (f'<div class="sc light" id="s{i}">{cap}<div class="station" id="st{i}"><div class="e">{sc["emoji"]}</div><div class="lbl">{t(sc.get("label",""))}</div>'
                f'<div class="mascot" id="ms{i}"><div class="eye l" id="el{i}"><i></i></div><div class="eye r" id="er{i}"><i></i></div><div class="mouth"></div></div></div>'
                f'<div class="ring" id="r1_{i}"></div><div class="ring" id="r2_{i}"></div><div class="check" id="ck{i}">{TICK}</div>'
                f'<div class="tphone" id="ph{i}"><div class="scr">{LOGO.format(bg="transparent", fg="#fff")}</div></div>{notif}</div>')
    if k == "checklist":
        rows = ""
        for j, r in enumerate(sc["rows"]):
            pts = f'<div class="pts">{html.escape(r["pts"])}</div><div class="float" id="fl{i}_{j}">{html.escape(r["pts"])}</div>' if r.get("pts") else ""
            rows += (f'<div class="row" id="rw{i}_{j}"><div class="cb"><div class="fill" id="fi{i}_{j}">{TICK}</div></div>'
                     f'<div><div class="rt">{t(r["t"])}</div><div class="rs" id="rs{i}_{j}">{t(r.get("s",""))}</div></div>{pts}</div>')
        return (f'<div class="sc blue" id="s{i}">{cap}<div class="bphone" id="bp{i}"><div class="bscr"><div class="notch"></div>'
                f'<div class="ah">{t(sc.get("head","Today"))}</div><div class="as" id="as{i}">{t(sc.get("sub",""))}</div>{rows}</div></div></div>')
    if k == "points":
        conf = "".join(f'<div class="confetti" id="cf{i}_{j}"></div>' for j in range(36))
        return (f'<div class="sc blue" id="s{i}">{cap}<div class="pcard" id="pc{i}"><div style="font-size:44px;font-weight:700;color:#5B6475">{t(sc["name"])}\'s points</div>'
                f'<div class="pnum" id="pn{i}">{sc["start"]}</div><div class="bar"><i id="pb{i}"></i></div><div class="goal" id="pg{i}">{t(sc["goal"])}</div></div>{conf}</div>')
    if k == "versus":
        L, R = sc["left"], sc["right"]
        li = "".join(f'<div class="vi" id="vl{i}_{j}"><span>✕</span><span>{t(x)}</span></div>' for j, x in enumerate(L["items"]))
        ri = "".join(f'<div class="vi" id="vr{i}_{j}"><span>✓</span><span>{t(x)}</span></div>' for j, x in enumerate(R["items"]))
        return (f'<div class="sc light" id="s{i}"><div class="vh" id="vh{i}">{t(sc["title"])}</div><div class="vgrid">'
                f'<div class="vcol vbad"><div class="vl">{t(L["label"])}</div>{li}</div><div class="vcol vgood"><div class="vl">{t(R["label"])}</div>{ri}</div></div></div>')
    if k == "cta":
        return (f'<div class="sc blue" id="s{i}"><div class="logo" id="lg{i}">{LOGO.format(bg="#fff", fg="#0A6CFF")}</div>'
                f'<div class="ctag" id="tg{i}">{t(sc.get("big","Tap it.\nKnow it."))}</div>'
                f'<div class="ccard" id="cc{i}"><div class="cbig">{t(sc.get("offer","6 stickers · $24.99"))}</div><div class="csub">{t(sc.get("offer_sub","Free US shipping · Try Family free for 7 days"))}</div></div>'
                f'<div class="link" id="lk{i}">tapsolutely.com ↗</div></div>')
    raise ValueError(k)


JS = r"""
const C=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const P=(t,a,b)=>C((t-a)/(b-a));
const E={out:t=>1-Math.pow(1-t,3),back:t=>{const c=2.2;return 1+(c+1)*Math.pow(t-1,3)+c*Math.pow(t-1,2)},io:t=>t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2,el:t=>t===0||t===1?t:Math.pow(2,-10*t)*Math.sin((t*10-.75)*2.0944)+1};
const $=id=>document.getElementById(id);
function S(id,o){const e=$(id);if(!e)return;for(const k in o)e.style[k]=o[k];}
const U={
chat(i,sc,t,d){const gap=sc.gap||0.62;let y=0;const n=sc.msgs.length;
  sc.msgs.forEach((m,j)=>{const t0=0.25+j*gap, ty=m.me?0:0.32;
    const tyEl=$(`ty${i}_${j}`), bb=$(`bb${i}_${j}`), el=$(`m${i}_${j}`);
    const show=t>=t0-ty;el.style.display=show?'flex':'none';
    if(tyEl){tyEl.style.display=(t>=t0-ty&&t<t0)?'inline-flex':'none';[...tyEl.children].forEach((d,k)=>{d.style.transform=`translateY(${-8*Math.max(0,Math.sin((t*9)-k*.9))}px)`});}
    bb.style.display=t>=t0?'block':'none';
    const k=E.back(P(t,t0,t0+0.28));el.style.transform=`scale(${t>=t0?0.5+0.5*k:1})`;el.style.opacity=t>=t0?C(k*1.5):1;});
  const msgs=$(`msgs${i}`);const h=msgs.scrollHeight;const maxH=1250;msgs.style.transform=`translateY(${-Math.max(0,h-maxH)}px)`;
  if(sc.caption){const k=E.back(P(t,0,0.35));S(`pill${i}`,{transform:`translateX(-50%) scale(${k})`});}
  if(sc.hook){const te=sc.overlay?d-1.35:d;const k=E.back(P(t,0,0.3));S(`hk${i}`,{transform:`scale(${0.5+0.5*k})`,opacity:t<te?1:0});}
  if(sc.overlay){const to=d-1.25;const k=E.back(P(t,to,to+0.3));S(`ov${i}`,{transform:`scale(${0.3+0.7*k}) rotate(${-4*(1-k)}deg)`,opacity:P(t,to,to+0.1)});}
},
slam(i,sc,t,d){const b=d/Math.max(sc.words.length,1);sc.words.forEach((w,j)=>{const t0=j*b*0.85+0.05;const k=E.back(P(t,t0,t0+0.22));
  S(`w${i}_${j}`,{opacity:t>=t0?1:0,transform:`scale(${0.4+0.6*k}) translateY(${(1-k)*60}px)`});});
  if(sc.emoji){const k=E.el(P(t,d*0.5,d*0.5+0.6));S(`em${i}`,{transform:`scale(${k}) rotate(${(1-k)*-30}deg)`});}
},
tap(i,sc,t,d){const tap=Math.min(1.05,d*0.33);
  S(`st${i}`,{transform:`scale(${0.85+0.15*E.back(P(t,0,0.35))}) translateY(${(1-E.out(P(t,0,0.35)))*120}px)`});
  const into=E.io(P(t,0.3,tap)), out=E.io(P(t,tap+0.75,tap+1.25));
  const px=1080+40 - (1080+40-640)*into + 500*out, py=1450 - (1450-1060)*into + 400*out;
  S(`ph${i}`,{left:px+'px',top:py+'px',transform:`rotate(${-18+8*into}deg) scale(${1-0.04*E.out(P(t,tap-0.05,tap))+0.04*E.out(P(t,tap,tap+0.15))})`});
  const sq=P(t,tap,tap+0.35);const squash=1-0.22*Math.sin(Math.PI*sq);
  S(`ms${i}`,{transform:`scale(${(2-squash)},${squash})`});
  const happy=t>tap+0.05&&t<tap+1.6;['el','er'].forEach(e=>S(`${e}${i}`,{transform:`scaleY(${happy?0.25:(Math.abs(Math.sin(t*1.7))>0.985?0.15:1)})`,borderRadius:happy?'50% 50% 10px 10px':'50%'}));
  const cx=150+780-40+115-40, cy=700+640-40+115-40; // mascot centre
  [1,2].forEach((r,ri)=>{const p=P(t,tap+ri*0.18,tap+ri*0.18+0.8);const s=60+460*E.out(p);
    S(`r${r}_${i}`,{left:(cx+40-s/2)+'px',top:(cy+40-s/2)+'px',width:s+'px',height:s+'px',opacity:p>0&&p<1?(1-p):0});});
  const ck=E.back(P(t,tap+0.1,tap+0.4));S(`ck${i}`,{left:(cx+40-75)+'px',top:(cy-260+40*(1-ck))+'px',transform:`scale(${ck})`,opacity:t>tap+0.1?1:0});
  const nf=E.back(P(t,tap+0.25,tap+0.6));S(`nf${i}`,{transform:`translateY(${-260*(1-nf)}px)`,opacity:t>tap+0.25?1:0});
  if(sc.caption){S(`cap${i}`,{top:'420px',transform:`scale(${0.7+0.3*E.back(P(t,0.05,0.35))})`,opacity:P(t,0.05,0.15)});}
},
checklist(i,sc,t,d){const n=sc.rows.length;const t0=0.55,step=(d-1.3)/n;
  S(`bp${i}`,{transform:`translateY(${(1-E.out(P(t,0,0.45)))*500}px) scale(0.92)`,top:'560px'});
  let done=0;sc.rows.forEach((r,j)=>{const tj=t0+j*step;const k=E.back(P(t,tj,tj+0.25));
    S(`fi${i}_${j}`,{transform:`scale(${k})`,opacity:t>=tj?1:0});S(`rw${i}_${j}`,{transform:`scale(${1+0.05*Math.sin(Math.PI*P(t,tj,tj+0.25))})`});
    if(t>=tj)done++;const fp=P(t,tj,tj+0.8);S(`fl${i}_${j}`,{opacity:fp>0&&fp<1?1-fp:0,transform:`translateY(${-90*fp}px)`});});
  if(sc.sub!==undefined){$(`as${i}`).textContent=`Today · ${done} of ${n} done`;}
  if(sc.caption){S(`cap${i}`,{top:'200px',transform:`scale(${0.7+0.3*E.back(P(t,0.05,0.35))})`,opacity:P(t,0.05,0.15)});}
},
points(i,sc,t,d){const p=E.io(P(t,0.4,d-0.8));const v=Math.round(sc.start+(sc.end-sc.start)*p);$(`pn${i}`).textContent=v;
  S(`pb${i}`,{width:(40+60*p)+'%'});S(`pc${i}`,{transform:`translateY(${(1-E.back(P(t,0,0.4)))*400}px)`});
  const boom=d-0.8;for(let j=0;j<36;j++){const a=j*10*Math.PI/180+j,sp=500+((j*73)%400);const q=P(t,boom,boom+1.2);
    const x=540+Math.cos(a)*sp*q*1.3, y=700-Math.abs(Math.sin(a))*sp*q*1.2+1100*q*q;
    S(`cf${i}_${j}`,{left:x+'px',top:y+'px',opacity:q>0&&q<1?1:0,background:['#22C55E','#FFD166','#fff','#FF7A59'][j%4],transform:`rotate(${q*720+j*20}deg)`});}
  const g=E.back(P(t,boom,boom+0.35));S(`pg${i}`,{transform:`scale(${1+0.12*Math.sin(Math.PI*P(t,boom,boom+0.35))})`});
  if(sc.caption){S(`cap${i}`,{top:'300px',transform:`scale(${0.7+0.3*E.back(P(t,0.05,0.35))})`,opacity:P(t,0.05,0.15)});}
},
versus(i,sc,t,d){S(`vh${i}`,{transform:`scale(${0.7+0.3*E.back(P(t,0,0.3))})`,opacity:P(t,0,0.1)});
  const n=Math.max(sc.left.items.length,sc.right.items.length);const step=(d-0.8)/(n*2);
  sc.left.items.forEach((x,j)=>{const tj=0.45+j*2*step;const k=E.back(P(t,tj,tj+0.22));S(`vl${i}_${j}`,{opacity:t>=tj?1:0,transform:`translateX(${(1-k)*-200}px)`});});
  sc.right.items.forEach((x,j)=>{const tj=0.45+(j*2+1)*step;const k=E.back(P(t,tj,tj+0.22));S(`vr${i}_${j}`,{opacity:t>=tj?1:0,transform:`translateX(${(1-k)*200}px)`});});
},
cta(i,sc,t,d){const l=E.el(P(t,0,0.9));S(`lg${i}`,{transform:`scale(${l}) rotate(${(1-l)*-90}deg)`});
  S(`tg${i}`,{transform:`translateY(${(1-E.back(P(t,0.3,0.6)))*80}px)`,opacity:P(t,0.3,0.4)});
  S(`cc${i}`,{transform:`translateY(${(1-E.back(P(t,0.55,0.9)))*300}px)`,opacity:P(t,0.55,0.65)});
  const pulse=1+0.06*Math.max(0,Math.sin((t-0.9)*6));S(`lk${i}`,{transform:`translateX(-50%) scale(${t>0.9?pulse:E.back(P(t,0.75,0.9))})`});
}};
function render(T){let acc=0;
  for(let i=0;i<SC.length;i++){const d=SC[i].dur;const el=$(`s${i}`);
    if(T>=acc&&T<acc+d||i===SC.length-1&&T>=acc){el.style.display='block';const lt=T-acc;
      const k=E.out(P(lt,0,0.22));el.style.transform=i?`translateX(${(1-k)*100}%)`:'none';el.style.filter=i&&k<1?`blur(${(1-k)*18}px)`:'none';
      U[SC[i].type](i,SC[i],lt,d);
      if(i>0&&lt<0.22){const pe=$(`s${i-1}`);pe.style.display='block';pe.style.transform=`translateX(${-k*35}%)`;pe.style.filter=`blur(${k*10}px)`;}
      else if(i>0){$(`s${i-1}`).style.display='none';}
      for(let j=0;j<SC.length;j++){if(j!==i&&j!==i-1)$(`s${j}`).style.display='none';}
      break;}
    acc+=d;}
}
"""


def sfx_for(scenes):
    """Sound-effect cue list matching the animation timings in JS."""
    out, acc = [], 0.0
    for i, sc in enumerate(scenes):
        d, k = sc["dur"], sc["type"]
        if i:
            out.append((acc, "whoosh"))
        if k == "chat":
            gap = sc.get("gap", 0.62)
            if sc.get("hook"):
                out.append((acc + 0.02, "thump"))
            for j, m in enumerate(sc["msgs"]):
                out.append((acc + 0.25 + j * gap, "pop"))
            if sc.get("overlay"):
                out.append((acc + d - 1.25, "thump"))
        elif k == "slam":
            b = d / max(len(sc["words"]), 1)
            for j in range(len(sc["words"])):
                out.append((acc + j * b * 0.85 + 0.05, "thump"))
        elif k == "tap":
            tap = min(1.05, d * 0.33)
            out += [(acc + tap, "tap"), (acc + tap + 0.05, "chime"), (acc + tap + 0.3, "pop")]
        elif k == "checklist":
            step = (d - 1.3) / len(sc["rows"])
            for j in range(len(sc["rows"])):
                out.append((acc + 0.55 + j * step, "chime"))
        elif k == "points":
            out.append((acc + d - 0.8, "chime"))
            out.append((acc + d - 0.8, "thump"))
        elif k == "versus":
            n = max(len(sc["left"]["items"]), len(sc["right"]["items"]))
            step = (d - 0.8) / (n * 2)
            for j in range(n * 2):
                out.append((acc + 0.45 + j * step, "pop"))
        elif k == "cta":
            out += [(acc + 0.05, "chime"), (acc + 0.6, "pop")]
        acc += d
    return out


def main(spec_path, outdir):
    spec = json.load(open(spec_path))
    slug = spec.get("slug", "reel")
    bpm = spec.get("bpm", 112)
    beat = 60 / bpm
    for sc in spec["scenes"]:
        sc["dur"] = sc.get("beats", 8) * beat
    total = sum(sc["dur"] for sc in spec["scenes"])
    os.makedirs(outdir, exist_ok=True)
    page = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
            + "".join(scene_html(i, sc) for i, sc in enumerate(spec["scenes"]))
            + f"<script>const SC={json.dumps(spec['scenes'])};{JS}</script></body></html>")
    hp = os.path.join(outdir, f"{slug}.html")
    open(hp, "w").write(page)
    fdir = os.path.join(outdir, f"{slug}_frames")
    shutil.rmtree(fdir, ignore_errors=True)
    os.makedirs(fdir)
    nframes = int(total * FPS)
    with sync_playwright() as p:
        exe = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
        b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto("file://" + os.path.abspath(hp))
        pg.wait_for_timeout(500)
        for f in range(nframes):
            pg.evaluate(f"render({f / FPS})")
            pg.screenshot(path=os.path.join(fdir, f"{f:05d}.jpg"), type="jpeg", quality=92)
        b.close()
    drop_scene = spec.get("drop_at_scene", 0)
    drop_at = sum(sc["dur"] for sc in spec["scenes"][:drop_scene])
    wav = make_track(total, [], seed=slug, path=os.path.join(outdir, f"{slug}.wav"), bpm=bpm,
                     sfx=sfx_for(spec["scenes"]), drop_at=drop_at)
    mp4 = os.path.join(outdir, f"{slug}.mp4")
    subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join(fdir, "%05d.jpg"), "-i", wav,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4], check=True, capture_output=True)
    cover = os.path.join(outdir, f"{slug}_cover.jpg")
    shutil.copy(os.path.join(fdir, f"{min(nframes - 1, int(spec.get('cover_at', 1.2) * FPS)):05d}.jpg"), cover)
    vol = subprocess.run(["ffmpeg", "-i", mp4, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.search(r"mean_volume: (-?[\d.]+) dB", vol)
    if not m or float(m.group(1)) < -40:
        raise SystemExit("Reel audio check failed: every Reel must have audible audio")
    os.remove(wav)
    print(json.dumps({"video": mp4, "cover": cover, "frames_dir": fdir, "seconds": round(total, 2)}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
