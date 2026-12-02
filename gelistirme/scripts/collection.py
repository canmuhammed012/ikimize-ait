"""Round 15: things to collect and things to look forward to.
Badges and charms (shared, mine, my partner's) on a wall in Anılarımız, each unlock celebrated;
a nudge for the partner once a day; the week's summary; a streak shield (one missed day a
month does not break the streak); the frequency (how often your quiz answers match), month
by month.
usage: collection.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ------------------------------------------------------------------ markup
rep('<section class="card on-this-day" id="onThisDay"', (
    '<section class="nudge-card" id="nudgeCard" aria-labelledby="nudgeTitle" hidden><span class="nudge-icon" aria-hidden="true">🫶</span>'
    '<div class="nudge-words"><strong id="nudgeTitle"></strong><p id="nudgeText"></p></div><button type="button" class="action nudge-go" id="nudgeBtn">Dürt ♡</button></section>\n'
    '<section class="card week-card" id="weekToday" aria-labelledby="weekTodayTitle" hidden></section>\n'
    '<section class="card on-this-day" id="onThisDay"'))
rep('<p class="muted" id="streakLine"></p></div></section>',
    '<p class="muted" id="streakLine"></p><p class="shield-line" id="shieldLine"></p></div></section>\n'
    '<section class="card extras-card badge-wall" id="badgeWall" aria-labelledby="badgeWallTitle"><div class="step">🏅 Koleksiyonumuz</div>'
    '<h3 id="badgeWallTitle">Rozetler ve charm’lar</h3><p class="muted" id="badgeSummary"></p>'
    '<div class="badge-tabs" role="group" aria-label="Kimin koleksiyonu"><button type="button" data-scope="shared" aria-pressed="true">Ortak</button>'
    '<button type="button" data-scope="mine" aria-pressed="false">Benim</button><button type="button" data-scope="theirs" aria-pressed="false">Partnerimin</button></div>'
    '<h4 class="badge-sub">Charm bilekliği</h4><div class="charm-bracelet" id="charmBracelet" role="group" aria-label="Charm’lar"></div><p class="charm-info" id="charmInfo" aria-live="polite"></p>'
    '<h4 class="badge-sub">Rozetler</h4><div class="badge-grid" id="badgeGrid"></div></section>\n'
    '<section class="card extras-card frequency-card" id="frequencyCard" aria-labelledby="frequencyTitle"><div class="step">📡 Uyum puanı</div>'
    '<h3 id="frequencyTitle">Frekansımız</h3><div id="frequencyBody"></div></section>\n'
    '<section class="card extras-card week-card" id="weekCard" aria-labelledby="weekCardTitle"></section>')
rep('<dialog class="star-dialog" id="starDialog"', (
    '<dialog class="day-welcome badge-dialog" id="badgeDialog" aria-labelledby="badgeTitle">\n'
    ' <div class="badge-big" id="badgeBig" aria-hidden="true"></div><p class="kicker" id="badgeKind"></p><h2 id="badgeTitle"></h2>\n'
    ' <p class="badge-desc" id="badgeDesc"></p><p class="badge-more" id="badgeMore"></p>\n'
    ' <div class="welcome-actions"><button class="action" id="badgeOk" type="button">Harika ♡</button><button class="quiz-back" id="badgeSee" type="button">Koleksiyonu gör</button></div>\n'
    '</dialog>\n<dialog class="star-dialog" id="starDialog"'))
rep('<p class="done-hearts" id="doneHearts"></p><p class="done-streak" id="doneStreak"></p>\n',
    '<p class="done-hearts" id="doneHearts"></p><p class="done-streak" id="doneStreak"></p>\n'
    ' <button type="button" class="done-nudge" id="doneNudge" hidden>🫶 Partnerini dürt: “Seni bekliyorum ♡”</button>\n')

# ------------------------------------------------------------------ the streak shield: one missed day a month is forgiven
i = s.index('function streakInfo(){')
j = s.index('\nfunction renderStreak(){', i)
s = s[:i] + r"""function streakInfo(){
 const done=new Set([...new Set(rows.map(row=>row.day))].filter(day=>pageDone(day,'self')&&pageDone(day,'partner')));
 // walking back from a day: a single missed day is bridged, once per calendar month
 const walk=start=>{
  let count=0,day=start;const used=new Set(),saved=[];
  for(;;){
   if(done.has(day)){count++;day=prior(day);continue}
   if(day!==today&&!used.has(day.slice(0,7))&&done.has(prior(day))&&(count>0||day===prior(today))){used.add(day.slice(0,7));saved.push(day);day=prior(day);continue}
   break;
  }
  return {count,saved};
 };
 const run=walk(done.has(today)?today:prior(today));
 let best=run.count;
 for(const each of done)best=Math.max(best,walk(each).count);
 const month=today.slice(0,7);
 return {current:run.count,best,saved:run.saved,shieldUsed:run.saved.some(day=>day.slice(0,7)===month),todayDone:done.has(today),mine:pageDone(today,role),theirs:pageDone(today,otherRole())};
}""" + s[j:]
rep(" $('streakCard').classList.toggle('lit',!!info.current);",
    " $('streakCard').classList.toggle('lit',!!info.current);\n"
    " $('shieldLine').textContent=(info.saved.length?'🛡 Seri koruyucu '+info.saved.map(day=>format(day)).join(', ')+' gününü kurtardı. ':'')"
    "+(info.shieldUsed?'Bu ayın koruyucusu kullanıldı.':'🛡 Bu ay bir günü kaçırsanız da seriniz bozulmaz.');")

# ------------------------------------------------------------------ hooks
rep(" renderStreak();\n renderOnThisDay();\n maybeWelcome();", " renderStreak();\n renderOnThisDay();\n renderNudge();\n renderCollection();\n maybeWelcome();\n checkBadges();")
rep("const inboxRoutes={react:['todayTab','waiting'],", "const inboxRoutes={nudge:['todayTab','dailyFlow'],react:['todayTab','waiting'],")
rep("$('doneClose').onclick=()=>{$('dayDone').close();scrollTo(0,0)};", "$('doneClose').onclick=()=>{$('dayDone').close();scrollTo(0,0)};\n$('dayDone').addEventListener('close',()=>setTimeout(checkBadges,400));")
rep(" if(!$('dayDone').open)$('dayDone').showModal();", " $('doneNudge').hidden=!nudgeAllowed();\n if(!$('dayDone').open)$('dayDone').showModal();")

rep("// ---- seen: the icon number is only what you have not looked at yet", r"""// ---- the nudge: once a day, "Seni bekliyorum ♡"
const nudgeKey='ikimize-ait-durt';
const nudgedToday=()=>{try{return localStorage.getItem(nudgeKey)===today}catch{return false}};
const nudgeAllowed=()=>cloudMode&&!!cloudStatus?.together&&partnerSteps()<requiredTasks&&!nudgedToday();
function renderNudge(){
 const card=$('nudgeCard'),theirs=partnerSteps();
 card.hidden=!(cloudMode&&cloudStatus?.together&&ready&&theirs<requiredTasks);
 if(card.hidden)return;
 const sent=nudgedToday();
 $('nudgeTitle').textContent=theirs?'Partnerin bugün '+theirs+' / 7 adımda':'Partnerin bugün henüz başlamadı';
 $('nudgeText').textContent=sent?'Dürttün ♡ Bildirimi gitti, bugünlük bu kadar yeter.':'Ona küçük bir “Seni bekliyorum ♡” gönder.';
 $('nudgeBtn').disabled=sent;
 $('nudgeBtn').textContent=sent?'Gönderildi ✓':'Dürt ♡';
}
async function sendNudge(button){
 button.disabled=true;
 try{
  await callNotifier({action:'notify',kind:'nudge'});
  try{localStorage.setItem(nudgeKey,today)}catch{}
  renderNudge();$('doneNudge').hidden=true;
  cheer('Dürttün! Partnerine “Seni bekliyorum ♡” gitti.');
  const g=motion();
  if(g)g.fromTo('.nudge-icon',{rotation:0},{keyframes:{rotation:[0,-18,16,-10,6,0]},duration:.7,ease:'power1.inOut'});
 }catch(e){button.disabled=false;$('nudgeText').textContent='Gönderilemedi. İnternetini kontrol edip tekrar dene.'}
}
$('nudgeBtn').onclick=()=>sendNudge($('nudgeBtn'));
$('doneNudge').onclick=()=>sendNudge($('doneNudge'));
// ---- what both of you (and each of you) have collected
function stepsOf(day,person){
 const row=rows.find(each=>each.day===day&&each.mine===(person===role))||{};
 return [row.mood,row.answer||row.hasAnswer,row.hasQuiz||isQuiz(row.choice),row.note,media.has(mediaKey('photo',day,person)),media.has(mediaKey('sketch',day,person)),row.song].filter(Boolean).length;
}
function quizDays(){
 return [...new Set(rows.map(row=>row.day))].map(day=>{
  const mine=rows.find(row=>row.day===day&&row.mine),other=rows.find(row=>row.day===day&&!row.mine);
  return comparableQuizzes(mine?.choice,other?.choice)?{day,matches:matchingAnswers(mine.choice,other.choice),mine:mine.choice,other:other.choice}:null;
 }).filter(Boolean).sort((a,b)=>a.day.localeCompare(b.day));
}
function personStats(person){
 const own=person===role,list=rows.filter(row=>row.mine===own),reacts=recordsOf('react');
 return {
  notes:list.filter(row=>row.note).length,songs:list.filter(row=>row.song).length,answers:list.filter(row=>row.answer||row.hasAnswer).length,
  moods:new Set(list.map(row=>moodName(row.mood)).filter(Boolean)).size,
  photos:recordsOf('photo').filter(item=>item.person===person).length,sketches:recordsOf('sketch').filter(item=>item.person===person).length,
  full:list.filter(row=>stepsOf(row.day,person)===7).length,
  given:reacts.filter(item=>item.person===person).length,hearts:reacts.filter(item=>item.person===person&&item.emoji==='❤️').length,
  laughs:reacts.filter(item=>item.owner===person&&item.emoji==='😂').length,
  guesses:quizDays().filter(q=>q.mine.length===4&&q.other.length===4&&(own?q.mine[3]===q.other[2]:q.other[3]===q.mine[2])).length
 };
}
function sharedStats(){
 const days=[...new Set(rows.map(row=>row.day))];
 const pair=day=>[rows.find(row=>row.day===day&&row.mine),rows.find(row=>row.day===day&&!row.mine)];
 const both=days.filter(day=>pair(day).every(Boolean));
 const notes=new Set(both.filter(day=>pair(day).every(row=>row.note)));
 const perDay={};for(const item of recordsOf('star'))perDay[item.day]=(perDay[item.day]||0)+1;
 const quizzes=quizDays();
 return {
  wrote:both.length,done:days.filter(day=>pageDone(day,'self')&&pageDone(day,'partner')).length,best:streakInfo().best,
  photos:recordsOf('photo').length,matched:quizzes.filter(q=>q.matches===3).length,
  relays:recordsOf('relay').filter(item=>item.added).length,opened:recordsOf('capsule').filter(item=>item.opened).length,
  senders:new Set(recordsOf('capsule').map(item=>item.person)).size,plans:recordsOf('plan').length,stars:recordsOf('star').length,
  reacts:recordsOf('react').length,together:dayIsValid(since)&&since<=today?dayNumber(today)-dayNumber(since):0,
  sameMood:both.some(day=>{const [a,b]=pair(day);return a.mood&&moodName(a.mood)===moodName(b.mood)}),
  rainbow:days.some(day=>stepsOf(day,'self')===7&&stepsOf(day,'partner')===7),
  tea:[...notes].some(day=>notes.has(prior(day))&&notes.has(prior(prior(day)))),
  starDay:Math.max(0,...Object.values(perDay)),songs:both.some(day=>pair(day).every(row=>row.song))
 };
}
const yes=value=>[value?1:0,1];
// [kind, id, emoji, name, what it takes, (stats)=>[have, need]]
const sharedItems=[
 ['badge','ilk-sayfa','🌱','İlk sayfa','İkinizin de sayfayı tamamladığı ilk gün',x=>[x.done,1]],
 ['badge','ilk-hafta','🗓️','İlk hafta','İkinizin de yazdığı 7 gün',x=>[x.wrote,7]],
 ['badge','seri-3','🔥','Kıvılcım','3 günlük seri',x=>[x.best,3]],
 ['badge','seri-7','🎇','Ateş böceği','7 günlük seri',x=>[x.best,7]],
 ['badge','seri-30','🌟','Yanan yıldız','30 günlük seri',x=>[x.best,30]],
 ['badge','seri-100','💫','Sonsuz alev','100 günlük seri',x=>[x.best,100]],
 ['badge','kare-10','📷','İlk rulo','Albümde 10 kare',x=>[x.photos,10]],
 ['badge','kare-50','🎞️','50. kare','Albümde 50 kare',x=>[x.photos,50]],
 ['badge','kare-100','🖼️','Sergi açılışı','Albümde 100 kare',x=>[x.photos,100]],
 ['badge','esles-1','📡','Aynı frekans','Quizde ilk tam eşleşme (3/3)',x=>[x.matched,1]],
 ['badge','esles-10','💞','Ruh ikizleri','10 tam quiz eşleşmesi',x=>[x.matched,10]],
 ['badge','cizim-1','🤝','İki el bir çizim','İlk ortak çizim',x=>[x.relays,1]],
 ['badge','cizim-5','🎨','Ortak atölye','5 ortak çizim',x=>[x.relays,5]],
 ['badge','kapsul','✉️','Zaman yolcuları','Bir zaman kapsülü açıldı',x=>[x.opened,1]],
 ['badge','plan-3','🗺️','Maceracılar','3 ortak plan',x=>[x.plans,3]],
 ['badge','yildiz-10','✨','Takımyıldızı','10 yıldızlı anı',x=>[x.stars,10]],
 ['badge','tepki-25','😂','Kahkaha kutusu','25 tepki',x=>[x.reacts,25]],
 ['badge','gun-100','💯','Yüz gün','Birlikte 100 gün',x=>[x.together,100]],
 ['badge','yil-1','💍','Bir yıl, bir kalp','Birlikte bir yıl',x=>[x.together,365]],
 ['charm','anahtar','🗝️','Kalp anahtarı','İkinizin de tamamladığı ilk sayfa',x=>[x.done,1]],
 ['charm','ay','🌙','Ay ışığı','Aynı gün aynı ruh hali',x=>yes(x.sameMood)],
 ['charm','gokkusagi','🌈','Gökkuşağı','Aynı gün ikinizin de 7/7',x=>yes(x.rainbow)],
 ['charm','cay','☕','Üç çay','Üç gün üst üste ikinizden de not',x=>yes(x.tea)],
 ['charm','muzik','🎶','Müzik kutusu','Aynı gün ikinizden de şarkı',x=>yes(x.songs)],
 ['charm','kayan','🌠','Kayan yıldız','Bir günden 3 anı yıldızladınız',x=>[x.starDay,3]],
 ['charm','fircalar','🖌️','İkiz fırçalar','Bir ortak çizim tamamlandı',x=>[x.relays,1]],
 ['charm','muhur','🔏','İki mühür','İkiniz de zarf kapattınız',x=>[x.senders,2]],
 ['charm','pusula','🧭','Pusula','İlk ortak plan',x=>[x.plans,1]],
 ['charm','tilki','🦊','Tilki ile tavşan','Birliktelik tarihiniz eklendi',x=>yes(x.together>0)]
];
const personItems=[
 ['badge','not-10','💌','Not perisi','10 küçük not',x=>[x.notes,10]],
 ['badge','not-50','📮','Mektup ustası','50 küçük not',x=>[x.notes,50]],
 ['badge','foto-10','📸','Objektif','10 fotoğraf',x=>[x.photos,10]],
 ['badge','foto-30','🎞️','Fotoğrafçı','30 fotoğraf',x=>[x.photos,30]],
 ['badge','cizim-10','✏️','Karakalem','10 çizim',x=>[x.sketches,10]],
 ['badge','cizim-30','🖌️','Ressam','30 çizim',x=>[x.sketches,30]],
 ['badge','sarki-10','🎧','DJ','10 şarkı',x=>[x.songs,10]],
 ['badge','cevap-30','🕊️','Sohbet kuşu','30 cevap',x=>[x.answers,30]],
 ['badge','duygu','🎨','Duygu paleti','Beş ruh halinin hepsi',x=>[x.moods,5]],
 ['badge','tam-7','⭐','Yedi yıldız','7 gün 7/7',x=>[x.full,7]],
 ['badge','nese','🥰','Neşe dağıtıcı','10 tepki',x=>[x.given,10]],
 ['badge','zihin','🔮','Zihin okuyucu','Partnerinin quiz cevabını 5 kez bildi',x=>[x.guesses,5]],
 ['charm','ugur','🐞','Uğur böceği','İlk not',x=>[x.notes,1]],
 ['charm','kamera','📷','Minik kamera','İlk fotoğraf',x=>[x.photos,1]],
 ['charm','kalem','✏️','Kurşun kalem','İlk çizim',x=>[x.sketches,1]],
 ['charm','nota','🎵','Nota','İlk şarkı',x=>[x.songs,1]],
 ['charm','gul','🌹','Gül','İlk ❤️ tepki',x=>[x.hearts,1]],
 ['charm','kahkaha','🤭','Kahkaha','5 kez 😂 aldı',x=>[x.laughs,5]],
 ['charm','kure','🔮','Kristal küre','Partnerinin cevabını ilk kez bildi',x=>[x.guesses,1]],
 ['charm','yonca','🍀','Dört yapraklı yonca','İlk 7/7 gün',x=>[x.full,1]],
 ['charm','kelebek','🦋','Kelebek','Üç farklı ruh hali',x=>[x.moods,3]]
];
function collectionFor(scope){
 if(scope==='shared'){const x=sharedStats();return sharedItems.map(([kind,id,emoji,name,need,rule])=>({key:'shared:'+id,kind,emoji,name,need,scope,progress:rule(x)}))}
 const person=scope==='mine'?role:otherRole(),x=personStats(person);
 return personItems.map(([kind,id,emoji,name,need,rule])=>({key:person+':'+id,kind,emoji,name,need,scope,progress:rule(x)}));
}
const isOpen=item=>item.progress[0]>=item.progress[1];
let collectionScope='shared',collectionSign='';
function renderCollection(){
 if(!ready)return;
 const all={shared:collectionFor('shared'),mine:collectionFor('mine'),theirs:collectionFor('theirs')};
 const list=all[collectionScope];
 const sign=collectionScope+JSON.stringify(list.map(item=>item.progress));
 const count=kind=>Object.values(all).flat().filter(item=>item.kind===kind);
 $('badgeSummary').textContent=count('badge').filter(isOpen).length+' / '+count('badge').length+' rozet · '+count('charm').filter(isOpen).length+' / '+count('charm').length+' charm';
 if(sign===collectionSign)return;
 collectionSign=sign;
 const charms=list.filter(item=>item.kind==='charm');
 $('charmBracelet').replaceChildren(...charms.map((item,index)=>{
  const open=isOpen(item),charm=element('button',open?item.emoji:'？','charm'+(open?' on':''));
  charm.type='button';
  charm.style.setProperty('--sway',(index%2?1:-1)*(2+index%3)+'deg');
  charm.setAttribute('aria-label',(open?item.name:'Kilitli charm')+' · '+item.need);
  charm.onclick=()=>{
   $('charmInfo').textContent=open?item.emoji+' '+item.name+' · '+item.need:'🔒 Kilitli · İpucu: '+item.need;
   const g=motion();if(g)g.fromTo(charm,{rotation:0},{keyframes:{rotation:[0,14,-10,6,0]},duration:.7,ease:'power1.inOut'});
  };
  return charm;
 }));
 $('charmInfo').textContent='Bir charm’a dokun, hikâyesini gör.';
 $('badgeGrid').replaceChildren(...list.filter(item=>item.kind==='badge').sort((a,b)=>isOpen(b)-isOpen(a)).map(item=>{
  const open=isOpen(item),[have,need]=item.progress,tile=element('div','','badge-tile'+(open?' on':''));
  tile.setAttribute('role','group');
  tile.setAttribute('aria-label',item.name+(open?' · kazanıldı':' · '+Math.min(have,need)+' / '+need));
  const bar=element('span','','badge-bar');bar.append(element('i'));bar.firstChild.style.width=Math.min(100,Math.round(have/need*100))+'%';
  tile.append(element('span',item.emoji,'badge-emoji'),element('strong',item.name),element('span',item.need,'badge-need'),
   ...(open?[element('span','✓ Kazanıldı','badge-state')]:[bar,element('span',Math.min(have,need)+' / '+need,'badge-state')]));
  return tile;
 }));
}
document.querySelectorAll('.badge-tabs button').forEach(button=>button.onclick=()=>{
 collectionScope=button.dataset.scope;
 document.querySelectorAll('.badge-tabs button').forEach(each=>each.setAttribute('aria-pressed',String(each===button)));
 collectionSign='';renderCollection();
 const g=motion();if(g)g.fromTo('#charmBracelet .charm, #badgeGrid .badge-tile',{opacity:0,y:10},{opacity:1,y:0,duration:.4,stagger:.025,ease:'power2.out',clearProps:'opacity,transform'});
});
// a new badge or charm gets its moment
const seenBadgeKey='ikimize-ait-rozet-gordu';
let badgeQueue=[],badgeRetry=0;
function checkBadges(){
 if(navigator.webdriver||!ready||!$('gate').hidden||cloudMode&&!cloudStatus?.member)return;
 // the journal may still be arriving: look again once it has
 if(!mediaReady||pulling||journeyOn){clearTimeout(badgeRetry);badgeRetry=setTimeout(checkBadges,1500);return}
 const open=['shared','mine','theirs'].flatMap(scope=>collectionFor(scope)).filter(isOpen);
 let seen=null;try{seen=JSON.parse(localStorage.getItem(seenBadgeKey)||'null')}catch{}
 const fresh=Array.isArray(seen)?open.filter(item=>!seen.includes(item.key)):[];
 if(!Array.isArray(seen)&&open.length)badgeQueue.push({summary:true,badges:open.filter(item=>item.kind==='badge').length,charms:open.filter(item=>item.kind==='charm').length,emoji:open[0].emoji});
 if(!Array.isArray(seen)||fresh.length){try{localStorage.setItem(seenBadgeKey,JSON.stringify(open.map(item=>item.key)))}catch{}}
 badgeQueue.push(...fresh);
 showNextBadge();
}
function showNextBadge(){
 if(!badgeQueue.length||document.querySelector('dialog[open]')||journeyOn)return;
 const item=badgeQueue.shift();
 if(item.summary){
  $('badgeBig').textContent='🏅';$('badgeKind').textContent='Koleksiyonunuz hazır';
  $('badgeTitle').textContent='Şimdiden '+item.badges+' rozet, '+item.charms+' charm!';
  $('badgeDesc').textContent='Birlikte yaptıklarınız rozete, küçük ilkleriniz charm’a dönüşüyor. Anılarımız’daki duvarda hepsi duruyor.';
 }else{
  $('badgeBig').textContent=item.emoji;
  const badge=item.kind==='badge';
  $('badgeKind').textContent=item.scope==='shared'?'Ortak '+(badge?'rozetiniz':'charm’ınız'):item.scope==='mine'?'Yeni '+(badge?'rozetin':'charm’ın'):'Partnerinin yeni '+(badge?'rozeti':'charm’ı');
  $('badgeTitle').textContent=item.name;
  $('badgeDesc').textContent=item.need;
 }
 $('badgeMore').textContent=badgeQueue.length?'+'+badgeQueue.length+' tane daha seni bekliyor':'';
 $('badgeOk').textContent=badgeQueue.length?'Sıradaki ✦':'Harika ♡';
 $('badgeDialog').showModal();
 confetti(80,{x:innerWidth/2,y:innerHeight*.3});
 const g=motion();
 if(g)g.fromTo('#badgeBig',{scale:.2,rotation:-30},{scale:1,rotation:0,duration:.9,ease:'elastic.out(1,.45)'});
}
$('badgeOk').onclick=()=>{$('badgeDialog').close();setTimeout(showNextBadge,250)};
$('badgeSee').onclick=()=>{badgeQueue=[];$('badgeDialog').close();tab(tabs.indexOf($('skyTab')));focusSection($('badgeWall'))};
// ---- frequency: how often your quiz answers match, month by month
const monthName=key=>new Intl.DateTimeFormat('tr-TR',{month:'short',timeZone:'UTC'}).format(new Date(key+'-15T12:00:00Z'));
let frequencySign='';
function renderFrequency(){
 const quizzes=quizDays(),months={};
 for(const q of quizzes){const key=q.day.slice(0,7);(months[key]=months[key]||{n:0,m:0}).n++;months[key].m+=q.matches}
 const keys=[];for(let date=new Date(today.slice(0,7)+'-15T12:00:00Z'),i=0;i<6;i++){keys.unshift(date.toISOString().slice(0,7));date.setUTCMonth(date.getUTCMonth()-1)}
 const score=key=>months[key]?Math.round(months[key].m/(months[key].n*3)*100):null;
 const sign=JSON.stringify(keys.map(key=>months[key]||0));
 if(sign===frequencySign)return;
 frequencySign=sign;
 const now=keys.at(-1),last=keys.at(-2),body=$('frequencyBody');
 if(!quizzes.length){body.replaceChildren(element('p','Aynı gün ikiniz de quizi çözünce frekansınız ölçülmeye başlar. Ne kadar çok aynı cevap, o kadar yüksek frekans 📡','muted'));return}
 const head=element('div','','frequency-head');
 const value=score(now);
 head.append(element('b',value===null?'—':'%'+value,'frequency-num'));
 const words=element('div','','frequency-words');
 words.append(element('strong',value===null?'Bu ay henüz ortak quiz yok':'Bu ayki uyumunuz'),
  element('span',months[now]?months[now].n+' ortak quiz · '+months[now].m+' / '+months[now].n*3+' aynı cevap':'Bugün ikiniz de quizi çözerseniz ölçüm başlar.'));
 if(value!==null&&score(last)!==null){const diff=value-score(last);words.append(element('span',diff>0?'▲ Geçen aydan %'+diff+' daha uyumlu':diff<0?'▼ Geçen aydan %'+(-diff)+' düşük, dert değil ♡':'= Geçen ayla aynı','frequency-trend'+(diff>0?' up':'')))}
 head.append(words);
 const bars=element('div','','frequency-bars');
 bars.setAttribute('role','img');
 bars.setAttribute('aria-label','Son altı ay: '+keys.map(key=>monthName(key)+' '+(score(key)===null?'ölçüm yok':'%'+score(key))).join(', '));
 for(const key of keys){
  const column=element('div','','frequency-col'+(key===now?' now':'')),fill=element('span','','frequency-fill');
  fill.style.height=(score(key)??0)+'%';
  const track=element('span','','frequency-track');track.append(fill);
  column.append(element('em',score(key)===null?'':'%'+score(key)),track,element('small',monthName(key)));
  bars.append(column);
 }
 body.replaceChildren(head,bars);
 const g=motion();
 if(g)g.from('#frequencyBody .frequency-fill',{height:0,duration:.9,stagger:.08,ease:'power3.out'});
}
// ---- the week, summed up
let weekOffset=0;
const weekday=day=>new Date(day+'T12:00:00Z').getUTCDay();
const shiftDay=(day,n)=>new Date(Date.parse(day+'T12:00:00Z')+n*864e5).toISOString().slice(0,10);
const shortDay=day=>new Intl.DateTimeFormat('tr-TR',{day:'numeric',month:'long',timeZone:'UTC'}).format(new Date(day+'T12:00:00Z'));
function weekSummary(start){
 const days=[...Array(7)].map((_,i)=>shiftDay(start,i)).filter(day=>day<=today);
 const inWeek=day=>day>=start&&day<=shiftDay(start,6);
 const hearts=days.reduce((sum,day)=>sum+stepsOf(day,'self')+stepsOf(day,'partner'),0);
 const together=days.filter(day=>pageDone(day,'self')&&pageDone(day,'partner')).length;
 const quiz=quizDays().filter(q=>inWeek(q.day)).sort((a,b)=>b.matches-a.matches||b.day.localeCompare(a.day))[0];
 const starred=recordsOf('star').filter(item=>item.type==='photo'&&inWeek(item.day)).map(item=>media.get(mediaKey('photo',item.day,item.person))).find(Boolean);
 const photo=starred||recordsOf('photo').filter(item=>inWeek(item.day)).sort((a,b)=>b.day.localeCompare(a.day))[0];
 return {days:days.length,hearts,together,quiz,photo,stars:recordsOf('star').filter(item=>inWeek(item.day)).length,reacts:recordsOf('react').filter(item=>inWeek(item.day)).length};
}
function weekMarkup(box,start,title,withNav){
 const sum=weekSummary(start);
 for(const url of box._urls||[])URL.revokeObjectURL(url);
 box._urls=[];
 const head=element('div','','week-head');
 const heading=element('h3',title);heading.id=box.id+'Title';
 head.append(element('div','🗓️ '+shortDay(start)+' – '+shortDay(shiftDay(start,6)),'step'),heading);
 const stats=element('div','','week-stats');
 const stat=(big,small)=>{const tile=element('div','','week-stat');tile.append(element('b',big),element('span',small));return tile};
 stats.append(stat('♥ '+sum.hearts,'kalp topladınız'),stat(sum.together+' / 7','gün ikiniz de tamam'),stat('★ '+sum.stars,'yıldızlı anı'),stat(sum.quiz?sum.quiz.matches+' / 3':'—',sum.quiz?'en uyumlu quiz · '+new Intl.DateTimeFormat('tr-TR',{weekday:'long',timeZone:'UTC'}).format(new Date(sum.quiz.day+'T12:00:00Z')):'ortak quiz yok'));
 const parts=[head,stats];
 if(sum.photo?.blob){
  const figure=element('button','','week-photo');figure.type='button';
  const img=element('img');img.alt='';img.src=URL.createObjectURL(sum.photo.blob);box._urls.push(img.src);
  figure.append(img,element('span','📸 Haftanın fotoğrafı'+(sum.photo.caption?' · '+sum.photo.caption:''),'week-photo-label'));
  figure.onclick=()=>openPhotoViewer(sum.photo);
  parts.push(figure);
 }
 parts.push(element('p',sum.hearts?sum.together>=5?'Harika bir hafta! Neredeyse her gün birlikteydiniz ♡':sum.together?'Güzel bir hafta. Gelecek hafta bir gün daha ekleyelim mi?':'Bu hafta adımlar tek tek atıldı; birlikte bitirdiğiniz bir gün seriyi başlatır.':'Bu haftanın sayfaları henüz boş.','week-note'));
 if(withNav){
  const nav=element('div','','week-nav');
  const back=element('button','‹ Önceki hafta','quiz-back');back.type='button';back.onclick=()=>{weekOffset++;renderWeek()};
  const next=element('button','Sonraki hafta ›','quiz-back');next.type='button';next.disabled=weekOffset===0;next.onclick=()=>{weekOffset=Math.max(0,weekOffset-1);renderWeek()};
  nav.append(back,next);parts.push(nav);
 }
 box.replaceChildren(...parts);
 box.setAttribute('aria-labelledby',heading.id);
}
let weekSign='';
function renderWeek(){
 const monday=shiftDay(today,-((weekday(today)+6)%7));
 const start=shiftDay(monday,-7*weekOffset);
 const sign=start+'|'+JSON.stringify(weekSummary(start),(key,value)=>key==='photo'?value?.id:value);
 if(sign!==weekSign){weekSign=sign;weekMarkup($('weekCard'),start,weekOffset===0?'Bu hafta':weekOffset===1?'Geçen hafta':'Haftanın özeti',true)}
 // on Bugün: Sunday evening this week's, all of Monday last week's
 const sunday=weekday(today)===0&&new Date().getHours()>=17,monday1=weekday(today)===1;
 const box=$('weekToday');
 box.hidden=!(sunday||monday1)||!rows.length;
 if(!box.hidden&&box.dataset.sign!==sign+sunday){box.dataset.sign=sign+sunday;weekMarkup(box,sunday?monday:shiftDay(monday,-7),sunday?'Haftanın özeti':'Geçen haftanın özeti',false)}
}
// ---- seen: the icon number is only what you have not looked at yet""")
rep(" renderNudge();\n renderCollection();\n", " renderNudge();\n renderCollection();\n renderFrequency();\n renderWeek();\n")

# ------------------------------------------------------------------ styles
rep('</style>', (
    # nudge
    '.nudge-card{display:flex;align-items:center;gap:12px;margin:0 0 18px;padding:12px 14px;border-radius:18px;background:#fff;border:1px dashed #e7b5cf}.nudge-card[hidden]{display:none}'
    '.nudge-icon{flex:none;font-size:26px}.nudge-words{flex:1;min-width:0}.nudge-words strong{display:block;font-size:14.5px}.nudge-words p{margin:2px 0 0;color:var(--sub);font-size:13px}'
    '.nudge-go{flex:none;min-height:44px;padding:9px 16px}.nudge-go:disabled{opacity:.75}'
    '.done-nudge{display:block;width:100%;margin:-8px 0 16px;min-height:44px;padding:10px;border:1px dashed #ffffff66;border-radius:14px;background:#ffffff14;color:#fff;font:650 14px system-ui,sans-serif;cursor:pointer}.done-nudge[hidden]{display:none}'
    # shield
    '.shield-line{margin:6px 0 0;color:#4f6b8a;font-size:13px;font-weight:650}'
    # badge wall
    '.badge-tabs{display:flex;gap:6px;margin:10px 0 6px;padding:4px;border-radius:999px;background:#f6e6ef}.badge-tabs button{flex:1;min-height:40px;border:0;border-radius:999px;background:none;color:var(--sub);font:650 14px system-ui,sans-serif;cursor:pointer}'
    '.badge-tabs button[aria-pressed=true]{background:#fff;color:var(--wine);box-shadow:0 2px 8px #88365e22}'
    '.badge-sub{margin:14px 0 6px;color:var(--sub);font:700 12px system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase}'
    # one gold chain per row of charms, so a second row hangs from its own chain
    '.charm-bracelet{position:relative;display:flex;flex-wrap:wrap;justify-content:center;gap:14px 4px;padding:10px 6px 4px;'
    'background:radial-gradient(130% 34px at 50% -6px,transparent 70%,#d9b26a 72%,#f3dba5 82%,transparent 86%) 0 2px/100% 66px repeat-y}'
    '.charm{position:relative;width:44px;height:52px;padding:14px 0 0;border:0;background:none;font-size:24px;line-height:1;cursor:pointer;transform:rotate(var(--sway));transform-origin:50% 0}'
    '.charm::before{content:"";position:absolute;top:0;left:50%;width:2px;height:12px;margin-left:-1px;background:#d9b26a}'
    '.charm:not(.on){color:#c9b8c3;font-size:18px;filter:grayscale(1);opacity:.7}.charm:focus-visible{outline:2px solid var(--wine);outline-offset:2px;border-radius:10px}'
    '.charm-info{min-height:20px;margin:4px 0 0;text-align:center;color:var(--sub);font-size:13px}'
    '.badge-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}'
    '.badge-tile{display:flex;flex-direction:column;align-items:center;gap:3px;padding:12px 6px 10px;border-radius:16px;background:#faf3f7;border:1px solid #f0e0e9;text-align:center;min-width:0}'
    '.badge-tile strong{font-size:12.5px;line-height:1.2}.badge-need{color:var(--sub);font-size:11px;line-height:1.25}'
    '.badge-emoji{width:48px;height:48px;display:grid;place-items:center;border-radius:50%;background:#eee3ea;font-size:24px;filter:grayscale(1);opacity:.55}'
    '.badge-tile.on{background:linear-gradient(160deg,#fff8e6,#ffeef6);border-color:#f0cf8a}.badge-tile.on .badge-emoji{filter:none;opacity:1;background:radial-gradient(circle,#fff,#ffe3a3);box-shadow:0 0 0 3px #ffe9b0,0 6px 16px #d9a43a40}'
    '.badge-state{color:var(--sub);font:700 11px system-ui,sans-serif}.badge-tile.on .badge-state{color:#9a6b00}'
    '.badge-bar{display:block;width:80%;height:5px;margin-top:3px;border-radius:9px;background:#eedfe8;overflow:hidden}.badge-bar i{display:block;height:100%;background:linear-gradient(90deg,#d6457f,#f08fb8)}'
    '.badge-dialog .badge-big{font-size:72px;line-height:1;margin:6px 0 10px}.badge-desc{margin:0 0 6px;color:#fff;font-size:15px}.badge-more{margin:0 0 16px;color:#f6cfe3;font-size:13px;min-height:1em}'
    # frequency
    '.frequency-head{display:flex;align-items:center;gap:14px;margin:6px 0 12px}.frequency-num{flex:none;font:600 40px/1 var(--serif);color:var(--wine)}'
    '.frequency-words{display:flex;flex-direction:column;gap:2px;min-width:0}.frequency-words span{color:var(--sub);font-size:13px}.frequency-trend.up{color:#2f7a52;font-weight:700}'
    '.frequency-bars{display:grid;grid-template-columns:repeat(6,1fr);gap:8px;align-items:end}.frequency-col{display:flex;flex-direction:column;align-items:center;gap:4px}'
    '.frequency-col em{font-style:normal;font-size:11px;color:var(--sub);min-height:14px}.frequency-col small{font-size:11.5px;color:var(--sub)}'
    '.frequency-track{position:relative;display:block;width:100%;max-width:34px;height:90px;border-radius:10px;background:#f4e7ee;overflow:hidden}'
    '.frequency-fill{position:absolute;left:0;right:0;bottom:0;border-radius:10px;background:linear-gradient(0deg,#b23a6f,#f08fb8)}.frequency-col.now .frequency-fill{background:linear-gradient(0deg,#7a3db2,#d6457f)}'
    # week
    '.week-card[hidden]{display:none}.week-head h3{margin:2px 0 10px}.week-stats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}'
    '.week-stat{padding:10px 12px;border-radius:14px;background:#faf3f7;border:1px solid #f0e0e9}.week-stat b{display:block;font:600 20px var(--serif);color:var(--wine)}.week-stat span{color:var(--sub);font-size:12.5px}'
    '.week-photo{position:relative;display:block;width:100%;margin:10px 0 0;padding:0;border:0;border-radius:16px;overflow:hidden;cursor:pointer;background:none}.week-photo img{display:block;width:100%;max-height:260px;object-fit:cover}'
    '.week-photo-label{position:absolute;left:10px;bottom:10px;padding:5px 10px;border-radius:999px;background:#000000a0;color:#fff;font:650 12.5px system-ui,sans-serif}'
    '.week-note{margin:10px 0 0;color:var(--sub);font-size:13.5px}.week-nav{display:flex;justify-content:space-between;gap:8px;margin-top:10px}'
    '#weekToday{margin:0 0 18px}'
    # dark
    ':root[data-theme=dark] .nudge-card{background:#211a24;border-color:#5a3a4c}:root[data-theme=dark] .shield-line{color:#9cc0e6}'
    ':root[data-theme=dark] .badge-tabs{background:#2a2030}:root[data-theme=dark] .badge-tabs button[aria-pressed=true]{background:#3a2433;color:#f2a7c6}'
    ':root[data-theme=dark] .badge-tile{background:#211a24;border-color:#3a2b37}:root[data-theme=dark] .badge-tile.on{background:linear-gradient(160deg,#2e2615,#2e1c27);border-color:#8a6a24}'
    ':root[data-theme=dark] .badge-emoji{background:#2a2030}:root[data-theme=dark] .badge-tile.on .badge-state{color:#f3d48a}:root[data-theme=dark] .badge-bar{background:#3a2b37}'
    ':root[data-theme=dark] .frequency-num{color:#f2a7c6}:root[data-theme=dark] .frequency-track{background:#2a2030}:root[data-theme=dark] .frequency-trend.up{color:#8fd4a9}'
    ':root[data-theme=dark] .week-stat{background:#211a24;border-color:#3a2b37}:root[data-theme=dark] .week-stat b{color:#f2a7c6}:root[data-theme=dark] .charm:not(.on){color:#6f5f6a}'
    '</style>'))

open(dst, 'w', encoding='utf-8').write(s)
print('collection ok', len(s))
