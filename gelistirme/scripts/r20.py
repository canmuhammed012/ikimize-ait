"""v20: canlı ekran (ia_pulse), beklemesiz mesaj, sabit mesaj kutusu, alt menüde Mesajlar,
çift puanı ve seviye, günün çift görevleri, yeni görünüm. new19.html -> new20.html"""
import sys, re
src, out, V = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(src, encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:120])
    s = s.replace(old, new)

ICON_CAM = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8.5A2.5 2.5 0 0 1 6.5 6h1.6l1.4-2h5l1.4 2h1.6A2.5 2.5 0 0 1 20 8.5v8A2.5 2.5 0 0 1 17.5 19h-11A2.5 2.5 0 0 1 4 16.5z"/><circle cx="12" cy="12.4" r="3.4"/></svg>'
ICON_MIC = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7"/></svg>'
ICON_CHAT = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 11.6c0 4.1-3.6 7.4-8 7.4-1.2 0-2.3-.2-3.3-.6L4 20l1.3-3.7C4.5 15 4 13.4 4 11.6 4 7.5 7.6 4.2 12 4.2s8 3.3 8 7.4z"/><path d="M12 14.6c-1.8-1.2-2.6-2.1-2.6-3 0-.8.6-1.3 1.3-1.3.5 0 1 .3 1.3.7.3-.4.8-.7 1.3-.7.7 0 1.3.5 1.3 1.3 0 .9-.8 1.8-2.6 3z"/></svg>'

# ---------------------------------------------------------------- markup
# chat: line icons instead of emoji, so the two round buttons sit exactly centred on every phone
rep('<span aria-hidden="true">📷</span><span class="sr">Fotoğraf gönder</span>', ICON_CAM + '<span class="sr">Fotoğraf gönder</span>')
rep('<button type="button" class="chat-attach" id="chatVoice" aria-label="Sesli mesaj kaydet"><span aria-hidden="true">🎤</span></button>',
    '<button type="button" class="chat-attach" id="chatVoice" aria-label="Sesli mesaj kaydet">' + ICON_MIC + '</button>')
rep('maxlength="200" placeholder="Bir mesaj yaz…"', 'maxlength="300" placeholder="Mesaj yaz…"')
# top bar: the couple level
rep('<div class="top-actions">', '<div class="top-actions"><button type="button" class="level-chip" id="levelChip" aria-label="Seviyeniz" hidden><span class="lv-star" aria-hidden="true">★</span><span id="levelChipText">1</span></button>')
# bottom bar: messages in the middle
rep('<button id="skyTab"', '<button type="button" id="navChat" class="nav-chat" aria-label="Mesajlarımız" hidden>' + ICON_CHAT +
    '<span data-short="Mesajlar">Mesajlar</span><span class="nav-count" id="navChatCount" hidden></span></button><button id="skyTab"')
# hero: level and progress
rep('<button type="button" class="streak-chip" id="streakChip" hidden></button></div>',
    '<button type="button" class="streak-chip" id="streakChip" hidden></button>'
    '<button type="button" class="hero-level" id="heroLevel" hidden><span class="lv-badge" id="lvBadge">1</span>'
    '<span class="lv-words"><strong id="lvName">İlk Kıvılcım</strong><small id="lvNext"></small></span>'
    '<span class="lv-bar" aria-hidden="true"><i id="lvFill"></i></span></button></div>')
# today's three couple quests, right under the hero
m = re.search(r'<(section|div) class="waiting" id="waiting"', s)
assert m and s.count('class="waiting" id="waiting"') == 1
s = s[:m.start()] + ('<section class="card quest-card" id="questCard" aria-labelledby="questTitle" hidden>'
    '<div class="quest-head"><h2 id="questTitle">Bugünün çift görevleri</h2><span class="quest-gain" id="questGain"></span></div>'
    '<div class="quest-list" id="questList"></div><p class="quest-foot" id="questFoot"></p></section>') + s[m.start():]
# the level sheet and the points toast
rep('<div class="confetti" id="confetti" aria-hidden="true"></div>',
    '<dialog id="levelDialog" class="quiz-dialog level-dialog" aria-labelledby="levelTitle">'
    '<div class="level-top"><span class="lv-badge big" id="lvdBadge">1</span><div><h3 id="levelTitle">İlk Kıvılcım</h3><p class="muted" id="lvdNext"></p></div></div>'
    '<span class="lv-bar wide" aria-hidden="true"><i id="lvdFill"></i></span>'
    '<div class="level-split" id="lvdSplit"></div>'
    '<h4>Puan nasıl kazanılır?</h4><ul class="level-ways">'
    '<li><span>Ruh hâli, günün sorusu, quiz, not</span><b>+10 her biri</b></li>'
    '<li><span>Fotoğraf ve çizim</span><b>+10 her biri</b></li>'
    '<li><span>İkiniz de sayfayı bitirince</span><b>+30</b></li>'
    '<li><span>Günaydın ya da iyi geceler</span><b>+5</b></li>'
    '<li><span>İkiniz de aynı gün deyince</span><b>+30</b></li>'
    '<li><span>Mesaj (günde 10’a kadar)</span><b>+2</b></li>'
    '<li><span>İkiniz de aynı gün yazınca</span><b>+20</b></li>'
    '<li><span>Kumbaraya katkı (günde 3’e kadar)</span><b>+5</b></li>'
    '<li><span>Kumbara dolunca</span><b>+100</b></li>'
    '<li><span>Haftanın görevi</span><b>+25</b></li>'
    '<li><span>Tamamlanan ortak plan</span><b>+15</b></li></ul>'
    '<h4>Sıradaki seviyeler</h4><div class="level-ladder" id="lvdLadder"></div>'
    '<div class="tour-actions"><button type="button" class="action" id="levelClose">Tamam</button></div></dialog>'
    '<p class="xp-toast" id="xpToast" role="status" aria-live="polite" hidden></p>'
    '<div class="confetti" id="confetti" aria-hidden="true"></div>')

# ---------------------------------------------------------------- script
JS = r"""
// ==== güncelleme 20 ====
// ---- couple points and levels: everything is counted by the server from what you two already did
const levelNames=['İlk Kıvılcım','Tatlı Merak','Kelebekler','El Ele','Gönül Bağı','Sıcak Yuva','Can Yoldaşı','Kalp Kalbe','Ruh İkizi','Yıldız Çift','Sonsuz Bahar','Efsane Aşk'];
const levelNeed=n=>50*n*(n-1);
const levelOf=total=>{let n=1;while(levelNeed(n+1)<=total)n++;return n};
const levelName=n=>n<=levelNames.length?levelNames[n-1]:'Efsane Aşk '+(n-levelNames.length+1)+'. yıldız';
let xp=null,xpBusy=false,xpTimer=0,xpSeen=null;
function xpShown(){return cloudMode&&cloudStatus?.together&&ready&&xp}
function xpToast(text){
 const t=$('xpToast');t.textContent=text;t.hidden=false;t.classList.remove('go');void t.offsetWidth;t.classList.add('go');
 clearTimeout(xpToast.timer);xpToast.timer=setTimeout(()=>{t.hidden=true},2600);
}
async function loadXp(){
 if(xpBusy||!cloudMode||!cloudStatus?.together||!ready){renderXp();return}
 xpBusy=true;
 try{
  const data=await rpc('ia_xp');
  if(data&&Number.isFinite(data.total)){
   const before=xpSeen;xp=data;
   if(before!==null&&data.total>before){
    const was=levelOf(before),now=levelOf(data.total);
    if(now>was){confetti(140);cheer('Seviye atladınız! ✨ '+now+'. seviye: '+levelName(now));xpToast('Yeni seviye: '+levelName(now)+' 🎉')}
    else if(data.total-before>=5&&!chatOpen())xpToast('+'+(data.total-before)+' puan ⭐');
   }
   xpSeen=data.total;
   try{localStorage.setItem('ikimize-ait-xp',String(data.total))}catch{}
  }
 }catch{}
 finally{xpBusy=false}
 renderXp();
}
const xpSoon=()=>{clearTimeout(xpTimer);xpTimer=setTimeout(loadXp,700)};
function renderXp(){
 const on=!!xpShown();
 $('levelChip').hidden=!on;$('heroLevel').hidden=!on;$('questCard').hidden=!on;
 if(!on)return;
 const n=levelOf(xp.total),from=levelNeed(n),to=levelNeed(n+1),pct=Math.max(3,Math.min(100,Math.round(100*(xp.total-from)/(to-from))));
 $('levelChipText').textContent=String(n);
 $('levelChip').setAttribute('aria-label','Seviyeniz '+n+': '+levelName(n));
 $('lvBadge').textContent=$('lvdBadge').textContent=String(n);
 $('lvName').textContent=$('levelTitle').textContent=levelName(n);
 $('lvNext').textContent=(to-xp.total)+' puan sonra '+levelName(n+1);
 $('lvdNext').textContent=xp.total+' puanınız var. '+(to-xp.total)+' puan sonra '+(n+1)+'. seviye.';
 $('lvFill').style.width=$('lvdFill').style.width=pct+'%';
 $('lvdSplit').replaceChildren(element('span','Senin katkın: '+xp.mine+' ⭐'),element('span','Sevgilinin katkısı: '+xp.theirs+' ⭐'),element('span','Birlikte kazandıklarınız: '+Math.max(0,xp.total-xp.mine-xp.theirs)+' ⭐'));
 $('lvdLadder').replaceChildren(...[1,2,3].map(k=>{const row=element('div','','ladder-row');row.append(element('b',String(n+k)),element('span',levelName(n+k)),element('small',levelNeed(n+k)+' ⭐'));return row}));
 renderQuests();
}
function renderQuests(){
 const q=xp?.quests;if(!q)return;
 const morning=new Date().getHours()<15;
 const rows=[
  {id:'page',icon:'📖',title:'Günün sayfasını tamamlayın',sub:'İkiniz de bitirince +30 ⭐',go:()=>goTo('remind')},
  {id:'ritual',icon:morning?'☀️':'🌙',title:morning?'Birbirinize günaydın deyin':'Birbirinize iyi geceler deyin',sub:'İkiniz de deyince +30 ⭐',go:()=>{goTo(morning?'morning':'night')}},
  {id:'message',icon:'💌',title:'Birbirinize bir mesaj yazın',sub:'İkiniz de yazınca +20 ⭐',go:()=>openChat()}];
 let done=0;
 $('questList').replaceChildren(...rows.map(r=>{
  const st=q[r.id]||{},both=st.mine&&st.theirs;if(both)done++;
  const row=element('button','','quest'+(both?' done':''));row.type='button';
  const words=element('span','','quest-words');words.append(element('strong',r.title),element('small',both?'Tamam ✓ puanlar kasada':r.sub));
  const who=element('span','','quest-who');
  for(const [label,ok] of [['Sen',st.mine],['O',st.theirs]]){const p=element('span',ok?'✓':label,'who'+(ok?' ok':''));p.title=label+(ok?': yaptı':': henüz değil');who.append(p)}
  row.append(element('span',r.icon,'quest-icon'),words,who);
  row.onclick=r.go;
  return row;
 }));
 $('questCard').classList.toggle('all-done',done===3);
 $('questGain').textContent=xp.today?'Bugün +'+xp.today+' ⭐':'';
 $('questFoot').textContent=done===3?'Bugünün bütün görevleri tamam 🏆 Yarın yenileri gelecek.':done?done+'/3 tamam. Biraz daha, aşkınız bir seviye daha yükselsin.':'Her gün üç küçük görev. Birlikte tamamladıkça seviyeniz yükselir.';
}
$('levelChip').onclick=$('heroLevel').onclick=()=>{renderXp();if(!$('levelDialog').open)$('levelDialog').showModal()};
$('levelClose').onclick=()=>$('levelDialog').close();
$('levelDialog').addEventListener('click',e=>{if(e.target===$('levelDialog'))$('levelDialog').close()});
try{const kept=Number(localStorage.getItem('ikimize-ait-xp'));if(Number.isFinite(kept)&&kept>0)xpSeen=kept}catch{}

// ---- the bottom bar carries the messages; the profile moves next to the bell
{
 const actions=document.querySelector('.top-actions');
 if(actions&&$('profileTab'))actions.append($('profileTab'));
 const sync=()=>{$('navChat').hidden=$('chatButton').hidden};
 new MutationObserver(sync).observe($('chatButton'),{attributes:true,attributeFilter:['hidden']});sync();
 new MutationObserver(()=>{const c=$('chatCount');$('navChatCount').hidden=c.hidden;$('navChatCount').textContent=c.textContent}).observe($('chatCount'),{attributes:true,childList:true,characterData:true,subtree:true});
 $('navChat').onclick=openChat;
}

// ---- the chat sheet follows the visible part of the screen, so the keyboard never pushes the writing box away
function fitChat(){
 const vv=window.visualViewport,root=document.documentElement;
 if(!vv||!chatOpen()){root.style.removeProperty('--vvh');root.style.removeProperty('--vvt');return}
 root.style.setProperty('--vvh',Math.round(vv.height)+'px');
 root.style.setProperty('--vvt',Math.round(vv.offsetTop)+'px');
}
if(window.visualViewport){visualViewport.addEventListener('resize',fitChat);visualViewport.addEventListener('scroll',fitChat)}
$('loveText').addEventListener('focus',()=>{setTimeout(()=>{fitChat();const box=$('chatList');box.scrollTop=box.scrollHeight},250)});
{
 const keep=new MutationObserver(()=>{document.documentElement.classList.toggle('chat-on',chatOpen());fitChat()});
 keep.observe($('chatSheet'),{attributes:true,attributeFilter:['open']});
}

// ---- messages go at once: stored first, shown at once, the notification follows on its own
try{localStorage.removeItem(loveKey)}catch{}
let sendSeq=0,oldSend=false;
const sendGhost=()=>Number.MAX_SAFE_INTEGER-1e6+(++sendSeq);
// messages on their way stay on screen while the list reloads
{
 const plainLoad=loadChat;
 loadChat=async function(older=false){
  const onWay=chat.items.filter(x=>x.ghost);
  await plainLoad(older);
  let add=false;
  for(const g of onWay)if(!chat.items.includes(g)&&!chat.items.some(y=>y.id===g.id)){chat.items.unshift(g);add=true}
  if(add){renderChat();const box=$('chatList');box.scrollTop=box.scrollHeight}
 };
}
function chatStatus(text,ms=2600){$('loveStatus').textContent=text;clearTimeout(chatStatus.t);if(text&&ms)chatStatus.t=setTimeout(()=>{if($('loveStatus').textContent===text)$('loveStatus').textContent=''},ms)}
sendLove=async function(kind,words,chip){
 const text=String(words||'').replace(/\s+/g,' ').trim();
 if(!text||!cloudMode||!cloudStatus?.together)return;
 if(kind==='love:own'){$('loveText').value='';renderLove();}
 typingSent=0;
 const ghost={id:sendGhost(),ghost:true,mine:true,body:text,kind:'text',at:new Date().toISOString(),seen:false,react:{mine:'',theirs:''}};
 chat.items.unshift(ghost);
 if(chatOpen()){renderChat();const box=$('chatList');box.scrollTop=box.scrollHeight}
 $('lovePreview').textContent='Sen: '+text;
 if(chip&&chip!==$('loveSend')){const b=chip.getBoundingClientRect();confetti(18,{x:b.left+b.width/2,y:b.top+b.height/2})}
 try{
  let id=null;
  if(!oldSend){
   try{const r=await rpc('ia_message_send',{p_body:text});id=r?.id}
   catch(e){if(e.offline)throw e;if(!e.api)throw e;if(/1–300/.test(e.message))throw e;oldSend=true}
  }
  if(id){
   if(chat.items.some(y=>y!==ghost&&y.id===id))chat.items=chat.items.filter(y=>y!==ghost);else{ghost.id=id;ghost.ghost=false}
   if(chatOpen())renderChat();
   callNotifier({action:'notify',kind:'love:msg:'+id}).then(d=>{if(d?.why==='no-device')chatStatus('Gönderildi ♡ Sevgilin bildirimleri açmamış; uygulamayı açınca görecek.',4000)}).catch(()=>{});
  }else{
   // an older server: the previous way (the notifier stores the message)
   if(kind==='love:own')await rpc('ia_love_set',{p_text:text.slice(0,200)});
   const d=await callNotifier({action:'notify',kind});
   if(d.why==='already-today')throw Object.assign(Error('Biraz yavaş ♡ Birkaç saniye sonra tekrar gönder.'),{api:true});
  }
  if(chatOpen())loadChat();else peekChat(true);
  xpSoon();
 }catch(e){
  chat.items=chat.items.filter(x=>x!==ghost);
  if(chatOpen())renderChat();
  if(kind==='love:own'&&!$('loveText').value)$('loveText').value=text;
  chatStatus(e.api?e.message:'Gönderilemedi. İnternetini kontrol edip tekrar dene.',5000);
  renderLove();
 }
};

// ---- the live screen: one request waits on the server until something changes, then the page updates by itself
let pulseStamp='',pulseParts=null,pulseOn=false,pulseFails=0,pulseDead=false;
async function pulseOnce(wait){
 const token=await freshToken();
 const ctl=typeof AbortController==='function'?new AbortController():null;
 const timer=ctl?setTimeout(()=>ctl.abort(),(wait+6)*1000):0;
 try{
  const response=await fetch(cloud.url+'/rest/v1/rpc/ia_pulse',{method:'POST',headers:{'Content-Type':'application/json',apikey:cloud.key,Authorization:'Bearer '+token},body:JSON.stringify({p_stamp:pulseStamp,p_wait:wait}),signal:ctl?.signal});
  if(response.status===404)return {missing:true};
  if(response.status===401){await freshToken(true);throw Error('token')}
  if(!response.ok)throw Error('pulse '+response.status);
  return await response.json();
 }finally{clearTimeout(timer)}
}
function onPulse(a,b){
 const changed=k=>JSON.stringify(a[k])!==JSON.stringify(b[k]);
 if(changed('rec')||changed('ent')||changed('inb')||changed('mem'))refresh(false,false).catch(()=>{});
 if(changed('msg')){if(chatOpen()){if(!document.querySelector('#chatList .chat-menu'))loadChat()}else peekChat(true)}
 if(changed('rit'))loadRitual(true);
 if(changed('jar'))loadJar(true);
 xpSoon();
}
async function pulseLoop(){
 if(pulseOn||pulseDead)return;
 pulseOn=true;
 while(!pulseDead){
  if(document.hidden||!ready||!cloudMode||!cloudStatus?.member){await new Promise(res=>setTimeout(res,1500));continue}
  try{
   const r=await pulseOnce(pulseStamp?4:0);
   if(r?.missing){pulseDead=true;liveBusy=false;break}
   pulseFails=0;liveBusy=true;
   if(chatOpen()){const typing=!!r.typing;if($('chatTyping').hidden===typing){$('chatTyping').hidden=!typing;if(typing){const box=$('chatList');if(box.scrollHeight-box.scrollTop-box.clientHeight<90)box.scrollTop=box.scrollHeight}}}
   if(r.stamp!==pulseStamp){const prev=pulseParts;pulseStamp=r.stamp;pulseParts=r;if(prev)onPulse(prev,r)}
  }catch{
   pulseFails++;liveBusy=false;
   await new Promise(res=>setTimeout(res,Math.min(15000,1500*pulseFails)));
  }
 }
 pulseOn=false;
}
document.addEventListener('visibilitychange',()=>{if(!document.hidden){pulseLoop();xpSoon()}});
setInterval(()=>{if(!document.hidden){pulseLoop()}},5000);
window.addEventListener('online',()=>{pulseFails=0;pulseLoop()});
{
 const first=setInterval(()=>{if(ready&&cloudMode&&cloudStatus?.member){clearInterval(first);pulseLoop();loadXp()}},400);
}
setInterval(()=>{if(!document.hidden)loadXp()},120000);
"""
anchor = "render();controls();refresh(true);loadMedia();\n"
rep(anchor, JS + anchor)

# the bell knows the new kinds
rep("const inboxRoutes={update:['todayTab'],",
    "const inboxRoutes={midnight:['todayTab','dailyFlow'],tipYear:['todayTab','yearBanner'],tipGoal:['togetherTab','weeklyGoal'],tipJar:['togetherTab','jarCard'],tipMsg:['todayTab','questCard'],update:['todayTab'],")
rep(" if(kind==='love'&&cloudStatus?.together){openChat();return}",
    " if((kind==='love'||kind==='tipMsg')&&cloudStatus?.together){openChat();return}\n if(kind==='tipYear'&&typeof openYear==='function'){closeInbox();openYear();return}")

# ---------------------------------------------------------------- design
CSS = r"""
/* ===== güncelleme 20: yeni görünüm ===== */
:root{--plum:#4a1f45;--plum2:#6b2c5f;--berry:#b8467f;--blush:#fbe6f0;--gold:#f4b740;--card:#fffcfe;--r-lg:26px;--r-md:18px;--r-sm:12px;--shadow:0 1px 0 #ffffff inset,0 10px 30px -18px #5b1f4a66}
:root[data-theme=dark]{--card:#211722;--blush:#3a2333;--shadow:0 10px 30px -20px #000c}
body{-webkit-tap-highlight-color:transparent}
/* top bar */
.top{min-height:60px}
.top-actions{display:flex;align-items:center;gap:4px}
.level-chip{display:inline-flex;align-items:center;gap:5px;height:34px;padding:0 12px 0 9px;border-radius:17px;border:0;background:linear-gradient(135deg,#ffd774,#f4a93a);color:#5a2d05;font:800 14px/1 system-ui,sans-serif;box-shadow:0 4px 12px -4px #e39a2a99;cursor:pointer}
.level-chip .lv-star{font-size:15px}
.top-actions #profileTab{display:grid;place-items:center;width:40px;height:40px;padding:0;border-radius:50%;border:0;background:var(--blush);color:var(--wine);cursor:pointer}
.top-actions #profileTab[hidden]{display:none}
.top-actions #profileTab svg{width:21px;height:21px;display:block}
.top-actions #profileTab span{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.top-actions #profileTab[aria-selected=true]{background:var(--wine);color:#fff}
#chatButton{display:none!important}
/* bottom bar: five places, messages raised in the middle */
nav .nav-chat{position:relative}
nav .nav-chat[hidden]{display:none}
nav .nav-chat svg{width:26px!important;height:26px!important;padding:8px;box-sizing:content-box;border-radius:50%;background:linear-gradient(140deg,#ff8fc0,#c4407f);color:#fff;margin-top:-22px;box-shadow:0 8px 18px -6px #c4407fcc,0 0 0 4px #3f1d37}
:root[data-theme=dark] nav .nav-chat svg{box-shadow:0 8px 18px -6px #000,0 0 0 4px #1d121c}
nav .nav-count{position:absolute;top:-14px;left:calc(50% + 8px);min-width:19px;height:19px;padding:0 5px;border-radius:10px;background:var(--gold);color:#4a2200;font:800 11px/19px system-ui,sans-serif;box-sizing:border-box}
nav .nav-count[hidden]{display:none}
/* hero: shorter, the level sits inside */
.hero-level{grid-column:1/-1;display:grid;grid-template-columns:auto 1fr;grid-template-rows:auto auto;column-gap:12px;row-gap:8px;align-items:center;width:100%;max-width:360px;margin-top:14px;padding:11px 14px;border-radius:18px;border:1px solid #ffffff2e;background:#ffffff1f;color:inherit;text-align:left;cursor:pointer;-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px)}
.hero-level[hidden]{display:none}
.lv-badge{display:grid;place-items:center;width:38px;height:38px;border-radius:12px;background:linear-gradient(135deg,#ffd774,#f4a93a);color:#5a2d05;font:800 17px/1 system-ui,sans-serif;box-shadow:0 6px 14px -6px #e39a2a;grid-row:1/3}
.lv-badge.big{width:58px;height:58px;border-radius:18px;font-size:26px}
.lv-words{display:flex;flex-direction:column;gap:2px;min-width:0}
.lv-words strong{font:700 15px/1.2 system-ui,sans-serif}
.lv-words small{font-size:12.5px;opacity:.82}
.lv-bar{display:block;height:8px;border-radius:4px;background:#ffffff33;overflow:hidden}
.lv-bar i{display:block;height:100%;width:3%;border-radius:4px;background:linear-gradient(90deg,#ffd774,#ff9ccc);transition:width .8s cubic-bezier(.2,.7,.2,1)}
.lv-bar.wide{height:10px;background:var(--blush);margin:14px 0 6px}
@media(max-width:560px){
 .hero{min-height:0;grid-template-columns:1fr 34%;margin:14px 0 18px}
 .hero h1{font-size:clamp(30px,9vw,40px);line-height:1.02}
 .hero-copy>p{display:none}
 .hero-copy{padding:22px 0 20px 20px}
 .hero-level{max-width:none}
}
/* today's couple quests */
.quest-card{margin:0 0 18px;padding:18px 16px 14px;border-radius:var(--r-lg);background:var(--card);border:1px solid var(--line);box-shadow:var(--shadow)}
.quest-card[hidden]{display:none}
.quest-head{display:flex;align-items:baseline;justify-content:space-between;gap:10px;margin:0 4px 10px}
.quest-head h2{margin:0;font:700 20px/1.2 var(--serif);color:var(--ink)}
.quest-gain{font:800 13px/1 system-ui,sans-serif;color:#b0700b;white-space:nowrap}
:root[data-theme=dark] .quest-gain{color:var(--gold)}
.quest-list{display:flex;flex-direction:column;gap:8px}
.quest{display:grid;grid-template-columns:44px 1fr auto;align-items:center;gap:12px;width:100%;padding:10px 12px;border-radius:var(--r-md);border:1px solid transparent;background:var(--blush);color:var(--ink);text-align:left;cursor:pointer;transition:transform .15s}
.quest:active{transform:scale(.98)}
.quest-icon{display:grid;place-items:center;width:44px;height:44px;border-radius:14px;background:var(--card);font-size:22px}
.quest-words{display:flex;flex-direction:column;gap:2px;min-width:0}
.quest-words strong{font:650 15px/1.25 system-ui,sans-serif}
.quest-words small{font-size:12.5px;color:var(--sub)}
.quest-who{display:flex;gap:4px}
.quest-who .who{display:grid;place-items:center;min-width:30px;height:30px;padding:0 6px;border-radius:15px;border:1.5px dashed #d9a6c2;color:var(--sub);font:700 11.5px/1 system-ui,sans-serif;box-sizing:border-box}
.quest-who .who.ok{border:0;background:#2f9e6b;color:#fff;font-size:15px}
.quest.done{background:#e7f6ee;border-color:#bfe6d1}
:root[data-theme=dark] .quest.done{background:#173327;border-color:#245a40}
.quest.done .quest-words small{color:#2a7a54}
:root[data-theme=dark] .quest.done .quest-words small{color:#7fd5a8}
.quest-foot{margin:10px 4px 0;font-size:13px;color:var(--sub)}
.quest-card.all-done{background:linear-gradient(160deg,#fff7e0,#ffeef6);border-color:#f3d48f}
:root[data-theme=dark] .quest-card.all-done{background:linear-gradient(160deg,#3a2c14,#341f2e);border-color:#6b5326}
/* level sheet */
.level-dialog{max-width:420px}
.level-top{display:flex;align-items:center;gap:14px}
.level-top h3{margin:0 0 4px}
.level-top p{margin:0}
.level-split{display:flex;flex-direction:column;gap:4px;margin:10px 0 6px;font-size:14px;color:var(--sub)}
.level-dialog h4{margin:16px 0 8px;font:700 15px/1.2 system-ui,sans-serif}
.level-ways{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:2px}
.level-ways li{display:flex;justify-content:space-between;gap:12px;padding:7px 2px;border-bottom:1px solid var(--line);font-size:14px}
.level-ways b{color:#b0700b;white-space:nowrap}
:root[data-theme=dark] .level-ways b{color:var(--gold)}
.level-ladder{display:flex;flex-direction:column;gap:6px}
.ladder-row{display:grid;grid-template-columns:30px 1fr auto;align-items:center;gap:10px;padding:8px 10px;border-radius:12px;background:var(--blush);font-size:14px}
.ladder-row b{display:grid;place-items:center;width:28px;height:28px;border-radius:9px;background:var(--card)}
.ladder-row small{color:var(--sub)}
/* points toast */
.xp-toast{position:fixed;left:50%;top:calc(70px + env(safe-area-inset-top));z-index:90;margin:0;padding:10px 18px;border-radius:22px;background:#2b1427;color:#ffe3a1;font:800 15px/1.2 system-ui,sans-serif;box-shadow:0 12px 30px -10px #000a;transform:translateX(-50%);pointer-events:none}
.xp-toast[hidden]{display:none}
.xp-toast.go{animation:xp-pop 2.6s cubic-bezier(.2,.8,.2,1) both}
@keyframes xp-pop{0%{opacity:0;transform:translate(-50%,-14px) scale(.9)}12%{opacity:1;transform:translate(-50%,0) scale(1)}80%{opacity:1}100%{opacity:0;transform:translate(-50%,-8px)}}
@media(prefers-reduced-motion:reduce){.xp-toast.go{animation:none}.lv-bar i{transition:none}}
/* calmer, more consistent cards everywhere */
.card{border-radius:var(--r-lg)}
.card,.waiting,.daily-flow{box-shadow:var(--shadow)}
/* chat: a fixed frame that follows the visible screen; the writing row never moves */
html.chat-on,html.chat-on body{overflow:hidden;overscroll-behavior:none}
.chat-sheet{position:fixed;inset:0 auto auto 0;margin:0;width:100vw;max-width:100vw;height:var(--vvh,100dvh);max-height:none;transform:translateY(var(--vvt,0px));padding-bottom:calc(8px + env(safe-area-inset-bottom))}
@media(min-width:700px){.chat-sheet{inset:0;margin:auto;width:min(560px,100vw);height:min(780px,var(--vvh,100dvh));border-radius:24px;transform:none}}
.chat-sheet .chat-top{flex:none}
.chat-sheet .chat{overscroll-behavior:contain}
.chat-sheet .love-wait{display:none}
.chat-sheet .love-own{position:relative;flex:none;display:flex;align-items:center;gap:8px;margin:6px 12px 0}
.chat-sheet .chat-attach{flex:none;display:inline-flex;align-items:center;justify-content:center;width:46px;height:46px;padding:0;margin:0;box-sizing:border-box;line-height:0;color:var(--wine);vertical-align:middle}
.chat-sheet .chat-attach svg{display:block;width:22px;height:22px;flex:none}
.chat-sheet .chat-attach .sr{position:absolute}
.chat-sheet .love-own input{flex:1;height:46px;min-height:46px;margin:0;box-sizing:border-box;font-size:16px}
.chat-sheet #loveSend{flex:none;margin:0;box-sizing:border-box}
.chat-sheet .love-status{position:absolute;left:12px;right:12px;bottom:calc(64px + env(safe-area-inset-bottom));margin:0;padding:0;text-align:center;pointer-events:none;z-index:2}
.chat-sheet .love-status:not(:empty){padding:7px 12px;border-radius:14px;background:#2b1427e6;color:#fff;font-size:13px}
.chat-sheet{position:fixed}
.chat-sheet .chat-typing{flex:none}
.chat-sheet .love-chips{flex:none}
:root[data-theme=dark] .chat-sheet .chat-attach{color:#f3c6dc}
"""
rep('</style>', CSS + '</style>', count=s.count('</style>'))
assert s.count('/* ===== güncelleme 20') == 1, 'one style block expected'
assert len(re.findall(r"appVersion='[0-9]{12}'", s)) == 1
s = re.sub(r"appVersion='[0-9]{12}'", "appVersion='" + V + "'", s)
open(out, 'w', encoding='utf-8').write(s)
print('ok', len(s))
