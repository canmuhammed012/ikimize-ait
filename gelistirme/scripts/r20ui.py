"""v20 · tasarım sistemi: tek yazı ailesi, düz kartlar, sade etiketler, kısa ana ekran. usage: r20ui.py <in> <out>"""
import sys
src, out = sys.argv[1:3]
s = open(src, encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:120])
    s = s.replace(old, new)

# the level sits along the bottom of the hero, not inside the words
rep("// ---- the bottom bar carries the messages; the profile moves next to the bell\n{\n",
    "// ---- the bottom bar carries the messages; the profile moves next to the bell\n{\n document.querySelector('.hero')?.append($('heroLevel'));\n")
# the new fox and bunny mark next to the name
import re as _re
m=_re.search(r'<div class="brand"><span aria-hidden="true"><svg.*?</svg></span>', s, _re.S)
assert m
s=s[:m.start()]+'<div class="brand"><img class="brand-logo" src="icon-192.png" alt="" width="36" height="36">'+s[m.end():]
# one celebration on a level up, not two
rep("cheer('Seviye atladınız! ✨ '+now+'. seviye: '+levelName(now));xpToast('Yeni seviye: '+levelName(now)+' 🎉')",
    "xpToast('Seviye atladınız! '+now+'. seviye: '+levelName(now)+' 🎉')")

JS_PARTS = r"""
// ---- long pages get a small switch on top: one part at a time, always in the same order
function paneParts(paneId,defs){
 const pane=$(paneId),head=pane?.querySelector('.responses-head');if(!pane||!head)return;
 const bar=element('div','','seg-bar');bar.setAttribute('role','group');bar.setAttribute('aria-label','Bölümler');
 head.after(bar);
 const els=d=>d.sel.flatMap(q=>[...pane.querySelectorAll(q)]);
 let current=0;
 const pick=k=>{current=k;defs.forEach((d,j)=>{btns[j].setAttribute('aria-pressed',String(j===k));for(const el of els(d))el.classList.toggle('seg-off',j!==k)});try{localStorage.setItem('ikimize-ait-bolum-'+paneId,String(k))}catch{}};
 const btns=defs.map((d,j)=>{const b=element('button',d.name,'seg');b.type='button';b.onclick=()=>{pick(j);const y=pane.getBoundingClientRect().top+scrollY-70;if(scrollY>y)scrollTo({top:Math.max(0,y)})};bar.append(b);return b});
 pane.partOf=el=>{const j=defs.findIndex(d=>els(d).some(x=>x===el||x.contains(el)));if(j>=0&&j!==current)pick(j)};
 let saved=0;try{saved=Number(localStorage.getItem('ikimize-ait-bolum-'+paneId))||0}catch{}
 pick(Math.min(saved,defs.length-1));
}
paneParts('skyPane',[
 {name:'Gökyüzü',sel:['.sky','#streakCard','#weekCard','#frequencyCard']},
 {name:'Başarılar',sel:['#badgeWall','#guessBoard']},
 {name:'Albüm',sel:['#memories','#personalAlbum','.card.album']},
 {name:'Takvim',sel:['#monthOverview']}]);
paneParts('togetherPane',[
 {name:'Bu hafta',sel:['#weeklyGoal','#yearCard','#relationship']},
 {name:'Hayaller',sel:['#jarCard','#plansSection']},
 {name:'Sürprizler',sel:['#capsuleSection','#sharedSketches']},
 {name:'Yedek',sel:['#backupSection','#accountCard']}]);
{
 const plainFocus=focusSection;
 focusSection=function(section){section?.closest?.('[role=tabpanel]')?.partOf?.(section);return plainFocus(section)};
}
"""
CSS = r"""
/* ===== güncelleme 20: tasarım sistemi ===== */
:root{--paper:#fbf6f8;--ink:#2a1726;--sub:#76606e;--line:#eee1e8;--wine:#5b2150;--rose:#f7e6ef;--card:#ffffff;--blush:#f8edf3;--accent:#d94f91;--sans:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
:root[data-theme=dark]{--paper:#140d14;--ink:#f6e9f0;--sub:#b8a1b0;--line:#2f2330;--card:#1d141d;--blush:#291c28;--rose:#2c1d2a}
html,body{background:var(--paper)}
body{font-family:var(--sans);color:var(--ink)}
/* one family for every heading; the hero keeps its serif line as the one signature */
main h2,main h3,.responses-head h2,.sectionline h2,.waiting-head h2,.quest-head h2,.chat-top strong,.quiz-dialog h3,.level-dialog h3{font-family:var(--sans)!important;font-style:normal;letter-spacing:-.015em}
.responses-head{margin:22px 2px 18px}
.responses-head h2{font-size:clamp(28px,7.4vw,34px)!important;font-weight:800!important;line-height:1.08;margin:2px 0 6px}
.responses-head .muted{font-size:15px;max-width:42ch}
main .card h3,main .card h2{font-weight:750;font-size:clamp(19px,5.2vw,23px)!important;line-height:1.25!important}
.sectionline h2,.waiting-head h2,.quest-head h2{font-size:20px!important;font-weight:780!important}
/* labels in sentence case, quiet */
.kicker,.step,.star-bar-label,.memory-month,.response-topic h4,.badge-sub,.capsule-group-title,.qr-kicker,.plan-suggest-kicker,.year-kicker{text-transform:none!important;letter-spacing:0!important;font-weight:650!important;font-size:13.5px!important}
/* flat cards: white, one hairline, no glow */
main .card,main .waiting,main .daily-flow,main .nudge-card,.quest-card{background:var(--card)!important;border:1px solid var(--line)!important;border-radius:22px!important;box-shadow:0 1px 2px #2a17260d!important}
main .card,main .waiting,main .nudge-card,.quest-card,.game-card{margin-bottom:14px!important}
.quest.done{background:#eaf7f0}
.quest{background:var(--blush)}
/* the top bar: lighter, no rule under it */
.brand-logo{width:36px;height:36px;border-radius:11px;flex:none;box-shadow:0 4px 10px -4px #5b215080}
.brand{display:flex;align-items:center;gap:10px}
.top{border-bottom:0!important;background:color-mix(in srgb,var(--paper) 92%,transparent)!important}
.top .brand{font-family:var(--sans);font-weight:800;letter-spacing:-.02em}
/* the saying is a line, not a card */
.quote{background:none!important;border:0!important;box-shadow:none!important;padding:2px 6px 0!important;margin:0 0 16px!important;gap:10px}
.quote p{font-size:16.5px!important;line-height:1.45}
.quote .step{display:none}
/* messages live in the bottom bar now */
#loveCard{display:none!important}
/* primary buttons */
main .action,.quiz-dialog .action{border-radius:999px}
/* the hero: shorter, words on the left, the two friends on the right, the level along the bottom */
.hero>.hero-level{grid-column:1/-1;justify-self:stretch;max-width:none;width:auto;margin:0 22px 22px}
@media(max-width:560px){
 .hero{grid-template-columns:1fr 132px!important;align-items:start!important;margin:10px 0 16px!important;border-radius:26px!important}
 .hero-copy{padding:20px 0 14px 20px!important}
 .hero .kicker{font-size:13px!important;opacity:.85;margin-bottom:6px}
 .hero h1{font-size:33px!important;margin:0 0 14px!important}
 .hero .art{width:170px!important;max-width:none!important;height:auto!important;margin:34px 0 0 -38px!important;align-self:start!important}
 .hero-cta{min-height:44px!important;padding:0 18px!important;font-size:15px!important;margin:0!important}
 .streak-chip{min-height:34px!important;margin:8px 0 0!important;font-size:13px!important;padding:0 12px!important}
 .hero>.hero-level{margin:4px 16px 16px}
}

/* the part switch on long pages */
.seg-bar{position:sticky;top:64px;z-index:15;display:flex;gap:4px;margin:0 0 16px;padding:5px;border-radius:18px;background:color-mix(in srgb,var(--card) 94%,transparent);border:1px solid var(--line);box-shadow:0 8px 20px -16px #2a172655;-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);overflow-x:auto;scrollbar-width:none}
.seg-bar::-webkit-scrollbar{display:none}
.seg{flex:1 0 auto;min-height:40px;padding:0 14px;border:0;border-radius:14px;background:transparent;color:var(--sub);font:650 14px/1 var(--sans);white-space:nowrap;cursor:pointer;transition:background .2s,color .2s}
.seg[aria-pressed=true]{background:var(--wine);color:#fff}
.seg:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.seg-off{display:none!important}
:root[data-theme=dark] .seg[aria-pressed=true]{background:#c2477f}
/* form controls: one shape everywhere */
main select,main input[type=text],main input[type=date],main input[type=number],main input[type=email],main input[type=password],main textarea{min-height:46px;box-sizing:border-box;border:1px solid var(--line);border-radius:14px;background-color:var(--card);color:var(--ink);font:16px/1.3 var(--sans);padding:10px 14px}
main select{-webkit-appearance:none;appearance:none;padding-right:40px;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%2376606e' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 12px center;background-size:18px}
main select:focus,main input:focus,main textarea:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 3px color-mix(in srgb,var(--accent) 22%,transparent)}
main .quiz-back{border-radius:999px}
main .action{min-height:46px;padding:0 22px;font-weight:700;box-shadow:none}
.responses-filter{display:flex;align-items:center;gap:10px;margin:0 0 16px;color:var(--sub);font-size:14px}
.responses-filter select{flex:1}
/* dark */
:root[data-theme=dark] .quest.done{background:#173327}
:root[data-theme=dark] .top{background:color-mix(in srgb,var(--paper) 92%,transparent)!important}
"""
rep("render();controls();refresh(true);loadMedia();\n", JS_PARTS + "render();controls();refresh(true);loadMedia();\n")
rep('</style>', CSS + '</style>', count=s.count('</style>'))
open(out, 'w', encoding='utf-8').write(s)
print('ok', len(s))
