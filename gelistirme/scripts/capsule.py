"""Round 17: a time capsule announces itself.
Opening the app, before anything else: a window for a capsule the partner has just sealed
(with the day it opens), and on that day a window to open it and read it right there, with
a small envelope animation. Every "Zarfı aç" (Seni bekleyenler, Birlikte) uses the same window.
usage: capsule.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ------------------------------------------------------------------ markup
rep('<dialog class="day-welcome" id="dayWelcome"', (
    '<dialog class="day-welcome capsule-dialog" id="capsuleDialog" aria-labelledby="capsuleDialogTitle">\n'
    ' <div class="envelope" id="capsuleEnvelope" aria-hidden="true"><span class="envelope-flap"></span><span class="envelope-body">✉</span></div>\n'
    ' <p class="kicker" id="capsuleDialogKind">Zaman kapsülü</p><h2 id="capsuleDialogTitle"></h2><p class="capsule-when" id="capsuleWhen"></p>\n'
    ' <div class="capsule-letter" id="capsuleLetter" hidden><p id="capsuleLetterText"></p><img id="capsuleLetterPhoto" alt="Zaman kapsülündeki fotoğraf" hidden></div>\n'
    ' <p class="capsule-status" id="capsuleDialogStatus" role="status"></p>\n'
    ' <div class="welcome-actions"><button class="action" id="capsuleMain" type="button"></button><button class="quiz-back" id="capsuleLater" type="button"></button></div>\n'
    '</dialog>\n<dialog class="day-welcome" id="dayWelcome"'))

# ------------------------------------------------------------------ the window
rep("// ---- the day as a little game: welcome → one step at a time → celebration", r"""// ---- time capsules: announced when sealed, opened on their day, read right in the window
const capsuleSeenKey='ikimize-ait-kapsul-gordu',capsuleLaterKey='ikimize-ait-kapsul-sonra';
const readStore=key=>{try{return JSON.parse(localStorage.getItem(key)||'{}')||{}}catch{return {}}};
const writeStore=(key,value)=>{try{localStorage.setItem(key,JSON.stringify(value))}catch{}};
const daysUntil=day=>Math.round((Date.parse(day+'T12:00:00Z')-Date.parse(today+'T12:00:00Z'))/864e5);
let capsuleShown=null,capsuleUrl='';
const readyCapsules=()=>recordsOf('capsule').filter(item=>capsuleIsReady(item)&&!item.opened).sort((a,b)=>a.release.localeCompare(b.release));
function capsuleWindow(item,mode){
 capsuleShown={item,mode};
 const dialog=$('capsuleDialog');
 if(capsuleUrl){URL.revokeObjectURL(capsuleUrl);capsuleUrl=''}
 $('capsuleLetter').hidden=true;$('capsuleLetterPhoto').hidden=true;$('capsuleDialogStatus').textContent='';
 $('capsuleEnvelope').classList.remove('open');
 const sealed=displayDay(item.day||today);
 if(mode==='new'){
  const left=daysUntil(item.release);
  $('capsuleDialogKind').textContent='Yeni bir zaman kapsülü';
  $('capsuleDialogTitle').textContent='Partnerin sana bir zarf kapattı ✉';
  $('capsuleWhen').textContent='Açılış günü: '+displayDay(item.release)+' · '+(left===1?'yarın':left+' gün kaldı')+'. O gün sana haber vereceğiz.';
  $('capsuleMain').textContent='Sabırsızlanıyorum ♡';
  $('capsuleLater').textContent='Zarflarıma bak';
 }else{
  $('capsuleDialogKind').textContent='Zaman kapsülü';
  $('capsuleDialogTitle').textContent='Zarfın açılma zamanı geldi!';
  $('capsuleWhen').textContent='Partnerin bu zarfı '+sealed+' kapattı; bugün açabilirsin.';
  $('capsuleMain').textContent='Zarfı aç ♡';
  $('capsuleLater').textContent='Sonra açarım';
 }
 $('capsuleMain').disabled=false;
 if(!dialog.open)dialog.showModal();
 const g=motion();
 if(g){
  g.fromTo(dialog,{opacity:0,y:40,scale:.96},{opacity:1,y:0,scale:1,duration:.6,ease:'power3.out',clearProps:'opacity,transform'});
  g.fromTo('#capsuleEnvelope',{rotation:-8,scale:.6},{rotation:0,scale:1,duration:.9,ease:'elastic.out(1,.5)'});
 }
 $('capsuleMain').focus({preventScroll:true});
}
function showLetter(item){
 $('capsuleDialogKind').textContent='Zaman kapsülü · '+displayDay(item.release);
 $('capsuleDialogTitle').textContent='Partnerinden sana';
 $('capsuleWhen').textContent=displayDay(item.day||today)+' tarihinde yazdı.';
 $('capsuleLetterText').textContent=item.note||'';
 const showPhoto=record=>{if(!record?.blob||!$('capsuleDialog').open)return false;if(capsuleUrl)URL.revokeObjectURL(capsuleUrl);capsuleUrl=URL.createObjectURL(record.blob);$('capsuleLetterPhoto').src=capsuleUrl;$('capsuleLetterPhoto').hidden=false;return true};
 // the picture may still be on its way from storage
 if(!showPhoto(item))for(const wait of [600,1500,3000,6000])setTimeout(()=>{if(capsuleShown?.item?.id===item.id&&$('capsuleLetterPhoto').hidden){const record=recordsOf('capsule').find(each=>each.id===item.id);showPhoto(record);if(record?.note&&!$('capsuleLetterText').textContent)$('capsuleLetterText').textContent=record.note}},wait);
 $('capsuleLetter').hidden=false;
 $('capsuleEnvelope').classList.add('open');
 const more=readyCapsules().length;
 $('capsuleMain').textContent=more?'Sıradaki zarf ✉':'Kapat ♡';
 $('capsuleLater').textContent='Tüm zarflar';
 capsuleShown={item,mode:'read'};
 confetti(70,{x:innerWidth/2,y:innerHeight*.25});
 const g=motion();
 if(g)g.fromTo('#capsuleLetter',{opacity:0,y:40,rotation:-2},{opacity:1,y:0,rotation:0,duration:.8,ease:'power3.out',clearProps:'opacity,transform'});
 $('capsuleMain').focus({preventScroll:true});
}
async function openCapsule(item){
 const button=$('capsuleMain');
 button.disabled=true;button.textContent='Açılıyor…';
 try{
  await changeExtras([{...item,opened:true}]);
  const opened=recordsOf('capsule').find(each=>each.id===item.id)||{...item,opened:true};
  button.disabled=false;
  showLetter(opened);
 }catch{
  button.disabled=false;button.textContent='Zarfı aç ♡';
  $('capsuleDialogStatus').textContent='Zarf açılamadı. İnternetini kontrol edip tekrar dene.';
 }
}
function openCapsuleWindow(item){capsuleWindow(item||readyCapsules()[0],'ready')}
$('capsuleMain').onclick=()=>{
 const shown=capsuleShown;
 if(!shown)return $('capsuleDialog').close();
 if(shown.mode==='ready')return openCapsule(shown.item);
 if(shown.mode==='read'&&readyCapsules().length)return capsuleWindow(readyCapsules()[0],'ready');
 $('capsuleDialog').close();
};
$('capsuleLater').onclick=()=>{
 const shown=capsuleShown;
 $('capsuleDialog').close();
 if(shown&&shown.mode!=='ready')goTo('capsule');
};
// closed without opening (Sonra açarım, Escape): it waits in "Seni bekleyenler" and asks again tomorrow
$('capsuleDialog').addEventListener('close',()=>{
 if($('capsuleDialog').open)return; // already showing the next one
 const shown=capsuleShown;
 if(shown?.mode==='ready'){const later=readStore(capsuleLaterKey);later[shown.item.id]=today;writeStore(capsuleLaterKey,later)}
 capsuleShown=null;
 setTimeout(()=>{renderWaiting()},350);
});
// on opening the app this comes first: a capsule due today, then one just sealed for you
function maybeCapsule(){
 if(!ready||!mediaReady||pulling||navigator.webdriver||journeyOn||document.querySelector('dialog[open]')||!$('gate').hidden)return false;
 if(cloudMode&&!cloudStatus?.member)return false;
 const later=readStore(capsuleLaterKey);
 const due=readyCapsules().find(item=>later[item.id]!==today);
 if(due){capsuleWindow(due,'ready');return true}
 const seen=readStore(capsuleSeenKey);
 const fresh=recordsOf('capsule').find(item=>item.person!==role&&item.release>today&&!seen[item.id]);
 if(fresh){seen[fresh.id]=today;writeStore(capsuleSeenKey,seen);capsuleWindow(fresh,'new');return true}
 return false;
}
// ---- the day as a little game: welcome → one step at a time → celebration""")
rep(" maybeWelcome();\n checkBadges();", " if(!maybeCapsule()){maybeWelcome();checkBadges()}")
rep("$('capsuleAlert').onclick=()=>goTo('capsule');", "$('capsuleAlert').onclick=()=>openCapsuleWindow();")
rep("""   const button=extraButton('Zarfı aç ♡',async()=>{
    button.disabled=true;
    try{
     await changeExtras([{...item,opened:true}]);
     if(!$('togetherPane').hidden)list.querySelector('[data-capsule-id="'+CSS.escape(item.id)+'"]')?.focus();
    }
    catch{button.disabled=false;$('capsuleStatus').textContent='Zarf açılamadı. Tekrar dene.'}
   });""", """   const button=extraButton('Zarfı aç ♡',()=>openCapsuleWindow(item));""")
rep("const inboxRoutes={nudge:", "const inboxRoutes={capsuleDue:['todayTab','waiting'],nudge:")

# ------------------------------------------------------------------ Birlikte: a clear "Yeni zarf hazırla", the form in its own window,
# and the envelopes in two groups below it
rep("""<h3>Zaman kapsülleri</h3>
   <details class="capsule-compose" id="capsuleCompose"><summary>Yeni zarf hazırla</summary><form id="capsuleForm">""",
    """<h3>Zaman kapsülleri</h3>
   <p class="muted capsule-intro">Bugün yaz, partnerin seçtiğin gün açsın. O gün saat 00.00’da ona haber veririz.</p>
   <button type="button" class="capsule-new" id="capsuleNew" aria-haspopup="dialog"><span class="capsule-new-icon" aria-hidden="true">✉</span><span class="capsule-new-words"><strong>Yeni zarf hazırla</strong><span>Bir not, istersen bir fotoğraf; açılış günü senden</span></span><span aria-hidden="true">＋</span></button>
   <dialog class="star-dialog compose-dialog" id="capsuleCompose" aria-labelledby="composeTitle"><div class="star-dialog-head"><div><div class="kicker">✉ Zaman kapsülü</div><h3 id="composeTitle">Yeni zarf hazırla</h3></div><button type="button" class="memory-close" id="composeClose" aria-label="Kapat">×</button></div><form id="capsuleForm">""")
rep("""<button class="action">Zarfı kapat ♡</button></form></details>""", """<button class="action">Zarfı kapat ♡</button></form></dialog>""")
rep("""  $('capsuleCompose').open=false;
  if(!$('togetherPane').hidden)$('capsuleCompose').querySelector('summary').focus({preventScroll:true});""",
    """  if($('capsuleCompose').open)$('capsuleCompose').close();
  if(!$('togetherPane').hidden)$('capsuleNew').focus({preventScroll:true});""")
rep("$('capsuleAlert').onclick=()=>openCapsuleWindow();", """$('capsuleAlert').onclick=()=>openCapsuleWindow();
$('capsuleNew').onclick=()=>{
 $('capsuleStatus').textContent='';
 $('capsuleCompose').showModal();
 const g=motion();
 if(g)g.fromTo('#capsuleCompose',{opacity:0,y:30,scale:.97},{opacity:1,y:0,scale:1,duration:.5,ease:'power3.out',clearProps:'opacity,transform'});
 $('capsuleNote').focus({preventScroll:true});
};
$('composeClose').onclick=()=>$('capsuleCompose').close();
$('capsuleCompose').addEventListener('click',event=>{if(event.target===$('capsuleCompose'))$('capsuleCompose').close()});""")
rep("  const sent=item.person===role;\n", "  const sent=item.person===role;\n  card.dataset.from=sent?'me':'them';\n")
rep(" list.replaceChildren(...(cards.length?cards:[element('p','Henüz bekleyen bir zarf yok.','muted')]));\n}\n$('capsuleAlert')",
    """ const group=(title,from,empty)=>{
  const box=element('div','','capsule-group');
  const own=cards.filter(card=>card.dataset.from===from);
  box.append(element('h4',title+(own.length?' · '+own.length:''),'capsule-group-title'),...(own.length?own:[element('p',empty,'muted capsule-empty')]));
  return box;
 };
 list.replaceChildren(group('Partnerimden gelen zarflar','them','Henüz partnerinden bir zarf yok.'),group('Benim zarflarım','me','Henüz zarf kapatmadın. Yukarıdan ilkini hazırla ✉'));
}
$('capsuleAlert')""")

# ------------------------------------------------------------------ the bell: "Temizle"
rep('<div class="inbox-head">Bildirimler</div>', '<div class="inbox-head"><span>Bildirimler</span><button type="button" class="inbox-clear" id="inboxClear">Temizle</button></div>')
rep("  if(data.unread){await rpc('ia_inbox_read');unread=0;renderBell()}", "  $('inboxClear').hidden=!data.items?.length;\n  if(data.unread){await rpc('ia_inbox_read');unread=0;renderBell()}")
rep("const birthdayIn=(day,now)=>", """$('inboxClear').onclick=async()=>{
 const button=$('inboxClear');
 button.disabled=true;
 try{
  await rpc('ia_inbox_clear');
  unread=0;renderBell();
  $('inboxList').replaceChildren(element('p','Bildirim yok. Yeni bir şey olunca burada görünür.','inbox-empty'));
  button.hidden=true;
 }catch(e){$('inboxList').prepend(element('p','Temizlenemedi. İnternetini kontrol edip tekrar dene.','inbox-empty'))}
 button.disabled=false;
};
const birthdayIn=(day,now)=>""")
# the capsule comes before the badges too
rep(" if(navigator.webdriver||!ready||!$('gate').hidden||cloudMode&&!cloudStatus?.member)return;\n // the journal may still be arriving",
    " if(navigator.webdriver||!ready||!$('gate').hidden||cloudMode&&!cloudStatus?.member)return;\n if(maybeCapsule())return;\n // the journal may still be arriving")

# ------------------------------------------------------------------ styles
rep('</style>', (
    '.capsule-dialog .envelope{position:relative;width:96px;height:70px;margin:4px auto 14px;border-radius:10px;background:linear-gradient(160deg,#fff4f9,#f6d2e4);box-shadow:0 10px 26px #0000003d}'
    '.envelope-body{position:absolute;inset:0;display:grid;place-items:center;color:#b23a6f;font-size:30px}'
    '.envelope-flap{position:absolute;left:0;right:0;top:0;height:40px;background:linear-gradient(160deg,#ffe3ef,#efb9d3);clip-path:polygon(0 0,100% 0,50% 100%);transform-origin:50% 0;transition:transform .6s ease}'
    '.envelope.open .envelope-flap{transform:rotateX(180deg)}'
    '.capsule-when{margin:0 0 16px;color:#f3dbe8;font-size:14.5px;line-height:1.45}'
    '.capsule-letter{margin:0 0 16px;padding:18px 18px 14px;border-radius:14px;background:#fffaf3;color:#3a2230;text-align:left;box-shadow:0 12px 30px #0000003a;'
    'background-image:repeating-linear-gradient(transparent 0 27px,#f0dfe6 27px 28px)}'
    '.capsule-letter[hidden]{display:none}.capsule-letter p{margin:0;font:italic 19px/28px var(--serif);white-space:pre-wrap;overflow-wrap:anywhere}'
    '.capsule-letter img{display:block;width:100%;max-height:300px;object-fit:cover;margin-top:12px;border-radius:10px}.capsule-letter img[hidden]{display:none}'
    '.capsule-intro{margin:2px 0 12px}'
    '.capsule-new{display:flex;align-items:center;gap:14px;width:100%;margin:0 0 6px;padding:16px 18px;border:0;border-radius:20px;background:linear-gradient(135deg,#b23a6f,#d6457f 55%,#f08fb8);color:#fff;text-align:left;font:inherit;cursor:pointer;box-shadow:0 12px 28px #b23a6f45}'
    '.capsule-new:focus-visible{outline:3px solid #f6c3da;outline-offset:3px}.capsule-new>span:last-child{font-size:24px;font-weight:300}'
    '.capsule-new-icon{flex:none;width:46px;height:46px;display:grid;place-items:center;border-radius:14px;background:#ffffff2e;font-size:24px}'
    '.capsule-new-words{flex:1;display:flex;flex-direction:column;gap:2px;min-width:0}.capsule-new-words strong{font-size:17px}.capsule-new-words span{font-size:13px;opacity:.92}'
    '@media(prefers-reduced-motion:no-preference){.capsule-new{animation:nudge-glow 3.2s ease-in-out infinite}@keyframes nudge-glow{0%,100%{box-shadow:0 12px 28px #b23a6f45}50%{box-shadow:0 12px 34px #d6457f80}}}'
    '.compose-dialog form{margin-top:10px}.compose-dialog label{display:block}'
    '#capsuleList{margin-top:18px;display:flex;flex-direction:column;gap:18px}.capsule-group{display:flex;flex-direction:column;gap:8px}'
    '.capsule-group-title{margin:0;color:var(--sub);font:700 12.5px system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase}.capsule-empty{margin:0}'
    '.inbox-head{display:flex;align-items:center;justify-content:space-between;gap:8px}.inbox-clear{min-height:36px;padding:4px 12px;border:1px solid var(--line);border-radius:999px;background:none;color:var(--wine);font:650 13px system-ui,sans-serif;cursor:pointer}.inbox-clear[hidden]{display:none}:root[data-theme=dark] .inbox-clear{color:var(--wine-fg)}'
    '.capsule-status{min-height:1em;margin:0 0 8px;color:#ffd0d0;font-size:13.5px}'
    ':root[data-theme=dark] .capsule-letter{background-color:#fff6ee;color:#3a2230}'
    '</style>'))

open(dst, 'w', encoding='utf-8').write(s)
print('capsule ok', len(s))
