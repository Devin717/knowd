"""Tapsolutely Instagram renderer.

Usage: python3 bot/render.py spec.json OUTDIR
spec.json:
{
  "format": "carousel" | "image" | "story" | "reel",
  "slides": [ {"layout": "...", ...}, ... ]
}
Feed (carousel/image) = 1080x1350 JPEG. Story = 1080x1920 JPEG. Reel = 1080x1920 MP4 with original music + tap chimes (bot/music.py); audio is mandatory.
Text: "\n" = line break, *word* = blue highlight.
Layouts: hook, steps, phone, bullets_phone, grid, versus, statement, cta
"""
import asyncio, html, json, os, re, subprocess, sys
from playwright.async_api import async_playwright
from PIL import Image

BLUE = "#0A6CFF"


def t(s):
    s = html.escape(s or "")
    s = re.sub(r"\*(.+?)\*", r'<span class="hl">\1</span>', s)
    return s.replace("\n", "<br>")


LOGO = """<svg viewBox="0 0 100 100"><rect width="100" height="100" rx="24" fill="{bg}"/>
<path d="M71.6 49.8 A24 24 0 1 1 56.2 31.4" fill="none" stroke="{fg}" stroke-width="7" stroke-linecap="round"/>
<path d="M36 54 L46 64 L76 27" fill="none" stroke="{fg}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></svg>"""
TICK = '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:Inter,sans-serif;background:#888}
.s{width:1080px;position:relative;overflow:hidden;color:#0B1220;display:flex;flex-direction:column;padding:70px 80px 80px}
.blue{background:radial-gradient(1200px 900px at 80% 10%,#2D86FF 0%,#0A6CFF 45%,#0050D0 100%);color:#fff}
.light{background:#F2F2F7}.white{background:#fff}
.top{display:flex;align-items:center;justify-content:space-between}
.brand{display:flex;align-items:center;gap:20px;font-weight:800;font-size:38px;letter-spacing:-.5px}
.brand svg{width:72px;height:72px}
.pg{font-weight:600;font-size:28px;opacity:.55}
.body{flex:1;display:flex;flex-direction:column;justify-content:center;padding:40px 0}
.eb{font-weight:700;font-size:30px;letter-spacing:3px;text-transform:uppercase;color:#0A6CFF;margin-bottom:22px}
.blue .eb{color:#fff;opacity:.8}
.h1{font-family:"Inter Display",Inter;font-weight:900;letter-spacing:-5px;line-height:.95}
.h2{font-family:"Inter Display",Inter;font-weight:800;letter-spacing:-2.5px;line-height:1.02;font-size:92px}
.hl{color:#0A6CFF}.blue .hl{color:#BFE0FF}
.small{font-size:50px;font-weight:600;opacity:.85;letter-spacing:-.5px;line-height:1.25;margin-bottom:70px}
.foot{font-weight:700;font-size:32px;display:flex;justify-content:space-between;align-items:center}
.card{background:#fff;border-radius:40px;padding:40px 46px;display:flex;gap:38px;align-items:center}
.blue .card{color:#0B1220}
.num{width:104px;height:104px;border-radius:30px;background:#0A6CFF;color:#fff;font-weight:900;font-size:56px;display:flex;align-items:center;justify-content:center;flex:none}
.ct{font-weight:800;font-size:44px;letter-spacing:-1px}.cb{font-size:31px;color:#5B6475;margin-top:8px;font-weight:500;line-height:1.3}
.phone{width:500px;border-radius:80px;background:#0B1220;padding:18px;box-shadow:0 60px 120px rgba(10,40,100,.28);flex:none}
.screen{border-radius:64px;background:#F2F2F7;overflow:hidden;position:relative;padding:84px 28px 30px;color:#0B1220}
.notch{position:absolute;top:22px;left:50%;transform:translateX(-50%);width:150px;height:44px;border-radius:30px;background:#0B1220}
.ah{font-weight:800;font-size:40px;letter-spacing:-1px;margin-bottom:6px}.as{font-size:22px;color:#5B6475;margin-bottom:24px;font-weight:500}
.row{background:#fff;border-radius:26px;padding:20px;display:flex;align-items:center;gap:18px;margin-bottom:14px}
.chk{width:52px;height:52px;border-radius:50%;background:#22C55E;display:flex;align-items:center;justify-content:center;flex:none;font-size:24px}
.chk svg{width:28px;height:28px}.pend{background:#FFE7C2}.todo{background:#E5E7EB}
.rt{font-weight:700;font-size:25px;letter-spacing:-.3px}.rs{font-size:20px;color:#5B6475;margin-top:3px;font-weight:500}
.pts{margin-left:auto;font-weight:800;font-size:20px;color:#0A6CFF;background:#E6F0FF;border-radius:999px;padding:8px 14px;flex:none}
.ptsbox{background:#0A6CFF;color:#fff;border-radius:28px;padding:24px;margin-bottom:20px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:28px}
.tile{background:#fff;border-radius:40px;padding:42px;color:#0B1220}.tile.acc{background:#0A6CFF;color:#fff}.tile.acc .cb{color:#fff;opacity:.85}
.em{font-size:68px}
.vs{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.vcol{border-radius:40px;padding:40px 36px}.vbad{background:#fff;color:#0B1220}.vgood{background:#0A6CFF;color:#fff}
.vl{font-weight:800;font-size:36px;margin-bottom:26px;letter-spacing:-.5px}
.vi{font-size:30px;font-weight:600;line-height:1.3;margin-bottom:22px;display:flex;gap:14px}
.bl{display:flex;gap:18px;font-size:31px;font-weight:600;line-height:1.3;margin-bottom:30px}.bl b{color:#0A6CFF}
.blue .bl b{color:#fff}
"""


def brand(theme, pg):
    logo = LOGO.format(bg="#fff", fg=BLUE) if theme == "blue" else LOGO.format(bg=BLUE, fg="#fff")
    return f'<div class="top"><div class="brand">{logo}Tapsolutely</div><div class="pg">{html.escape(pg)}</div></div>'


def phone_html(p, scale=1.0):
    rows = ""
    for r in p.get("rows", []):
        st = r.get("state", "done")
        icon = TICK if st == "done" else ("⏳" if st == "pend" else ("📷" if st == "photo" else ""))
        cls = "chk" + ("" if st == "done" else (" pend" if st in ("pend", "photo") else " todo"))
        pts = f'<div class="pts">{html.escape(r["pts"])}</div>' if r.get("pts") else ""
        op = ' style="opacity:.6"' if st == "todo" else ""
        rows += f'<div class="row"{op}><div class="{cls}">{icon}</div><div><div class="rt">{t(r["t"])}</div><div class="rs">{t(r.get("s",""))}</div></div>{pts}</div>'
    pb = ""
    if p.get("points") is not None:
        pct = int(p.get("progress", 70))
        pb = (f'<div class="ptsbox"><div style="font-size:20px;font-weight:600;opacity:.85">My points</div>'
              f'<div style="font-size:62px;font-weight:900;letter-spacing:-2px">{html.escape(str(p["points"]))}</div>'
              f'<div style="height:12px;background:rgba(255,255,255,.3);border-radius:9px;margin-top:10px"><div style="width:{pct}%;height:100%;background:#fff;border-radius:9px"></div></div>'
              f'<div style="font-size:19px;font-weight:600;margin-top:10px;opacity:.9">{t(p.get("goal",""))}</div></div>')
    return (f'<div class="phone" style="transform:scale({scale});transform-origin:top center">'
            f'<div class="screen"><div class="notch"></div><div class="ah">{t(p.get("head",""))}</div>'
            f'<div class="as">{t(p.get("sub",""))}</div>{pb}{rows}</div></div>')


def slide_html(sl, pg, h):
    lay = sl["layout"]
    theme = sl.get("theme", "blue" if lay in ("hook", "cta", "statement") else "light")
    eb = f'<div class="eb">{t(sl["eyebrow"])}</div>' if sl.get("eyebrow") else ""
    foot = f'<div class="foot"><span>{t(sl["footer"])}</span></div>' if sl.get("footer") else ""
    tall = h > 1500
    if lay == "hook":
        small = f'<div class="small">{t(sl["small"])}</div>' if sl.get("small") else ""
        size = sl.get("size", 200 if not tall else 210)
        body = f'{eb}{small}<div class="h1" style="font-size:{size}px">{t(sl["big"])}</div>'
        if sl.get("sub"):
            body += f'<div style="font-size:44px;font-weight:600;margin-top:44px;opacity:.9;line-height:1.3">{t(sl["sub"])}</div>'
    elif lay == "statement":
        body = f'{eb}<div class="h2" style="font-size:{sl.get("size",104)}px">{t(sl["text"])}</div>'
        if sl.get("sub"):
            body += f'<div style="font-size:42px;font-weight:600;margin-top:44px;opacity:.85;line-height:1.3">{t(sl["sub"])}</div>'
    elif lay == "steps":
        cards = "".join(
            f'<div class="card"><div class="num">{i+1}</div><div><div class="ct">{t(it["title"])}</div><div class="cb">{t(it.get("body",""))}</div></div></div>'
            for i, it in enumerate(sl["items"]))
        body = f'{eb}<div class="h2">{t(sl["title"])}</div><div style="margin-top:60px;display:flex;flex-direction:column;gap:28px">{cards}</div>'
    elif lay == "grid":
        tiles = "".join(
            f'<div class="tile{" acc" if it.get("accent") else ""}"><div class="em">{it.get("emoji","")}</div><div class="ct" style="margin-top:18px">{t(it["title"])}</div><div class="cb">{t(it.get("body",""))}</div></div>'
            for it in sl["tiles"])
        body = f'{eb}<div class="h2">{t(sl["title"])}</div><div class="grid" style="margin-top:60px">{tiles}</div>'
    elif lay == "versus":
        L, R = sl["left"], sl["right"]
        li = "".join(f'<div class="vi"><span>✕</span><span>{t(x)}</span></div>' for x in L["items"])
        ri = "".join(f'<div class="vi"><span>✓</span><span>{t(x)}</span></div>' for x in R["items"])
        body = (f'{eb}<div class="h2">{t(sl["title"])}</div><div class="vs" style="margin-top:60px">'
                f'<div class="vcol vbad"><div class="vl">{t(L["label"])}</div>{li}</div>'
                f'<div class="vcol vgood"><div class="vl">{t(R["label"])}</div>{ri}</div></div>')
    elif lay == "phone":
        body = (f'<div style="text-align:center">{eb}<div class="h2" style="font-size:{sl.get("size",96)}px">{t(sl["title"])}</div></div>'
                f'<div style="display:flex;justify-content:center;margin-top:60px">{phone_html(sl["phone"])}</div>')
    elif lay == "bullets_phone":
        bl = "".join(f'<div class="bl"><b>●</b><span>{t(x)}</span></div>' for x in sl["bullets"])
        if tall:
            body = (f'{eb}<div class="h2" style="font-size:84px">{t(sl["title"])}</div><div style="margin-top:46px">{bl}</div>'
                    f'<div style="display:flex;justify-content:center;margin-top:10px">{phone_html(sl["phone"],0.9)}</div>')
        else:
            body = (f'<div style="display:flex;gap:30px;align-items:center"><div style="flex:1">{eb}<div class="h2" style="font-size:80px">{t(sl["title"])}</div>'
                    f'<div style="margin-top:50px">{bl}</div></div><div style="margin-right:-110px">{phone_html(sl["phone"])}</div></div>')
    elif lay == "cta":
        head = sl.get("big", "6 stickers.\n$24.99.")
        body = (f'<div class="eb">{t(sl.get("eyebrow","The Starter Pack"))}</div><div class="h1" style="font-size:150px">{t(head)}</div>'
                f'<div style="font-size:40px;font-weight:600;margin-top:30px;opacity:.9">Free US shipping.</div>'
                f'<div style="margin-top:70px;background:#fff;color:#0B1220;border-radius:44px;padding:48px 52px">'
                f'<div style="font-weight:900;font-size:56px;letter-spacing:-1.5px">{t(sl.get("offer","Try Family free for 7 days"))}</div>'
                f'<div style="font-size:31px;color:#5B6475;margin-top:12px;font-weight:500">{t(sl.get("offer_sub","Then $5.99/mo or $49.99/yr. Cancel anytime."))}</div></div>')
        foot = '<div class="foot"><span style="font-size:46px;font-weight:800;letter-spacing:-1px">tapsolutely.com</span><span style="background:rgba(255,255,255,.18);border-radius:999px;padding:18px 34px;font-size:30px">Link in bio ↗</span></div>'
    else:
        raise ValueError(f"unknown layout {lay}")
    zoom = 1.3 if tall and lay in ("versus", "phone", "grid", "steps") else 1
    safe = ";padding-bottom:230px" if tall else ""  # keep story text clear of IG's reply bar
    return f'<div class="s {theme}" style="height:{h}px{safe}">{brand(theme, pg)}<div class="body"><div style="zoom:{zoom}">{body}</div></div>{foot}</div>'


async def shoot(htmls, w, h, outdir, prefix):
    page_html = f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>' + "".join(
        f'<div id="x{i}" style="margin-bottom:10px">{x}</div>' for i, x in enumerate(htmls)) + "</body></html>"
    path = os.path.join(outdir, f"{prefix}.html")
    open(path, "w").write(page_html)
    outs = []
    async with async_playwright() as p:
        exe = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
        b = await p.chromium.launch(executable_path=exe) if exe else await p.chromium.launch()
        pg = await b.new_page(viewport={"width": w, "height": h})
        await pg.goto("file://" + os.path.abspath(path))
        await pg.wait_for_timeout(400)
        for i in range(len(htmls)):
            png = os.path.join(outdir, f"{prefix}_{i+1}.png")
            await pg.locator(f"#x{i} > .s").screenshot(path=png)
            jpg = png[:-4] + ".jpg"
            Image.open(png).convert("RGB").save(jpg, quality=90)
            os.remove(png)
            outs.append(jpg)
        await b.close()
    return outs


def main(spec_path, outdir):
    spec = json.load(open(spec_path))
    fmt = spec["format"]
    os.makedirs(outdir, exist_ok=True)
    prefix = spec.get("slug", "post")
    h = 1350 if fmt in ("carousel", "image") else 1920
    n = len(spec["slides"])
    htmls = [slide_html(s, f"{i+1}/{n}" if fmt == "carousel" else "", h) for i, s in enumerate(spec["slides"])]
    jpgs = asyncio.run(shoot(htmls, 1080, h, outdir, prefix))
    if fmt != "reel":
        print(json.dumps(jpgs))
        return
    # Reel: each frame ~2.6s with 0.4s crossfades, slow push-in, silent audio track
    dur, fade = spec.get("seconds_per_slide", 2.6), 0.4
    inputs, filters = [], []
    for i, j in enumerate(jpgs):
        inputs += ["-loop", "1", "-t", str(dur), "-i", j]
        filters.append(f"[{i}:v]scale=1188:-1,zoompan=z='min(zoom+0.0008,1.06)':d={int(dur*30)}:s=1080x1920:fps=30,setsar=1,format=yuv420p[v{i}]")
    chain, last, off = [], "v0", dur - fade
    for i in range(1, len(jpgs)):
        chain.append(f"[{last}][v{i}]xfade=transition=slideleft:duration={fade}:offset={off:.2f}[x{i}]")
        last, off = f"x{i}", off + dur - fade
    total = dur * len(jpgs) - fade * (len(jpgs) - 1)
    fc = ";".join(filters + chain)
    mp4 = os.path.join(outdir, f"{prefix}.mp4")
    # Audio is required on every Reel: original synthesized music + a tap chime at each slide change
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from music import make_track
    hits = [i * (dur - fade) for i in range(1, len(jpgs))]
    wav = make_track(total, hits, seed=prefix, path=os.path.join(outdir, f"{prefix}.wav"))
    cmd = ["ffmpeg", "-y", *inputs, "-i", wav,
           "-filter_complex", fc, "-map", f"[{last}]", "-map", f"{len(jpgs)}:a", "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4]
    subprocess.run(cmd, check=True, capture_output=True)
    os.remove(wav)
    vol = subprocess.run(["ffmpeg", "-i", mp4, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.search(r"mean_volume: (-?[\d.]+) dB", vol)
    if not m or float(m.group(1)) < -40:
        raise SystemExit(f"Reel audio check failed (mean volume {m.group(1) if m else 'none'} dB): every Reel must have audible audio")
    print(json.dumps({"video": mp4, "frames": jpgs}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
