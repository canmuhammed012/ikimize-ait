"""Güncelleme 18 (23 Aralık 2026, r17'nin üstüne): mesajlar kendi penceresinde (üst çubukta 💬),
fotoğraf ve sesli mesaj, haftalık çift görevi, ruh hâli takvimi ve ayın özeti, "kim daha iyi tanıyor"
puan tablosu, ilk kullanım turu, görülen bildirimlerin "Seni bekleyenler"den kalkması.
usage: r18.py <r17 index.html> <out index.html> <hafta-gorevleri.txt>
"""
import sys, json

src, dst, goals_path = sys.argv[1:4]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:140])
    s = s.replace(old, new)


goals = [l.strip() for l in open(goals_path, encoding='utf-8') if l.strip()]
assert len(goals) >= 53 and len(set(goals)) == len(goals)

# ================================================================ page
CHAT_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 12.2c0 4-3.6 7.1-8 7.1-1.1 0-2.2-.2-3.2-.6L4 20l1.2-3.6C4.4 15.2 4 13.8 4 12.2 4 8.2 7.6 5 12 5s8 3.2 8 7.2z"/><path d="M8.6 12.3h.01M12 12.3h.01M15.4 12.3h.01"/></svg>'
rep('<button type="button" id="bell" class="bell" aria-label="Bildirimler"',
    '<button type="button" id="chatButton" class="bell chat-button" aria-label="Mesajlarımız" hidden>' + CHAT_ICON + '<span id="chatCount" class="top-count" hidden></span></button><button type="button" id="bell" class="bell" aria-label="Bildirimler"')

# the love card on the first screen becomes one tap that opens the conversation
start = s.index('<section class="love-card" id="loveCard"')
end = s.index('</section>', start) + len('</section>')
old_card = s[start:end]
inner = old_card[old_card.index('>') + 1:-len('</section>')]
assert 'id="chatList"' in inner and 'id="loveOwn"' in inner
inner = inner.replace('<div class="love-head"><strong id="loveTitle">Mesajlarımız 💌</strong><span class="love-wait" id="loveWait"></span></div>', '')
s = s[:start] + ('<section class="love-card love-preview" id="loveCard" aria-label="Mesajlarımız" hidden>'
                 '<button type="button" class="love-open" id="loveOpen"><span class="love-open-icon" aria-hidden="true">💬</span>'
                 '<span class="love-open-words"><strong>Mesajlarımız</strong><span id="lovePreview">Ona bir şey yaz, hemen gitsin ♡</span></span>'
                 '<span class="top-count love-open-count" id="lovePreviewCount" hidden></span><span class="love-open-go" aria-hidden="true">›</span></button></section>') + s[end:]
inner = inner.replace('<form class="love-own" id="loveOwn">',
    '<div class="chat-pending" id="chatPending" hidden></div>'
    '<div class="chat-record" id="chatRecord" hidden><span class="rec-dot" aria-hidden="true"></span><span id="recTime">0:00</span><span class="rec-word">Kaydediliyor…</span>'
    '<button type="button" class="quiz-back" id="recCancel">Vazgeç</button><button type="button" class="action" id="recSend">Gönder ♡</button></div>'
    '<form class="love-own" id="loveOwn"><label class="chat-attach" title="Fotoğraf gönder"><input type="file" id="chatPhoto" accept="image/*" hidden><span aria-hidden="true">📷</span><span class="sr">Fotoğraf gönder</span></label>'
    '<button type="button" class="chat-attach" id="chatVoice" aria-label="Sesli mesaj kaydet"><span aria-hidden="true">🎤</span></button>')
sheet = ('<dialog id="chatSheet" class="chat-sheet" aria-labelledby="chatTitle"><header class="chat-top"><div><strong id="chatTitle">Mesajlarımız 💌</strong>'
         '<span class="love-wait" id="loveWait"></span></div><button type="button" class="quiz-back" id="chatClose" aria-label="Mesajları kapat">✕</button></header>'
         + inner + '</dialog>')
rep('<div class="confetti" id="confetti" aria-hidden="true"></div>', sheet + '<div class="confetti" id="confetti" aria-hidden="true"></div>')

# the weekly goal, first thing in Birlikte
rep(' <section class="relationship" id="relationship" aria-label="Birlikte olduğunuz süre">',
    ' <section class="card weekly-goal" id="weeklyGoal" aria-labelledby="goalText"><div class="step">🎯 Haftanın çift görevi</div><h3 id="goalText"></h3>'
    '<p class="muted" id="goalWhen"></p><div class="goal-people" id="goalPeople"></div><div class="goal-actions"><button type="button" class="action" id="goalDone">✓ Ben yaptım</button>'
    '<span class="goal-count" id="goalCount"></span></div><p class="creative-small" id="goalStatus" role="status"></p></section>\n'
    ' <section class="relationship" id="relationship" aria-label="Birlikte olduğunuz süre">')

# who knows the other better
rep('<section class="card extras-card" id="monthOverview">',
    '<section class="card extras-card guess-board" id="guessBoard"><div class="step">🏆 Tahmin yarışı</div><h3>Kim daha iyi tanıyor?</h3>'
    '<p class="muted">Quizin son sorusunda birbirinizin cevabını tahmin ediyorsunuz. Tutan tahminler burada puan olur.</p><div id="guessBody"></div></section>'
    '<section class="card extras-card" id="monthOverview">')
rep('<h3>Ayın anı haritası</h3>', '<h3>Ayımızın özeti</h3>')
rep('<p class="muted">★ Yıldızlı anı · ▣ Fotoğraf · ♥ Ortak quiz</p><button class="action" id="downloadMonth" type="button">Ay kartını kaydet ⤓</button>',
    '<p class="muted">★ Yıldızlı anı · ▣ Fotoğraf · ♥ Ortak quiz · alttaki iki nokta o günkü ruh hâlleriniz (sen · sevgilin)</p><div class="mood-legend" id="moodLegend"></div><button class="action" id="downloadMonth" type="button">Ayımızın özet kartını kaydet ⤓</button>')

# first-time tour, and a way back to it from Profilim
rep('<div class="responses-head"><div class="kicker">♡ Hesabın</div><h2>Profilim</h2></div>',
    '<div class="responses-head"><div class="kicker">♡ Hesabın</div><h2>Profilim</h2></div>'
    '<section class="card extras-card help-card"><div class="step">? Yardım</div><h3>Uygulama nasıl kullanılır?</h3><p class="muted">Hangi şey nerede, bir dakikada gösterelim.</p>'
    '<button type="button" class="action" id="tourAgain">Kısa turu izle</button></section>')
rep('<div class="confetti" id="confetti" aria-hidden="true"></div>',
    '<dialog id="tourDialog" class="quiz-dialog tour-dialog" aria-labelledby="tourTitle"><div class="tour-emoji" id="tourEmoji" aria-hidden="true"></div>'
    '<h3 id="tourTitle"></h3><p class="muted" id="tourText"></p><div class="tour-dots" id="tourDots" aria-hidden="true"></div>'
    '<div class="tour-actions"><button type="button" class="quiz-back" id="tourSkip">Atla</button><button type="button" class="quiz-back" id="tourBack">Geri</button>'
    '<button type="button" class="action" id="tourNext">İleri →</button></div></dialog><div class="confetti" id="confetti" aria-hidden="true"></div>')

# ================================================================ script
js = r"""
// ==== güncelleme 18 ====
// ---- the conversation has its own sheet; the first screen and the top bar only open it
const chatOpen=()=>$('chatSheet').open;
let chatUnread=0,peekBusy=false,peekAt=0;
function renderChatBadges(){
 for(const [id,count] of [['chatCount',chatUnread],['lovePreviewCount',chatUnread]]){$(id).hidden=!count;$(id).textContent=count>9?'9+':String(count)}
 $('chatButton').setAttribute('aria-label',chatUnread?'Mesajlarımız, '+chatUnread+' yeni':'Mesajlarımız');
}
async function peekChat(force=false){
 if(peekBusy||!cloudMode||!cloudStatus?.together||(!force&&Date.now()-peekAt<15000))return;
 peekBusy=true;peekAt=Date.now();
 try{
  const data=await rpc('ia_messages_peek');
  chatUnread=chatOpen()?0:Number(data?.unread)||0;
  const last=data?.last;
  $('lovePreview').textContent=last?(last.mine?'Sen: ':'Sevgilin: ')+last.body:'Ona bir şey yaz, hemen gitsin ♡';
  renderChatBadges();
 }catch{}
 finally{peekBusy=false}
}
function openChat(){
 if(!cloudMode||!cloudStatus?.together)return;
 closeInbox();
 if(!chatOpen())$('chatSheet').showModal();
 chatUnread=0;renderChatBadges();
 renderLove();
 loadChat().then(()=>{const box=$('chatList');box.scrollTop=box.scrollHeight});
}
$('chatButton').onclick=openChat;
$('loveOpen').onclick=openChat;
$('chatClose').onclick=()=>$('chatSheet').close();
$('chatSheet').addEventListener('close',()=>{stopRecording(false);clearPending();peekChat(true)});
$('chatSheet').addEventListener('click',event=>{if(event.target===$('chatSheet'))$('chatSheet').close()});
// ---- photos and voice notes in the conversation
const mediaCache=new Map();
async function messageMedia(id){
 if(!mediaCache.has(id))mediaCache.set(id,rpc('ia_message_media',{p_id:id}).catch(e=>{mediaCache.delete(id);throw e}));
 return mediaCache.get(id);
}
function mediaBubble(item,bubble){
 const holder=element('div','',item.kind==='photo'?'bubble-photo':'bubble-voice');
 holder.append(element('span',item.kind==='photo'?'Fotoğraf yükleniyor…':'Ses yükleniyor…','bubble-loading'));
 bubble.prepend(holder);
 messageMedia(item.id).then(data=>{
  if(!data){holder.replaceChildren(element('span','Bu mesaj artık açılamıyor.','bubble-loading'));return}
  if(item.kind==='photo'){
   const img=element('img');img.src=data;img.alt='Gönderilen fotoğraf';img.loading='lazy';
   img.onclick=()=>{const view=element('button','','photo-zoom');view.type='button';view.setAttribute('aria-label','Fotoğrafı kapat');const big=element('img');big.src=data;big.alt='Gönderilen fotoğraf';view.append(big);view.onclick=()=>view.remove();$('chatSheet').append(view)};
   holder.replaceChildren(img);
  }else{
   const audio=element('audio');audio.controls=true;audio.preload='metadata';audio.src=data;
   holder.replaceChildren(audio);
  }
 }).catch(()=>holder.replaceChildren(element('span','Yüklenemedi · tekrar açmayı dene','bubble-loading')));
}
let pending=null;
function clearPending(){pending=null;$('chatPending').hidden=true;$('chatPending').replaceChildren()}
function showPending(dataUrl){
 pending={kind:'photo',media:dataUrl};
 const img=element('img');img.src=dataUrl;img.alt='Gönderilecek fotoğraf';
 const send=element('button','Fotoğrafı gönder ♡','action');send.type='button';
 const cancel=element('button','Vazgeç','quiz-back');cancel.type='button';
 cancel.onclick=clearPending;
 send.onclick=()=>sendMedia('photo',dataUrl,$('loveText').value,send);
 $('chatPending').replaceChildren(img,element('span','Yazdığın kelimeler fotoğrafın altına not olarak gider.','creative-small'),cancel,send);
 $('chatPending').hidden=false;
}
async function shrinkImage(file){
 const bitmap=await createImageBitmap(file);
 try{
  const scale=Math.min(1,1280/Math.max(bitmap.width,bitmap.height));
  const canvas=element('canvas');canvas.width=Math.round(bitmap.width*scale);canvas.height=Math.round(bitmap.height*scale);
  canvas.getContext('2d').drawImage(bitmap,0,0,canvas.width,canvas.height);
  for(const quality of [.82,.7,.55]){const url=canvas.toDataURL('image/jpeg',quality);if(url.length<1500000)return url}
  throw Error('big');
 }finally{bitmap.close?.()}
}
$('chatPhoto').onchange=async()=>{
 const file=$('chatPhoto').files[0];$('chatPhoto').value='';
 if(!file)return;
 $('loveStatus').textContent='Fotoğraf hazırlanıyor…';
 try{showPending(await shrinkImage(file));$('loveStatus').textContent=''}
 catch{$('loveStatus').textContent='Bu fotoğraf açılamadı. JPEG ya da PNG deneyebilirsin.'}
};
async function sendMedia(kind,media,caption,button){
 if(loveSending)return;
 loveSending=true;renderLove();if(button)button.disabled=true;
 $('loveStatus').textContent=kind==='photo'?'Fotoğraf gönderiliyor…':'Sesli mesaj gönderiliyor…';
 try{
  const id=await rpc('ia_message_put',{p_kind:kind,p_media:media,p_caption:(caption||'').replace(/\s+/g,' ').trim().slice(0,200)});
  mediaCache.set(id,Promise.resolve(media));
  callNotifier({action:'notify',kind:'love:media:'+id}).catch(()=>{});
  if(kind==='photo'){clearPending();$('loveText').value=''}
  $('loveStatus').textContent='Gönderildi ♡';
  setTimeout(()=>{if($('loveStatus').textContent==='Gönderildi ♡')$('loveStatus').textContent=''},2500);
  await loadChat();const box=$('chatList');box.scrollTop=box.scrollHeight;
 }catch(e){$('loveStatus').textContent=e.api||e.shown?e.message:'Gönderilemedi. İnternetini kontrol edip tekrar dene.';if(button)button.disabled=false}
 loveSending=false;renderLove();
}
let recorder=null,recChunks=[],recStart=0,recTimer=0,recSend=false;
function recMime(){for(const type of ['audio/mp4','audio/webm;codecs=opus','audio/webm','audio/ogg'])if(window.MediaRecorder?.isTypeSupported?.(type))return type;return ''}
$('chatVoice').onclick=async()=>{
 if(recorder)return;
 if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder){$('loveStatus').textContent='Bu tarayıcı ses kaydını desteklemiyor.';return}
 let stream;
 try{stream=await navigator.mediaDevices.getUserMedia({audio:true})}
 catch{$('loveStatus').textContent='Mikrofon izni verilmedi. Telefonun ayarlarından mikrofona izin verebilirsin.';return}
 const type=recMime();
 try{recorder=new MediaRecorder(stream,type?{mimeType:type,audioBitsPerSecond:48000}:undefined)}catch{recorder=new MediaRecorder(stream)}
 recChunks=[];recSend=false;
 recorder.ondataavailable=event=>{if(event.data?.size)recChunks.push(event.data)};
 recorder.onstop=()=>{
  stream.getTracks().forEach(track=>track.stop());
  clearInterval(recTimer);$('chatRecord').hidden=true;$('loveOwn').hidden=false;
  const send=recSend;recorder=null;
  if(!send||!recChunks.length)return;
  const blob=new Blob(recChunks,{type:(recChunks[0].type||type||'audio/webm')});
  const reader=new FileReader();
  reader.onload=()=>sendMedia('voice',String(reader.result),'',null);
  reader.readAsDataURL(blob);
 };
 recorder.start(500);recStart=Date.now();
 $('chatRecord').hidden=false;$('loveOwn').hidden=true;$('recTime').textContent='0:00';
 recTimer=setInterval(()=>{const sec=Math.floor((Date.now()-recStart)/1000);$('recTime').textContent=Math.floor(sec/60)+':'+String(sec%60).padStart(2,'0');if(sec>=60)stopRecording(true)},250);
};
function stopRecording(send){if(!recorder)return;recSend=send;try{recorder.stop()}catch{}}
$('recCancel').onclick=()=>stopRecording(false);
$('recSend').onclick=()=>stopRecording(true);
// ---- the weekly goal: the same one for both of you, a new one every Monday
const weeklyGoals=__GOALS__;
const goalWeek=day=>weekStart(day);
const goalFor=monday=>weeklyGoals[((Math.floor(dayNumber(monday)/7))%weeklyGoals.length+weeklyGoals.length)%weeklyGoals.length];
const goalId=(monday,person)=>'plan/'+monday+'/g-'+person;
const isGoal=item=>/\/g-(self|partner)$/.test(item.id||'');
const goalDone=(monday,person)=>!!media.get(goalId(monday,person))?.done;
const goalWeeksDone=()=>[...new Set(recordsOf('plan').filter(isGoal).map(item=>item.day))].filter(monday=>goalDone(monday,'self')&&goalDone(monday,'partner')).length;
let goalBusy=false;
function renderGoal(){
 const monday=goalWeek(today),text=goalFor(monday);
 $('goalText').textContent=text;
 const end=new Date(Date.parse(monday+'T12:00:00Z')+6*864e5).toISOString().slice(0,10);
 $('goalWhen').textContent=displayDay(monday)+' – '+displayDay(end)+' · pazartesi yeni görev gelir';
 const mine=goalDone(monday,role),theirs=goalDone(monday,otherRole());
 $('goalPeople').replaceChildren(element('span',(mine?'✓ ':'⏳ ')+'Sen',mine?'goal-chip on':'goal-chip'),...(cloudMode?[element('span',(theirs?'✓ ':'⏳ ')+'Sevgilin',theirs?'goal-chip on':'goal-chip')]:[]));
 $('goalDone').textContent=mine?'↺ Henüz yapmadım':'✓ Ben yaptım';
 $('goalDone').className=mine?'quiz-back':'action';
 $('goalDone').disabled=goalBusy||!mediaReady||mediaError;
 $('weeklyGoal').classList.toggle('both',mine&&(theirs||!cloudMode));
 const weeks=goalWeeksDone();
 $('goalCount').textContent=(mine&&theirs?'İkiniz de yaptınız! 🏅 ':'')+(weeks?weeks+' hafta birlikte tamamlandı':'');
}
$('goalDone').onclick=async()=>{
 const monday=goalWeek(today),id=goalId(monday,role),was=goalDone(monday,role);
 goalBusy=true;renderGoal();
 try{
  await changeExtras([{id,kind:'plan',day:monday,person:role,title:goalFor(monday),photoId:'',done:!was}]);
  if(!was){confetti(70);cheer(goalDone(monday,otherRole())?'Haftanın görevi ikiniz için de tamam! 🏅':'Süper! Sevgiline haber verdik 🎯');notifyPartner('goal')}
 }catch{$('goalStatus').textContent='Kaydedilemedi. Tekrar dene.'}
 goalBusy=false;renderGoal();
};
// ---- who guesses the other better: the quiz's last question
function guessScore(from){
 let mine=0,theirs=0,days=0;
 for(const q of quizDays()){
  if(q.day<from||q.mine.length!==4||q.other.length!==4)continue;
  days++;if(q.mine[3]===q.other[2])mine++;if(q.other[3]===q.mine[2])theirs++;
 }
 return {mine,theirs,days};
}
let guessSign='';
function renderGuessBoard(){
 const rowsOf=[['Bu hafta',guessScore(weekStart(today))],['Bu ay',guessScore(today.slice(0,7)+'-01')],['Tüm zamanlar',guessScore('0000')]];
 const sign=JSON.stringify(rowsOf);
 if(sign===guessSign)return;guessSign=sign;
 if(!rowsOf[2][1].days){$('guessBody').replaceChildren(element('p','İkiniz de aynı gün quizi çözünce skor başlar. İlk tahmini tutturan kim olacak? 👀','muted'));return}
 $('guessBody').replaceChildren(...rowsOf.map(([label,score])=>{
  const row=element('div','','guess-row');
  const lead=score.mine>score.theirs?'mine':score.theirs>score.mine?'theirs':'';
  row.append(element('span',label,'guess-label'),
   element('span',(lead==='mine'?'👑 ':'')+'Sen '+score.mine,'guess-side'+(lead==='mine'?' lead':'')),
   element('span','–','guess-vs'),
   element('span','Sevgilin '+score.theirs+(lead==='theirs'?' 👑':''),'guess-side'+(lead==='theirs'?' lead':'')));
  return row;
 }));
}
// ---- the moods of a month, and the month card says it too
const moodOf=code=>moods.find(([key])=>key===moodCode(code));
function moodDots(day){
 const box=element('span','','month-moods');
 if(!rows.some(item=>item.day===day&&item.mood))return box;
 for(const mine of [true,false]){
  const row=rows.find(item=>item.day===day&&item.mine===mine),mood=row?.mood&&moodOf(row.mood);
  const dot=element('i');if(mood){dot.style.background=mood[2];dot.title=(mine?'Sen: ':'Sevgilin: ')+mood[1];dot.className='has'}
  box.append(dot);
 }
 return box;
}
function topMood(month,mine){
 const count={};
 for(const row of rows)if(row.mine===mine&&row.day.startsWith(month)&&row.mood){const m=moodOf(row.mood);if(m)count[m[1]]=(count[m[1]]||0)+1}
 return Object.entries(count).sort((a,b)=>b[1]-a[1])[0]?.[0]||'';
}
function monthExtras(month){
 const out=[];
 const mine=topMood(month,true),theirs=topMood(month,false);
 if(mine||theirs)out.push('En sık ruh hâli: sen '+(mine||'—')+' · sevgilin '+(theirs||'—'));
 const both=[...new Set(rows.filter(row=>row.day.startsWith(month)).map(row=>row.day))].filter(day=>pageDone(day,'self')&&pageDone(day,'partner')).length;
 if(both)out.push(both+' gün ikiniz de sayfayı tamamladınız');
 const plans=recordsOf('plan').filter(item=>!isGoal(item)&&item.done&&(item.when||item.day).startsWith(month)).length;
 if(plans)out.push(plans+' ortak plan yapıldı');
 const g=guessScore(month+'-01');
 if(g.days)out.push('Tahmin skoru: sen '+g.mine+' – '+g.theirs+' sevgilin');
 return out;
}
// ---- “Seni bekleyenler” shows only what is new to you; today's note stays
let seenBefore=null;
const refreshSeenBefore=()=>{seenBefore=seenWaiting()};
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='hidden')refreshSeenBefore()});
// ---- first visit: a short tour of where things are
const tourKey='ikimize-ait-tur';
const tourSteps=[
 ['👋','Hoş geldin!','İkimize Ait, ikinizin her gün birkaç dakikalık küçük bir sayfa doldurduğu ortak günlük. Nerede ne var, hızlıca gösterelim.'],
 ['📅','Bugün','Her gün 7 küçük adım: ruh hâli, soru, quiz, not, fotoğraf, çizim ve şarkı. “Güne başla” düğmesi seni adım adım götürür. Sevgilinin paylaştıkları “Seni bekleyenler”de çıkar.'],
 ['💬','Mesajlar ve zil','Üstteki 💬 düğmesi mesajlarınızı açar: yazı, hazır mesaj, fotoğraf ve sesli mesaj. 🔔 zil, sevgilinden gelen bildirimlerin listesi.'],
 ['🗨️','Yanıtlar','İkinizin aynı gün yazdıkları yan yana. Bir tarih seç; cevaplar, notlar, kareler, çizimler ve quiz sonucu orada.'],
 ['⭐','Anılar','Seriniz, rozetler, yıldızladığınız anlar, kolaj albümünüz, “Kim daha iyi tanıyor?” skoru ve ayın özeti.'],
 ['♡','Birlikte','Haftanın çift görevi, birlikte geçen günler sayacı, ortak çizimler, ileri tarihte açılan zaman kapsülleri ve ortak planlar.'],
 ['👤','Profilim','Adın, doğum günün, bildirim ayarları ve yedek. Bu turu buradan yeniden izleyebilirsin. Keyifli günler ♡']
];
let tourIndex=0;
function showTour(){
 const [emoji,title,text]=tourSteps[tourIndex];
 $('tourEmoji').textContent=emoji;$('tourTitle').textContent=title;$('tourText').textContent=text;
 $('tourDots').replaceChildren(...tourSteps.map((_,i)=>element('i','',i===tourIndex?'on':'')));
 $('tourBack').hidden=!tourIndex;
 $('tourNext').textContent=tourIndex===tourSteps.length-1?'Başlayalım ♡':'İleri →';
 const g=motion();if(g)g.fromTo('#tourDialog .tour-emoji',{scale:.4,rotation:-15},{scale:1,rotation:0,duration:.6,ease:'back.out(2)'});
}
function openTour(){tourIndex=0;if(!$('tourDialog').open)$('tourDialog').showModal();showTour()}
function endTour(){try{localStorage.setItem(tourKey,'1')}catch{}$('tourDialog').close()}
$('tourNext').onclick=()=>{if(tourIndex>=tourSteps.length-1){endTour();return}tourIndex++;showTour()};
$('tourBack').onclick=()=>{tourIndex=Math.max(0,tourIndex-1);showTour()};
$('tourSkip').onclick=endTour;
$('tourDialog').addEventListener('cancel',()=>{try{localStorage.setItem(tourKey,'1')}catch{}});
$('tourAgain').onclick=openTour;
function maybeTour(){
 let seen='';try{seen=localStorage.getItem(tourKey)||''}catch{}
 if(seen||navigator.webdriver)return false;
 openTour();return true;
}
"""
js = js.replace('__GOALS__', json.dumps(goals, ensure_ascii=False))
rep("$('doneNudge').onclick=()=>sendNudge($('doneNudge'));", "$('doneNudge').onclick=()=>sendNudge($('doneNudge'));" + js)

# renderLove: no history load on the first screen any more, just a peek; the top button follows the card
rep(" if(!chat.loaded&&!chat.busy)loadChat();", " $('chatButton').hidden=false;\n if(!chatOpen())peekChat();")
rep(" card.hidden=!(cloudMode&&cloudStatus?.together&&ready);\n if(card.hidden)return;",
    " card.hidden=!(cloudMode&&cloudStatus?.together&&ready);\n if(card.hidden){$('chatButton').hidden=true;return}")
rep("setInterval(()=>{if(document.visibilityState==='visible'&&ready&&!$('loveCard').hidden)loadChat()},20000);",
    "setInterval(()=>{if(document.visibilityState!=='visible'||!ready||$('loveCard').hidden)return;if(chatOpen())loadChat();else peekChat()},20000);")
rep("document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'&&ready&&chat.loaded&&!$('loveCard').hidden)loadChat()});",
    "document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'&&ready&&!$('loveCard').hidden){if(chatOpen())loadChat();else peekChat(true)}});")
rep("if(event.data?.fresh&&ready&&cloudStatus?.member){chime();if(chat.loaded)loadChat();",
    "if(event.data?.fresh&&ready&&cloudStatus?.member){chime();if(chatOpen())loadChat();else peekChat(true);")
rep("  if(data.why!=='already-today'){loadChat();setTimeout(",
    "  if(data.why!=='already-today'){if(chatOpen())loadChat();else peekChat(true);setTimeout(")
rep(" button.onclick=()=>{sendLove('love:'+care[0],loveLines[care[0]-1],button);$('loveCard').scrollIntoView({behavior:'smooth',block:'center'})};",
    " button.onclick=()=>{sendLove('love:'+care[0],loveLines[care[0]-1],button);openChat()};")
# media bubbles
rep("  bubble.append(element('span',item.body,'bubble-text'));",
    "  if(item.kind==='photo'||item.kind==='voice'){bubble.classList.add('media');if(!/^(📷 Fotoğraf|🎤 Sesli mesaj)$/.test(item.body))bubble.append(element('span',item.body,'bubble-text'))}\n  else bubble.append(element('span',item.body,'bubble-text'));\n  if(item.kind==='photo'||item.kind==='voice')mediaBubble(item,bubble);")
# a love note in the bell opens the conversation
rep("function goTo(kind){\n const [tabId,target]=inboxRoutes[kind]||['todayTab'];\n closeInbox();",
    "function goTo(kind){\n if(kind==='love'&&cloudStatus?.together){openChat();return}\n const [tabId,target]=inboxRoutes[kind]||['todayTab'];\n closeInbox();")
rep("love:['todayTab','loveCard'],", "love:['todayTab','loveCard'],goal:['togetherTab','weeklyGoal'],")
# inbox lines for photos and voice notes
rep("words.append(item.kind==='love'?'💌 Sevgilinden: '+item.body:item.body,element('small',ago(item.at)));",
    "words.append(item.kind==='love'?(/^(📷|🎤) Sana/.test(item.body)?'💌 Sevgilin: '+item.body.replace(/^(📷|🎤) Sana /,m=>m.slice(0,3)):'💌 Sevgilinden: '+item.body):item.body,element('small',ago(item.at)));")

# plans: the weekly goal is stored beside them, but is not a plan
rep(" const plans=recordsOf('plan').sort(", " const plans=recordsOf('plan').filter(item=>!isGoal(item)).sort(")
rep("plans:recordsOf('plan').length,", "plans:recordsOf('plan').filter(item=>!isGoal(item)).length,goals:goalWeeksDone(),")
rep(" if(kind==='plan'&&new RegExp('^plan/'+day+'/([0-2]|m[a-z0-9]{1,16})$').test(id)",
    " if(kind==='plan'&&isPerson(person)&&id===goalId(day,person)&&isText(record.title,300))return {...base,person,title:record.title,photoId:'',done:record.done===true};\n if(kind==='plan'&&new RegExp('^plan/'+day+'/([0-2]|m[a-z0-9]{1,16})$').test(id)")
rep("const sharedItems=[\n",
    "const sharedItems=[\n ['badge','gorev-1','🎯','İlk görev','Haftanın çift görevini ikiniz de yaptınız',x=>[x.goals,1]],\n ['badge','gorev-4','🏹','Görev avcıları','4 hafta çift görevi tamam',x=>[x.goals,4]],\n ['badge','gorev-12','🏆','Takım ruhu','12 hafta çift görevi tamam',x=>[x.goals,12]],\n")

# waiting list: what you have already seen goes away (today's note stays); the weekly goal says hello once
rep(" const capsule=!$('capsuleAlert').hidden;\n const count=items.length+(capsule?1:0);",
    """ {
  const monday=goalWeek(today);
  if(!goalDone(monday,role)){
   const theirs=cloudMode&&goalDone(monday,otherRole());
   sign.push('goal'+monday+theirs);
   items.push(waitingItem('🎯',theirs?'Sevgilin haftanın görevini yaptı':'Bu haftanın çift görevi',goalFor(monday),waitingButton('Gör',()=>{tab(tabs.indexOf($('togetherTab')));focusSection($('weeklyGoal'))})));
  }
 }
 const keepNote=items.find(node=>node.querySelector('strong')?.textContent==='Sevgilinin bugünkü notu');
 if(!seenBefore)seenBefore=seenWaiting();
 for(let i=items.length-1;i>=0;i--)if(items[i]!==keepNote&&seenBefore.has(waitingKey(items[i])))items.splice(i,1);
 sign.push('shown:'+items.map(waitingKey).join(','));
 const capsule=!$('capsuleAlert').hidden;
 const count=items.length+(capsule?1:0);""")
# coming back to Bugün from another tab counts as a new look
rep(" if(was!==i){scrollTo(0,tabScroll[i]||0);placePill(true);enterPane($(tabs[i].getAttribute('aria-controls')))}",
    " if(was!==i&&tabs[i].id==='todayTab'){refreshSeenBefore();renderWaiting()}\n if(was!==i){scrollTo(0,tabScroll[i]||0);placePill(true);enterPane($(tabs[i].getAttribute('aria-controls')))}")
# a waiting item you act on is seen at once
rep("function waitingButton(label,run){const button=element('button',label,'action waiting-go');button.type='button';button.onclick=()=>run(button);return button}",
    "function waitingButton(label,run){const button=element('button',label,'action waiting-go');button.type='button';button.onclick=()=>{const item=button.closest('.waiting-item');if(item){const seen=seenWaiting();seen.add(waitingKey(item));try{localStorage.setItem(seenWaitKey,JSON.stringify([...seen].slice(-200)))}catch{}}run(button)};return button}")
# the weekly goal, the guess board and the moods are drawn with the rest
rep(" renderFrequency();\n renderWeek();", " renderFrequency();\n renderWeek();\n renderGoal();\n renderGuessBoard();")
rep(" $('monthStats').replaceChildren(...monthStats(data).map(value=>element('span',value)));",
    " $('monthStats').replaceChildren(...monthStats(data).map(value=>element('span',value)),...monthExtras($('memoryMonth').value).map(value=>element('span',value,'month-extra')));\n"
    " $('moodLegend').replaceChildren(...moods.map(([,label,color])=>{const chip=element('span',label,'mood-key');chip.style.setProperty('--mood',color);return chip}));")
rep("  button.append(element('span',marks,'month-mark'));\n  button.disabled=!marks;",
    "  button.append(element('span',marks,'month-mark'),moodDots(day.day));\n  button.disabled=!marks&&!rows.some(row=>row.day===day.day);")
rep(" ctx.font='24px Georgia';ctx.fillText('Ayın anı haritası',460,184);",
    " ctx.font='24px Georgia';ctx.fillText('Ayımızın özeti',460,184);")
rep("  ctx.fillStyle='#91466f';ctx.fillText(marks,x,y+38);\n }",
    "  ctx.fillStyle='#91466f';ctx.fillText(marks,x,y+36);\n  for(const [k,mine] of [[0,true],[1,false]]){const row=rows.find(item=>item.day===day.day&&item.mine===mine),mood=row?.mood&&moodOf(row.mood);if(mood){ctx.fillStyle=mood[2];ctx.beginPath();ctx.arc(x-8+16*k,y+43,5,0,Math.PI*2);ctx.fill();ctx.strokeStyle='#c9a0bb';ctx.lineWidth=1;ctx.stroke()}}\n }\n { const extra=monthExtras(month);if(extra.length){ctx.fillStyle='#6b425b';ctx.font='17px system-ui';ctx.fillText(extra.join('  ·  '),460,248,820)} }")
rep("$('downloadMonth').onclick=async()=>{", "$('downloadMonth').onclick=async()=>{\n if(!rows.length&&!recordsOf('photo').length){$('monthStatus').textContent='Önce birkaç gün doldurun; kart onlarla dolsun ♡';return}")
# “Sürpriz açıldı!” came back every time the app was opened; once a day is enough
rep("let surpriseOpened='';", "const surpriseKey='ikimize-ait-surpriz';\nlet surpriseOpened=(()=>{try{return localStorage.getItem(surpriseKey)||''}catch{return ''}})();")
rep(" surpriseOpened=today;\n if(waiting)", " surpriseOpened=today;try{localStorage.setItem(surpriseKey,today)}catch{}\n if(waiting)")
# the tour comes before the day's welcome, once
rep(" let seen='';try{seen=localStorage.getItem(welcomeKey)||''}catch{}\n if(seen===today)return;",
    " if(maybeTour())return;\n let seen='';try{seen=localStorage.getItem(welcomeKey)||''}catch{}\n if(seen===today)return;")

css = """
.chat-button[hidden]{display:none}.top-count{position:absolute;top:5px;right:4px;min-width:18px;height:18px;padding:0 5px;border-radius:9px;background:#d6456f;color:#fff;font:700 11px/18px system-ui,sans-serif;text-align:center;box-shadow:0 0 0 2px #fff6fa}.top-count[hidden]{display:none}
.love-preview{padding:0;background:none;border:0}.love-open{display:flex;align-items:center;gap:12px;width:100%;min-height:64px;padding:12px 14px;border-radius:18px;border:1px solid #f3c6da;background:linear-gradient(135deg,#fff0f6,#fff8ee);color:var(--ink);text-align:left;font:inherit;cursor:pointer;position:relative}
.love-open-icon{flex:none;width:42px;height:42px;display:grid;place-items:center;border-radius:50%;background:#fff;font-size:21px;box-shadow:0 2px 8px #c2558d22}
.love-open-words{flex:1;min-width:0;display:flex;flex-direction:column;gap:1px}.love-open-words strong{font-size:15px}.love-open-words span{color:var(--sub);font-size:13.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.love-open .love-open-count{position:static;box-shadow:none}.love-open-go{flex:none;font-size:26px;color:var(--wine);line-height:1}
.chat-sheet{width:min(560px,100vw);max-width:100vw;height:min(760px,100dvh);max-height:100dvh;margin:auto;padding:0;border:0;border-radius:24px;background:var(--paper);color:var(--ink);display:none;flex-direction:column;overflow:hidden;box-shadow:0 24px 80px #40163255}
.chat-sheet[open]{display:flex}.chat-sheet::backdrop{background:#32142b8c;backdrop-filter:blur(3px);-webkit-backdrop-filter:blur(3px)}
@media(max-width:600px){.chat-sheet{width:100vw;height:100dvh;border-radius:0}}
.chat-top{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:calc(12px + env(safe-area-inset-top)) 16px 10px;border-bottom:1px solid var(--line);background:linear-gradient(135deg,#fff0f6,#fff8ee)}
.chat-top strong{display:block;font:600 19px var(--serif)}.chat-top .love-wait{display:block;font-size:12px}
.chat-sheet .chat{flex:1;max-height:none;min-height:0;margin:0;padding:12px 14px}
.chat-sheet .chat-more{margin:8px auto 0}
.chat-sheet .love-chips{padding:6px 12px 4px;margin:0}
.chat-sheet .love-own{margin:6px 12px 0;align-items:center}
.chat-sheet .love-status{margin:4px 14px 0}
.chat-sheet>*:last-child{margin-bottom:calc(10px + env(safe-area-inset-bottom))}
.chat-attach{flex:none;width:44px;height:44px;display:grid;place-items:center;border-radius:50%;border:1px solid #efb8d0;background:#fff;font-size:20px;cursor:pointer}
.chat-pending{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:6px 12px 0;padding:8px;border-radius:14px;background:#fff;border:1px solid #f1d4e3}.chat-pending[hidden]{display:none}
.chat-pending img{width:72px;height:72px;object-fit:cover;border-radius:10px}.chat-pending .creative-small{flex:1 1 140px;margin:0}
.chat-record{display:flex;align-items:center;gap:8px;margin:6px 12px 0;padding:8px 10px;border-radius:14px;background:#fff;border:1px solid #f1d4e3;font-weight:650}.chat-record[hidden]{display:none}
.rec-dot{width:12px;height:12px;border-radius:50%;background:#e23b5a;animation:rec 1s infinite}.rec-word{flex:1;color:var(--sub);font-weight:500}
@keyframes rec{50%{opacity:.25}}
.photo-zoom{position:fixed;inset:0;z-index:9;display:grid;place-items:center;padding:12px;border:0;background:#000000e0;cursor:zoom-out}.photo-zoom img{max-width:100%;max-height:100%;border-radius:12px}.bubble.media{padding:5px 5px 6px}.bubble-photo img{display:block;max-width:min(240px,60vw);max-height:300px;border-radius:14px;cursor:zoom-in}.bubble-voice audio{display:block;width:min(240px,62vw);height:40px}
.bubble.media .bubble-text{padding:4px 7px 0}.bubble.media .bubble-time{padding:0 7px}.bubble-loading{display:block;padding:10px 12px;font-size:13px;opacity:.8}
.weekly-goal{margin:0 0 16px;background:linear-gradient(135deg,#fff6e8,#ffeef6);border-color:#f2d3b8}.weekly-goal h3{font:600 22px/1.3 var(--serif);color:var(--ink)}
.weekly-goal.both{background:linear-gradient(135deg,#eafaf0,#fff6e8);border-color:#b9e2c6}
.goal-people{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}.goal-chip{padding:5px 12px;border-radius:999px;background:#fff;border:1px solid #ecd3e1;font-size:13.5px;font-weight:650;color:var(--sub)}.goal-chip.on{background:#e4f5ea;border-color:#9fd3b0;color:#2f6b45}
.goal-actions{display:flex;flex-wrap:wrap;align-items:center;gap:10px}.goal-count{font-size:13.5px;font-weight:700;color:var(--wine)}
.guess-row{display:grid;grid-template-columns:7.5em 1fr auto 1fr;align-items:center;gap:6px;padding:9px 0;border-top:1px solid #f1e2ea;font-size:14.5px}.guess-row:first-child{border-top:0}
.guess-label{color:var(--sub);font-size:13px;font-weight:650}.guess-side{font-weight:650}.guess-side:last-child{text-align:right}.guess-side.lead{color:var(--wine)}.guess-vs{color:var(--sub)}
.month-moods{display:flex;justify-content:center;gap:3px;margin-top:2px}.month-moods i{display:block;width:7px;height:7px;border-radius:50%;background:transparent;border:1px solid #e6cfdd}.month-moods i.has{border-color:#0000001f}
.mood-legend{display:flex;flex-wrap:wrap;gap:5px;margin:6px 0 10px}.mood-key{display:inline-flex;align-items:center;gap:5px;font-size:12px;color:var(--sub)}.mood-key::before{content:"";width:10px;height:10px;border-radius:50%;background:var(--mood);border:1px solid #0000001a}
.month-extra{background:#fff4dc!important;color:#6b4500!important}
.help-card{margin-bottom:14px}
.tour-dialog{text-align:center;max-width:420px}.tour-emoji{font-size:54px;line-height:1.1;margin:4px 0 6px}.tour-dialog h3{font:600 26px var(--serif);margin:0 0 8px}.tour-dialog p{font-size:15px;line-height:1.5}
.tour-dots{display:flex;justify-content:center;gap:6px;margin:16px 0}.tour-dots i{width:8px;height:8px;border-radius:50%;background:var(--line)}.tour-dots i.on{background:var(--wine);width:20px;border-radius:4px}
.tour-actions{display:flex;justify-content:center;flex-wrap:wrap;gap:8px}.tour-actions [hidden]{display:none}
:root[data-theme=dark] .love-open,:root[data-theme=dark] .chat-top{background:linear-gradient(135deg,#2a1b26,#241d1f);border-color:#5a3a4c}:root[data-theme=dark] .love-open-icon,:root[data-theme=dark] .chat-attach,:root[data-theme=dark] .chat-pending,:root[data-theme=dark] .chat-record{background:#1d1620;border-color:#5a3a4c}
:root[data-theme=dark] .weekly-goal{background:linear-gradient(135deg,#2a2216,#2a1b26);border-color:#5a4a22}:root[data-theme=dark] .weekly-goal.both{background:linear-gradient(135deg,#17261d,#2a2216)}
:root[data-theme=dark] .goal-chip{background:#1d1620;border-color:#463440}:root[data-theme=dark] .goal-chip.on{background:#18301f;border-color:#3f7a55;color:#9fdcb4}
:root[data-theme=dark] .guess-row{border-color:#3a2b37}:root[data-theme=dark] .month-extra{background:#3a3016!important;color:#f3d48a!important}:root[data-theme=dark] .top-count{box-shadow:0 0 0 2px #151017}
"""
rep('</style>', css + '</style>')

open(dst, 'w', encoding='utf-8').write(s)
print('OK', len(s), 'goals', len(goals))
