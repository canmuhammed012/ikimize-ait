"""Round 14: the day as a little game.
First open of the day: a welcome window with the word of the day, the seven steps and how
far the partner is, with "Başlayalım" and "Daha sonra". Başlayalım opens the journey: only
the current step on screen, a progress bar with hearts on top, a small cheer after every
step, and a celebration with the streak at the end.
usage: journey.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ------------------------------------------------------------------ markup
rep('<dialog class="star-dialog" id="starDialog"', (
    '<dialog class="day-welcome" id="dayWelcome" aria-labelledby="welcomeTitle">\n'
    ' <div class="welcome-glow" aria-hidden="true">✦ ✧ ✦</div>\n'
    ' <p class="kicker" id="welcomeDate"></p><h2 id="welcomeTitle"></h2>\n'
    ' <figure class="welcome-quote"><figcaption>Günün sözü</figcaption><blockquote id="welcomeQuote"></blockquote></figure>\n'
    ' <ol class="welcome-steps" id="welcomeSteps" aria-label="Bugünün adımları"></ol>\n'
    ' <p class="welcome-plan" id="welcomePlan"></p><p class="welcome-partner" id="welcomePartner"></p>\n'
    ' <div class="welcome-actions"><button class="action" id="welcomeStart" type="button">Başlayalım ♡</button><button class="quiz-back" id="welcomeLater" type="button">Daha sonra</button></div>\n'
    '</dialog>\n'
    '<dialog class="day-welcome day-done" id="dayDone" aria-labelledby="doneTitle">\n'
    ' <div class="done-burst" aria-hidden="true">🎉</div><h2 id="doneTitle">Bugünün sayfası tamam!</h2>\n'
    ' <p class="done-hearts" id="doneHearts"></p><p class="done-streak" id="doneStreak"></p>\n'
    ' <div class="welcome-actions"><button class="action" id="doneResponses" type="button">Yanıtlarımıza bak</button><button class="quiz-back" id="doneClose" type="button">Ana sayfaya dön</button></div>\n'
    '</dialog>\n'
    '<dialog class="star-dialog" id="starDialog"'))
rep('<section class="daily-flow" id="dailyFlow" aria-labelledby="flowTitle">\n', (
    '<section class="daily-flow" id="dailyFlow" aria-labelledby="flowTitle">\n'
    '<div class="journey-bar" id="journeyBar" hidden><button type="button" class="journey-close" id="journeyClose" aria-label="Ara ver, sonra devam et">✕</button>'
    '<div class="journey-mid"><div class="journey-track" id="journeyTrack" aria-hidden="true"></div><p class="journey-step" id="journeyStep" aria-live="polite"></p></div>'
    '<span class="journey-hearts" id="journeyHearts" role="img"></span></div>\n'
    '<div class="journey-toast" id="journeyToast" role="status" hidden></div>\n'))
rep('</main>', '</main>\n<div class="confetti" id="confetti" aria-hidden="true"></div>')

# ------------------------------------------------------------------ the journey
rep("$('heroCta').onclick=()=>{\n if(flowIndex===flowTasks.length){", "$('heroCta').onclick=()=>{\n if(completedTasks().slice(0,requiredTasks).indexOf(false)>=0||!completedTasks()[6]&&flowIndex<flowTasks.length)return startJourney();\n if(flowIndex===flowTasks.length){")
rep(" renderTestTools(busy);\n syncHeroCta();\n}", " renderTestTools(busy);\n syncHeroCta();\n journeyTick();\n}")
rep(" renderStreak();\n renderOnThisDay();", " renderStreak();\n renderOnThisDay();\n maybeWelcome();")
rep("// ---- seen: the icon number is only what you have not looked at yet", r"""// ---- the day as a little game: welcome → one step at a time → celebration
const stepIcons=['☺','?','✦','💌','📸','✎','♪'];
const stepCheers=['Ruh halin kaydedildi, partnerin görecek ♡','Güzel cevap! İkiniz cevaplayınca yan yana açılır.','Quiz bitti! Eşleşmeleri birlikte göreceksiniz ✦','Notun bırakıldı 💌','Kare albüme eklendi 📸','Çizimin kaydedildi ✎','Şarkı paylaşıldı ♪'];
let journeyOn=false,journeyDone=[],toastTimer=0;
const welcomeKey='ikimize-ait-karsilama';
function greeting(){const hour=new Date().getHours();return hour<5?'İyi geceler':hour<12?'Günaydın':hour<17?'İyi günler':hour<22?'İyi akşamlar':'İyi geceler'}
function partnerSteps(){
 const other=rows.find(row=>row.day===today&&!row.mine)||{},who=otherRole();
 return [other.mood,other.answer||other.hasAnswer,other.hasQuiz||isQuiz(other.choice),other.note,media.has(mediaKey('photo',today,who)),media.has(mediaKey('sketch',today,who)),other.song].filter(Boolean).length;
}
function confetti(count=70,from){
 const g=motion();
 if(!g)return;
 const host=document.querySelector('dialog[open]')||$('confetti');
 const colors=['#f2a7c6','#c2558d','#ffd36e','#9ad0f5','#b39ddb','#ff8fab','#7fd1b9'];
 const x=from?.x??innerWidth/2,y=from?.y??innerHeight*.3;
 for(let i=0;i<count;i++){
  const bit=document.createElement('i');
  bit.className='confetti-bit';
  bit.style.cssText='left:'+x+'px;top:'+y+'px;background:'+colors[i%colors.length]+(i%3?'':';border-radius:50%');
  host.append(bit);
  const dx=(Math.random()-.5)*Math.min(innerWidth,520),rise=-(60+Math.random()*160),fall=180+Math.random()*innerHeight*.5;
  g.fromTo(bit,{x:0,y:0,rotation:0,opacity:1,scale:.6+Math.random()*.7},{keyframes:{x:[dx*.5,dx],y:[rise,fall],opacity:[1,1,0]},rotation:(Math.random()-.5)*900,duration:1.5+Math.random()*.9,ease:'power1.out',onComplete:()=>bit.remove()});
 }
}
let cheering=false;
function cheer(text){
 if(journeyOn){
  // inside the journey the bar itself says it, so nothing covers the step
  const line=$('journeyStep');
  cheering=true;line.textContent=text;line.classList.add('cheer');
  clearTimeout(toastTimer);
  const g=motion();
  if(g)g.fromTo(line,{opacity:0,y:6},{opacity:1,y:0,duration:.4,ease:'power2.out',clearProps:'opacity,transform'});
  toastTimer=setTimeout(()=>{cheering=false;line.classList.remove('cheer');if(journeyOn)renderJourneyBar()},2600);
  return;
 }
 const toast=$('journeyToast');
 toast.textContent=text;toast.hidden=false;
 clearTimeout(toastTimer);
 const g=motion();
 if(g)g.fromTo(toast,{opacity:0,y:-14,scale:.92},{opacity:1,y:0,scale:1,duration:.45,ease:'back.out(1.8)'});
 toastTimer=setTimeout(()=>{if(g)g.to(toast,{opacity:0,y:-10,duration:.35,onComplete:()=>{toast.hidden=true}});else toast.hidden=true},2400);
}
function renderJourneyBar(){
 const done=completedTasks(),count=done.filter(Boolean).length,at=Math.min(flowIndex,flowTasks.length-1);
 $('journeyTrack').replaceChildren(...flowTasks.map((task,index)=>element('span','', 'journey-seg'+(done[index]?' done':'')+(index===flowIndex?' now':''))));
 if(!cheering)$('journeyStep').textContent=flowIndex>=flowTasks.length?'Son dokunuş':'Adım '+(at+1)+' / '+flowTasks.length+' · '+flowTasks[at][1];
 $('journeyHearts').textContent='♥ '+count;
 $('journeyHearts').setAttribute('aria-label',count+' kalp');
}
function startJourney(){
 const done=completedTasks();
 const first=done.slice(0,requiredTasks).indexOf(false);
 const next=done[flowIndex]===false&&flowIndex<flowTasks.length?flowIndex:first>=0?first:done[6]?flowTasks.length:6;
 journeyOn=true;journeyDone=done;
 document.body.classList.add('journey');
 $('journeyBar').hidden=false;
 if($('todayPane').hidden)tab(tabs.indexOf($('todayTab')));
 goToTask(next);
 scrollTo(0,0);
 renderJourneyBar();
 const g=motion();
 if(g)g.fromTo('#journeyBar',{opacity:0,y:-20},{opacity:1,y:0,duration:.5,ease:'power3.out',clearProps:'opacity,transform'});
}
function endJourney(){
 if(!journeyOn)return;
 journeyOn=false;
 document.body.classList.remove('journey');
 cheering=false;$('journeyStep').classList.remove('cheer');clearTimeout(toastTimer);
 $('journeyBar').hidden=true;
 $('journeyToast').hidden=true;
 syncHeroCta();
}
function journeyTick(){
 if(!journeyOn)return;
 const done=completedTasks();
 done.forEach((ok,index)=>{
  if(ok&&!journeyDone[index]){
   cheer(stepCheers[index]);
   const seg=$('journeyTrack').children[index]?.getBoundingClientRect();
   confetti(22,seg?{x:seg.left+seg.width/2,y:seg.bottom}:null);
   const g=motion();
   if(g)g.fromTo('#journeyHearts',{scale:1},{keyframes:{scale:[1,1.5,1]},duration:.5,ease:'power2.out'});
  }
 });
 journeyDone=done;
 renderJourneyBar();
 if(flowIndex===flowTasks.length&&done.slice(0,requiredTasks).every(Boolean))finishJourney();
}
function finishJourney(){
 const count=completedTasks().filter(Boolean).length;
 endJourney();
 const info=streakInfo(),theirs=partnerSteps();
 $('doneHearts').textContent='♥ '+count+' kalp topladın'+(count===flowTasks.length?' · yedi adımın hepsi!':'');
 $('doneStreak').textContent=info.todayDone?'🔥 '+info.current+' gündür ikiniz de buradasınız!'
  :theirs>=requiredTasks?'Partnerin de bitirmişti; seriniz birazdan güncellenir 🔥'
  :'Partnerin de bitirince seriniz '+(info.current+1)+' gün olacak 🔥'+(theirs?' · Partnerin şu an '+theirs+'/7 adımda.':'');
 if(!$('dayDone').open)$('dayDone').showModal();
 confetti(110,{x:innerWidth/2,y:innerHeight*.28});
 const g=motion();
 if(g)g.fromTo('#dayDone .done-burst',{scale:.3,rotation:-20},{scale:1,rotation:0,duration:.8,ease:'elastic.out(1,.5)'});
}
function maybeWelcome(){
 if(!ready||!mediaReady||navigator.webdriver||journeyOn||document.querySelector('dialog[open]')||$('todayPane').hidden)return;
 if(!$('gate').hidden||cloudMode&&!cloudStatus?.member)return;
 if(/^#bildirim=/.test(location.hash))return;
 let seen='';try{seen=localStorage.getItem(welcomeKey)||''}catch{}
 if(seen===today)return;
 const done=completedTasks();
 if(done.slice(0,requiredTasks).every(Boolean))return;
 try{localStorage.setItem(welcomeKey,today)}catch{}
 const name=cloudStatus?.name||'';
 const count=done.filter(Boolean).length,theirs=partnerSteps(),info=streakInfo();
 $('welcomeDate').textContent=format(today);
 $('welcomeTitle').textContent=greeting()+(name?', '+name:'')+' ♡';
 $('welcomeQuote').textContent='“'+quoteFor(today)+'”';
 $('welcomeSteps').replaceChildren(...flowTasks.map(([,label],index)=>{const step=element('li','', done[index]?'done':'');step.append(element('span',done[index]?'✓':stepIcons[index],'welcome-icon'),element('span',label,'welcome-label'));step.setAttribute('aria-label',label+(done[index]?' tamam':''));return step}));
 $('welcomePlan').textContent=count?count+' / 7 adım tamam · kaldığın yerden devam edelim.':'Bugün 7 küçük adım var · yaklaşık 5 dakika.';
 $('welcomePartner').textContent=[theirs?'Partnerin bugün '+theirs+' adımı bitirdi.':'Partnerin henüz başlamadı; ilk sen başla!',info.current?'🔥 '+info.current+' günlük seriniz var.':''].filter(Boolean).join(' ');
 $('welcomeStart').textContent=count?'Devam edelim ♡':'Başlayalım ♡';
 $('dayWelcome').showModal();
 const g=motion();
 if(g){
  g.fromTo('#dayWelcome',{opacity:0,y:40,scale:.96},{opacity:1,y:0,scale:1,duration:.7,ease:'power3.out',clearProps:'opacity,transform'});
  g.fromTo('#dayWelcome .welcome-quote, #welcomeSteps li, #dayWelcome .welcome-actions',{opacity:0,y:16},{opacity:1,y:0,duration:.55,stagger:.06,delay:.25,ease:'power3.out',clearProps:'opacity,transform'});
 }
 $('welcomeStart').focus({preventScroll:true});
}
$('welcomeStart').onclick=()=>{$('dayWelcome').close();startJourney()};
$('welcomeLater').onclick=()=>$('dayWelcome').close();
$('journeyClose').onclick=()=>{endJourney();cheer('Ara verdik. Kaldığın yer seni bekliyor ♡');$('heroCta').focus({preventScroll:true});scrollTo(0,0)};
$('doneResponses').onclick=()=>{$('dayDone').close();openResponseDay(today)};
$('doneClose').onclick=()=>{$('dayDone').close();scrollTo(0,0)};
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&journeyOn&&!document.querySelector('dialog[open]')){event.preventDefault();$('journeyClose').click()}});
{const plainTab=tab;tab=function(index){if(journeyOn&&tabs[index]&&tabs[index].id!=='todayTab')endJourney();return plainTab(index)}}
// ---- seen: the icon number is only what you have not looked at yet""")

# the hero button names the next thing still to do, not the step you happen to be on
rep(" const label=flowTasks[finished?pending:flowIndex]?.[1];", " const all=completedTasks(),open=pending>=0?pending:!all[6]&&!finished?6:-1,label=open>=0?flowTasks[open][1]:'';")
rep(" button.textContent=finished&&pending<0?'Bugünün yanıtlarını gör':label&&(done||flowIndex>0)?'Devam et · '+label:'Günlüğe başla';",
    " button.textContent=open<0?'Bugünün yanıtlarını gör':done?'Devam et · '+label:'Güne başla ♡';")

# ------------------------------------------------------------------ styles
rep('</style>', (
    # journey mode: only the step on screen
    'body.journey .top,body.journey #todayPane>:not(#dailyFlow),body.journey #dailyFlow>.sectionline,body.journey #taskTrack,body.journey .site-foot,body.journey footer{display:none!important}'
    'body.journey #dailyFlow{padding-top:6px}body.journey main{padding-bottom:30px}'
    '.journey-bar{position:sticky;top:0;z-index:30;display:flex;align-items:center;gap:12px;margin:0 -4px 14px;padding:calc(10px + env(safe-area-inset-top)) 4px 10px;background:color-mix(in srgb,var(--paper) 92%,transparent);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px)}'
    '.journey-bar[hidden]{display:none}'
    '.journey-close{flex:none;width:44px;height:44px;border:1px solid var(--line);border-radius:50%;background:var(--white);color:var(--sub);font-size:17px;cursor:pointer}'
    '.journey-mid{flex:1;min-width:0}.journey-track{display:grid;grid-template-columns:repeat(7,1fr);gap:4px}'
    '.journey-seg{height:8px;border-radius:99px;background:#efdbe6;transition:background .4s}.journey-seg.done{background:linear-gradient(90deg,#d6457f,#f08fb8)}.journey-seg.now{box-shadow:0 0 0 2px #d6457f55;background:#f6c7dc}.journey-seg.done.now{background:linear-gradient(90deg,#d6457f,#f08fb8)}'
    '.journey-step{margin:6px 0 0;color:var(--sub);font:650 12.5px system-ui,sans-serif}'
    '.journey-hearts{flex:none;min-width:52px;height:36px;padding:0 10px;display:grid;place-items:center;border-radius:99px;background:#ffe3ee;color:#c2255c;font:800 15px system-ui,sans-serif}'
    '.journey-step.cheer{color:#c2255c;font-weight:800;font-size:13.5px}:root[data-theme=dark] .journey-step.cheer{color:#f2a7c6}'
    '.journey-toast{position:fixed;bottom:calc(104px + env(safe-area-inset-bottom));z-index:40;padding:11px 18px;border-radius:16px;background:#3d1b33;color:#fff;font:650 14px/1.35 system-ui,sans-serif;text-align:center;box-shadow:0 12px 30px #3d1b3355}'
    '.journey-toast{left:16px;right:16px;margin:0 auto;width:auto;max-width:420px}.journey-toast[hidden]{display:none}'
    # welcome + celebration windows
    '.day-welcome{width:min(460px,calc(100% - 24px));max-height:calc(100dvh - 28px);overflow:auto;padding:26px 22px 22px;border:0;border-radius:28px;text-align:center;color:#fff6fb;'
    'background:radial-gradient(circle at 80% 10%,#f6a5cf55,transparent 45%),radial-gradient(circle at 10% 90%,#8f7fe055,transparent 50%),linear-gradient(160deg,#4a2450,#6b3567 55%,#3f2a5e);box-shadow:0 30px 90px #1d0b1a80}'
    '.day-welcome::backdrop{background:#22101ecc;-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px)}'
    '.welcome-glow{color:#ffd6ea;letter-spacing:.5em;font-size:15px}.day-welcome .kicker{margin:8px 0 2px;color:#f6cfe3}'
    '.day-welcome h2{margin:0 0 14px;font:600 30px/1.15 var(--serif);color:#fff}'
    '.welcome-quote{margin:0 0 16px;padding:14px 16px;border-radius:18px;background:#ffffff14;border:1px solid #ffffff26}'
    '.welcome-quote figcaption{color:#f6cfe3;font:700 11.5px system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase}'
    '.welcome-quote blockquote{margin:6px 0 0;font:italic 21px/1.35 var(--serif);color:#fff}'
    '.welcome-steps{display:grid;grid-template-columns:repeat(7,1fr);gap:5px;list-style:none;margin:0 0 12px;padding:0}'
    '.welcome-steps li{display:flex;flex-direction:column;align-items:center;gap:3px;min-width:0}'
    '.welcome-icon{width:38px;height:38px;display:grid;place-items:center;border-radius:50%;background:#ffffff1f;border:1px solid #ffffff33;font-size:16px}'
    '.welcome-steps li.done .welcome-icon{background:#f08fb8;border-color:#f08fb8;color:#fff;font-weight:800}'
    '.welcome-label{max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:10.5px;color:#f3dbe8}'
    '.welcome-plan{margin:4px 0 2px;font:650 15px system-ui,sans-serif;color:#fff}.welcome-partner{margin:0 0 18px;color:#f3dbe8;font-size:13.5px;line-height:1.45}'
    '.welcome-actions{display:flex;flex-direction:column;gap:8px}.welcome-actions .action{min-height:52px;font-size:17px;background:#fff;color:#6b2753;box-shadow:0 10px 24px #0000003a}'
    '.welcome-actions .quiz-back{min-height:46px;background:transparent;border-color:#ffffff55;color:#fff}'
    ':root[data-theme=dark] .welcome-actions .action{background:#fff;color:#6b2753}:root[data-theme=dark] .welcome-actions .quiz-back{background:transparent;border-color:#ffffff55;color:#fff}'
    '.done-burst{font-size:58px;line-height:1;margin:6px 0 8px}.done-hearts{margin:0 0 6px;font:800 18px system-ui,sans-serif;color:#ffd6ea}.done-streak{margin:0 0 20px;color:#fff;font-size:15px;line-height:1.45}'
    '.confetti{position:fixed;inset:0;pointer-events:none;z-index:1000}.confetti-bit{position:fixed;width:9px;height:13px;border-radius:2px;pointer-events:none;z-index:1000}'
    ':root[data-theme=dark] .journey-seg{background:#3a2b37}:root[data-theme=dark] .journey-seg.now{background:#5a3a4c}:root[data-theme=dark] .journey-hearts{background:#3a2433;color:#f2a7c6}'
    ':root[data-theme=dark] .journey-close{background:#211a24;border-color:#3a2b37;color:#e8d6e1}'
    '@media(min-width:721px){body.journey main{max-width:640px;margin:0 auto}}'
    '</style>'))

open(dst, 'w', encoding='utf-8').write(s)
print('journey ok', len(s))
