"""Round 8: polish. Accessibility fixes from the WCAG scan, easier reach on phones,
and motion (GSAP, loaded from the site itself; nothing moves for people who ask
their phone for less motion, and everything works if the library is missing).
usage: polish.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


PENCIL = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
          'stroke-linejoin="round" aria-hidden="true"><path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z"/><path d="M13.5 6.5l4 4"/></svg>')

# ------------------------------------------------------------------ the library, from our own address
rep('</head>', '<script src="gsap.min.js" defer></script>\n</head>')

# ------------------------------------------------------------------ accessibility (axe, WCAG 2.1 AA)
# album cards: the visible caption and date are the button's name
rep("  open.setAttribute('aria-label',(item.caption||'Günün karesi')+' · '+momentDate(item)+' · Fotoğrafı aç');\n", "")
rep("open.append(photo,caption);", "open.append(photo,caption,element('span',' · Fotoğrafı aç','sr'));")
# Yanıtlar thumbnails: the caption the button shows starts its name
rep("    open.setAttribute('aria-label',label+' · '+(kind==='photo'?'Fotoğrafı aç':'Çizimi aç'));\n", "")
rep("     open.append(caption);\n    }\n    column.append(open);",
    "     open.append(caption);\n    }\n    open.append(element('span',(item.caption?' · ':'')+label+' · '+(kind==='photo'?'Fotoğrafı aç':'Çizimi aç'),'sr'));\n    column.append(open);")
# sky switch: the visible name is part of the accessible one
rep('aria-label="Gökyüzü arka planını değiştir">↻ <span id="skyName"',
    'title="Gökyüzü arka planını değiştir"><span aria-hidden="true">↻</span> <span class="sr">Arka planı değiştir: </span><span id="skyName"')
rep('<div class="star-actions" id="responseStars" aria-label="Anıları yıldızla">',
    '<div class="star-actions" id="responseStars" role="group" aria-label="Anıları yıldızla">')

# ------------------------------------------------------------------ sign-in: secondary actions as quiet links
rep('<button type="button" class="quiz-back" id="authToggle">Hesabın yok mu? Kayıt ol</button>\n'
    '  <button type="button" class="quiz-back" id="authForgot">Şifremi unuttum</button>\n </form>',
    '<button type="button" class="quiz-back gate-link" id="authToggle">Hesabın yok mu? Kayıt ol</button>\n </form>')
i = s.index('<label>Şifre<input id="authPassword"')
j = s.index('</label>', i) + len('</label>')
s = s[:j] + '\n  <div class="gate-forgot"><button type="button" class="quiz-back gate-link" id="authForgot">Şifremi unuttum</button></div>' + s[j:]
rep('id="recoverBack">', 'id="recoverBack" data-link>')
rep('class="quiz-back" id="recoverBack"', 'class="quiz-back gate-link" id="recoverBack"')
rep('class="quiz-back" id="gateSignOut"', 'class="quiz-back gate-link" id="gateSignOut"')
rep('class="quiz-back" id="tryDemo"', 'class="quiz-back gate-link" id="tryDemo"')

# ------------------------------------------------------------------ hero: one tap to where you left off
rep('<p>Günün içinde birbirimize ayırdığımız küçük bir yer.</p></div>',
    '<p>Günün içinde birbirimize ayırdığımız küçük bir yer.</p><button type="button" class="hero-cta" id="heroCta" hidden></button></div>')

# ------------------------------------------------------------------ the counter card
rep("$('togetherEdit').textContent=known?'Düzenle':'Tarihi ekle';",
    "if(known){$('togetherEdit').innerHTML='" + PENCIL + "<span class=\"sr\">Düzenle</span>';$('togetherEdit').classList.add('icon-only')}"
    "else{$('togetherEdit').textContent='Tarihi ekle';$('togetherEdit').classList.remove('icon-only')}")
rep("$('togetherCount').textContent=info.days===0?'Bugün ilk gününüz ♡':info.days+' gündür birliktesiniz ♡';",
    "if(info.days===0)$('togetherCount').textContent='Bugün ilk gününüz ♡';"
    "else $('togetherCount').replaceChildren(element('b',String(info.days),'together-num'),' gündür birliktesiniz ♡');")
# the details read as small chips (the text stays exactly the same)
i = s.index("$('togetherCount').replaceChildren(")
j = s.index("$('togetherNext').textContent=", i)
k = s.index(";\n", j)
line = s[j:k]
s = s[:j] + "chipText($('togetherNext')," + line[len("$('togetherNext').textContent="):] + ")" + s[k:]
rep("let profileBusy=false;", """let profileBusy=false;
function chipText(box,text){
 const parts=text.split(' · ');
 box.replaceChildren(...parts.flatMap((part,index)=>index?[element('span',' · ','sep'),element('span',part,'chip')]:[element('span',part,'chip')]));
}""")

# ------------------------------------------------------------------ capsule photo: a real button, in Turkish
rep('<label>İstersen bir fotoğraf<input id="capsulePhoto" type="file" accept="image/*"></label>',
    '<div class="file-pick"><span class="file-label" id="capsulePhotoLabel">İstersen bir fotoğraf</span>'
    '<input id="capsulePhoto" class="sr" type="file" accept="image/*" tabindex="-1" aria-hidden="true">'
    '<div class="file-row"><button type="button" class="quiz-back" id="capsulePick" aria-describedby="capsulePhotoLabel capsuleFileName">Fotoğraf seç</button>'
    '<span class="creative-small" id="capsuleFileName">Seçilmedi</span>'
    '<button type="button" class="quiz-back gate-link" id="capsuleFileClear" hidden>Kaldır</button></div></div>')
rep("const form=$('capsuleForm');\n const submit=form.querySelector('button');",
    "const form=$('capsuleForm');\n const submit=form.querySelector('button.action');")

# ------------------------------------------------------------------ Yanıtlar: recent days one tap away
rep('<label class="responses-filter">Gün <select id="responseDay"></select></label>',
    '<div class="day-chips" id="responseChips" role="group" aria-label="Son günler"></div>\n'
    ' <label class="responses-filter">Tüm günler <select id="responseDay"></select></label>')
rep(" const day=picker.value;\n const mine=rows.find", " const day=picker.value;\n renderDayChips(days,day);\n const mine=rows.find")

# ------------------------------------------------------------------ bell: a little bump when something new arrives
rep("function renderBell(){", "let bellSeen=0;\nfunction renderBell(){\n if(unread>bellSeen)bellBump();\n bellSeen=unread;")
# notices lead to their page directly (a click on the active tab now scrolls to the top)
rep("const [tabId,target]=inboxRoutes[kind]||['todayTab'];\n closeInbox();\n $(tabId).click();",
    "const [tabId,target]=inboxRoutes[kind]||['todayTab'];\n closeInbox();\n tab(tabs.indexOf($(tabId)));")

# ------------------------------------------------------------------ tabs: each keeps its scroll; a second tap goes to the top
rep("function tab(i){tabs.forEach((b,k)=>{b.setAttribute('aria-selected',i===k);b.tabIndex=i===k?0:-1;$(b.getAttribute('aria-controls')).hidden=i!==k});if(!saving)refresh()}",
    "function tab(i){\n"
    " const was=tabs.findIndex(b=>b.getAttribute('aria-selected')==='true');\n"
    " if(was>=0&&was!==i)tabScroll[was]=scrollY;\n"
    " tabs.forEach((b,k)=>{b.setAttribute('aria-selected',i===k);b.tabIndex=i===k?0:-1;$(b.getAttribute('aria-controls')).hidden=i!==k});\n"
    " if(!saving)refresh();\n"
    " if(was!==i){scrollTo(0,tabScroll[i]||0);placePill(true);enterPane($(tabs[i].getAttribute('aria-controls')))}\n"
    "}")
rep("tabs.forEach((b,i)=>{b.onclick=()=>tab(i);",
    "tabs.forEach((b,i)=>{b.onclick=()=>{if(b.getAttribute('aria-selected')==='true'){scrollTo({top:0,behavior:calm.matches?'auto':'smooth'});return}tab(i)};")

# ------------------------------------------------------------------ motion and reach, defined before the tabs use them
rep("const tabs=[$('todayTab')", r"""// ---- motion: GSAP when it has loaded, nothing at all for people who asked for less motion
const calm=matchMedia('(prefers-reduced-motion: reduce)');
const motion=()=>!calm.matches&&window.gsap?window.gsap:null;
const tabScroll={};
function enterPane(pane){
 const g=motion();
 if(!g||!pane)return;
 const items=[...pane.children].filter(item=>!item.hidden&&item.offsetParent!==null).slice(0,6);
 g.fromTo(items,{opacity:0,y:14},{opacity:1,y:0,duration:.36,ease:'power2.out',stagger:.045,clearProps:'opacity,transform'});
}
const navPill=document.createElement('span');
navPill.className='nav-pill';
navPill.setAttribute('aria-hidden','true');
document.querySelector('.top nav').prepend(navPill);
function placePill(animate){
 const on=tabs.find(b=>b.getAttribute('aria-selected')==='true');
 if(!on||getComputedStyle(navPill).display==='none')return;
 const x=on.offsetLeft,width=on.offsetWidth,g=animate&&motion();
 if(g)g.to(navPill,{x,width,duration:.45,ease:'back.out(1.25)',overwrite:true});
 else{navPill.style.transform='translateX('+x+'px)';navPill.style.width=width+'px'}
}
addEventListener('resize',()=>placePill(false));
addEventListener('load',()=>placePill(false));
requestAnimationFrame(()=>placePill(false));
function bellBump(){
 const g=motion();
 if(!g||$('bell').hidden)return;
 g.fromTo('#bellCount',{scale:.3},{scale:1,duration:.5,ease:'back.out(3)'});
 g.fromTo('#bell svg',{rotation:0},{keyframes:{rotation:[0,-16,13,-9,6,0]},duration:.7,ease:'power1.inOut',transformOrigin:'50% 15%'});
}
// the daily flow: each step slides in from the side it comes from
let shownStep=-1;
const flowSteps=()=>[...document.querySelectorAll('#dailyFlow [data-task],#flowFinish')];
new MutationObserver(()=>{
 const steps=flowSteps(),now=steps.findIndex(step=>!step.hidden);
 if(now<0||now===shownStep)return;
 const g=motion(),from=shownStep;
 shownStep=now;
 if(g&&from>=0)g.fromTo(steps[now],{opacity:0,x:from<now?28:-28},{opacity:1,x:0,duration:.34,ease:'power2.out',clearProps:'opacity,transform'});
}).observe($('dailyFlow'),{attributes:true,attributeFilter:['hidden'],subtree:true});
// the hero says where today's page stands and takes you there
function syncHeroCta(){
 const button=$('heroCta');
 const done=Number(($('progressText').textContent.match(/^(\d+)/)||[])[1]||0);
 const finished=!$('flowFinish').hidden;
 button.hidden=!ready;
 button.dataset.go=finished?'responses':'flow';
 button.textContent=finished?'Yanıtlara bak':done?'Devam et · '+done+'/7':'Bugüne başla';
 button.setAttribute('aria-label',finished?'Bugünün sayfası tamam. Yanıtlara bak':done?'Bugünün sayfasına devam et, '+done+' / 7 görev tamam':'Bugünün sayfasına başla');
}
new MutationObserver(syncHeroCta).observe($('progressText'),{childList:true,characterData:true,subtree:true});
new MutationObserver(syncHeroCta).observe($('flowFinish'),{attributes:true,attributeFilter:['hidden']});
$('heroCta').onclick=()=>{
 if($('heroCta').dataset.go==='responses')return tab(tabs.indexOf($('responsesTab')));
 $('dailyFlow').scrollIntoView({behavior:calm.matches?'auto':'smooth',block:'start'});
};
// phones: the bottom bar steps aside while the keyboard is open
if(window.visualViewport){
 const keyboard=()=>document.body.classList.toggle('typing',visualViewport.height<innerHeight-150);
 visualViewport.addEventListener('resize',keyboard);
}
// recent days on Yanıtlar
const dayBefore=day=>new Date(Date.parse(day+'T12:00:00Z')-864e5).toISOString().slice(0,10);
let chipSign='';
function renderDayChips(days,current){
 const box=$('responseChips');
 const shared=day=>{const both=rows.some(row=>row.day===day&&row.mine)&&rows.some(row=>row.day===day&&!row.mine);return both?'both':rows.some(row=>row.day===day)?'one':''};
 const recent=days.slice(0,10);
 const sign=recent.map(day=>day+shared(day)).join('/');
 if(sign!==chipSign){
  chipSign=sign;
  box.replaceChildren(...recent.map(day=>{
   const chip=document.createElement('button');
   chip.type='button';
   chip.className='day-chip '+shared(day);
   chip.dataset.day=day;
   const name=day===today?'Bugün':day===dayBefore(today)?'Dün':new Date(day+'T12:00:00').toLocaleDateString('tr-TR',{day:'numeric',month:'short'});
   chip.append(element('span',name),element('span',shared(day)==='both'?'♡':shared(day)?'•':'','mark'));
   chip.setAttribute('aria-label',name+(shared(day)==='both'?', ikiniz de yazdınız':shared(day)?', biriniz yazdı':''));
   chip.onclick=()=>{$('responseDay').value=day;renderResponses();chip.scrollIntoView({block:'nearest',inline:'nearest',behavior:calm.matches?'auto':'smooth'})};
   return chip;
  }));
 }
 for(const chip of box.children)chip.setAttribute('aria-pressed',String(chip.dataset.day===current));
}
// capsule photo picker
function syncCapsuleFile(){
 const file=$('capsulePhoto').files[0];
 $('capsuleFileName').textContent=file?file.name:'Seçilmedi';
 $('capsuleFileClear').hidden=!file;
 $('capsulePick').textContent=file?'Değiştir':'Fotoğraf seç';
}
$('capsulePick').onclick=()=>$('capsulePhoto').click();
$('capsulePhoto').addEventListener('change',syncCapsuleFile);
$('capsuleFileClear').onclick=()=>{$('capsulePhoto').value='';syncCapsuleFile();$('capsulePick').focus()};
$('capsuleForm').addEventListener('reset',()=>setTimeout(syncCapsuleFile));
const tabs=[$('todayTab')""")
# the bell list: items arrive one after another
rep("  if(data.unread){await rpc('ia_inbox_read');unread=0;renderBell()}",
    "  {const g=motion();if(g)g.from('#inboxList > *',{opacity:0,y:-6,duration:.25,stagger:.04,ease:'power2.out',clearProps:'opacity,transform'})}\n"
    "  if(data.unread){await rpc('ia_inbox_read');unread=0;renderBell()}")
rep("  await refresh(true);\n  renderBell();", "  await refresh(true);\n  renderBell();\n  syncHeroCta();\n  placePill(false);")

# ------------------------------------------------------------------ styles
rep('</style>', (
    # focus: one brand ring everywhere, never the browser's black box
    'input:focus,select:focus,textarea:focus{outline:none;border-color:var(--wine);box-shadow:0 0 0 3px #b5649138}'
    # tap feedback
    '.action,.quiz-back,.hero-cta,.day-chip,[data-mood]{transition:transform .12s ease,background-color .2s,color .2s,box-shadow .2s}'
    '.action:active,.quiz-back:active,.hero-cta:active,.day-chip:active,[data-mood]:active{transform:scale(.96)}'
    # sign-in links
    '.gate .gate-link,.gate-link{border:0;background:none;box-shadow:none;color:var(--wine);font-weight:600;text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px;padding:10px 2px;min-height:44px}'
    '.gate .gate-link:hover{background:none;text-decoration-thickness:2px}#authForm .gate-link#authToggle,#tryDemo,#gateSignOut,#recoverBack{display:block;margin:6px auto 0}'
    '.gate-forgot{display:flex;justify-content:flex-end;margin:-6px 0 6px}.gate-forgot .gate-link{padding:8px 0;font-size:13px}.gate-forgot:has(#authForgot[hidden]){display:none}'
    # hero call to action
    '.hero-cta{margin-top:16px;white-space:nowrap;display:inline-flex;align-items:center;gap:6px;min-height:44px;padding:10px 18px;border:0;border-radius:999px;background:#fff;color:#5d2348;font-weight:700;font-size:14px;box-shadow:0 6px 18px #2a0e2440;cursor:pointer}'
    '.hero-cta[hidden]{display:none}.hero-cta::after{content:"→";transition:transform .2s}@media(hover:hover){.hero-cta:hover::after{transform:translateX(3px)}}'
    '#dailyFlow,#capsuleSection,#relayList,#together,#accountCard{scroll-margin-top:84px}'
    # counter card
    '.together{position:relative}#togetherCount{font-size:18px;line-height:1.25}.together-num{font:600 34px/1 var(--serif);color:var(--wine);margin-right:2px;vertical-align:-3px}'
    '#togetherNext{display:flex;flex-wrap:wrap;gap:6px;margin-top:9px}#togetherNext .sep{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}'
    '#togetherNext .chip{display:inline-block;padding:4px 10px;border-radius:999px;background:#f6e4ee;color:#6a3355;font-size:12.5px;line-height:1.35}'
    '.together.party #togetherNext .chip{background:#fff;color:var(--wine);font-weight:600}'
    '.together button.icon-only{width:44px;height:44px;min-height:44px;padding:0;display:grid;place-items:center;border-radius:50%}.together button.icon-only svg{width:19px;height:19px}'
    '@media(max-width:560px){.together{padding:16px 62px 16px 18px;flex-wrap:nowrap}.together>.quote-icon{display:none}.together button{position:absolute;top:12px;right:12px;margin:0}'
    '.together button:not(.icon-only){position:static;margin-top:10px}.together:has(button:not(.icon-only)){flex-wrap:wrap;padding-right:18px}}'
    # capsule picker
    '.file-pick{margin:12px 0 14px}.file-label{display:block;color:#684459;font-size:13px;margin-bottom:6px}.file-row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}'
    '#capsuleFileName{min-width:0;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1}'
    # recent days
    '.day-chips{display:flex;gap:8px;overflow-x:auto;padding:4px 2px 10px;margin:6px -2px 4px;scroll-snap-type:x proximity;scrollbar-width:none}.day-chips::-webkit-scrollbar{display:none}'
    '.day-chip{flex:none;scroll-snap-align:start;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;min-width:60px;min-height:52px;padding:6px 12px;border:1px solid var(--line);border-radius:14px;background:#fff;color:var(--ink);font-size:13px;font-weight:600;cursor:pointer}'
    '.day-chip .mark{min-height:14px;font-size:12px;line-height:14px;color:#c25b8c}.day-chip.both .mark{color:var(--wine)}'
    '.day-chip[aria-pressed=true]{background:var(--wine);border-color:var(--wine);color:#fff}.day-chip[aria-pressed=true] .mark{color:#ffd7ea}'
    '.responses-filter{font-size:13px;color:var(--sub)}'
    # bottom bar: the white pill slides between tabs
    '.nav-pill{display:none}'
    '@media(max-width:560px){.top nav .nav-pill{display:block;position:absolute;left:0;top:6px;bottom:6px;width:0;border-radius:20px;background:#fff;box-shadow:0 4px 14px #0000002e;z-index:0;pointer-events:none}'
    '.top nav button{position:relative;z-index:1}.top nav button[aria-selected=true]{background:none}'
    '.top nav{transition:transform .25s ease,opacity .25s}.typing .top nav{transform:translateY(150%);opacity:0;pointer-events:none}}'
    '@media (prefers-reduced-motion:reduce){.action:active,.quiz-back:active,.hero-cta:active,.day-chip:active,[data-mood]:active{transform:none}}'
    '</style>'))

open(dst, 'w', encoding='utf-8').write(s)
print('polish ok', len(s))
