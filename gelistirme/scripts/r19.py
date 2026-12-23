"""Güncelleme 19 (23 Aralık 2026, r18'in üstüne): mesajlara tepki / silme / "yazıyor…" ve açıkken 3 saniyede bir yenilenen sohbet,
günaydın–iyi geceler ritüeli, sevgilinin ruh hâline göre iyilik önerisi, ortak hayal kumbarası, "2026'mız" yıl hikâyesi,
biten günün derli toplu görünmesi, yedeğe mesajlar/kumbara/ritüeller, içerik havuzu rev 3.
usage: r19.py <r18 index.html> <out index.html> <icerik rev3 json> <version>
"""
import sys, json, re

src, dst, bank_path, version = sys.argv[1:5]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:140])
    s = s.replace(old, new)


# ---------------------------------------------------------------- content bank rev 3 and the version
bank = open(bank_path, encoding='utf-8').read().strip()
assert '</script' not in bank.lower() and json.loads(bank)['rev'] == 3
m = re.search(r'const bankSeed=(\{"rev":2,.*?\]\]\});\n', s)
assert m
s = s[:m.start()] + 'const bankSeed=' + bank + ';\n' + s[m.end():]
assert s.count("appVersion='202612231021'") == 1
s = s.replace("appVersion='202612231021'", "appVersion='" + version + "'")

# ---------------------------------------------------------------- page
# Bugün: the year banner, the ritual, and the care idea under the conversation card
rep('<section class="waiting" id="waiting" aria-labelledby="waitingTitle" hidden>',
    '<button type="button" class="year-banner" id="yearBanner" hidden><span class="year-banner-spark" aria-hidden="true">✨</span>'
    '<span class="year-banner-words"><strong id="yearBannerTitle"></strong><span>Bir yılın hikâyesi: günleriniz, ruh hâlleriniz, kareleriniz…</span></span>'
    '<span class="love-open-go" aria-hidden="true">›</span></button>'
    '<section class="waiting" id="waiting" aria-labelledby="waitingTitle" hidden>')
start = s.index('<section class="love-card love-preview" id="loveCard"')
end = s.index('</section>', start) + len('</section>')
s = s[:end] + (
    '<section class="card ritual-card" id="ritualCard" aria-labelledby="ritualTitle" hidden><div class="ritual-top"><span class="ritual-icon" id="ritualIcon" aria-hidden="true"></span>'
    '<div><h3 id="ritualTitle"></h3><p class="muted" id="ritualText"></p></div></div><div class="ritual-row"><div class="goal-people" id="ritualPeople"></div>'
    '<button type="button" class="action" id="ritualGo"></button></div><p class="ritual-streak" id="ritualStreak"></p><p class="creative-small" id="ritualStatus" role="status"></p></section>'
    '<section class="card care-card" id="careCard" aria-labelledby="careMood" hidden><div class="care-top"><span class="care-face" id="careFace" aria-hidden="true"></span>'
    '<div><div class="step">💡 Ona küçük bir iyilik</div><h3 id="careMood"></h3></div></div><p class="care-idea" id="careIdea"></p>'
    '<div class="care-actions"><button type="button" class="action" id="careSend" hidden></button><button type="button" class="quiz-back" id="careChat" hidden>💬 Ona yaz</button>'
    '<button type="button" class="quiz-back" id="careMore">Başka öneri ↻</button></div><p class="creative-small" id="careStatus" role="status"></p></section>'
) + s[end:]

# the finished day folds up
rep('<article class="card flow-finish" id="flowFinish" hidden><div class="step">✦ ♡ ✧</div><h3>Bugünün sayfası hazır.</h3>',
    '<article class="card flow-finish" id="flowFinish" hidden><div class="step">✦ ♡ ✧</div><h3>Bugünün sayfası hazır.</h3><p class="finish-summary" id="finishSummary"></p>')
rep('<button class="quiz-back" id="seeAlbum" type="button">Albümü gör ↓</button></div></article>',
    '<button class="quiz-back" id="seeAlbum" type="button">Albümü gör ↓</button><button class="quiz-back" id="flowExpand" type="button" hidden>Adımları göster</button></div></article>')

# Birlikte: the dream jar and the year, right after the weekly goal
rep(' <section class="relationship" id="relationship" aria-label="Birlikte olduğunuz süre">',
    ' <section class="card jar-card" id="jarCard" aria-labelledby="jarHead" hidden><div class="step" id="jarHead">🫙 Hayal kumbaramız</div><div id="jarBody"><p class="muted">Yükleniyor…</p></div>'
    '<p class="creative-small" id="jarStatus" role="status"></p></section>\n'
    ' <section class="card year-card" id="yearCard" aria-labelledby="yearCardTitle" hidden><div class="step">✨ Yıl hikâyemiz</div><h3 id="yearCardTitle"></h3>'
    '<p class="muted" id="yearCardText"></p><button type="button" class="action" id="yearOpen">Yılımızı izle ▶</button></section>\n'
    ' <section class="relationship" id="relationship" aria-label="Birlikte olduğunuz süre">')

# the conversation: who is typing, and a hint
rep('<div class="chat" id="chatList" role="log" aria-label="Mesaj geçmişi" tabindex="0"></div>',
    '<div class="chat" id="chatList" role="log" aria-label="Mesaj geçmişi" tabindex="0"></div>'
    '<p class="chat-typing" id="chatTyping" hidden>Sevgilin yazıyor<span class="typing-dots" aria-hidden="true"><i></i><i></i><i></i></span></p>'
    '<p class="chat-hint" id="chatHint" hidden>İpucu: bir mesaja dokun; tepki bırak ya da kendi mesajını sil.</p>')

# backup says what it holds
rep('<p class="muted">Günlüğü fotoğrafları, çizimleri ve anılarıyla tek dosyaya kaydet. Yedeği geri yüklerken mevcut kayıtlar korunur.</p>',
    '<p class="muted">Günlüğü fotoğrafları, çizimleri, anıları, mesajlarınız (fotoğraf ve sesli mesajlar dahil), hayal kumbaranız ve günaydın–iyi geceler kayıtlarıyla tek dosyaya kaydet. Yedeği geri yüklerken mevcut kayıtlar korunur.</p>')

# the year as a story
rep('<div class="confetti" id="confetti" aria-hidden="true"></div>',
    '<dialog id="yearDialog" class="year-story" aria-labelledby="yearBig"><div class="year-bars" id="yearBars" aria-hidden="true"></div>'
    '<button type="button" class="year-close" id="yearClose" aria-label="Yıl hikâyesini kapat">✕</button>'
    '<div class="year-slide" id="yearSlide" aria-live="polite"><div class="year-emoji" id="yearEmoji" aria-hidden="true"></div><p class="year-kicker" id="yearKicker"></p>'
    '<h2 class="year-big" id="yearBig"></h2><p class="year-text" id="yearText"></p><div class="year-extra" id="yearExtra"></div></div>'
    '<div class="year-actions" id="yearActions" hidden><button type="button" class="action" id="yearSave">Yıl kartını kaydet ⤓</button><button type="button" class="quiz-back" id="yearAgain">Baştan izle</button></div>'
    '<button type="button" class="year-nav prev" id="yearPrev" aria-label="Önceki"></button><button type="button" class="year-nav next" id="yearNext" aria-label="Sonraki"></button>'
    '<p class="year-hint" id="yearHint">Dokun, ilerlesin →</p></dialog>'
    '<div class="confetti" id="confetti" aria-hidden="true"></div>')

# ---------------------------------------------------------------- script hooks
rep("const inboxRoutes={update:['todayTab'],",
    "const inboxRoutes={update:['todayTab'],morning:['todayTab','ritualCard'],night:['todayTab','ritualCard'],jar:['togetherTab','jarCard'],jarNew:['togetherTab','jarCard'],jarDone:['togetherTab','jarCard'],")
rep("function goTo(kind){\n",
    "function goTo(kind){\n if(/^jar/.test(kind))loadJar(true);\n if(kind==='morning'||kind==='night')loadRitual(true);\n")
rep("   row.onclick=()=>goTo(item.kind);", "   row.onclick=()=>goTo(item.kind==='react'&&/mesajına/.test(item.body)?'love':item.kind);")
rep("renderTogether();renderWaiting();", "renderTogether();renderWaiting();loadJar();renderYearEntry();")
rep(" renderMoodCare(other);\n", " renderMoodCare(other);\n renderCare(other);\n")
rep(" $('chatButton').hidden=false;\n if(!chatOpen())peekChat();", " $('chatButton').hidden=false;\n if(!chatOpen())peekChat();\n loadRitual();")
rep(" card.hidden=!(cloudMode&&cloudStatus?.together&&ready);\n if(card.hidden){$('chatButton').hidden=true;return}",
    " card.hidden=!(cloudMode&&cloudStatus?.together&&ready);\n if(card.hidden){$('chatButton').hidden=true;$('ritualCard').hidden=true;return}")
rep("if(event.data?.fresh&&ready&&cloudStatus?.member){chime();if(chatOpen())loadChat();else peekChat(true);",
    "if(event.data?.fresh&&ready&&cloudStatus?.member){chime();if(chatOpen())loadChat();else peekChat(true);loadRitual(true);loadJar(true);")
# while the conversation is open the quick look (every 3 s) takes over from the 20 s reload
rep("setInterval(()=>{if(document.visibilityState!=='visible'||!ready||$('loveCard').hidden)return;if(chatOpen())loadChat();else peekChat()},20000);",
    "setInterval(()=>{if(document.visibilityState!=='visible'||!ready||$('loveCard').hidden)return;if(!chatOpen())peekChat()},20000);")
rep("$('chatSheet').addEventListener('close',()=>{stopRecording(false);clearPending();peekChat(true)});",
    "$('chatSheet').addEventListener('close',()=>{stopRecording(false);clearPending();peekChat(true);chatStamp='';$('chatTyping').hidden=true;closeChatMenu()});")
# bubbles: no replayed animation on reload, emoji under the bubble, a tap opens the little menu
rep("  const bubble=element('div','','bubble '+(item.mine?'mine':'theirs'));",
    "  const bubble=element('div','','bubble '+(item.mine?'mine':'theirs'));\n  if(chatShown.has(item.id))bubble.classList.add('no-anim');chatShown.add(item.id);")
rep("  bubble.append(meta);\n  nodes.push(bubble);",
    "  bubble.append(meta);\n  decorateBubble(item,bubble);\n  nodes.push(bubble);")
rep(" $('chatList').replaceChildren(...(nodes.length?nodes:[element('p','Henüz mesajınız yok. İlk tatlı sözü sen gönder ♡','chat-empty')]));",
    " $('chatList').replaceChildren(...(nodes.length?nodes:[element('p','Henüz mesajınız yok. İlk tatlı sözü sen gönder ♡','chat-empty')]));\n $('chatHint').hidden=!nodes.length||hintSeen();")
# the finished day: folded, with a one-line summary
rep(" $('flowFinish').hidden=!finished;\n",
    " $('flowFinish').hidden=!finished;\n const complete=finished&&dayLocked();\n $('dailyFlow').classList.toggle('day-complete',complete&&!flowExpanded);\n"
    " $('flowExpand').hidden=!complete;$('flowExpand').textContent=flowExpanded?'Adımları gizle':'Adımları göster';\n"
    " $('finishSummary').textContent=complete?finishLine(count):'';\n")
# backup: what lives only on the server goes into the file and comes back from it
rep(" const data={type:backupType,version:1,days:plans,since,journal:restoreJournal(cloudMode?cloudJournal():demoData()),records:await Promise.all([...media.values()].filter(item=>!item.sealed).map(({blobRev,...item})=>recordToBackup(item)))};\n",
    " const data={type:backupType,version:1,days:plans,since,journal:restoreJournal(cloudMode?cloudJournal():demoData()),records:await Promise.all([...media.values()].filter(item=>!item.sealed).map(({blobRev,...item})=>recordToBackup(item)))};\n"
    " if(cloudMode&&cloudStatus?.together)data.server=await serverExtras(count=>{$('backupStatus').textContent='Mesajlar yedekleniyor… '+count});\n")
rep(" await changeExtras(additions,[],true);\n const merged=mergeJournal(",
    " await changeExtras(additions,[],true);\n if(backup.server&&typeof backup.server==='object'&&cloudMode&&cloudStatus?.together)await restoreServerExtras(backup.server);\n const merged=mergeJournal(")
# first open on a new device: the journal comes after the pictures, so the step is chosen once both are in
rep(" if(mediaReady&&flowContext!==context){", " if(mediaReady&&ready&&flowContext!==context){")
rep("let flowContext='',flowIndex=0,flowMoving=false;", "let flowContext='',flowIndex=0,flowMoving=false,flowAuto=true;")
rep(" const finished=flowIndex===flowTasks.length;\n const task=flowTasks[flowIndex]?.[0];",
    " // a day finished elsewhere (or whose pictures arrive late) opens on its finish card until you choose a step yourself\n"
    " if(flowAuto&&dayLocked()&&flowIndex<flowTasks.length&&completion[flowIndex])flowIndex=flowTasks.length;\n"
    " const finished=flowIndex===flowTasks.length;\n const task=flowTasks[flowIndex]?.[0];")
rep(" flowIndex=index;\n showQuiz();", " flowIndex=index;flowAuto=false;\n showQuiz();")
# the tour mentions the new places
rep("“Güne başla” düğmesi seni adım adım götürür. Sevgilinin paylaştıkları “Seni bekleyenler”de çıkar.'",
    "“Güne başla” düğmesi seni adım adım götürür. Sevgilinin paylaştıkları “Seni bekleyenler”de çıkar; sabah ve akşam da tek dokunuşla günaydın, iyi geceler dersiniz.'")
rep("['♡','Birlikte','Haftanın çift görevi, birlikte geçen günler sayacı, ortak çizimler, ileri tarihte açılan zaman kapsülleri ve ortak planlar.'],",
    "['♡','Birlikte','Haftanın çift görevi, hayal kumbaranız, yıl hikâyeniz, birlikte geçen günler sayacı, ortak çizimler, zaman kapsülleri ve ortak planlar.'],")
rep("['💬','Mesajlar ve zil','Üstteki 💬 düğmesi mesajlarınızı açar: yazı, hazır mesaj, fotoğraf ve sesli mesaj. 🔔 zil, sevgilinden gelen bildirimlerin listesi.'],",
    "['💬','Mesajlar ve zil','Üstteki 💬 düğmesi mesajlarınızı açar: yazı, hazır mesaj, fotoğraf ve sesli mesaj. Bir mesaja dokunup tepki bırakabilirsin. 🔔 zil, sevgilinden gelen bildirimlerin listesi.'],")

js = r"""
// ==== güncelleme 19 ====
// ---- the conversation: emoji on a message, deleting your own, "yazıyor…", and a look every 3 s while it is open
const chatEmojis=['❤️','😂','😮','😢','👍','🔥'];
const chatShown=new Set();
let chatStamp='',typingSent=0,liveBusy=false;
const hintKey='ikimize-ait-tepki-ipucu';
const hintSeen=()=>{try{return !!localStorage.getItem(hintKey)}catch{return true}};
function closeChatMenu(){document.querySelector('#chatList .chat-menu')?.remove()}
function decorateBubble(item,bubble){
 const marks=[item.react?.theirs,item.react?.mine].filter(Boolean);
 if(marks.length){
  const badge=element('span',[...new Set(marks)].join(''),'bubble-react');
  badge.title=[item.react.theirs?'Sevgilin: '+item.react.theirs:'',item.react.mine?'Sen: '+item.react.mine:''].filter(Boolean).join(' · ');
  bubble.append(badge);bubble.classList.add('reacted');
 }
 bubble.tabIndex=0;
 bubble.addEventListener('click',event=>{if(event.target.closest('img,audio,a,button'))return;openChatMenu(item,bubble)});
 bubble.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();openChatMenu(item,bubble)}});
}
function openChatMenu(item,bubble){
 const had=bubble.nextElementSibling?.classList.contains('chat-menu');
 closeChatMenu();
 if(had)return;
 try{localStorage.setItem(hintKey,'1')}catch{}
 $('chatHint').hidden=true;
 const menu=element('div','','chat-menu '+(item.mine?'mine':'theirs'));
 menu.setAttribute('role','group');menu.setAttribute('aria-label','Mesaja tepki');
 for(const emoji of chatEmojis){
  const on=item.react?.mine===emoji;
  const button=element('button',emoji,'chat-emoji'+(on?' on':''));button.type='button';
  button.setAttribute('aria-label',emoji+(on?' tepkisini geri al':' tepkisi bırak'));
  button.onclick=()=>reactMessage(item,emoji);
  menu.append(button);
 }
 if(item.mine){
  const del=element('button','🗑 Sil','chat-delete');del.type='button';
  del.onclick=()=>{if(del.dataset.sure){deleteMessage(item);return}del.dataset.sure='1';del.textContent='Silinsin mi? Evet';del.classList.add('sure')};
  menu.append(del);
 }
 bubble.after(menu);
 const g=motion();if(g)g.fromTo(menu,{opacity:0,y:-6,scale:.96},{opacity:1,y:0,scale:1,duration:.25,ease:'power2.out',clearProps:'opacity,transform'});
}
async function reactMessage(item,emoji){
 closeChatMenu();
 const before=item.react?.mine||'';
 item.react={theirs:item.react?.theirs||'',mine:before===emoji?'':emoji};
 renderChat();
 try{
  const now=await rpc('ia_message_react',{p_id:item.id,p_emoji:emoji});
  item.react.mine=now||'';
  if(now&&!item.mine)notifyPartner('react:message:'+now+':'+today);
 }catch(e){item.react.mine=before;$('loveStatus').textContent=e.api?e.message:'Tepki gönderilemedi.'}
 renderChat();
}
async function deleteMessage(item){
 closeChatMenu();
 try{
  await rpc('ia_message_delete',{p_id:item.id});
  chat.items=chat.items.filter(x=>x.id!==item.id);mediaCache.delete(item.id);
  renderChat();
  $('loveStatus').textContent='Mesaj silindi.';
  setTimeout(()=>{if($('loveStatus').textContent==='Mesaj silindi.')$('loveStatus').textContent=''},2000);
  peekChat(true);
 }catch(e){$('loveStatus').textContent=e.api?e.message:'Silinemedi. Tekrar dene.'}
}
async function livePeek(){
 if(liveBusy||!chatOpen()||document.visibilityState!=='visible'||!cloudMode||!cloudStatus?.together)return;
 liveBusy=true;
 try{
  const data=await rpc('ia_messages_peek');
  const typing=!!data?.typing;
  if($('chatTyping').hidden===typing){$('chatTyping').hidden=!typing;if(typing){const box=$('chatList');if(box.scrollHeight-box.scrollTop-box.clientHeight<90)box.scrollTop=box.scrollHeight}}
  // an open emoji menu is not swept away by a reload; the next look picks the change up
  if(data?.stamp&&data.stamp!==chatStamp&&!document.querySelector('#chatList .chat-menu')){const first=!chatStamp;chatStamp=data.stamp;if(!first)await loadChat()}
 }catch{}
 finally{liveBusy=false}
}
setInterval(livePeek,3000);
$('loveText').addEventListener('input',()=>{
 if(!cloudMode||!cloudStatus?.together||!$('loveText').value.trim()||Date.now()-typingSent<4000)return;
 typingSent=Date.now();rpc('ia_typing').catch(()=>{});
});
document.addEventListener('click',event=>{if(!event.target.closest?.('.chat-menu,.bubble'))closeChatMenu()});

// ---- good morning / good night: one tap each; the days you both did it make a streak
let ritualState=null,ritualAt=0,ritualKey='',ritualBusy=false;
let ritualClock=()=>new Date();
const ymdLocal=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
function ritualNow(){
 const now=ritualClock(),h=now.getHours();
 return {kind:h>=4&&h<13?'morning':h>=19||h<4?'night':'',day:ymdLocal(h<4?new Date(now.getTime()-864e5):now)};
}
async function loadRitual(force=false){
 if(!cloudMode||!cloudStatus?.together||!ready){renderRitual();return}
 const {kind,day}=ritualNow();
 if(!kind||(!force&&ritualKey===day&&Date.now()-ritualAt<60000)){renderRitual();return}
 ritualAt=Date.now();
 try{ritualState=await rpc('ia_ritual_state',{p_day:day});ritualKey=day}catch{}
 renderRitual();
}
function renderRitual(){
 const card=$('ritualCard'),{kind,day}=ritualNow();
 const st=ritualKey===day&&kind?ritualState?.[kind]:null;
 card.hidden=!(cloudMode&&cloudStatus?.together&&ready&&st);
 if(card.hidden)return;
 const morning=kind==='morning';
 card.classList.toggle('night',!morning);card.classList.toggle('both',st.mine&&st.theirs);
 $('ritualIcon').textContent=morning?'☀️':'🌙';
 $('ritualTitle').textContent=morning?'Günaydın':'İyi geceler';
 $('ritualText').textContent=st.mine&&st.theirs?(morning?'İkiniz de günaydın dediniz. Güzel bir gün olsun ☀️':'İkiniz de iyi geceler dediniz. Tatlı rüyalar 🌙')
  :st.mine?(morning?'Günaydının gitti ♡ Onunki bekleniyor.':'İyi gecelerin gitti ♡ Onunki bekleniyor.')
  :st.theirs?(morning?'Sevgilin sana günaydın dedi ☀️ Sen de karşılık ver.':'Sevgilin sana iyi geceler dedi 🌙 Sen de karşılık ver.')
  :(morning?'Güne ona tek dokunuşla günaydın diyerek başla.':'Günü ona tek dokunuşla iyi geceler diyerek kapat.');
 $('ritualPeople').replaceChildren(element('span',(st.mine?'✓ ':'⏳ ')+'Sen',st.mine?'goal-chip on':'goal-chip'),element('span',(st.theirs?'✓ ':'⏳ ')+'Sevgilin',st.theirs?'goal-chip on':'goal-chip'));
 $('ritualGo').hidden=st.mine;
 $('ritualGo').textContent=morning?'☀️ Günaydın de':'🌙 İyi geceler de';
 $('ritualGo').disabled=ritualBusy;
 $('ritualStreak').textContent=st.streak>1?'🔥 '+st.streak+(morning?' gündür birlikte günaydın':' gecedir birlikte iyi geceler')
  :st.total?(morning?'Birlikte '+st.total+' sabah günaydın dediniz':'Birlikte '+st.total+' gece iyi geceler dediniz'):'';
}
$('ritualGo').onclick=async()=>{
 const {kind,day}=ritualNow();
 if(!kind||ritualBusy)return;
 ritualBusy=true;renderRitual();$('ritualStatus').textContent='';
 const box=$('ritualGo').getBoundingClientRect();
 try{
  ritualState=await rpc('ia_ritual',{p_kind:kind,p_day:day});ritualKey=day;ritualAt=Date.now();
  notifyPartner(kind);
  confetti(28,{x:box.left+box.width/2,y:box.top+box.height/2});
  if(ritualState?.[kind]?.theirs)cheer(kind==='morning'?'İkiniz de günaydın dediniz ☀️':'İkiniz de iyi geceler dediniz 🌙');
 }catch(e){$('ritualStatus').textContent=e.api?e.message:'Gönderilemedi. Tekrar dene.'}
 ritualBusy=false;renderRitual();
};
setInterval(()=>{if(document.visibilityState==='visible')loadRitual()},60000);
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'&&ready)loadRitual(true)});

// ---- the partner's mood, and one small kindness for it
const careIdeas={
 huzurlu:['Bu huzuru bozmadan akşam birlikte sakin bir çay içmeyi teklif et.','Ona en sevdiğin anınızı anlatan kısa bir not yaz.','Sessiz bir yürüyüş öner; konuşmadan yan yana yürümek de güzel.','Bulunduğun yerden ona huzurlu bir kare gönder.','Ona “Seninle her şey daha sakin” de; bunu duymak iyi gelir.','Birlikte dinleyeceğiniz yavaş bir şarkı seç ve gönder.'],
 mutlu:['Mutluluğunu paylaş: bugün onu neyin gülümsettiğini sor.','Bu güzel günü küçük bir tatlıyla kutlayın.','Ona bugünün en güzel anını sor, sen de kendininkini anlat.','Akşam için küçük bir sürpriz hazırla; en sevdiği atıştırmalık yeter.','Ona birlikte çekildiğiniz komik bir fotoğrafı gönder.','Ona “Seni böyle görmek beni de mutlu ediyor” de.'],
 enerjik:['Bu enerjiyi değerlendirin: akşam kısa bir yürüyüş ya da bisiklet turu öner.','Hafta sonu için küçük bir macera planı yapmayı teklif et.','Birlikte dans edeceğiniz hareketli bir şarkı gönder.','Ona bugün ne başarmak istediğini sor ve cesaret ver.','Haftanın çift görevini bugün birlikte bitirmeyi öner.','Akşam yeni bir tarif deneyin; mutfakta ona eşlik et.'],
 aşık:['Sen de hislerini söyle: ona neden aşık olduğunu bir cümleyle yaz.','Bu akşam için baş başa küçük bir randevu planla.','Ona ilk tanıştığınız günü hatırlatan bir mesaj gönder.','Bir zaman kapsülüne ona bir mektup bırak.','Birlikte dinlediğiniz ilk şarkıyı ona gönder.','Ona bir sarılma borcun olduğunu söyle ve borcunu öde 🤗'],
 özlemli:['Ona da özlediğini söyle; kısa bir sesli mesaj çok iyi gelir.','Kısa bir görüntülü görüşme öner; beş dakika bile yeter.','Bir sonraki buluşmanızı planlayın ve tarihini koyun.','Birlikte çekildiğiniz en sevdiğin fotoğrafı ona gönder.','Aynı saatte aynı şarkıyı dinlemeyi teklif et.','Ona bir sonraki buluşmada yapmak istediğin üç şeyi yaz.'],
 dalgın:['Aklında ne olduğunu nazikçe sor; sadece dinlemek yeter.','Ona “Her şey yolunda mı? Buradayım” diye yaz.','Kafasını dağıtacak kısa bir yürüyüş ya da mola öner.','Onu düşündüğünü göstermek için küçük bir not bırak.','Bugün ondan bir şey istemeden sadece ilgini göster.','Ona sakinleştirici bir şarkı gönder.'],
 yorgun:['Bugün işlerinden birini sen üstlen; yükünü biraz hafiflet.','Ona bir kahve ya da çay ısmarla, ya da hazırlayıp götür.','Akşam için hiçbir şey planlamayın: battaniye ve film yeter.','Erken uyumasını söyle ve tatlı bir iyi geceler mesajı gönder.','Ona kısa bir omuz masajı teklif et.','Yemeği bu akşam sen hazırla ya da sipariş et.'],
 stresli:['Ona başaracağına inandığını söyle; moral çok şey değiştirir.','Anlatmak isterse dinle; çözüm sunmak zorunda değilsin.','Birlikte beş dakikalık bir nefes molası verin.','Yapılacaklar listesinden bir şeyi senin halletmeni teklif et.','Akşam için onu rahatlatacak küçük bir plan yap.','Onu güldürecek bir anınızı hatırlat.'],
 üzgün:['Ona sarılma gönder ve yanında olduğunu söyle.','Ne olduğunu sormadan önce sadece “Buradayım” de.','Sevdiği bir tatlıyla gününü biraz tatlandır.','Onu güldürecek bir video ya da anı gönder.','Bu akşam onunla biraz daha fazla vakit geçir.','Ona onu ne kadar değerli bulduğunu yaz.'],
 hasta:['Geçmiş olsun de ve ihtiyacı olan bir şey var mı diye sor.','Ona çorba ya da bitki çayı götür ya da sipariş et.','Bugün ondan hiçbir şey bekleme; dinlenmesine izin ver.','Birlikte izleyebileceğiniz sakin bir film öner.','Suyunu içmesini tatlı bir notla hatırlat.','Kısa bir sesli mesajla moral ver; sesini duymak iyi gelir.']
};
const careSend={huzurlu:12,mutlu:11,enerjik:7,aşık:1,özlemli:2,dalgın:10,yorgun:13,stresli:17,üzgün:4,hasta:16};
let careShift=0,careLast={};
const partnerToday=()=>rows.find(row=>row.day===today&&!row.mine)||{};
function renderCare(other){
 careLast=other||{};
 const code=moodCode(other?.mood||''),ideas=careIdeas[code],card=$('careCard');
 card.hidden=!ideas||!ready;
 if(card.hidden)return;
 const mood=moodOf(code);
 $('careFace').innerHTML=mood?moodFace(mood):'';
 $('careMood').textContent='Sevgilin bugün '+moodName(code).toLocaleLowerCase('tr-TR');
 $('careIdea').textContent=ideas[((dayNumber(today)+careShift)%ideas.length+ideas.length)%ideas.length];
 const line=careSend[code],together=cloudMode&&cloudStatus?.together;
 $('careSend').hidden=!together||!line;
 if(line)$('careSend').textContent='💌 “'+loveLines[line-1]+'” gönder';
 $('careChat').hidden=!together;
}
$('careMore').onclick=()=>{careShift++;renderCare(careLast);const g=motion();if(g)g.fromTo('#careIdea',{opacity:0,y:6},{opacity:1,y:0,duration:.35,clearProps:'opacity,transform'})};
$('careSend').onclick=async()=>{
 const line=careSend[moodCode(careLast.mood||'')];
 if(!line)return;
 await sendLove('love:'+line,loveLines[line-1],$('careSend'));
 $('careStatus').textContent=$('loveStatus').textContent;
 setTimeout(()=>{$('careStatus').textContent=''},3000);
};
$('careChat').onclick=openChat;

// ---- the dream jar: one dream at a time; both of you drop something in until it is full
let jar=null,jarAt=0,jarBusy=false,jarEditing=false,jarSign='';
const jarUnits=['₺','€','$','£','Rp','adım','gün','puan'];
const jarIdeas=['Kapadokya’da balon turu','Birlikte yurt dışı tatili','Yeni bir fotoğraf makinesi','Motorla uzun bir yol gezisi','Evimize yeni bir kanepe','Bir konser bileti'];
function fmtAmount(value,unit){
 const text=(Number(value)||0).toLocaleString('tr-TR',{maximumFractionDigits:2});
 return unit==='₺'?text+' ₺':['€','$','£'].includes(unit)?unit+text:unit==='Rp'?'Rp '+text:text+' '+unit;
}
function parseAmount(text){
 let t=String(text||'').replace(/\s/g,'').replace(/[₺€$£]|rp/gi,'');
 if(t.includes(','))t=t.replace(/\./g,'').replace(',','.');
 else if(/^\d{1,3}(\.\d{3})+$/.test(t))t=t.replace(/\./g,'');
 const n=Number(t);
 return Number.isFinite(n)&&n>0&&n<=1e8?Math.round(n*100)/100:0;
}
async function loadJar(force=false){
 if(!cloudMode||!cloudStatus?.together||!ready){renderJar();return}
 if(!force&&Date.now()-jarAt<30000){renderJar();return}
 jarAt=Date.now();
 try{jar=await rpc('ia_jar')}catch{}
 renderJar();
}
function jarPicture(ratio){
 const fill=Math.max(0,Math.min(1,ratio)),top=26+(1-fill)*92;
 return '<svg viewBox="0 0 120 140" class="jar-svg" aria-hidden="true"><defs><clipPath id="jarInside"><path d="M30 26h60c4 0 6 4 6 8v8c10 8 14 18 14 30v42c0 12-8 20-20 20H30c-12 0-20-8-20-20V72c0-12 4-22 14-30v-8c0-4 2-8 6-8z"/></clipPath>'
  +'<linearGradient id="jarFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd36e"/><stop offset="1" stop-color="#f29e4c"/></linearGradient></defs>'
  +'<g clip-path="url(#jarInside)"><rect x="0" y="'+top.toFixed(1)+'" width="120" height="140" fill="url(#jarFill)"/>'
  +(fill>.04?'<circle cx="42" cy="'+(top+12).toFixed(1)+'" r="6" fill="#ffe7a3" opacity=".8"/><circle cx="74" cy="'+(top+20).toFixed(1)+'" r="5" fill="#ffe7a3" opacity=".7"/>':'')+'</g>'
  +'<path d="M30 26h60c4 0 6 4 6 8v8c10 8 14 18 14 30v42c0 12-8 20-20 20H30c-12 0-20-8-20-20V72c0-12 4-22 14-30v-8c0-4 2-8 6-8z" fill="#ffffff22" stroke="#c2558d" stroke-width="3"/>'
  +'<rect x="26" y="12" width="68" height="16" rx="6" fill="#e9a7c5" stroke="#c2558d" stroke-width="3"/><path d="M24 60q4-14 14-18" stroke="#fff" stroke-width="4" stroke-linecap="round" fill="none" opacity=".6"/></svg>';
}
function jarForm(active){
 const form=element('form','','jar-form');
 const isNew=!active||active.done;
 form.append(element('h3',isNew?'Birlikte neyin hayalini kuruyorsunuz?':'Hayalinizi düzenleyin'));
 if(isNew)form.append(element('p','Bir hedef koyun; ikiniz de ara ara kumbaraya bir şey atın. Dolunca birlikte kutlarsınız ♡','muted'));
 const title=element('input');title.type='text';title.maxLength=80;title.required=true;title.id='jarTitle';title.placeholder='Örn. Kapadokya’da balon turu';title.value=isNew?'':active.title;
 const label=element('label','Hayalimiz','jar-label');label.append(title);
 if(isNew){
  const chips=element('div','','jar-ideas');
  for(const idea of jarIdeas){const chip=element('button',idea,'love-chip');chip.type='button';chip.onclick=()=>{title.value=idea;title.focus()};chips.append(chip)}
  form.append(chips);
 }
 const target=element('input');target.type='text';target.inputMode='decimal';target.required=true;target.id='jarTarget';target.placeholder='Örn. 20.000';target.value=isNew?'':String(active.target).replace('.',',');
 const unit=element('select');unit.id='jarUnit';unit.setAttribute('aria-label','Birim');
 for(const u of jarUnits){const o=element('option',u);o.value=u;unit.append(o)}
 unit.value=isNew?'₺':active.unit;
 const row=element('label','Hedef','jar-label');const wrap=element('span','','jar-target');wrap.append(target,unit);row.append(wrap);
 const submit=element('button',isNew?'Hayali kur 🫙':'Kaydet','action');submit.disabled=jarBusy;
 const actions=element('div','','jar-actions');actions.append(submit);
 if(jarEditing){const cancel=element('button','Vazgeç','quiz-back');cancel.type='button';cancel.onclick=()=>{jarEditing=false;renderJar(true)};actions.append(cancel)}
 form.append(label,row,actions);
 form.onsubmit=async event=>{
  event.preventDefault();
  const amount=parseAmount(target.value),words=title.value.replace(/\s+/g,' ').trim();
  if(!words||!amount){$('jarStatus').textContent='Hayalin adını ve hedefini yaz (örn. 20.000).';return}
  jarBusy=true;submit.disabled=true;$('jarStatus').textContent='';
  try{
   jar=await rpc('ia_jar_set',{p_title:words,p_target:amount,p_unit:unit.value});jarAt=Date.now();
   jarEditing=false;
   if(isNew){notifyPartner('jarNew');confetti(40);$('jarStatus').textContent='Hayaliniz kumbarada ♡ Sevgiline haber verdik.'}
   else $('jarStatus').textContent='Kaydedildi.';
  }catch(e){$('jarStatus').textContent=e.api?e.message:'Kaydedilemedi. Tekrar dene.'}
  jarBusy=false;renderJar(true);
 };
 return form;
}
function renderJar(force=false){
 const card=$('jarCard');
 card.hidden=!(cloudMode&&cloudStatus?.together&&ready);
 if(card.hidden||!jar)return;
 const sign=JSON.stringify([jar,jarEditing,jarBusy]);
 if(!force&&sign===jarSign)return;
 jarSign=sign;
 const a=jar.active,body=[];
 card.classList.toggle('full',!!a?.done&&!jarEditing);
 if(!a||jarEditing)body.push(jarForm(a));
 else{
  const ratio=a.total/a.target,pct=Math.min(100,Math.floor(ratio*100));
  const top=element('div','','jar-top');
  const pic=element('div','','jar-pic');pic.innerHTML=jarPicture(ratio);
  const words=element('div','','jar-words');
  words.append(element('h3',a.done?'🎉 '+a.title:a.title),
   element('p',fmtAmount(a.total,a.unit)+' / '+fmtAmount(a.target,a.unit),'jar-amount'),
   element('p',a.done?'Kumbara doldu! Hayaliniz gerçek oluyor ♡':'%'+pct+' doldu · kalan '+fmtAmount(Math.max(0,a.target-a.total),a.unit),'jar-pct'));
  const people=element('div','','goal-people');
  people.append(element('span','Sen '+fmtAmount(a.mine,a.unit),'goal-chip'+(a.mine?' on':'')),element('span','Sevgilin '+fmtAmount(a.theirs,a.unit),'goal-chip'+(a.theirs?' on':'')));
  words.append(people);
  top.append(pic,words);body.push(top);
  if(a.done){
   const again=element('button','Yeni bir hayal kur 🫙','action');again.type='button';again.onclick=()=>{jarEditing=true;renderJar(true)};
   body.push(element('p','Hayalinizi gerçekleştirince yeni bir hayal kurabilirsiniz; bu hayal “Gerçekleşen hayaller” rafına geçer.','muted'),again);
  }else{
   const form=element('form','','jar-add');
   const amount=element('input');amount.type='text';amount.inputMode='decimal';amount.id='jarAmount';amount.placeholder='Miktar';amount.required=true;amount.setAttribute('aria-label','Kumbaraya atılacak miktar');
   const note=element('input');note.type='text';note.maxLength=80;note.id='jarNote';note.placeholder='Küçük bir not (isteğe bağlı)';note.setAttribute('aria-label','Not');
   const go=element('button','Kumbaraya at 🪙','action');go.disabled=jarBusy;
   form.append(amount,note,go);
   form.onsubmit=async event=>{
    event.preventDefault();
    const value=parseAmount(amount.value);
    if(!value){$('jarStatus').textContent='Bir miktar yaz (örn. 250).';return}
    jarBusy=true;go.disabled=true;$('jarStatus').textContent='';
    const box=go.getBoundingClientRect();
    try{
     jar=await rpc('ia_jar_add',{p_amount:value,p_note:note.value});jarAt=Date.now();
     if(jar.finished){confetti(140);cheer('Hayal kumbaranız doldu! 🎉');notifyPartner('jarDone')}
     else{confetti(22,{x:box.left+box.width/2,y:box.top});notifyPartner('jar');$('jarStatus').textContent=fmtAmount(value,a.unit)+' kumbarada ♡'}
    }catch(e){$('jarStatus').textContent=e.api?e.message:'Eklenemedi. Tekrar dene.'}
    jarBusy=false;renderJar(true);
   };
   body.push(form);
  }
  if(a.adds?.length){
   const list=element('ul','','jar-list');
   for(const add of a.adds){
    const li=element('li');
    li.append(element('span',(add.mine?'Sen':'Sevgilin')+' · '+fmtAmount(add.amount,a.unit)+(add.note?' · '+add.note:''),'jar-line'),element('small',ago(add.at)));
    if(add.mine&&!a.done){
     const undo=element('button','Geri al','link-button');undo.type='button';
     undo.onclick=async()=>{if(!undo.dataset.sure){undo.dataset.sure='1';undo.textContent='Emin misin?';return}
      jarBusy=true;try{jar=await rpc('ia_jar_remove',{p_id:add.id});jarAt=Date.now();$('jarStatus').textContent='Geri alındı.'}catch(e){$('jarStatus').textContent=e.api?e.message:'Geri alınamadı.'}jarBusy=false;renderJar(true)};
     li.append(undo);
    }
    list.append(li);
   }
   body.push(list);
  }
  if(!a.done){
   const more=element('details','','jar-more');more.append(element('summary','Hayali düzenle'));
   const edit=element('button','Adını ya da hedefini değiştir','quiz-back');edit.type='button';edit.onclick=()=>{jarEditing=true;renderJar(true)};
   const quit=element('button','Bu hayalden vazgeç','link-button');quit.type='button';
   quit.onclick=async()=>{if(!quit.dataset.sure){quit.dataset.sure='1';quit.textContent='Emin misin? Kumbara boşalır';return}
    jarBusy=true;try{jar=await rpc('ia_jar_close');jarAt=Date.now();$('jarStatus').textContent='Bu hayal kapandı. Yeni bir hayal kurabilirsiniz.'}catch(e){$('jarStatus').textContent=e.api?e.message:'Olmadı. Tekrar dene.'}jarBusy=false;renderJar(true)};
   more.append(edit,quit);body.push(more);
  }
 }
 if(jar.done?.length){
  const shelf=element('div','','jar-shelf');
  shelf.append(element('p','🏆 Gerçekleşen hayaller','jar-shelf-title'));
  for(const d of jar.done)shelf.append(element('p','✓ '+d.title+' · '+fmtAmount(d.target,d.unit)+' · '+new Date(d.at).toLocaleDateString('tr-TR',{day:'numeric',month:'long',year:'numeric'}),'jar-shelf-item'));
  body.push(shelf);
 }
 $('jarBody').replaceChildren(...body);
}

// ---- the finished day folds up into one line
var flowExpanded=false;
function finishLine(count){
 const theirs=cloudMode&&cloudStatus?.together?stepsOf(today,otherRole()):null;
 return '✓ '+count+' / 7 adım'+(theirs===null?'':pageDone(today,otherRole())?' · Sevgilin de tamamladı ♡':' · Sevgilin '+theirs+' / 7');
}
$('flowExpand').onclick=()=>{flowExpanded=!flowExpanded;renderFlow()};

// ---- backup: messages (with their photos and voices), the jar and the rituals live on the server
async function serverExtras(progress){
 const out={messages:[],rituals:[],jars:[]};let after=0;
 for(let guard=0;guard<5000;guard++){
  const page=await rpc('ia_backup_extra',{p_after:after});
  if(!after){out.rituals=page?.rituals||[];out.jars=page?.jars||[]}
  out.messages.push(...(page?.messages||[]));
  progress?.(out.messages.length);
  if(!page?.more||!page.last||page.last===after)break;
  after=page.last;
 }
 return out;
}
async function restoreServerExtras(server){
 const messages=Array.isArray(server.messages)?server.messages.filter(item=>item&&typeof item==='object'):[];
 let batch={rituals:Array.isArray(server.rituals)?server.rituals:[],jars:Array.isArray(server.jars)?server.jars:[],messages:[]},size=0,added=0;
 const flush=async()=>{if(!batch.messages.length&&!batch.rituals.length&&!batch.jars.length)return;added+=(await rpc('ia_backup_extra_restore',{p_data:batch}))?.added||0;batch={messages:[]};size=0};
 for(const item of messages){
  const bytes=JSON.stringify(item).length;
  if(batch.messages.length>=40||(size+bytes>6e6&&batch.messages.length))await flush();
  batch.messages.push(item);size+=bytes;
  $('backupStatus').textContent='Mesajlar geri yükleniyor…';
 }
 await flush();
 chat.loaded=false;chat.items=[];chatShown.clear();jarAt=0;ritualAt=0;
 return added;
}

// ---- the year, told as a short story
const yearSuffix=year=>{const d=year%10,t=Math.floor(year/10)%10;return d?["","'imiz","'miz","'ümüz","'ümüz","'imiz","'mız","'miz","'imiz","'umuz"][d]:["'imiz","'umuz","'miz","'umuz","'ımız","'miz","'ımız","'imiz","'imiz","'ımız"][t]};
const yearName=year=>year+yearSuffix(year);
const yearOf=()=>today.slice(5,7)==='01'?Number(today.slice(0,4))-1:Number(today.slice(0,4));
const yearSeason=()=>{const md=today.slice(5);return md>='12-20'||md<='01-15'};
const yearSeenKey=year=>'ikimize-ait-yil-'+year;
let yearSlides=[],yearIndex=0,yearInfo=null;
function renderYearEntry(){
 const year=yearOf(),has=rows.some(row=>row.day.startsWith(String(year)));
 let seen=false;try{seen=!!localStorage.getItem(yearSeenKey(year))}catch{}
 $('yearBanner').hidden=!(ready&&has&&yearSeason()&&!seen);
 $('yearBannerTitle').textContent=yearName(year)+' hazır ✨';
 $('yearCard').hidden=!(ready&&has);
 $('yearCardTitle').textContent=yearName(year);
 $('yearCardText').textContent=yearSeason()?'Bu yıl birlikte doldurduğunuz sayfaların kısa hikâyesi hazır. Birlikte izleyin ♡':'Bu yıl şimdiye kadar neler biriktirdiniz? Kısa bir hikâye olarak izleyin.';
}
async function yearData(year){
 const prefix=String(year),yr=rows.filter(row=>row.day.startsWith(prefix));
 const days=[...new Set(yr.map(row=>row.day))].sort();
 const pair=day=>[yr.find(row=>row.day===day&&row.mine),yr.find(row=>row.day===day&&!row.mine)];
 const both=days.filter(day=>pair(day).every(Boolean));
 const done=days.filter(day=>pageDone(day,'self')&&pageDone(day,'partner'));
 let best=0,run=0,prev='';
 for(const day of done){run=prev&&nextDay(prev)===day?run+1:1;best=Math.max(best,run);prev=day}
 const moodCount=mine=>{const c={};for(const row of yr)if(row.mine===mine&&row.mood){const m=moodOf(row.mood);if(m)c[m[0]]=(c[m[0]]||0)+1}return Object.entries(c).sort((a,b)=>b[1]-a[1]).slice(0,3)};
 const same=both.filter(day=>{const [a,b]=pair(day);return a.mood&&b.mood&&moodCode(a.mood)===moodCode(b.mood)}).length;
 const quizzes=quizDays().filter(q=>q.day.startsWith(prefix));
 let gm=0,gt=0;for(const q of quizzes)if(q.mine.length===4&&q.other.length===4){if(q.mine[3]===q.other[2])gm++;if(q.other[3]===q.mine[2])gt++}
 let server=null;
 if(cloudMode&&cloudStatus?.together){try{server=await rpc('ia_year',{p_year:year})}catch{}}
 const stats=sharedStats();
 return {year,days,both,done,best,same,server,first:days[0],
  moods:[moodCount(true),moodCount(false)],
  photos:albumPhotos().filter(item=>item.day.startsWith(prefix)),
  sketches:recordsOf('sketch').filter(item=>item.day.startsWith(prefix)).length,
  quizzes:quizzes.length,perfect:quizzes.filter(q=>q.matches===3).length,guess:[gm,gt],
  answers:yr.filter(row=>row.mine&&(row.answer||row.hasAnswer)).length+yr.filter(row=>!row.mine&&(row.answer||row.hasAnswer)).length,
  notes:yr.filter(row=>row.note||row.hasNote).length,songs:yr.filter(row=>row.song||row.hasSong).length,
  plans:recordsOf('plan').filter(item=>!isGoal(item)&&item.done&&(item.when||item.day).startsWith(prefix)).length,
  goals:[...new Set(recordsOf('plan').filter(isGoal).map(item=>item.day))].filter(monday=>monday.startsWith(prefix)&&goalDone(monday,'self')&&goalDone(monday,'partner')).length,
  capsules:recordsOf('capsule').filter(item=>item.day.startsWith(prefix)).length,
  badges:sharedItems.filter(item=>item[0]==='badge'&&typeof item[5]==='function').filter(item=>{try{const [have,need]=item[5](stats);return have>=need}catch{return false}}).length};
}
function moodRow(list,who){
 const row=element('div','','year-moods');
 row.append(element('span',who,'year-who'));
 if(!list.length)row.append(element('span','—','year-muted'));
 for(const [code,count] of list){const m=moodOf(code);const chip=element('span','','year-mood');chip.innerHTML=m?moodFace(m):'';chip.append(element('b',m?m[1]:code),element('small',count+' gün'));row.append(chip)}
 return row;
}
function buildYearSlides(d){
 const out=[],n=value=>Number(value)||0,s=d.server;
 out.push({emoji:'✨',kicker:'İkimize Ait',big:yearName(d.year),text:(d.first?'İlk sayfanız '+displayDay(d.first)+'. ':'')+'Birlikte doldurduğunuz sayfalardan küçük bir yıl hikâyesi.'});
 if(d.days.length)out.push({emoji:'📅',kicker:'Günlerimiz',big:(d.both.length||d.days.length)+' gün',
  text:d.both.length?'aynı sayfada buluştunuz.':'sayfanıza bir şeyler yazıldı.',
  lines:[d.done.length?d.done.length+' gün ikiniz de sayfayı baştan sona tamamladınız':'',d.best>1?'En uzun seriniz '+d.best+' gün 🔥':''].filter(Boolean)});
 if(d.moods[0].length||d.moods[1].length)out.push({emoji:'🌈',kicker:'Ruh hâllerimiz',big:'En çok böyle hissettiniz',text:d.same?d.same+' gün ikiniz de aynı şeyi hissettiniz ♡':'',moods:true});
 if(d.photos.length||d.sketches)out.push({emoji:'📸',kicker:'Karelerimiz',big:d.photos.length+' kare',text:(d.sketches?d.sketches+' çizim ve ':'')+'bir albüm dolusu anı.',photos:d.photos.slice(0,4)});
 if(d.answers||d.notes)out.push({emoji:'✍️',kicker:'Sözlerimiz',big:d.answers+' cevap',text:[d.notes?d.notes+' küçük not':'',d.songs?d.songs+' şarkı':''].filter(Boolean).join(', ')+(d.notes||d.songs?' bıraktınız.':'')});
 if(d.quizzes)out.push({emoji:'🎯',kicker:'Quizlerimiz',big:d.quizzes+' quiz',text:d.perfect?d.perfect+' kez üç soruda da aynı cevabı verdiniz.':'birlikte çözdünüz.',
  lines:[d.guess[0]||d.guess[1]?'Tahmin yarışı: Sen '+d.guess[0]+' – '+d.guess[1]+' Sevgilin'+(d.guess[0]>d.guess[1]?' · 👑 sen':d.guess[1]>d.guess[0]?' · 👑 sevgilin':' · berabere'):''].filter(Boolean)});
 if(s&&(n(s.mine)+n(s.theirs))){const media=[n(s.photos)?n(s.photos)+' fotoğraf':'',n(s.voices)?n(s.voices)+' sesli mesaj':'',n(s.reacts)?n(s.reacts)+' tepki':''].filter(Boolean).join(' · ');
  out.push({emoji:'💬',kicker:'Mesajlarımız',big:(n(s.mine)+n(s.theirs))+' mesaj',text:'Sen '+n(s.mine)+' · Sevgilin '+n(s.theirs),lines:media?[media]:[]})}
 if(s&&(n(s.mornings)||n(s.nights)))out.push({emoji:'🌙',kicker:'Günaydın ve iyi geceler',big:(n(s.mornings)+n(s.nights))+' kez',text:'birlikte günaydın ya da iyi geceler dediniz.',lines:['☀️ '+n(s.mornings)+' sabah · 🌙 '+n(s.nights)+' gece']});
 const together=[d.plans?d.plans+' ortak plan':'',d.goals?d.goals+' hafta çift görevi':'',s&&n(s.dreams)?n(s.dreams)+' gerçekleşen hayal':'',d.capsules?d.capsules+' zaman kapsülü':'',d.badges?d.badges+' rozet':''].filter(Boolean);
 if(together.length)out.push({emoji:'🏅',kicker:'Birlikte yaptıklarımız',big:together[0],text:together.slice(1).join(' · ')});
 out.push({emoji:'💞',kicker:'Yeni yıl',big:'Nice yıllara ♡',text:'Yeni yılda da her gün birlikte yazmaya devam. Bu hikâye ikimize ait.',final:true});
 return out;
}
function showYearSlide(){
 const slide=yearSlides[yearIndex];
 $('yearBars').replaceChildren(...yearSlides.map((_,i)=>element('i','',i<yearIndex?'done':i===yearIndex?'on':'')));
 $('yearEmoji').textContent=slide.emoji;$('yearKicker').textContent=slide.kicker;$('yearBig').textContent=slide.big;$('yearText').textContent=slide.text||'';
 const extra=[];
 for(const line of slide.lines||[])extra.push(element('p',line,'year-line'));
 if(slide.moods)extra.push(moodRow(yearInfo.moods[0],'Sen'),moodRow(yearInfo.moods[1],'Sevgilin'));
 if(slide.photos?.length){
  const grid=element('div','','year-photos');
  for(const photo of slide.photos){if(!photo.blob)continue;const img=element('img');img.alt='Albümden bir kare';img.src=URL.createObjectURL(photo.blob);img.onload=()=>URL.revokeObjectURL(img.src);grid.append(img)}
  if(grid.children.length)extra.push(grid);
 }
 $('yearExtra').replaceChildren(...extra);
 $('yearActions').hidden=!slide.final;
 $('yearHint').hidden=yearIndex>0;
 $('yearDialog').classList.toggle('final',!!slide.final);
 $('yearDialog').dataset.slide=String(yearIndex);
 const g=motion();
 if(g)g.fromTo('#yearSlide > *',{opacity:0,y:14},{opacity:1,y:0,duration:.5,stagger:.07,ease:'power3.out',clearProps:'opacity,transform'});
}
async function openYear(){
 const year=yearOf();
 try{localStorage.setItem(yearSeenKey(year),'1')}catch{}
 renderYearEntry();
 $('yearOpen').disabled=true;
 try{yearInfo=await yearData(year)}finally{$('yearOpen').disabled=false}
 yearSlides=buildYearSlides(yearInfo);yearIndex=0;
 if(!$('yearDialog').open)$('yearDialog').showModal();
 showYearSlide();
}
function yearStep(by){
 const next=yearIndex+by;
 if(next<0)return;
 if(next>=yearSlides.length){$('yearDialog').close();return}
 yearIndex=next;showYearSlide();
 if(yearSlides[yearIndex].final)confetti(90);
}
$('yearBanner').onclick=openYear;
$('yearOpen').onclick=openYear;
$('yearNext').onclick=()=>yearStep(1);
$('yearPrev').onclick=()=>yearStep(-1);
$('yearClose').onclick=()=>$('yearDialog').close();
$('yearAgain').onclick=()=>{yearIndex=0;showYearSlide()};
$('yearDialog').addEventListener('keydown',event=>{if(event.key==='ArrowRight'){event.preventDefault();yearStep(1)}if(event.key==='ArrowLeft'){event.preventDefault();yearStep(-1)}});
async function yearCardImage(d){
 const canvas=element('canvas');canvas.width=1080;canvas.height=1350;
 const ctx=canvas.getContext('2d');
 const bg=ctx.createLinearGradient(0,0,1080,1350);bg.addColorStop(0,'#5a2a52');bg.addColorStop(.55,'#9b4777');bg.addColorStop(1,'#f0a6b8');
 ctx.fillStyle=bg;ctx.fillRect(0,0,1080,1350);
 ctx.fillStyle='#ffffff14';for(let i=0;i<40;i++){ctx.beginPath();ctx.arc((i*263)%1080,(i*151)%1350,2+(i%4),0,Math.PI*2);ctx.fill()}
 ctx.textAlign='center';ctx.fillStyle='#ffe6f2';ctx.font='bold 26px system-ui';ctx.fillText('✦  İKİMİZE AİT  ✦',540,120);
 ctx.fillStyle='#fff';ctx.font='96px Georgia';ctx.fillText(yearName(d.year),540,240);
 const s=d.server||{},n=v=>Number(v)||0;
 const lines=[
  ['📅',(d.both.length||d.days.length)+' gün aynı sayfada'],
  d.done.length?['✅',d.done.length+' gün ikimiz de tamamladık']:null,
  d.best>1?['🔥','En uzun seri: '+d.best+' gün']:null,
  d.photos.length?['📸',d.photos.length+' kare'+(d.sketches?' · '+d.sketches+' çizim':'')]:null,
  d.quizzes?['🎯',d.quizzes+' quiz'+(d.perfect?' · '+d.perfect+' kez tam uyum':'')]:null,
  n(s.mine)+n(s.theirs)?['💬',(n(s.mine)+n(s.theirs))+' mesaj']:null,
  n(s.mornings)+n(s.nights)?['🌙',(n(s.mornings)+n(s.nights))+' günaydın ve iyi geceler']:null,
  d.plans||d.goals?['🏅',[d.plans?d.plans+' ortak plan':'',d.goals?d.goals+' çift görevi':''].filter(Boolean).join(' · ')]:null,
  n(s.dreams)?['🫙',n(s.dreams)+' gerçekleşen hayal']:null
 ].filter(Boolean).slice(0,8);
 let y=360;
 for(const [icon,text] of lines){
  ctx.fillStyle='#ffffff1f';ctx.beginPath();ctx.roundRect?ctx.roundRect(140,y-50,800,78,39):ctx.rect(140,y-50,800,78);ctx.fill();
  ctx.fillStyle='#fff';ctx.font='34px system-ui';ctx.textAlign='left';ctx.fillText(icon,175,y+2);
  ctx.font='32px system-ui';ctx.fillText(text,240,y+1,670);ctx.textAlign='center';
  y+=100;
 }
 const moodsLine=[d.moods[0][0],d.moods[1][0]].map(item=>item?moodOf(item[0])?.[1]:'').map((name,i)=>name?(i?'Sevgilin: ':'Sen: ')+name:'').filter(Boolean).join('   ·   ');
 if(moodsLine){ctx.fillStyle='#ffe6f2';ctx.font='28px system-ui';ctx.fillText('En sık ruh hâli — '+moodsLine,540,Math.min(y+20,1200),920)}
 ctx.fillStyle='#fff';ctx.font='italic 40px Georgia';ctx.fillText('Yeni yılda da ikimize ait ♡',540,1270);
 return await new Promise((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(Error('Kart oluşturulamadı.')),'image/png'));
}
$('yearSave').onclick=async()=>{
 if(!yearInfo)return;
 $('yearSave').disabled=true;
 try{const blob=await yearCardImage(yearInfo);$('yearDialog').close();offerImage(blob,'ikimize-ait-'+yearInfo.year+'.png',yearName(yearInfo.year))}
 catch{}
 finally{$('yearSave').disabled=false}
};
"""
# placed right after the r18 block (before anything at start-up can call it)
rep(" openTour();return true;\n}\n", " openTour();return true;\n}\n" + js)

css = """
.no-anim{animation:none!important}
.bubble{position:relative;cursor:pointer;-webkit-tap-highlight-color:transparent}.bubble:focus-visible{outline:2px solid var(--wine);outline-offset:2px}
.bubble.reacted{margin-bottom:12px}.bubble-react{position:absolute;bottom:-13px;padding:1px 6px;border-radius:999px;background:#fff;border:1px solid #f1d4e3;font-size:13px;line-height:20px;box-shadow:0 2px 6px #5a254b1f}
.bubble.mine .bubble-react{right:10px}.bubble.theirs .bubble-react{left:10px}
.chat-menu{display:flex;flex-wrap:wrap;align-items:center;gap:4px;max-width:92%;padding:5px 6px;border-radius:999px;background:#fff;border:1px solid #f1d4e3;box-shadow:0 6px 20px #5a254b26}
.chat-menu.mine{align-self:flex-end}.chat-menu.theirs{align-self:flex-start}
.chat-emoji{width:38px;height:38px;border:0;border-radius:50%;background:transparent;font-size:21px;cursor:pointer}.chat-emoji.on{background:#ffe0ec}
.chat-delete{min-height:34px;padding:0 12px;border:0;border-radius:999px;background:#f8eef3;color:#9a2b4c;font:650 13px system-ui,sans-serif;cursor:pointer}.chat-delete.sure{background:#d6456f;color:#fff}
.chat-typing{margin:2px 16px 0;font-size:12.5px;color:var(--sub);font-style:italic}.chat-typing[hidden],.chat-hint[hidden]{display:none}
.typing-dots{display:inline-flex;gap:3px;margin-left:5px;vertical-align:middle}.typing-dots i{width:5px;height:5px;border-radius:50%;background:var(--wine);animation:typing 1.2s infinite}.typing-dots i:nth-child(2){animation-delay:.2s}.typing-dots i:nth-child(3){animation-delay:.4s}
@keyframes typing{0%,60%,100%{opacity:.25;transform:none}30%{opacity:1;transform:translateY(-3px)}}
.chat-hint{margin:2px 16px 0;font-size:12px;color:var(--sub)}
.ritual-card{margin:12px 0 0;background:linear-gradient(135deg,#fff8e1,#fff0f6);border-color:#f3dcae}.ritual-card.night{background:linear-gradient(135deg,#ece8ff,#f8eefb);border-color:#d3c8f2}
.ritual-card.both{border-color:#a9dbb9}.ritual-top{display:flex;gap:12px;align-items:center}.ritual-icon{flex:none;width:48px;height:48px;display:grid;place-items:center;border-radius:50%;background:#fff;font-size:26px;box-shadow:0 2px 8px #c2558d22}
.ritual-card h3{margin:0;font:600 20px var(--serif)}.ritual-card .muted{margin:2px 0 0}.ritual-row{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin-top:10px}.ritual-row .goal-people{margin:0}
.ritual-row .action[hidden]{display:none}.ritual-streak{margin:8px 0 0;font-size:13.5px;font-weight:700;color:var(--wine)}.ritual-streak:empty,.care-card .creative-small:empty,.ritual-card .creative-small:empty{display:none}
.care-card{margin:12px 0 0;background:linear-gradient(135deg,#f1fbf4,#fff6ec);border-color:#cfe8d6}.care-top{display:flex;gap:12px;align-items:center}.care-face svg{width:52px;height:52px}
.care-card h3{margin:2px 0 0;font:600 19px var(--serif)}.care-idea{margin:10px 0;font-size:15.5px;line-height:1.45}.care-actions{display:flex;flex-wrap:wrap;gap:8px}.care-actions [hidden]{display:none}
.year-banner{display:flex;align-items:center;gap:12px;width:100%;margin:12px 0 0;padding:12px 14px;border-radius:18px;border:0;background:linear-gradient(120deg,#5a2a52,#b2507f 60%,#f0a6b8);color:#fff;text-align:left;font:inherit;cursor:pointer;box-shadow:0 8px 22px #5a2a5240}
.year-banner[hidden]{display:none}.year-banner-spark{font-size:26px}.year-banner-words{flex:1;display:flex;flex-direction:column}.year-banner-words strong{font:600 18px var(--serif)}.year-banner-words span{font-size:13px;opacity:.9}.year-banner .love-open-go{color:#fff}
.jar-card{margin:0 0 16px;background:linear-gradient(135deg,#fff8e6,#fff0f6);border-color:#f3dcae}.jar-card.full{background:linear-gradient(135deg,#eafaf0,#fff8e6);border-color:#a9dbb9}
.jar-top{display:flex;gap:14px;align-items:center}.jar-pic{flex:none;width:96px}.jar-svg{width:96px;height:112px;display:block}.jar-words{flex:1;min-width:0}.jar-words h3{margin:0;font:600 21px/1.25 var(--serif)}
.jar-amount{margin:4px 0 0;font-size:18px;font-weight:750;color:var(--ink)}.jar-pct{margin:2px 0 6px;font-size:13.5px;color:var(--sub)}.jar-words .goal-people{margin:6px 0 0}
.jar-add{display:grid;grid-template-columns:1fr;gap:8px;margin:14px 0 4px}@media(min-width:520px){.jar-add{grid-template-columns:8em 1fr auto}}
.jar-add input,.jar-form input,.jar-form select{width:100%;min-height:44px;padding:0 12px;border-radius:12px;border:1px solid var(--line);background:#fff;color:var(--ink);font:inherit;font-size:16px}
.jar-form h3{margin:0 0 6px;font:600 21px var(--serif)}.jar-label{display:block;margin:10px 0 0;font-size:13.5px;font-weight:650;color:var(--sub)}.jar-label input{margin-top:5px}
.jar-target{display:grid;grid-template-columns:1fr 6.5em;gap:8px;margin-top:5px}.jar-target input{margin:0}.jar-ideas{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 0}.jar-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.jar-list{list-style:none;margin:10px 0 0;padding:0}.jar-list li{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px;padding:7px 0;border-top:1px solid #f1e2ea;font-size:14px}.jar-line{flex:1}.jar-list small{color:var(--sub)}
.jar-more{margin-top:10px}.jar-more summary{cursor:pointer;font-size:13.5px;color:var(--sub)}.jar-more[open]{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.jar-more[open] summary{width:100%}
.jar-shelf{margin-top:14px;padding-top:10px;border-top:1px dashed #e7cbd9}.jar-shelf-title{margin:0 0 4px;font-weight:750}.jar-shelf-item{margin:2px 0;font-size:13.5px;color:var(--sub)}
.year-card{margin:0 0 16px;background:linear-gradient(135deg,#f6ecff,#fff0f6);border-color:#e0cdf3}.year-card h3{font:600 24px var(--serif);margin:0 0 4px}
.finish-summary{margin:4px 0 8px;font-weight:700;color:var(--wine)}.finish-summary:empty{display:none}
.day-complete .task-track,.day-complete .flow-nav,.day-complete .swipe-hint{display:none!important}.day-complete .flow-finish{padding-block:16px}.day-complete .flow-finish .step{display:none}
.year-story{width:min(480px,100vw);max-width:100vw;height:min(820px,100dvh);max-height:100dvh;margin:auto;padding:0;border:0;border-radius:28px;color:#fff;overflow:hidden;
 background:radial-gradient(circle at 20% 10%,#ffffff26,transparent 40%),linear-gradient(160deg,#3e1c3c,#8e3d6c 55%,#e98aa6)}
.year-story[open]{display:flex;flex-direction:column}.year-story::backdrop{background:#1d0b19d9}
@media(max-width:600px){.year-story{width:100vw;height:100dvh;border-radius:0}}
.year-bars{display:flex;gap:4px;padding:calc(14px + env(safe-area-inset-top)) 16px 0}.year-bars i{flex:1;height:3px;border-radius:2px;background:#ffffff40}.year-bars i.done,.year-bars i.on{background:#fff}
.year-close{position:absolute;top:calc(24px + env(safe-area-inset-top));right:12px;z-index:3;width:40px;height:40px;border:0;border-radius:50%;background:#ffffff26;color:#fff;font-size:18px;cursor:pointer}
.year-slide{flex:1;display:flex;flex-direction:column;justify-content:center;padding:24px 28px;text-align:center;position:relative;z-index:1;pointer-events:none}
.year-emoji{font-size:64px;line-height:1.1}.year-kicker{margin:10px 0 0;font-size:13px;letter-spacing:.14em;text-transform:uppercase;opacity:.85}
.year-big{margin:8px 0;font:600 clamp(34px,10vw,52px)/1.1 var(--serif);color:#fff}.year-text{margin:0;font-size:17px;line-height:1.45;opacity:.95}
.year-extra{margin-top:16px;display:flex;flex-direction:column;align-items:center;gap:8px}.year-line{margin:0;padding:8px 14px;border-radius:999px;background:#ffffff1f;font-size:15px}
.year-moods{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:6px;width:100%}.year-who{width:100%;font-weight:700;font-size:14px;opacity:.9}
.year-mood{display:inline-flex;flex-direction:column;align-items:center;min-width:76px;padding:6px 8px;border-radius:16px;background:#ffffff1f}.year-mood svg{width:40px;height:40px}.year-mood b{font-size:13px}.year-mood small{font-size:11.5px;opacity:.85}.year-muted{opacity:.7}
.year-photos{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;width:min(300px,80vw)}.year-photos img{width:100%;aspect-ratio:1;object-fit:cover;border-radius:14px;border:3px solid #fff}
.year-actions{position:relative;z-index:3;display:flex;flex-wrap:wrap;justify-content:center;gap:8px;padding:0 20px 18px}.year-actions[hidden]{display:none}.year-actions .quiz-back{background:#ffffff26;color:#fff;border-color:#ffffff55}
.year-nav{position:absolute;top:60px;bottom:0;z-index:2;width:50%;border:0;background:transparent;cursor:pointer}.year-nav.prev{left:0}.year-nav.next{right:0}.year-story.final .year-nav{bottom:90px}
.year-hint{position:relative;z-index:1;margin:0 0 calc(18px + env(safe-area-inset-bottom));text-align:center;font-size:13px;opacity:.8;pointer-events:none}.year-hint[hidden]{display:none}
:root[data-theme=dark] .bubble-react,:root[data-theme=dark] .chat-menu{background:#1d1620;border-color:#5a3a4c}:root[data-theme=dark] .chat-emoji.on{background:#3a2432}:root[data-theme=dark] .chat-delete{background:#3a2432;color:#ffb3c8}
:root[data-theme=dark] .ritual-card{background:linear-gradient(135deg,#2a2416,#2a1b26);border-color:#5a4a22}:root[data-theme=dark] .ritual-card.night{background:linear-gradient(135deg,#1e1b33,#2a1b26);border-color:#463d6b}:root[data-theme=dark] .ritual-icon{background:#1d1620}
:root[data-theme=dark] .care-card{background:linear-gradient(135deg,#17261d,#2a2216);border-color:#3f6a4f}
:root[data-theme=dark] .jar-card{background:linear-gradient(135deg,#2a2416,#2a1b26);border-color:#5a4a22}:root[data-theme=dark] .jar-card.full{background:linear-gradient(135deg,#17261d,#2a2416)}
:root[data-theme=dark] .jar-add input,:root[data-theme=dark] .jar-form input,:root[data-theme=dark] .jar-form select{background:#1d1620;border-color:#463440}:root[data-theme=dark] .jar-list li{border-color:#3a2b37}
:root[data-theme=dark] .year-card{background:linear-gradient(135deg,#241b33,#2a1b26);border-color:#4a3a6b}
"""
rep('</style>', css + '</style>')


# ---------------------------------------------------------------- layout fixes (23 Aralık akşamı)
SEND_ICON = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12l16-8-6 17-3-7z"/><path d="M11 14l9-10"/></svg>'
rep('<button type="submit" class="action" id="loveSend">Gönder ♡</button>',
    '<button type="submit" class="action" id="loveSend" aria-label="Gönder">' + SEND_ICON + '<span class="send-word">Gönder</span></button>')
rep("button.textContent=open<0?'Bugünün yanıtlarını gör':", "button.textContent=open<0?'Yanıtlarımızı gör':")
rep('placeholder="Kendi planınızı yazın: ör. Cumartesi sahilde kahvaltı"', 'placeholder="Kendi planınız: ör. sahilde kahvaltı"')
fix = """
/* chat: the ready messages start inside the margin, the writing row sits on one line, nothing touches the bottom edge */
.chat-sheet{padding-bottom:calc(10px + env(safe-area-inset-bottom))}.chat-sheet>*:last-child{margin-bottom:0}
.chat-sheet .love-chips{scroll-padding-inline:12px;padding:6px 12px 6px}.chat-sheet .love-chips::after{content:"";flex:0 0 4px}
.chat-sheet .love-own{gap:6px;margin:6px 12px 0}.love-own .action{margin:0}
.chat-sheet .love-own input{min-height:46px;border-radius:23px;padding:10px 16px}
.chat-sheet .chat-attach{width:46px;height:46px;font-size:19px}
.chat-sheet #loveSend{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-width:0;width:auto;min-height:46px;height:46px;padding:0 16px;border-radius:23px;font-size:15px}
@media(max-width:420px){.chat-sheet #loveSend{width:46px;padding:0}.chat-sheet #loveSend .send-word{display:none}}
.chat-sheet .love-status{margin:6px 16px 0}
.chat-pending,.chat-record{margin-left:12px;margin-right:12px}
.chat-top{gap:12px}.chat-top>div{min-width:0}.chat-top .love-wait{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.chat-sheet .chat{padding:12px 14px 16px}
/* the first screen: one rhythm between cards */
.year-banner{margin:0 0 22px}
.ritual-card,.care-card{margin:0 0 18px}
#loveCard+.ritual-card[hidden]+.care-card{margin-top:0}
/* Birlikte: the new cards keep the same gap as the rest */
.weekly-goal,.jar-card,.year-card{margin:0 0 18px}
.jar-words h3{overflow-wrap:anywhere}
.jar-ideas .love-chip{min-height:38px;padding:7px 12px;font-size:13.5px}
.goal-people{row-gap:6px}
.chat-menu{flex-wrap:nowrap;gap:2px;max-width:100%;border-radius:24px}.chat-emoji{width:36px;height:36px;font-size:20px;flex:none}
.chat-delete{flex:none;margin-left:2px;padding:0 10px}
@media(max-width:400px){.chat-hero-cta{font-size:14px}}
"""
rep('</style>', fix + '</style>')
open(dst, 'w', encoding='utf-8').write(s)
print('r19 ok', len(s))
