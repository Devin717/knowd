#!/usr/bin/env python3
"""Rebuild the kids' app demo (demo/home/index.html) from the real app (index.html).

Run from the repo root after any app change:  python3 tools/build-demo.py
The demo is the real app, with the fake backend in demo/home/demo-backend.js,
signed in as the demo kid (Mia) and grown-up approval simulated."""
import re, sys, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
s = (root / 'index.html').read_text()

def sub(old, new, count=1):
    global s
    if old not in s:
        sys.exit(f'build-demo: could not find: {old[:80]}')
    s = s.replace(old, new, count)

# keep the demo out of search results
sub('<meta charset="utf-8">', '<meta name="robots" content="noindex">\n<meta charset="utf-8">')
# real backend -> fake demo backend
sub(re.search(r'<script src="config\.js[^"]*"></script>', s).group(0),
    '<script>window.KNOWD_CONFIG={url:"demo",key:"demo",stripe:{}};</script>')
sub(re.search(r'<script src="supabase\.js[^"]*"></script>', s).group(0),
    '<script src="demo-backend.js?v=1"></script>')
# the demo lives two folders down: point shared files back at the site root
s = re.sub(r'(?<=["\'`(])(img/|legal\.js|apple-touch-icon\.png|icon-192\.png|icon-512\.png|manifest\.webmanifest|privacy\.html|terms\.html|support\.html|delete\.html)', r'../../\1', s)
# start signed in as the demo kid
sub("  const {data:{session}}=await sb.auth.getSession();await start(session);",
    "  try{const r=await q(sb.rpc('kid_login',{p_kid:'k-mia',p_pin:'1234'}));KID={token:r.token,kid:r.kid};KS.tab='chores';KD=null;screen='kid';render();await loadKidState();return}catch(e){}\n"
    "  const {data:{session}}=await sb.auth.getSession();await start(session);")
# grown-ups approve sent chores automatically in the demo
sub("await loadKidState();tpSent()}", "await loadKidState();tpSent();demoAutoApprove()}")
sub("/* ================= boot ================= */",
    "/* demo only: kids view, with grown-up approval simulated */\n"
    "function demoAutoApprove(){setTimeout(async()=>{try{const st=await q(sb.rpc('kid_state',{p_token:KID.token}));for(const x of st.subs.filter(x=>x.status==='pending'))await q(sb.rpc('review_chore',{p_sub:x.id,p_ok:true,p_note:null}));if(screen==='kid')await loadKidState()}catch(e){}},3500)}\n"
    "/* ================= boot ================= */")
(root / 'demo/home/index.html').write_text(s)
print('demo/home/index.html rebuilt from index.html')
