"""Round 11: emoji reactions, the app-icon badge, starred memories as a timeline with
"a year ago today", and the streak of days you both finished the page.
usage: bond.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ------------------------------------------------------------------ markup
rep('<button type="button" class="hero-cta" id="heroCta" hidden></button></div>',
    '<button type="button" class="hero-cta" id="heroCta" hidden></button>'
    '<button type="button" class="streak-chip" id="streakChip" hidden></button></div>')
rep('<div id="waitingList"></div></section>\n',
    '<div id="waitingList"></div></section>\n'
    '<section class="card on-this-day" id="onThisDay" aria-labelledby="onThisDayTitle" hidden></section>\n')
rep('<section class="card extras-card"><div class="step">✦ Anı takımyıldızı</div><h3>Yıldızlı anılar</h3><div id="favoriteList" class="extra-list"></div></section>',
    '<section class="card streak-card" id="streakCard" aria-labelledby="streakTitle"><div class="streak-flame" aria-hidden="true">🔥</div>'
    '<div><div class="step">✦ İkinizin serisi</div><h3 id="streakTitle">Seri</h3><p class="muted" id="streakLine"></p></div></section>\n'
    '<section class="card extras-card memories" id="memories"><div class="step">✦ Anı takımyıldızı</div>'
    '<h3>Yıldızlı anılarımız <span class="memory-total" id="memoryTotal"></span></h3>'
    '<p class="muted memories-hint">Yanıtlarda ya da albümde ☆ işaretine dokunduğunuz her şey burada, zamana göre dizilir.</p>'
    '<div id="favoriteList" class="memory-timeline"></div></section>')
rep('</main>', '</main>\n<div id="reactPicker" class="react-picker" role="group" aria-label="Tepki seç" hidden></div>')

# ------------------------------------------------------------------ the answer cards: a reaction under every shared thing
rep("""function responseCard(title,row,isMine){""", """function responseCard(title,row,isMine,day){
 const owner=isMine?role:otherRole();""")
rep(""" for(const [label,value] of [
  ['Ruh hali',moodName(row?.mood)||'Henüz paylaşılmadı.'],
  ['Günün sorusuna cevap',answer],
  ['Küçük not',row?.note||'Henüz not yok.']
 ]){
  const term=document.createElement('dt');
  term.textContent=label;
  const detail=document.createElement('dd');
  detail.textContent=value;
  fields.append(term,detail);
 }""", """ for(const [label,value,type] of [
  ['Ruh hali',moodName(row?.mood)||'Henüz paylaşılmadı.'],
  ['Günün sorusuna cevap',answer,row?.answer?'answer':''],
  ['Küçük not',row?.note||'Henüz not yok.',row?.note?'note':'']
 ]){
  const term=document.createElement('dt');
  term.textContent=label;
  const detail=document.createElement('dd');
  detail.textContent=value;
  fields.append(term,detail);
  const react=type&&reactControl(day,owner,type,type==='answer'?'Cevap':'Not');
  if(react){const holder=element('dd','','react-dd');holder.append(react);fields.append(holder)}
 }""")
rep(""" if(song)songDetail.append(song);else songDetail.textContent='Paylaşılmadı.';
 fields.append(songTerm,songDetail);""", """ if(song)songDetail.append(song);else songDetail.textContent='Paylaşılmadı.';
 fields.append(songTerm,songDetail);
 const songReact=song&&reactControl(day,owner,'song','Şarkı');
 if(songReact){const holder=element('dd','','react-dd');holder.append(songReact);fields.append(holder)}""")
rep("responseCard('Sen',mine,true),responseCard('Partnerin',other,false)", "responseCard('Sen',mine,true,day),responseCard('Partnerin',other,false,day)")
rep(" const next=[day,role,mediaReady,mediaError,...groups.flatMap(group=>group.items)];",
    " const next=[day,role,mediaReady,mediaError,...groups.flatMap(group=>group.items),...['photo','sketch'].flatMap(kind=>[reactionFor(day,role,kind),reactionFor(day,partnerRole,kind)])];")
rep("""    open.append(element('span',(item.caption?' · ':'')+label+' · '+(kind==='photo'?'Fotoğrafı aç':'Çizimi aç'),'sr'));
    column.append(open);""", """    open.append(element('span',(item.caption?' · ':'')+label+' · '+(kind==='photo'?'Fotoğrafı aç':'Çizimi aç'),'sr'));
    column.append(open);
    const react=reactControl(day,index===0?role:partnerRole,kind,kind==='photo'?'Fotoğraf':'Çizim');
    if(react)column.append(react);""")
# the album: partner's photos can be reacted to, yours show what they left
rep("  card.append(starToggle(item.day,item.person,'photo',item.caption||'Günün karesi'));",
    "  card.append(starToggle(item.day,item.person,'photo',item.caption||'Günün karesi'));\n"
    "  const react=reactControl(item.day,item.person,'photo',item.caption||'Günün karesi');\n"
    "  if(react){react.classList.add('on-photo');card.append(react)}")

# ------------------------------------------------------------------ "Seni bekleyenler": reactions in, reactions out, the badge
rep(""" if(action)item.append(action);
 return item;""", """ for(const part of [].concat(action||[]))if(part)item.append(part);
 return item;""")
rep("""  sign.push('note'+other.note);
  items.push(waitingItem('💌','Partnerinin bugünkü notu','“'+other.note+'”'));""",
    """  sign.push('note'+other.note+reactionFor(today,otherRole(),'note'));
  items.push(waitingItem('💌','Partnerinin bugünkü notu','“'+other.note+'”',reactControl(today,otherRole(),'note','Not')));""")
rep("""  sign.push('song'+song.url);""", """  sign.push('song'+song.url+reactionFor(today,otherRole(),'song'));""")
rep("""  items.push(waitingItem('♪','Partnerin bugünün şarkısını seçti',song.service,link));""",
    """  items.push(waitingItem('♪','Partnerin bugünün şarkısını seçti',song.service,[link,reactControl(today,otherRole(),'song','Şarkı')]));""")
rep(""" const capsule=!$('capsuleAlert').hidden;""", """ const fresh=unseenReactions();
 if(fresh.length){
  sign.push('react'+fresh.map(item=>item.id+item.emoji).join());
  const what=fresh.map(item=>item.emoji+' '+reactWords[item.type]).join(' · ');
  items.unshift(waitingItem(fresh[0].emoji,fresh.length===1?'Partnerin '+reactWords[fresh[0].type]+' '+fresh[0].emoji+' bıraktı':'Partnerin '+fresh.length+' tepki bıraktı',
   fresh.length===1?displayDay(fresh[0].day):what,waitingButton('Gör',()=>{markReactionsSeen(fresh);openResponseDay(fresh[0].day)})));
 }
 const capsule=!$('capsuleAlert').hidden;""")
rep(""" $('waitingCount').textContent=count?String(count):'';""", """ $('waitingCount').textContent=count?String(count):'';
 setBadge(count);
 renderStreak();
 renderOnThisDay();""")

rep("// a star on every photo in the album", r"""// ---- one emoji on something the partner shared
const reactEmojis=['❤️','😂','🥹','😍','🔥','👏','😮','🤗'];
const reactWords={answer:'cevabına',note:'notuna',photo:'fotoğrafına',sketch:'çizimine',song:'şarkına'};
const otherRole=()=>role==='self'?'partner':'self';
const reactId=(day,owner,type)=>['react',day,owner,type].join('/');
const reactionFor=(day,owner,type)=>media.get(reactId(day,owner,type))?.emoji||'';
function reactControl(day,owner,type,what){
 if(!dayIsValid(day))return null;
 const emoji=reactionFor(day,owner,type);
 if(owner===role){
  if(!emoji)return null;
  const badge=element('span',emoji,'react-badge');
  badge.setAttribute('role','img');
  badge.setAttribute('aria-label','Partnerinin tepkisi: '+emoji);
  badge.title='Partnerinin tepkisi';
  return badge;
 }
 const button=element('button','','react-button'+(emoji?' on':''));
 button.type='button';
 button.append(element('span',emoji||'☺','react-face'));
 if(!emoji)button.append(element('span','Tepki','react-word'));
 button.setAttribute('aria-label',emoji?what+' · tepkin '+emoji+' · değiştir':what+' · tepki bırak');
 button.setAttribute('aria-haspopup','true');
 button.setAttribute('aria-expanded','false');
 button.disabled=!mediaReady||mediaError;
 button.onclick=event=>{event.stopPropagation();openReactPicker(button,{day,owner,type})};
 return button;
}
let reactTarget=null,reactAnchor=null,reactOpenedAt=0;
function openReactPicker(anchor,target){
 const picker=$('reactPicker');
 if(!picker.hidden&&reactAnchor===anchor)return closeReactPicker(true);
 closeReactPicker(false);
 reactTarget=target;reactAnchor=anchor;reactOpenedAt=scrollY;
 const current=reactionFor(target.day,target.owner,target.type);
 picker.replaceChildren(...reactEmojis.map(emoji=>{
  const choice=element('button',emoji,'react-choice'+(emoji===current?' on':''));
  choice.type='button';
  choice.setAttribute('aria-pressed',String(emoji===current));
  choice.setAttribute('aria-label',emoji===current?emoji+' · kaldır':emoji);
  choice.onclick=event=>{event.stopPropagation();chooseReaction(emoji)};
  return choice;
 }));
 picker.hidden=false;
 const box=anchor.getBoundingClientRect(),width=picker.offsetWidth,height=picker.offsetHeight;
 picker.style.left=Math.round(Math.min(Math.max(8,box.left+box.width/2-width/2),innerWidth-width-8))+'px';
 picker.style.top=Math.round(box.top-height-10<64?box.bottom+10:box.top-height-10)+'px';
 anchor.setAttribute('aria-expanded','true');
 const g=motion();
 if(g)g.fromTo(picker,{opacity:0,scale:.85,y:8},{opacity:1,scale:1,y:0,duration:.35,ease:'back.out(1.6)',clearProps:'opacity,transform'});
 (picker.querySelector('.on')||picker.firstChild).focus({preventScroll:true});
}
function closeReactPicker(focusBack){
 const picker=$('reactPicker');
 if(picker.hidden)return;
 picker.hidden=true;
 reactAnchor?.setAttribute('aria-expanded','false');
 if(focusBack&&reactAnchor?.isConnected)reactAnchor.focus({preventScroll:true});
 reactTarget=null;
}
async function chooseReaction(emoji){
 const target=reactTarget;
 closeReactPicker(false);
 if(!target)return;
 const id=reactId(target.day,target.owner,target.type),same=reactionFor(target.day,target.owner,target.type)===emoji;
 try{
  await changeExtras(same?[]:[{id,kind:'react',day:target.day,person:role,owner:target.owner,type:target.type,emoji}],same?[id]:[]);
  if(!same)notifyPartner('react:'+target.type+':'+emoji+':'+target.day);
  visibleMoments=[];renderResponses();renderAlbum();renderWaiting();
 }catch(e){error(e?.message||'Tepki kaydedilemedi. Tekrar dene.')}
}
document.addEventListener('pointerdown',event=>{if(!$('reactPicker').hidden&&!event.target.closest('#reactPicker,.react-button'))closeReactPicker(false)});
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!$('reactPicker').hidden){event.preventDefault();closeReactPicker(true)}});
addEventListener('scroll',()=>{if(Math.abs(scrollY-reactOpenedAt)>60)closeReactPicker(false)},{passive:true});
const seenReactKey='ikimize-ait-tepki-gordum';
function seenReactions(){try{return new Set(JSON.parse(localStorage.getItem(seenReactKey)||'[]'))}catch{return new Set()}}
function unseenReactions(){
 const seen=seenReactions(),from=prior(prior(prior(today)));
 return recordsOf('react').filter(item=>item.owner===role&&item.person!==role&&item.day>=from&&!seen.has(item.id+'|'+item.emoji))
  .sort((a,b)=>b.day.localeCompare(a.day));
}
function markReactionsSeen(list){
 const seen=seenReactions();
 for(const item of list)seen.add(item.id+'|'+item.emoji);
 try{localStorage.setItem(seenReactKey,JSON.stringify([...seen].slice(-300)))}catch{}
 renderWaiting();
}
// ---- the number on the app icon: what is waiting for you
let badgeShown=-1;
async function setBadge(count){
 if(!cloudMode)count=0;
 if(count===badgeShown)return;
 badgeShown=count;
 try{if('setAppBadge' in navigator){if(count)await navigator.setAppBadge(count);else await navigator.clearAppBadge()}}catch{}
 try{const store=await caches.open('ikimize-ait-rozet');await store.put('rozet',new Response(String(count)))}catch{}
}
// ---- the streak: days in a row you both finished the page
function pageDone(day,person){
 const row=rows.find(item=>item.day===day&&item.mine===(person===role));
 return !!(row&&row.mood&&(row.answer||row.hasAnswer)&&(row.hasQuiz||isQuiz(row.choice))&&row.note
  &&media.has(mediaKey('photo',day,person))&&media.has(mediaKey('sketch',day,person)));
}
function streakInfo(){
 const done=new Set([...new Set(rows.map(row=>row.day))].filter(day=>pageDone(day,'self')&&pageDone(day,'partner')));
 let current=0,day=done.has(today)?today:prior(today);
 while(done.has(day)){current++;day=prior(day)}
 let best=0,run=0,last='';
 for(const each of [...done].sort()){run=last&&prior(each)===last?run+1:1;best=Math.max(best,run);last=each}
 return {current,best,todayDone:done.has(today),mine:pageDone(today,role),theirs:pageDone(today,otherRole())};
}
function renderStreak(){
 if(!ready)return;
 const info=streakInfo(),chip=$('streakChip');
 const started=rows.length>0;
 chip.hidden=!started||(!info.current&&!mediaReady);
 if(info.current&&info.todayDone)chip.textContent='🔥 '+info.current+' günlük seri';
 else if(info.current)chip.textContent='🔥 '+info.current+' gün · bugün de bitirin';
 else chip.textContent='✦ Seriyi bugün başlatın';
 chip.setAttribute('aria-label',chip.textContent.replace(/^\S+ /,'')+' · '+(info.current?info.current+' gündür ikiniz de sayfayı tamamlıyorsunuz':'seri henüz başlamadı'));
 chip.classList.toggle('lit',!!info.current);
 $('streakTitle').textContent=info.current?info.current+' gündür ikiniz de buradasınız':'Seri henüz başlamadı';
 $('streakLine').textContent='İkinizin de sayfayı tamamladığı her gün seriye eklenir.'+(info.best?' En uzun seriniz: '+info.best+' gün.':'')
  +(info.todayDone?' Bugün ikiniz de tamamladınız ♡':info.mine?' Bugün sen bitirdin; partnerini bekliyor.':info.theirs?' Partnerin bugün bitirdi; sıra sende.':'');
 $('streakCard').classList.toggle('lit',!!info.current);
}
$('streakChip').onclick=()=>{tab(tabs.indexOf($('skyTab')));setTimeout(()=>$('streakCard').scrollIntoView({block:'center',behavior:calm.matches?'auto':'smooth'}),60)};
// ---- the same day, a year (or a month) ago
const memoryUrls=[];
function yearsBefore(day,years){const each=String(+day.slice(0,4)-years)+day.slice(4);return dayIsValid(each)?each:''}
function monthBefore(day){const date=new Date(day+'T12:00:00Z');date.setUTCMonth(date.getUTCMonth()-1);const each=date.toISOString().slice(0,10);return each.slice(8)===day.slice(8)?each:''}
function memoryPicture(day,prefer){
 const stars=recordsOf('star').filter(item=>item.day===day&&item.type!=='answer');
 for(const [type,person] of [...stars.map(item=>[item.type,item.person]),...(prefer?[]:[['photo',role],['photo',otherRole()],['sketch',role],['sketch',otherRole()]])]){
  const record=media.get(mediaKey(type,day,person));
  if(!record)continue;
  const img=element('img','','memory-thumb');img.alt='';img.loading='lazy';
  if(type==='photo'&&record.blob){img.src=URL.createObjectURL(record.blob);memoryUrls.push(img.src)}else if(type==='sketch')img.src=sketchImage(record);else continue;
  return img;
 }
 return null;
}
let onThisDaySign='';
function renderOnThisDay(){
 const box=$('onThisDay');
 let pick=null;
 for(let years=1;years<=5&&!pick;years++){
  const day=yearsBefore(today,years);
  if(day&&(rows.some(row=>row.day===day)||recordsOf('star').some(item=>item.day===day)))pick={day,title:years===1?'Bir yıl önce bugün':years+' yıl önce bugün'};
 }
 if(!pick){const day=monthBefore(today);if(day&&recordsOf('star').some(item=>item.day===day))pick={day,title:'Bir ay önce bugün'}}
 let closed='';try{closed=localStorage.getItem('ikimize-ait-hatira')||''}catch{}
 if(pick&&closed===today+pick.day)pick=null;
 const sign=pick?pick.day+recordsOf('star').filter(item=>item.day===pick.day).length+rows.filter(row=>row.day===pick.day).length:'';
 if(sign===onThisDaySign)return;
 onThisDaySign=sign;
 box.hidden=!pick;
 if(!pick){box.replaceChildren();return}
 const mine=rows.find(row=>row.day===pick.day&&row.mine)||{},theirs=rows.find(row=>row.day===pick.day&&!row.mine)||{};
 const words=element('div','','memory-words');
 const head=element('div','','memory-head');
 const title=element('h2',pick.title);title.id='onThisDayTitle';
 const close=element('button','×','memory-close');close.type='button';close.setAttribute('aria-label','Bugünlük kapat');
 close.onclick=()=>{try{localStorage.setItem('ikimize-ait-hatira',today+pick.day)}catch{}renderOnThisDay()};
 head.append(element('span','✧','memory-spark'),title,close);
 words.append(element('p',displayDay(pick.day),'memory-date'),element('p','“'+questionFor(pick.day)+'”','memory-question'));
 const said=mine.answer||theirs.answer;
 if(said)words.append(element('p',(mine.answer?'Sen: ':'Partnerin: ')+said,'memory-said'));
 const go=element('button','O güne dön','action memory-go');go.type='button';go.onclick=()=>openResponseDay(pick.day);
 words.append(go);
 const picture=memoryPicture(pick.day,false);
 box.replaceChildren(head,element('div','','memory-body'));
 box.lastChild.append(...(picture?[picture]:[]),words);
 const g=motion();
 if(g)g.fromTo(box,{opacity:0,y:20},{opacity:1,y:0,duration:.7,ease:'power3.out',clearProps:'opacity,transform'});
}
// a star on every photo in the album""")

# ------------------------------------------------------------------ the starred memories, as a timeline
i = s.index('function renderFavorites(){')
j = s.index('\nconst capsuleUrls=[];', i)
s = s[:i] + r"""function renderFavorites(){
 const favorites=recordsOf('star').filter(item=>{
  if(item.type!=='answer')return media.has(mediaKey(item.type,item.day,item.person));
  return rows.some(row=>row.day===item.day&&(row.mine?role:otherRole())===item.person&&(row.answer||row.hasAnswer));
 }).sort((a,b)=>b.day.localeCompare(a.day)||a.type.localeCompare(b.type));
 for(const url of memoryUrls.splice(0))URL.revokeObjectURL(url);
 onThisDaySign='';
 $('memoryTotal').textContent=favorites.length?String(favorites.length):'';
 if(!favorites.length){
  $('favoriteList').replaceChildren(element('p','Henüz yıldızlı anınız yok. Sevdiğiniz bir cevabı, fotoğrafı ya da çizimi ☆ ile işaretleyin; burada bir zaman çizelgesine dönüşsün.','muted memory-empty'));
  return;
 }
 const month=new Intl.DateTimeFormat('tr-TR',{month:'long',year:'numeric',timeZone:'UTC'});
 const labels={photo:'fotoğrafı',sketch:'çizimi',answer:'cevabı'};
 const nodes=[];let lastMonth='';
 for(const item of favorites){
  const heading=month.format(new Date(item.day+'T12:00:00Z'));
  if(heading!==lastMonth){nodes.push(element('h4',heading,'memory-month'));lastMonth=heading}
  const entry=element('button','','memory-item');entry.type='button';
  entry.onclick=()=>openResponseDay(item.day);
  const who=item.person===role?'Senin ':'Partnerinin ';
  const words=element('span','','memory-words');
  words.append(element('strong',who+labels[item.type]),element('span',format(item.day),'memory-date'));
  if(item.type==='answer'){
   const row=rows.find(each=>each.day===item.day&&(each.mine?role:otherRole())===item.person)||{};
   words.append(element('span','“'+questionFor(item.day)+'”','memory-question'),element('span',row.answer||'🔒 Kendi cevabını yazınca açılır.','memory-said'));
   entry.append(element('span','❝','memory-quote'),words);
  }else{
   const record=media.get(mediaKey(item.type,item.day,item.person));
   const img=element('img','','memory-thumb');img.alt='';img.loading='lazy';
   if(item.type==='photo'){img.src=URL.createObjectURL(record.blob);memoryUrls.push(img.src)}else img.src=sketchImage(record);
   if(record.caption)words.append(element('span',record.caption,'memory-said'));
   entry.append(img,words);
  }
  const react=reactionFor(item.day,item.person,item.type);
  if(react)entry.append(element('span',react,'memory-react'));
  entry.append(element('span','·  O günü aç','sr'));
  nodes.push(entry);
 }
 $('favoriteList').replaceChildren(...nodes);
}
""" + s[j:]

# only what is new in the list moves in; what was already there stays still
rep(" $('waitingList').replaceChildren(...items);\n const g=motion();\n if(g&&items.length)g.fromTo('#waitingList > *',{opacity:0,y:18},{opacity:1,y:0,duration:.55,stagger:.1,ease:'power3.out',clearProps:'opacity,transform'});",
    " const shown=new Set([...$('waitingList').children].map(node=>node.querySelector('strong')?.textContent));\n $('waitingList').replaceChildren(...items);\n const g=motion(),arriving=items.filter(node=>!shown.has(node.querySelector('strong')?.textContent));\n if(g&&arriving.length)g.fromTo(arriving,{opacity:0,y:18},{opacity:1,y:0,duration:.55,stagger:.1,ease:'power3.out',clearProps:'opacity,transform'});")

# ------------------------------------------------------------------ the bell: a reaction leads to what is waiting
rep("const inboxRoutes={flow:['responsesTab'],", "const inboxRoutes={react:['todayTab','waiting'],flow:['responsesTab'],")
rep("async function signOut(){\n const leaving=session;", "async function signOut(){\n setBadge(0);\n const leaving=session;")

# ------------------------------------------------------------------ styles
rep('</style>', (
    # streak
    '.streak-chip{position:relative;z-index:2;white-space:nowrap;display:inline-flex;align-items:center;gap:6px;margin-top:12px;min-height:40px;padding:8px 14px;border:1px solid #ffffff59;border-radius:999px;background:#ffffff26;color:#fff;font:650 13.5px/1.25 system-ui,sans-serif;text-align:left;cursor:pointer;backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px)}'
    '.streak-chip[hidden]{display:none}.streak-chip.lit{background:#ffffff3d;border-color:#ffd6a8a6}.streak-chip:focus-visible{outline:2px solid #fff;outline-offset:2px}'
    '.hero-cta+.streak-chip,.hero-cta[hidden]+.streak-chip{margin-left:0}.hero-copy .streak-chip{display:flex;width:fit-content}.hero-copy .streak-chip[hidden]{display:none}'
    '.streak-card{display:flex;align-items:center;gap:16px}.streak-card h3{margin:2px 0 4px}.streak-card p{margin:0}'
    '.streak-flame{flex:none;width:56px;height:56px;display:grid;place-items:center;border-radius:18px;background:#f4e9ef;font-size:28px;filter:grayscale(1);opacity:.55}'
    '.streak-card.lit .streak-flame{background:#ffe7cf;filter:none;opacity:1}'
    # on this day
    '.on-this-day{margin:0 0 24px;padding:16px;background:linear-gradient(135deg,#fff,#f8eef7);border:1px solid #ecd3e1}.on-this-day[hidden]{display:none}'
    '.memory-head{display:flex;align-items:center;gap:8px;margin-bottom:10px}.memory-head h2{flex:1;margin:0;font:600 19px var(--serif);color:var(--ink)}'
    '.memory-spark{color:var(--wine);font-size:18px}.memory-close{width:44px;height:44px;margin:-8px -8px -8px 0;border:0;border-radius:50%;background:none;color:var(--sub);font-size:24px;line-height:1;cursor:pointer}'
    '.memory-body{display:flex;gap:14px;align-items:flex-start}.memory-body .memory-thumb{width:92px;height:92px;border-radius:12px}'
    '.memory-words{display:flex;flex-direction:column;gap:3px;min-width:0;flex:1}.memory-date{margin:0;color:var(--sub);font-size:12.5px}'
    '.memory-question{margin:0;font:italic 15px/1.35 var(--serif);color:var(--wine)}.memory-said{margin:0;color:var(--ink);font-size:13.5px;line-height:1.4;overflow-wrap:anywhere}'
    '.memory-go{margin-top:8px;align-self:flex-start;min-height:44px}'
    # the timeline
    '.memories h3{display:flex;align-items:center;gap:8px}.memory-total{min-width:26px;height:26px;padding:0 8px;border-radius:13px;background:#fff0c7;color:#6b4500;font:700 13px/26px system-ui,sans-serif;text-align:center}.memory-total:empty{display:none}'
    '.memories-hint{margin-top:0}.memory-timeline{position:relative;display:flex;flex-direction:column;gap:10px;padding-left:18px;border-left:2px solid #f0dfb0;margin-left:6px}'
    '.memory-month{margin:8px 0 0 -18px;padding-left:18px;color:#8a5a00;font:700 12.5px system-ui,sans-serif;letter-spacing:.05em;text-transform:uppercase;position:relative}'
    '.memory-month::before{content:"★";position:absolute;left:-9px;top:-1px;width:16px;text-align:center;background:var(--paper);color:#c98a00;font-size:13px}'
    '.memory-item{position:relative;display:flex;align-items:center;gap:12px;width:100%;padding:10px;border:1px solid #f1e2ea;border-radius:16px;background:#fff;color:var(--ink);text-align:left;font:inherit;cursor:pointer}'
    '.memory-item:focus-visible{outline:2px solid var(--wine);outline-offset:2px}.memory-thumb{flex:none;width:64px;height:64px;border-radius:10px;object-fit:cover;background:#f7eef3}'
    '.memory-quote{flex:none;width:64px;height:64px;display:grid;place-items:center;border-radius:10px;background:#fff4cf;color:#c98a00;font:700 30px var(--serif)}'
    '.memory-item strong{font-size:14.5px}.memory-react{position:absolute;top:8px;right:10px;font-size:18px}.memory-empty{margin:0}'
    # reactions
    '.react-dd{margin:-4px 0 12px}.react-button{display:inline-flex;align-items:center;gap:5px;min-height:36px;min-width:44px;padding:5px 12px;border:1px solid #ecd3e1;border-radius:999px;background:#fff;color:var(--wine);font:600 13px system-ui,sans-serif;cursor:pointer;position:relative}'
    '.react-button::after{content:"";position:absolute;inset:-5px -2px}.react-button.on{background:#fff4f8;border-color:#e7b5cf;padding:3px 10px}.react-button.on .react-face{font-size:20px}'
    '.react-button:focus-visible{outline:2px solid var(--wine);outline-offset:2px}.react-face{font-size:16px;line-height:1}'
    '.react-badge{display:inline-grid;place-items:center;min-width:34px;height:34px;padding:0 4px;border-radius:999px;background:#fff4f8;border:1px solid #f1d4e3;font-size:19px;line-height:1}'
    '.moment-pair .react-button,.moment-pair .react-badge{margin-top:8px}'
    '.polaroid .react-button.on-photo,.polaroid .react-badge.on-photo{position:absolute;top:10px;left:10px;z-index:2;width:auto;height:44px;min-height:44px;min-width:44px;border-radius:999px;padding:0 12px;background:#fffffff0;border:0;box-shadow:0 3px 10px #0000002e;color:var(--wine)}'
    '.polaroid .react-badge.on-photo{padding:0 8px}'
    '.react-picker{position:fixed;z-index:60;display:flex;gap:2px;padding:6px;border-radius:999px;background:#fff;border:1px solid #ecd3e1;box-shadow:0 14px 34px #3a1a3240}.react-picker[hidden]{display:none}'
    '.react-choice{width:44px;height:44px;border:0;border-radius:50%;background:none;font-size:25px;line-height:1;cursor:pointer;transition:transform .2s}'
    '.react-choice:hover,.react-choice:focus-visible{transform:scale(1.18);background:#f8e2ee;outline:none}.react-choice.on{background:#f8e2ee;box-shadow:inset 0 0 0 2px var(--wine)}'
    '@media (max-width:380px){.react-choice{width:38px;height:38px;font-size:22px}}'
    # dark
    ':root[data-theme=dark] .on-this-day{background:linear-gradient(135deg,#211a24,#2a1d2a);border-color:#3a2b37}:root[data-theme=dark] .memory-question{color:#f2a7c6}'
    ':root[data-theme=dark] .memory-item{background:#211a24;border-color:#3a2b37}:root[data-theme=dark] .memory-timeline{border-color:#5a4a22}:root[data-theme=dark] .memory-month{color:#f3d48a}'
    ':root[data-theme=dark] .memory-quote{background:#3a3016;color:#f3d48a}:root[data-theme=dark] .memory-thumb{background:#2a2030}:root[data-theme=dark] .memory-total{background:#5a4512;color:#fff2c9}'
    ':root[data-theme=dark] .streak-flame{background:#2a2030}:root[data-theme=dark] .streak-card.lit .streak-flame{background:#4a2e1a}'
    ':root[data-theme=dark] .react-button{background:#211a24;border-color:#4a3542;color:#f2a7c6}:root[data-theme=dark] .react-button.on,:root[data-theme=dark] .react-badge{background:#3a2433;border-color:#5a3a4c}'
    ':root[data-theme=dark] .polaroid .react-button.on-photo,:root[data-theme=dark] .polaroid .react-badge.on-photo{background:#1f1822f0;color:#f2a7c6}'
    ':root[data-theme=dark] .react-picker{background:#211a24;border-color:#4a3542;box-shadow:0 14px 34px #000a}:root[data-theme=dark] .react-choice:hover,:root[data-theme=dark] .react-choice:focus-visible,:root[data-theme=dark] .react-choice.on{background:#3a2433}'
    '</style>'))

open(dst, 'w', encoding='utf-8').write(s)
print('bond ok', len(s))
