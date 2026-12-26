"""v21: dokunuşlar (sarıl / öp / aklımdasın / özledim), Unutma beni, anı haritası, uygulama kilidi.
usage: r21.py <new20.html> <new21.html> <version>"""
import sys, re
src, out, V = sys.argv[1:4]
s = open(src, encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:120])
    s = s.replace(old, new)

# ---------------------------------------------------------------- the lock covers the page before anything else paints
rep('<body>', '<body><script>try{if(localStorage.getItem("ikimize-ait-kilit"))document.documentElement.classList.add("ia-locked")}catch(e){}</script>')

# ---------------------------------------------------------------- markup
TOUCH_CARD = ('<section class="touch-card" id="touchCard" aria-labelledby="touchTitle" hidden>'
              '<p class="touch-title" id="touchTitle">Ona bir dokunuş gönder</p><div class="touch-row" id="touchRow"></div></section>')
rep('<section class="card quest-card" id="questCard"', TOUCH_CARD + '<section class="card quest-card" id="questCard"')
rep('<div class="love-chips" id="loveChips"', '<div class="touch-row chat-touch" id="chatTouch" aria-label="Dokunuş gönder"></div><div class="love-chips" id="loveChips"')

ABOUT = ('<section class="card about-card" id="aboutCard" aria-labelledby="aboutTitle" hidden>'
         '<div class="step">📝 Unutma beni</div><h3 id="aboutTitle">Birbirinizi ezbere bilin</h3>'
         '<p class="muted">Beden, sevdiği çiçek, kahve siparişi, istekleri… Hediye ve sürprizler için hep elinizin altında.</p>'
         '<div class="mini-seg" id="aboutSeg" role="group" aria-label="Unutma beni bölümleri">'
         '<button type="button" data-k="theirs" aria-pressed="true">Onun listesi</button>'
         '<button type="button" data-k="mine" aria-pressed="false">Benim listem</button>'
         '<button type="button" data-k="notes" aria-pressed="false">Notlarım 🔒</button></div>'
         '<div class="about-pane" id="aboutTheirs"></div><div class="about-pane" id="aboutMine" hidden></div>'
         '<div class="about-pane" id="aboutNotes" hidden></div><p class="creative-small" id="aboutStatus" role="status"></p></section>')
rep('<section class="card extras-card backup-info" id="accountCard"', ABOUT + '<section class="card extras-card backup-info" id="accountCard"')

MAP = ('<section class="card map-card" id="mapCard" aria-labelledby="mapTitle" hidden>'
       '<div class="step">📍 Anı haritası</div><h3 id="mapTitle">Birlikte gittiğimiz yerler</h3>'
       '<p class="muted">Gittiğiniz yerleri fotoğraflarıyla ekleyin; o günün kareleri de yanında dursun. Haritaya dokunarak da yer seçebilirsiniz.</p>'
       '<div class="map-box" id="mapBox" aria-label="Anı haritası"></div>'
       '<div class="map-actions"><button type="button" class="action" id="placeAdd">+ Yer ekle</button><span class="map-count" id="mapCount"></span></div>'
       '<div class="place-list" id="placeList"></div></section>')
rep('<section class="card extras-card" id="monthOverview"', MAP + '<section class="card extras-card" id="monthOverview"')

LOCK_CARD = ('<section class="card extras-card lock-card" id="lockCard"><div class="step">🔒 Gizlilik</div><h3>Uygulama kilidi</h3>'
             '<p class="muted" id="lockState">Kilit kapalı. Telefonun başkasının elindeyken mesajlarınız ve fotoğraflarınız görünmesin istersen bir PIN belirle.</p>'
             '<div class="lock-actions" id="lockActions"></div>'
             '<label class="lock-when" id="lockWhenRow" hidden>Kilitlensin <select id="lockWhen"><option value="0">uygulamadan çıkınca hemen</option>'
             '<option value="60000">1 dakika sonra</option><option value="300000">5 dakika sonra</option></select></label>'
             '<p class="creative-small" id="lockStatus" role="status"></p></section>')
m = re.search(r'<section class="card extras-card help-card">.*?</section>', s, re.S)
assert m
s = s[:m.end()] + LOCK_CARD + s[m.end():]

DIALOGS = ('<dialog id="placeDialog" class="quiz-dialog place-dialog" aria-labelledby="placeTitle">'
           '<h3 id="placeTitle">Haritaya yer ekle</h3>'
           '<div class="place-search"><input type="search" id="placeQuery" placeholder="Yer ara: ör. Uluwatu, Galata Kulesi" autocomplete="off" enterkeyhint="search">'
           '<button type="button" class="quiz-back" id="placeFind">Ara</button></div>'
           '<button type="button" class="place-here" id="placeHere">📍 Şu an bulunduğum yer</button>'
           '<div class="place-results" id="placeResults"></div>'
           '<div class="place-form" id="placeForm" hidden><p class="place-picked" id="placePicked"></p>'
           '<label>Adı<input type="text" id="placeName" maxlength="80"></label>'
           '<label>Tarih<input type="date" id="placeDay"></label>'
           '<label>Küçük bir not (isteğe bağlı)<textarea id="placeNote" maxlength="300" rows="2" placeholder="ör. İlk gün batımımız"></textarea></label>'
           '<div class="place-pics" id="placePics"></div>'
           '<label class="place-addpic">📷 Fotoğraf ekle<input type="file" id="placePicInput" accept="image/*" multiple hidden></label></div>'
           '<p class="creative-small" id="placeStatus" role="status"></p>'
           '<div class="tour-actions"><button type="button" class="quiz-back" id="placeCancel">Vazgeç</button>'
           '<button type="button" class="action" id="placeSave" disabled>Kaydet</button></div></dialog>'
           '<dialog id="placeView" class="quiz-dialog place-view" aria-labelledby="pvTitle">'
           '<div class="pv-head"><div><h3 id="pvTitle"></h3><p class="pv-sub" id="pvSub"></p></div>'
           '<button type="button" class="pv-close" id="pvClose" aria-label="Kapat">✕</button></div>'
           '<div class="pv-body" id="pvBody"></div>'
           '<div class="pv-ask" id="pvAsk" hidden><div class="pv-ask-card" role="alertdialog" aria-labelledby="pvAskText">'
           '<p class="pv-ask-icon" aria-hidden="true">🗑️</p><p id="pvAskText"></p>'
           '<div class="pv-ask-btns"><button type="button" class="quiz-back" id="pvAskNo">Vazgeç</button>'
           '<button type="button" class="action pv-ask-yes" id="pvAskYes">Sil</button></div></div></div></dialog>'
           '<dialog id="lockScreen" class="lock-screen" aria-label="Uygulama kilidi">'
           '<img class="lock-logo" src="icon-192.png" alt="" width="84" height="84">'
           '<p class="lock-title" id="lockTitle">İkimize Ait</p><p class="lock-sub" id="lockSub">Kilidi açmak için PIN’ini gir</p>'
           '<div class="lock-dots" id="lockDots" aria-hidden="true"><i></i><i></i><i></i><i></i></div>'
           '<p class="lock-msg" id="lockMsg" role="alert"></p>'
           '<div class="lock-pad" id="lockPad"></div>'
           '<div class="lock-foot"><button type="button" class="lock-link" id="lockForgot">PIN’imi unuttum</button>'
           '<button type="button" class="lock-link" id="lockCancel" hidden>Vazgeç</button></div></dialog>'
           '<div class="touch-show" id="touchShow" hidden><div class="touch-hearts" id="touchHearts" aria-hidden="true"></div>'
           '<div class="touch-big" id="touchBig" aria-hidden="true"></div><p class="touch-text" id="touchText" role="status"></p>'
           '<p class="touch-back-title">Karşılık ver</p><div class="touch-row" id="touchBack"></div></div>')
rep('<p class="xp-toast" id="xpToast"', DIALOGS + '<p class="xp-toast" id="xpToast"')


# ---------------------------------------------------------------- the game: change your answer until the question closes
rep("""   if(run.picks[i]!==null)return;
   const slot=gameLine(run)[i],t=sNow()-slot.open;if(sNow()>=slot.rev)return;
   run.picks[i]=String(orig);run.secs[i]=Math.min(10,Math.max(0,Math.round(t/1000)));
   for(const x of opts.children){x.disabled=true;x.classList.toggle('chosen',x===b)}
   document.querySelector('.game-status').textContent='Seçimin kilitlendi. '+otherName()+' de cevaplayınca açılacak.';""",
"""   if(run.phase!=='ask'||run.picks[i]===String(orig))return;
   const slot=gameLine(run)[i],t=sNow()-slot.open;if(sNow()>=slot.rev)return;
   const changed=run.picks[i]!==null;
   run.picks[i]=String(orig);run.secs[i]=Math.min(10,Math.max(0,Math.round(t/1000)));
   for(const x of opts.children)x.classList.toggle('chosen',x===b);
   try{navigator.vibrate?.(15)}catch{}
   document.querySelector('.game-status').textContent=(changed?'Cevabın değişti. ':'Seçimin kaydedildi. ')+'Süre bitene kadar başka bir şıkka dokunarak değiştirebilirsin.';""")
rep("""    $('gameStep').textContent='Soru '+(i+1)+'/10 · '+Math.ceil(rest/1000)+' sn';""",
"""    $('gameStep').textContent='Soru '+(i+1)+'/10 · '+Math.ceil(rest/1000)+' sn';
    if(Number(live?.attempt===run.attempt?live?.picks?.at?.[i]:0)>0&&run.picks[i]!==null){const st=document.querySelector('.game-status');const msg='İkiniz de cevapladınız ✓ '+Math.ceil(rest/1000)+' sn içinde açılıyor, istersen hâlâ değiştirebilirsin.';if(st&&st.textContent!==msg)st.textContent=msg}""")


# ---------------------------------------------------------------- voice notes: a plain audio type, a size check, and warnings that go away
rep("type?{mimeType:type,audioBitsPerSecond:48000}:undefined", "type?{mimeType:type,audioBitsPerSecond:32000}:undefined")
rep("""  const blob=new Blob(recChunks,{type:(recChunks[0].type||type||'audio/webm')});
  const reader=new FileReader();
  reader.onload=()=>sendMedia('voice',String(reader.result),'',null);""",
"""  const plain=t=>String(t||'').split(';')[0].trim().toLowerCase().replace(/^video\\//,'audio/');
  const okType=t=>/^audio\\/(mp4|webm|ogg|mpeg|aac|x-m4a)$/.test(t);
  const base=[plain(recChunks[0].type),plain(type)].find(okType)||(/iPhone|iPad|Macintosh/.test(navigator.userAgent)?'audio/mp4':'audio/webm');
  const blob=new Blob(recChunks,{type:base});
  if(blob.size<200){$('loveStatus').textContent='Ses kaydedilemedi. Mikrofonu kontrol edip tekrar dene.';return}
  if(blob.size>2100000){$('loveStatus').textContent='Kayıt çok uzun oldu. Biraz daha kısa bir sesli mesaj dene.';return}
  const reader=new FileReader();
  reader.onload=()=>{const url=String(reader.result).replace(/^data:[^,]*?;base64,/,'data:'+base+';base64,');sendMedia('voice',url,'',null)};
  reader.onerror=()=>{$('loveStatus').textContent='Ses kaydı okunamadı. Tekrar dene.'};""")


# ---------------------------------------------------------------- the message box and the keyboard: shift the sheet only as far as the phone has not
rep("""function fitChat(){
 const vv=window.visualViewport,root=document.documentElement;
 if(!vv||!chatOpen()){root.style.removeProperty('--vvh');root.style.removeProperty('--vvt');return}
 root.style.setProperty('--vvh',Math.round(vv.height)+'px');
 root.style.setProperty('--vvt',Math.round(vv.offsetTop)+'px');
}""","""// Messages is its own screen: not a layer over the home page, so nothing of the home page can show under it
{
 const cs=$('chatSheet');
 cs.showModal=function(){if(!this.open)HTMLDialogElement.prototype.show.call(this)};
}
const chatAnchor=document.createElement('div');
chatAnchor.style.cssText='position:absolute;top:0;left:0;width:1px;height:1px;pointer-events:none;visibility:hidden';
document.body.prepend(chatAnchor);
let fitUntil=0,preUntil=0;
// Before the keyboard opens, the box is lifted to the middle of the screen: the phone then has no reason to
// slide the whole screen up, and when the keyboard is in place the box is set right on top of it.
$('loveText').addEventListener('pointerdown',()=>{
 if(document.activeElement===$('loveText')||innerWidth>=700)return;
 preUntil=Date.now()+1500;
 document.documentElement.style.setProperty('--vvh',Math.round(innerHeight*0.5)+'px');
 document.documentElement.style.setProperty('--vvt','0px');
 fitChatSoon();
},{passive:true});
function fitChat(){
 const vv=window.visualViewport,root=document.documentElement,sheet=$('chatSheet');
 if(!vv||!chatOpen()){root.style.removeProperty('--vvh');root.style.removeProperty('--vvt');return}
 const typing=document.activeElement===$('loveText');
 const keyboard=vv.height<innerHeight-80;
 if(!keyboard||!typing){
  if(Date.now()<preUntil)return;          // the keyboard is still on its way
  root.style.removeProperty('--vvh');root.style.setProperty('--vvt','0px');chatProbe();return
 }
 preUntil=0;
 root.style.setProperty('--vvh',Math.round(vv.height)+'px');
 // if the phone still slid the screen, follow it: measure how far the sheet is carried, never shift twice
 root.style.setProperty('--vvt','0px');
 let moved=0;try{moved=new DOMMatrixReadOnly(getComputedStyle(sheet).transform).m42||0}catch{}
 const carried=(sheet.getBoundingClientRect().top-moved)-(chatAnchor.getBoundingClientRect().top+scrollY);
 const shift=Math.max(0,Math.min(vv.offsetTop,vv.offsetTop-carried));
 root.style.setProperty('--vvt',Math.round(shift)+'px');
 chatProbe(carried,shift);
}
// while the keyboard comes and goes the phone moves the screen in steps: follow it for a moment
function fitChatSoon(){
 fitUntil=Date.now()+1600;
 const step=()=>{fitChat();if(Date.now()<fitUntil)requestAnimationFrame(step)};
 requestAnimationFrame(step);
}
$('loveText').addEventListener('focus',fitChatSoon);
$('loveText').addEventListener('blur',fitChatSoon);
if(window.visualViewport)visualViewport.addEventListener('resize',fitChatSoon);
// five taps on the title show what the phone reports, for when a screen still looks wrong
let probeOn=false,probeTaps=0,probeAt=0;
function chatProbe(carried=0,shift=0){
 if(!probeOn)return;
 const vv=window.visualViewport,r=$('chatSheet').getBoundingClientRect(),i=$('loveText').getBoundingClientRect();
 let box=$('chatProbe');if(!box){box=element('p','','chat-probe');box.id='chatProbe';$('chatSheet').append(box)}
 box.textContent='vv '+Math.round(vv?.height||0)+'/'+Math.round(vv?.offsetTop||0)+' · win '+innerHeight+' · y '+Math.round(scrollY)+' · sheet '+Math.round(r.top)+'/'+Math.round(r.height)+' · box '+Math.round(i.bottom)+' · c '+Math.round(carried)+' s '+Math.round(shift);
}
$('chatTitle').addEventListener('click',()=>{const now=Date.now();probeTaps=now-probeAt<600?probeTaps+1:1;probeAt=now;if(probeTaps>=5){probeOn=!probeOn;probeTaps=0;if(!probeOn)$('chatProbe')?.remove();else fitChat()}});""")

# the long pages get their new parts
rep("{name:'Gökyüzü',sel:['.sky','#streakCard','#weekCard','#frequencyCard']},",
    "{name:'Gökyüzü',sel:['.sky','#streakCard','#weekCard','#frequencyCard']},\n {name:'Harita',sel:['#mapCard']},")
rep("{name:'Hayaller',sel:['#jarCard','#plansSection']},",
    "{name:'Hayaller',sel:['#jarCard','#plansSection']},\n {name:'Unutma beni',sel:['#aboutCard']},")

# ---------------------------------------------------------------- script
JS = r"""
// ==== güncelleme 21 ====
// ---- touches: one tap, the other phone shows it (and buzzes where the phone allows it)
const touchKinds=[
 {k:'hug',e:'🤗',label:'Sarıl',sent:'Sarılman gitti 🤗',got:'sana sarıldı'},
 {k:'kiss',e:'😘',label:'Öp',sent:'Öpücüğün gitti 😘',got:'sana bir öpücük gönderdi'},
 {k:'think',e:'💭',label:'Aklımdasın',sent:'Aklında olduğunu bildi 💭',got:'seni düşünüyor'},
 {k:'miss',e:'🥺',label:'Özledim',sent:'Özlediğini bildi 🥺',got:'seni özledi'}];
const touchKey=()=>'ikimize-ait-dokunus-'+(cloudStatus?.space||'')+'-'+role;
let touchBusy=0,touchSeen=null,touchLoading=false;
function touchButtons(box,small){
 box.replaceChildren(...touchKinds.map(t=>{const b=element('button','','touch-btn');b.type='button';b.dataset.k=t.k;
  b.append(element('span',t.e,'touch-e'),element('span',t.label,'touch-l'));b.onclick=()=>sendTouch(t,b);return b}));
}
async function sendTouch(t,btn){
 if(!cloudMode||!cloudStatus?.together||Date.now()-touchBusy<700)return;
 touchBusy=Date.now();
 btn.classList.remove('pop');void btn.offsetWidth;btn.classList.add('pop');
 const r=btn.getBoundingClientRect();floatEmoji(t.e,r.left+r.width/2,r.top);
 try{navigator.vibrate?.(30)}catch{}
 try{
  await rpc('ia_touch_send',{p_kind:t.k});
  xpToast(t.sent);
  callNotifier({action:'notify',kind:'touch:'+t.k}).catch(()=>{});
  xpSoon();
 }catch(e){xpToast(e.api?e.message:'Gönderilemedi. İnternetini kontrol et.')}
}
// an open sheet (the chat) sits above the page: what must be seen goes inside it
const topHost=()=>[...document.querySelectorAll('dialog[open]')].filter(d=>d.id!=='lockScreen').pop()||document.body;
function floatEmoji(e,x,y){
 const n=element('span',e,'touch-fly');n.style.left=x+'px';n.style.top=y+'px';topHost().append(n);
 setTimeout(()=>n.remove(),1300);
}
function showTouch(item,name,more){
 const t=touchKinds.find(x=>x.k===item.kind)||touchKinds[0];
 const box=$('touchShow');
 const host=topHost();if(box.parentNode!==host)host.append(box);
 $('touchBig').textContent=t.e;
 $('touchText').textContent=(name||'Sevgilin')+' '+t.got+(more?' · +'+more+' dokunuş daha':'');
 const hearts=$('touchHearts');hearts.replaceChildren();
 const set=item.kind==='kiss'?['💋','❤️','💕']:item.kind==='hug'?['🤍','💞','💗']:item.kind==='miss'?['🥺','💗','✨']:['💭','💗','✨'];
 for(let i=0;i<16;i++){const h=element('span',set[i%set.length],'heart');h.style.left=(4+Math.random()*92)+'%';h.style.animationDelay=(Math.random()*1.2)+'s';h.style.fontSize=(18+Math.random()*22)+'px';hearts.append(h)}
 box.hidden=false;box.classList.remove('on');void box.offsetWidth;box.classList.add('on');
 try{navigator.vibrate?.(item.kind==='kiss'?[40,60,40]:item.kind==='hug'?[120,80,120]:[60,40,60])}catch{}
 clearTimeout(showTouch.t);showTouch.t=setTimeout(hideTouch,4200);
}
function hideTouch(){$('touchShow').hidden=true;$('touchShow').classList.remove('on')}
$('touchShow').addEventListener('click',e=>{if(!e.target.closest('.touch-btn'))hideTouch()});
async function loadTouches(){
 if(touchLoading||!cloudMode||!cloudStatus?.together||!ready)return;
 touchLoading=true;
 try{
  if(touchSeen===null){try{touchSeen=Number(localStorage.getItem(touchKey()))||0}catch{touchSeen=0}}
  const r=await rpc('ia_touch_new',{p_after:touchSeen});
  const items=(r?.items||[]).filter(x=>Date.now()-x.at<30*60*1000);
  if(items.length&&!document.hidden&&!$('lockScreen').open){const last=items[items.length-1];showTouch(last,r.name,items.length-1)}
  touchSeen=Math.max(touchSeen,Number(r?.last)||0);
  try{localStorage.setItem(touchKey(),String(touchSeen))}catch{}
 }catch{}
 finally{touchLoading=false}
}
function renderTouchCard(){$('touchCard').hidden=!(cloudMode&&cloudStatus?.together&&ready)}
touchButtons($('touchRow'));touchButtons($('chatTouch'));touchButtons($('touchBack'));

// ---- Unutma beni
const aboutGroups=[
 {title:'Beden ve ölçüler',icon:'👕',fields:[['ust','Üst beden','ör. M'],['alt','Alt beden','ör. 38'],['ayakkabi','Ayakkabı numarası','ör. 39'],['yuzuk','Yüzük ölçüsü','ör. 14'],['olcu','Diğer ölçüler','ör. kemer 85']]},
 {title:'Sevdiklerim',icon:'💐',fields:[['cicek','Çiçek','ör. papatya'],['renk','Renk','ör. lila'],['yemek','Yemek','ör. mantı'],['tatli','Tatlı','ör. sufle'],['icecek','İçecek','ör. limonata'],['kahve','Kahve siparişim','ör. yulaf sütlü latte'],['koku','Parfüm / koku',''],['muzik','Müzik / sanatçı',''],['film','Film / dizi',''],['mekan','Mekân','ör. sahil kafesi'],['hobi','Hobi','']]},
 {title:'Sevmediklerim',icon:'🙅',fields:[['sevmez','Sevmediğim şeyler','ör. kalabalık, kişniş'],['yiyemem','Yiyemediğim / alerjim','']]}];
let about=null,aboutTab='theirs',aboutTimer=0,aboutDraft=null;
async function loadAbout(){
 if(!cloudMode||!cloudStatus?.together||!ready){renderAbout();return}
 try{about=await rpc('ia_about_get')}catch{}
 renderAbout();
}
function aboutName(){return about?.name||'Sevgilin'}
function renderAbout(){
 const card=$('aboutCard');card.hidden=!(cloudMode&&cloudStatus?.together&&ready&&about);
 if(card.hidden)return;
 for(const b of $('aboutSeg').children)b.setAttribute('aria-pressed',String(b.dataset.k===aboutTab));
 $('aboutTheirs').hidden=aboutTab!=='theirs';$('aboutMine').hidden=aboutTab!=='mine';$('aboutNotes').hidden=aboutTab!=='notes';
 if(aboutTab==='theirs')renderAboutTheirs();
 if(aboutTab==='mine'&&!$('aboutMine').contains(document.activeElement))renderAboutMine();
 if(aboutTab==='notes')renderAboutNotes();
}
function renderAboutTheirs(){
 const d=about.theirs||{},box=$('aboutTheirs'),nodes=[];
 let any=false;
 for(const g of aboutGroups){
  const rows=g.fields.filter(([k])=>String(d[k]||'').trim());
  if(!rows.length)continue;any=true;
  const sec=element('div','','about-group');sec.append(element('h4',g.icon+' '+g.title));
  for(const [k,label] of rows){const r=element('div','','about-row');r.append(element('span',label,'ab-k'),element('span',String(d[k]),'ab-v'));sec.append(r)}
  nodes.push(sec);
 }
 const wish=(Array.isArray(d.istek)?d.istek:[]).filter(Boolean);
 if(wish.length){any=true;const sec=element('div','','about-group');sec.append(element('h4','🎁 İstekleri ve hediye fikirleri'));const ul=element('ul','','about-wish');for(const w of wish)ul.append(element('li',w));sec.append(ul);nodes.push(sec)}
 if(!any){
  const empty=element('div','','about-empty');
  empty.append(element('p',aboutName()+' listesini henüz doldurmadı.'));
  const ask=element('button','Doldurmasını iste ♡','action');ask.type='button';
  ask.onclick=()=>{notifyPartner('aboutAsk');ask.disabled=true;ask.textContent='Haber verdik ✓'};
  empty.append(ask);nodes.push(empty);
 }else if(about.theirsAt)nodes.push(element('p','Son güncelleme: '+new Date(about.theirsAt).toLocaleDateString('tr-TR',{day:'numeric',month:'long'}),'creative-small'));
 box.replaceChildren(...nodes);
}
function renderAboutMine(){
 const d={...(about.mine||{})},box=$('aboutMine'),nodes=[];
 aboutDraft=d;
 nodes.push(element('p',aboutName()+' bu listeyi görebilir. Yazdıkça kendiliğinden kaydedilir.','creative-small'));
 for(const g of aboutGroups){
  const sec=element('div','','about-group');sec.append(element('h4',g.icon+' '+g.title));
  for(const [k,label,ph] of g.fields){
   const l=element('label','','about-field');const i=element('input');i.type='text';i.maxLength=120;i.value=d[k]||'';i.placeholder=ph||'';
   i.oninput=()=>{aboutDraft[k]=i.value.trim();saveAboutSoon()};
   l.append(element('span',label),i);sec.append(l);
  }
  nodes.push(sec);
 }
 const sec=element('div','','about-group');sec.append(element('h4','🎁 İsteklerim ve hediye fikirleri'));
 const list=element('ul','','about-wish edit');
 const wishes=()=>Array.isArray(aboutDraft.istek)?aboutDraft.istek:(aboutDraft.istek=[]);
 const draw=()=>{list.replaceChildren(...wishes().map((w,ix)=>{const li=element('li');li.append(element('span',w));const x=element('button','✕','ab-x');x.type='button';x.setAttribute('aria-label','Sil');x.onclick=()=>{wishes().splice(ix,1);draw();saveAboutSoon(0)};li.append(x);return li}))};
 draw();
 const add=element('div','','about-add');const inp=element('input');inp.type='text';inp.maxLength=120;inp.placeholder='ör. Polaroid fotoğraf makinesi';
 const btn=element('button','Ekle','quiz-back');btn.type='button';
 const push=()=>{const v=inp.value.trim();if(!v||wishes().length>=30)return;wishes().push(v);inp.value='';draw();saveAboutSoon(0)};
 btn.onclick=push;inp.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();push()}};
 add.append(inp,btn);sec.append(list,add);nodes.push(sec);
 box.replaceChildren(...nodes);
}
function saveAboutSoon(ms=900){
 clearTimeout(aboutTimer);$('aboutStatus').textContent='Kaydediliyor…';
 aboutTimer=setTimeout(async()=>{
  try{about=await rpc('ia_about_set',{p_data:aboutDraft});$('aboutStatus').textContent='Kaydedildi ✓';setTimeout(()=>{if($('aboutStatus').textContent==='Kaydedildi ✓')$('aboutStatus').textContent=''},1800)}
  catch(e){$('aboutStatus').textContent=e.api?e.message:'Kaydedilemedi. İnternetini kontrol et.'}
 },ms);
}
function renderAboutNotes(){
 const notes=Array.isArray(about.notes)?about.notes:[],box=$('aboutNotes');
 const nodes=[element('p','Bu notları yalnızca sen görürsün. '+aboutName()+' hakkında fark ettiğin küçük şeyleri buraya yaz: “o kafedeki çikolatalı keki çok sevdi” gibi.','creative-small')];
 const add=element('div','','about-add');const ta=element('textarea');ta.rows=2;ta.maxLength=200;ta.placeholder='Bir not yaz…';
 const btn=element('button','Ekle','action');btn.type='button';
 btn.onclick=async()=>{const v=ta.value.trim();if(!v)return;btn.disabled=true;
  try{about=await rpc('ia_about_set',{p_notes:[{t:v,at:Date.now()},...notes].slice(0,100)});ta.value='';renderAboutNotes()}catch(e){$('aboutStatus').textContent=e.api?e.message:'Kaydedilemedi.'}
  btn.disabled=false};
 add.append(ta,btn);nodes.push(add);
 const ul=element('ul','','about-notes');
 notes.forEach((n,ix)=>{const li=element('li');li.append(element('span',n.t),element('small',new Date(n.at).toLocaleDateString('tr-TR',{day:'numeric',month:'short'})));
  const x=element('button','✕','ab-x');x.type='button';x.setAttribute('aria-label','Notu sil');
  x.onclick=async()=>{try{about=await rpc('ia_about_set',{p_notes:notes.filter((_,j)=>j!==ix)});renderAboutNotes()}catch{}};
  li.append(x);ul.append(li)});
 if(notes.length)nodes.push(ul);
 box.replaceChildren(...nodes);
}
for(const b of $('aboutSeg').children)b.onclick=()=>{aboutTab=b.dataset.k;renderAbout()};

// ---- the map of the places you two went to
let places=[],mapObj=null,mapLayer=null,leafletLoading=null,placePick=null,placeMarkers=new Map();
function loadLeaflet(){
 if(window.L)return Promise.resolve();
 if(leafletLoading)return leafletLoading;
 leafletLoading=new Promise((res,rej)=>{
  const css=document.createElement('link');css.rel='stylesheet';css.href='leaflet/leaflet.css';document.head.append(css);
  const js=document.createElement('script');js.src='leaflet/leaflet.js';js.onload=()=>res();js.onerror=()=>{leafletLoading=null;rej(Error('Harita yüklenemedi.'))};document.head.append(js);
 });
 return leafletLoading;
}
async function loadPlaces(){
 if(!cloudMode||!cloudStatus?.together||!ready){renderPlaces();return}
 try{places=await rpc('ia_places')||[]}catch{}
 renderPlaces();
}
const placeDate=d=>new Date(d+'T12:00:00').toLocaleDateString('tr-TR',{day:'numeric',month:'long',year:'numeric'});
function renderPlaces(){
 if(viewing!==null&&$('placeView').open){const np=places.find(x=>x.id===viewing);if(!np)$('placeView').close();else if(!$('pvBody').querySelector('.pv-add.busy'))openPlaceView(np)}
 const card=$('mapCard');card.hidden=!(cloudMode&&cloudStatus?.together&&ready);
 if(card.hidden)return;
 $('mapCount').textContent=places.length?places.length+' yer':'';
 $('placeList').replaceChildren(...(places.length?places.map(p=>{const b=element('button','','place-row');b.type='button';
  const pin=element('span',(p.photos||[]).length?'':'📍','pr-pin');if((p.photos||[]).length){pin.classList.add('pr-thumb');picThumb(p.photos[0].p,pin)}
  b.append(pin,element('span',p.name,'pr-name'),element('small',placeDate(p.day)+((p.photos||[]).length?' · 📷 '+p.photos.length:''),'pr-day'));
  b.onclick=()=>focusPlace(p);return b}):[element('p','Henüz yer yok. İlk yerinizi ekleyin: tanıştığınız kafe, ilk tatiliniz, en sevdiğiniz sahil…','creative-small')]));
 if(!card.classList.contains('seg-off'))drawMap();
}
async function drawMap(){
 const box=$('mapBox');
 if(box.offsetParent===null)return;
 try{await loadLeaflet()}catch{box.replaceChildren(element('p','Harita yüklenemedi. İnternetini kontrol et.','creative-small'));return}
 if(!mapObj){
  mapObj=L.map(box,{zoomControl:true,attributionControl:true,worldCopyJump:true}).setView([20,40],2);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> katkıda bulunanlar'}).addTo(mapObj);
  mapLayer=L.layerGroup().addTo(mapObj);
  mapObj.on('click',e=>openPlace({lat:e.latlng.lat,lng:e.latlng.lng,name:''}));
  mapObj._fitted=false;
 }
 setTimeout(()=>mapObj.invalidateSize(),60);
 mapLayer.clearLayers();placeMarkers.clear();
 const icon=L.divIcon({className:'heart-pin',html:'<span><b>♥</b></span>',iconSize:[34,34],iconAnchor:[17,32],popupAnchor:[0,-30]});
 for(const p of places){const mk=L.marker([p.lat,p.lng],{icon}).addTo(mapLayer);mk.on('click',()=>openPlaceView(p));placeMarkers.set(p.id,mk)}
 if(places.length&&!mapObj._fitted){mapObj._fitted=true;const b=L.latLngBounds(places.map(p=>[p.lat,p.lng]));mapObj.fitBounds(b.pad(.3),{maxZoom:13})}
}
const placeImgs=new Map();
function placeImg(path){
 if(!placeImgs.has(path))placeImgs.set(path,storeGet(path).then(b=>URL.createObjectURL(b)).catch(e=>{placeImgs.delete(path);throw e}));
 return placeImgs.get(path);
}
function zoomPic(src){const view=element('button','','photo-zoom');view.type='button';view.setAttribute('aria-label','Fotoğrafı kapat');const big=element('img');big.src=src;big.alt='Yerin fotoğrafı';view.append(big);view.style.zIndex='300';view.onclick=()=>view.remove();topHost().append(view)}
function picThumb(path,box){
 const img=element('img');img.alt='Bu yerin fotoğrafı';img.className='pp-wait';box.append(img);
 placeImg(path).then(src=>{img.src=src;img.className='';img.onclick=()=>zoomPic(src)}).catch(()=>{img.remove()});
 return img;
}
async function addPlacePics(p,files,status,quiet=false){
 const list=[...files].slice(0,8-(p.photos||[]).length);
 if(!list.length){status.textContent='Bir yere en çok 8 fotoğraf eklenebilir.';return false}
 const paths=[];
 for(const [i,f] of list.entries()){
  status.textContent='Fotoğraf yükleniyor '+(i+1)+'/'+list.length+'…';
  try{
   const blob=await (await fetch(await shrinkImage(f))).blob();
   const stored=await storePut(blob,true);
   if(!stored)throw Error('store');
   const path=stored.slice(6);placeImgs.set(path,Promise.resolve(URL.createObjectURL(blob)));paths.push(path);
  }catch{status.textContent='Bir fotoğraf yüklenemedi. JPEG ya da PNG deneyebilirsin.';break}
 }
 if(!paths.length)return false;
 places=await rpc('ia_place_photo_add',{p_id:p.id,p_paths:paths});
 if(!quiet)notifyPartner('placePhoto:'+p.id+':'+paths.length);
 status.textContent='';return true;
}
function askPlace(text,yes,onYes){
 const box=$('pvAsk');
 $('pvAskText').textContent=text;$('pvAskYes').textContent=yes;
 $('pvAskYes').onclick=async()=>{$('pvAskYes').disabled=true;try{await onYes()}finally{$('pvAskYes').disabled=false;box.hidden=true}};
 box.hidden=false;$('pvAskNo').focus();
}
let viewing=null;
function openPlaceView(p){
 viewing=p.id;$('pvAsk').hidden=true;
 $('pvTitle').textContent=p.name;
 $('pvSub').textContent=placeDate(p.day)+' · '+(p.mine?'Senin eklediğin':'Onun eklediği');
 const body=$('pvBody'),nodes=[];
 const gal=element('div','','pv-gallery');
 for(const ph of p.photos||[]){
  const slide=element('div','','pv-slide');picThumb(ph.p,slide);
  if(ph.mine){const del=element('button','','pv-trash');del.type='button';del.setAttribute('aria-label','Bu fotoğrafı sil');
   del.innerHTML='<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M9 3h6l1 2h4v2H4V5h4l1-2Zm-3 6h12l-1 11a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2L6 9Zm4 2v8h2v-8h-2Zm4 0v8h2v-8h-2Z"/></svg>';
   del.onclick=e=>{e.stopPropagation();askPlace('Bu fotoğraf “'+p.name+'” anılarından silinsin mi? Geri alınamaz.','Sil',async()=>{
    try{places=await rpc('ia_place_photo_delete',{p_id:p.id,p_path:ph.p});xpToast('Fotoğraf silindi');renderPlaces();const np=places.find(x=>x.id===p.id);if(np)openPlaceView(np)}
    catch(err){xpToast(err.api?err.message:'Silinemedi. Tekrar dene.')}
   })};
   slide.append(del)}
  gal.append(slide);
 }
 for(const who of ['self','partner']){const item=media.get(p.day+'/'+who+'/photo');if(item?.blob&&!item.sealed){const slide=element('div','','pv-slide');const img=element('img');img.alt='O günün fotoğrafı';const src=URL.createObjectURL(item.blob);img.src=src;img.onclick=()=>zoomPic(src);slide.append(img,element('span','Günün karesi','pv-tag'));gal.append(slide)}}
 const count=gal.children.length;
 if(count){
  nodes.push(gal);
  if(count>1){const dots=element('p','1 / '+count,'pv-count');gal.addEventListener('scroll',()=>{const i=Math.round(gal.scrollLeft/Math.max(1,gal.clientWidth));dots.textContent=(Math.min(count,i+1))+' / '+count},{passive:true});nodes.push(dots)}
 }else nodes.push(element('div','📷 Bu yerin henüz fotoğrafı yok','pv-empty'));
 if(p.note)nodes.push(element('p',p.note,'pv-note'));
 const st=element('p','','pv-status');st.setAttribute('role','status');
 const acts=element('div','','pv-actions');
 if((p.photos||[]).length<8){
  const add=element('label',count?'📷 Fotoğraf ekle':'📷 İlk fotoğrafı ekle','action pv-add');const inp=element('input');inp.type='file';inp.accept='image/*';inp.multiple=true;inp.hidden=true;add.append(inp);
  inp.onchange=async()=>{const files=inp.files;if(!files?.length)return;add.classList.add('busy');
   try{if(await addPlacePics(p,files,st)){renderPlaces();const np=places.find(x=>x.id===p.id);if(np&&$('placeView').open&&viewing===np.id)openPlaceView(np)}}
   catch(e){st.textContent=e.api?e.message:'Kaydedilemedi.'}
   add.classList.remove('busy');inp.value=''};
  acts.append(add);
 }
 if(p.mine){const del=element('button','Bu yeri sil','pv-del');del.type='button';del.onclick=()=>askPlace('“'+p.name+'” ve fotoğrafları haritadan silinsin mi? Geri alınamaz.','Yeri sil',async()=>{try{places=await rpc('ia_place_delete',{p_id:p.id});$('placeView').close();renderPlaces()}catch(e){st.textContent=e.api?e.message:'Silinemedi.'}});acts.append(del)}
 nodes.push(acts,st);
 body.replaceChildren(...nodes);
 if(!$('placeView').open)$('placeView').showModal();
}
$('pvClose').onclick=()=>$('placeView').close();
$('pvAskNo').onclick=()=>{$('pvAsk').hidden=true};
$('placeView').addEventListener('click',e=>{if(e.target===$('placeView')&&$('pvAsk').hidden)$('placeView').close()});
$('placeView').addEventListener('close',()=>{viewing=null;$('pvAsk').hidden=true;$('placeView').querySelectorAll('.photo-zoom').forEach(z=>z.remove())});
function focusPlace(p){if(mapObj)mapObj.flyTo([p.lat,p.lng],Math.max(mapObj.getZoom(),13),{duration:.8});openPlaceView(p)}
let placeFiles=[];
function drawPlaceFiles(){
 $('placePics').replaceChildren(...placeFiles.map((f,i)=>{const w=element('span','','pp-new');const img=element('img');img.alt='Eklenecek fotoğraf';img.src=f.url;const x=element('button','✕','ab-x');x.type='button';x.setAttribute('aria-label','Fotoğrafı çıkar');x.onclick=()=>{URL.revokeObjectURL(f.url);placeFiles.splice(i,1);drawPlaceFiles()};w.append(img,x);return w}));
}
$('placePicInput').onchange=()=>{
 for(const f of $('placePicInput').files){if(placeFiles.length>=8)break;placeFiles.push({file:f,url:URL.createObjectURL(f)})}
 $('placePicInput').value='';drawPlaceFiles();
};
function openPlace(pre){
 placeFiles.forEach(f=>URL.revokeObjectURL(f.url));placeFiles=[];drawPlaceFiles();
 placePick=pre&&Number.isFinite(pre.lat)?{lat:pre.lat,lng:pre.lng,name:pre.name||''}:null;
 $('placeQuery').value='';$('placeResults').replaceChildren();$('placeStatus').textContent='';
 $('placeDay').value=today;$('placeDay').max=today;$('placeNote').value='';
 showPicked();
 if(!$('placeDialog').open)$('placeDialog').showModal();
 if(placePick&&!placePick.name)reverseName(placePick);
}
function showPicked(){
 const on=!!placePick;$('placeForm').hidden=!on;$('placeSave').disabled=!on;
 if(on){$('placePicked').textContent='Seçilen yer: '+placePick.lat.toFixed(4)+', '+placePick.lng.toFixed(4);if(placePick.name)$('placeName').value=placePick.name}
}
async function reverseName(p){
 try{const r=await fetch('https://nominatim.openstreetmap.org/reverse?format=jsonv2&zoom=16&accept-language=tr&lat='+p.lat+'&lon='+p.lng);const d=await r.json();
  const a=d.address||{},name=d.name||a.attraction||a.beach||a.cafe||a.restaurant||a.neighbourhood||a.suburb||a.village||a.town||a.city||'';
  if(placePick===p&&name&&!$('placeName').value){p.name=[name,a.city||a.town||a.county].filter((x,i,arr)=>x&&arr.indexOf(x)===i).join(', ').slice(0,80);$('placeName').value=p.name}}catch{}
}
async function findPlace(){
 const q=$('placeQuery').value.trim();if(q.length<2)return;
 $('placeStatus').textContent='Aranıyor…';
 try{
  const r=await fetch('https://nominatim.openstreetmap.org/search?format=jsonv2&limit=6&accept-language=tr&q='+encodeURIComponent(q));
  const list=await r.json();
  $('placeStatus').textContent=list.length?'':'Bulunamadı. Başka bir adla dene ya da haritaya dokunarak seç.';
  $('placeResults').replaceChildren(...list.map(x=>{const b=element('button','','place-res');b.type='button';b.append(element('strong',String(x.name||x.display_name).slice(0,60)),element('small',String(x.display_name).slice(0,90)));
   b.onclick=()=>{placePick={lat:Number(x.lat),lng:Number(x.lon),name:String(x.name||x.display_name.split(',')[0]).slice(0,80)};$('placeName').value=placePick.name;$('placeResults').replaceChildren();showPicked()};return b}));
 }catch{$('placeStatus').textContent='Arama yapılamadı. İnternetini kontrol et.'}
}
$('placeFind').onclick=findPlace;
$('placeQuery').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();findPlace()}});
$('placeHere').onclick=()=>{
 if(!navigator.geolocation){$('placeStatus').textContent='Bu cihaz konum vermiyor.';return}
 $('placeStatus').textContent='Konumun alınıyor…';
 navigator.geolocation.getCurrentPosition(pos=>{placePick={lat:pos.coords.latitude,lng:pos.coords.longitude,name:''};$('placeName').value='';$('placeStatus').textContent='';showPicked();reverseName(placePick)},
  ()=>{$('placeStatus').textContent='Konuma izin verilmedi. Arayarak ya da haritaya dokunarak seçebilirsin.'},{enableHighAccuracy:true,timeout:12000,maximumAge:60000});
};
$('placeCancel').onclick=()=>$('placeDialog').close();
$('placeSave').onclick=async()=>{
 if(!placePick)return;
 const name=$('placeName').value.trim();
 if(!name){$('placeStatus').textContent='Bu yere bir ad ver.';$('placeName').focus();return}
 $('placeSave').disabled=true;
 try{
  places=await rpc('ia_place_add',{p_day:$('placeDay').value||today,p_name:name,p_lat:placePick.lat,p_lng:placePick.lng,p_note:$('placeNote').value.trim()});
  if(placeFiles.length){
   const mine=places.filter(x=>x.mine).sort((a,b)=>b.id-a.id)[0];
   if(mine){try{await addPlacePics(mine,placeFiles.map(f=>f.file),$('placeStatus'),true)}catch{}}
  }
  {const mine=places.filter(x=>x.mine).sort((a,b)=>b.id-a.id)[0];if(mine)notifyPartner('place:'+mine.id)}
  $('placeDialog').close();xpToast('Haritaya eklendi 📍');xpSoon();
  if(mapObj)mapObj._fitted=true;
  renderPlaces();
  const p=places.filter(x=>x.mine&&x.name===name).sort((a,b)=>b.id-a.id)[0];if(p)setTimeout(()=>focusPlace(p),300);
 }catch(e){$('placeStatus').textContent=e.api?e.message:'Kaydedilemedi. İnternetini kontrol et.';$('placeSave').disabled=false}
};
$('placeAdd').onclick=()=>openPlace(null);
document.addEventListener('click',e=>{if(e.target.closest?.('.seg,[role=tab]'))setTimeout(()=>{if(!$('mapCard').classList.contains('seg-off'))drawMap()},60)});

// ---- the app lock: a PIN (and Face ID / fingerprint where the phone offers it), kept on this phone only
const lockKey='ikimize-ait-kilit';
let lockMode='',lockEntry='',lockFirst='',lockTries=0,lockUntil=0,lockHiddenAt=0;
const lockGet=()=>{try{return JSON.parse(localStorage.getItem(lockKey)||'null')}catch{return null}};
const lockPut=v=>{try{v?localStorage.setItem(lockKey,JSON.stringify(v)):localStorage.removeItem(lockKey)}catch{}};
const b64=buf=>btoa(String.fromCharCode(...new Uint8Array(buf)));
const unb64=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
async function pinHash(pin,salt){const d=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(salt+':'+pin));return b64(d)}
async function bioAvailable(){try{return !!(window.PublicKeyCredential&&await PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable())}catch{return false}}
function lockPad(){
 const keys=['1','2','3','4','5','6','7','8','9','bio','0','del'];
 $('lockPad').replaceChildren(...keys.map(k=>{const b=element('button',k==='del'?'⌫':k==='bio'?'':k,'lk'+(k==='bio'?' bio':k==='del'?' del':''));b.type='button';
  if(k==='bio'){b.setAttribute('aria-label','Face ID ya da parmak iziyle aç');b.textContent='🙂';}
  if(k==='del')b.setAttribute('aria-label','Sil');
  b.onclick=()=>lockKeyPress(k);return b}));
}
function lockDots(){[...$('lockDots').children].forEach((d,i)=>d.classList.toggle('on',i<lockEntry.length))}
function lockShow(mode){
 lockMode=mode;lockEntry='';lockFirst='';lockDots();$('lockMsg').textContent='';
 const l=lockGet();
 $('lockTitle').textContent=mode==='open'?'İkimize Ait':mode==='set1'||mode==='set2'?'PIN belirle':'PIN’ini doğrula';
 $('lockSub').textContent=mode==='open'?'Kilidi açmak için PIN’ini gir':mode==='set1'?'4 haneli yeni bir PIN seç':mode==='set2'?'Aynı PIN’i bir kez daha gir':'Devam etmek için mevcut PIN’ini gir';
 $('lockForgot').hidden=mode!=='open';$('lockCancel').hidden=mode==='open';
 const bio=$('lockPad').querySelector('.bio');if(bio)bio.style.visibility=mode==='open'&&l?.bio?'visible':'hidden';
 if(!$('lockScreen').open)$('lockScreen').showModal();
}
function lockHide(){const was=lockMode==='open';if($('lockScreen').open)$('lockScreen').close();document.documentElement.classList.remove('ia-locked');lockMode='';if(was)setTimeout(()=>{try{loadTouches()}catch{}},300)}
async function lockKeyPress(k){
 if(k==='bio'){bioUnlock();return}
 if(Date.now()<lockUntil){$('lockMsg').textContent='Biraz bekle: '+Math.ceil((lockUntil-Date.now())/1000)+' sn';return}
 if(k==='del'){lockEntry=lockEntry.slice(0,-1);lockDots();return}
 if(lockEntry.length>=4)return;
 lockEntry+=k;lockDots();
 if(lockEntry.length<4)return;
 const pin=lockEntry;
 await new Promise(r=>setTimeout(r,120));
 if(lockMode==='set1'){lockFirst=pin;lockMode='set2';lockEntry='';lockDots();$('lockSub').textContent='Aynı PIN’i bir kez daha gir';return}
 if(lockMode==='set2'){
  if(pin!==lockFirst){lockShake('PIN’ler eşleşmedi. Baştan başlayalım.');lockMode='set1';$('lockSub').textContent='4 haneli yeni bir PIN seç';return}
  const salt=b64(crypto.getRandomValues(new Uint8Array(12)));const old=lockGet();
  lockPut({salt,hash:await pinHash(pin,salt),bio:old?.bio||null,after:old?.after??0});
  lockHide();renderLockCard();$('lockStatus').textContent='Kilit açıldı ✓ Uygulamadan çıkınca PIN sorulacak.';return
 }
 const l=lockGet();if(!l){lockHide();return}
 if(await pinHash(pin,l.salt)===l.hash){
  lockTries=0;
  if(lockMode==='open'){lockHide();return}
  if(lockMode==='remove'){lockPut(null);lockHide();renderLockCard();$('lockStatus').textContent='Kilit kaldırıldı.';return}
  if(lockMode==='change'){lockShow('set1');return}
 }
 lockTries++;
 if(lockTries>=5){lockUntil=Date.now()+30000;lockTries=0;lockShake('Çok fazla deneme. 30 saniye sonra tekrar dene.')}
 else lockShake('PIN yanlış. Tekrar dene.');
}
function lockShake(msg){lockEntry='';lockDots();$('lockMsg').textContent=msg;const d=$('lockDots');d.classList.remove('shake');void d.offsetWidth;d.classList.add('shake');try{navigator.vibrate?.([40,40,40])}catch{}}
async function bioUnlock(){
 const l=lockGet();if(!l?.bio)return;
 try{
  await navigator.credentials.get({publicKey:{challenge:crypto.getRandomValues(new Uint8Array(32)),allowCredentials:[{type:'public-key',id:unb64(l.bio)}],userVerification:'required',timeout:60000}});
  lockHide();
 }catch{$('lockMsg').textContent='Olmadı. PIN’inle açabilirsin.'}
}
async function bioSetup(on){
 const l=lockGet();if(!l)return;
 if(!on){l.bio=null;lockPut(l);renderLockCard();return}
 try{
  const cred=await navigator.credentials.create({publicKey:{challenge:crypto.getRandomValues(new Uint8Array(32)),rp:{name:'İkimize Ait'},
   user:{id:crypto.getRandomValues(new Uint8Array(16)),name:'ikimize-ait',displayName:'İkimize Ait'},
   pubKeyCredParams:[{type:'public-key',alg:-7},{type:'public-key',alg:-257}],
   authenticatorSelection:{authenticatorAttachment:'platform',userVerification:'required',residentKey:'discouraged'},timeout:60000}});
  l.bio=b64(cred.rawId);lockPut(l);$('lockStatus').textContent='Face ID / parmak izi eklendi ✓';
 }catch{$('lockStatus').textContent='Face ID / parmak izi eklenemedi. PIN ile devam edebilirsin.'}
 renderLockCard();
}
async function renderLockCard(){
 const l=lockGet(),box=$('lockActions');
 $('lockState').textContent=l?'Kilit açık 🔒 Uygulamaya dönünce PIN'+(l.bio?' ya da Face ID / parmak izi':'')+' soruluyor. Bu ayar yalnızca bu telefonda geçerli.':'Kilit kapalı. Telefonun başkasının elindeyken mesajlarınız ve fotoğraflarınız görünmesin istersen bir PIN belirle.';
 const btn=(t,cls,fn)=>{const b=element('button',t,cls);b.type='button';b.onclick=fn;return b};
 const nodes=[];
 if(!l)nodes.push(btn('PIN belirle','action',()=>lockShow('set1')));
 else{
  nodes.push(btn('PIN’i değiştir','quiz-back',()=>lockShow('change')),btn('Kilidi kaldır','quiz-back',()=>lockShow('remove')));
  if(await bioAvailable())nodes.push(btn(l.bio?'Face ID / parmak izini kapat':'Face ID / parmak izi ile aç','quiz-back',()=>bioSetup(!l.bio)));
 }
 box.replaceChildren(...nodes);
 $('lockWhenRow').hidden=!l;if(l)$('lockWhen').value=String(l.after||0);
}
$('lockWhen').onchange=()=>{const l=lockGet();if(l){l.after=Number($('lockWhen').value)||0;lockPut(l)}};
$('lockCancel').onclick=()=>{lockHide();renderLockCard()};
$('lockForgot').onclick=async()=>{
 if(!confirm('Kilit kaldırılacak ve çıkış yapılacak. Sonra e-postan ve şifrenle yeniden giriş yaparsın. Devam edilsin mi?'))return;
 lockPut(null);lockHide();try{await signOut()}catch{}
};
$('lockScreen').addEventListener('cancel',e=>{if(lockMode==='open')e.preventDefault();else{lockMode='';document.documentElement.classList.remove('ia-locked')}});
document.addEventListener('visibilitychange',()=>{
 const l=lockGet();if(!l)return;
 if(document.hidden){lockHiddenAt=Date.now();return}
 if(lockHiddenAt&&Date.now()-lockHiddenAt>=(l.after||0)&&lockMode!=='open'){document.documentElement.classList.add('ia-locked');lockShow('open')}
});
lockPad();
if(lockGet())lockShow('open');else document.documentElement.classList.remove('ia-locked');
renderLockCard();


// ---- a warning under the message box goes away by itself
{
 let quietTimer=0;
 const status=$('loveStatus');
 new MutationObserver(()=>{
  clearTimeout(quietTimer);
  const text=status.textContent;
  if(!text||/…$/.test(text))return;
  quietTimer=setTimeout(()=>{if(status.textContent===text)status.textContent=''},6000);
 }).observe(status,{childList:true,characterData:true,subtree:true});
}
// ---- the new parts follow the live screen
{
 const plainPulse=onPulse;
 onPulse=function(a,b){
  plainPulse(a,b);
  const changed=k=>JSON.stringify(a[k])!==JSON.stringify(b[k]);
  if(changed('tch'))loadTouches();
  if(changed('abt'))loadAbout();
  if(changed('plc'))loadPlaces();
 };
 const start=setInterval(()=>{if(ready&&cloudMode&&cloudStatus?.member){clearInterval(start);renderTouchCard();loadTouches();loadAbout();loadPlaces()}},500);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden){loadTouches()}});
 const plainBanner=renderBanner;
 renderBanner=function(...a){const r=plainBanner.apply(this,a);renderTouchCard();return r};
}
"""
anchor = "render();controls();refresh(true);loadMedia();\n"
rep(anchor, JS + anchor)

# the bell knows the new kinds
rep("const inboxRoutes={game:", "const inboxRoutes={place:['skyTab','mapCard'],touch:['todayTab','touchCard'],aboutAsk:['togetherTab','aboutCard'],game:")

CSS = r"""
/* ===== güncelleme 21 ===== */
html.ia-locked body>*:not(#lockScreen):not(script){visibility:hidden}
/* touches */
.touch-card{margin:0 0 14px;padding:14px 14px 12px;border-radius:22px;background:var(--card);border:1px solid var(--line)}
.touch-card[hidden]{display:none}
.touch-title{margin:0 4px 10px;font:700 15px/1.2 var(--sans);color:var(--ink)}
.touch-row{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.touch-btn{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;min-height:68px;padding:8px 4px;border:0;border-radius:18px;background:var(--blush);color:var(--ink);cursor:pointer;font:650 12.5px/1.1 var(--sans);transition:transform .15s}
.touch-btn:active{transform:scale(.94)}
.touch-btn .touch-e{font-size:26px;line-height:1}
.touch-btn.pop{animation:touch-pop .45s cubic-bezier(.2,.8,.2,1)}
@keyframes touch-pop{0%{transform:scale(1)}40%{transform:scale(1.15)}100%{transform:scale(1)}}
.chat-touch{flex:none;margin:4px 12px 2px;gap:6px}
.chat-touch .touch-btn{min-height:44px;flex-direction:row;gap:6px;border-radius:14px;font-size:12px}
.chat-touch .touch-btn .touch-e{font-size:18px}
@media(max-width:380px){.chat-touch .touch-l{display:none}}
.touch-fly{position:fixed;z-index:120;font-size:34px;pointer-events:none;transform:translate(-50%,0);animation:touch-fly 1.3s ease-out forwards}
@keyframes touch-fly{0%{opacity:1;transform:translate(-50%,0) scale(.8)}100%{opacity:0;transform:translate(-50%,-140px) scale(1.4)}}
.touch-show{position:fixed;inset:0;z-index:200;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;padding:24px;background:radial-gradient(circle at 50% 45%,#ff9ccc 0%,#c4407f 45%,#3b1a4a 100%);color:#fff;text-align:center;overflow:hidden}
.touch-show[hidden]{display:none}
.touch-show.on .touch-big{animation:touch-beat 1.1s ease-in-out infinite}
.touch-big{font-size:120px;line-height:1;filter:drop-shadow(0 16px 30px #0006)}
@keyframes touch-beat{0%,100%{transform:scale(1)}20%{transform:scale(1.18)}40%{transform:scale(1)}60%{transform:scale(1.1)}}
.touch-text{margin:8px 0 18px;font:800 24px/1.25 var(--sans);text-wrap:balance}
.touch-back-title{margin:0;font:700 13px/1 var(--sans);opacity:.85}
.touch-show .touch-row{width:min(420px,100%)}
.touch-show .touch-btn{background:#ffffff26;color:#fff}
.touch-hearts{position:absolute;inset:0;pointer-events:none}
.touch-hearts .heart{position:absolute;bottom:-40px;animation:heart-up 3.2s ease-in forwards}
@keyframes heart-up{0%{transform:translateY(0) rotate(0);opacity:0}10%{opacity:1}100%{transform:translateY(-110vh) rotate(25deg);opacity:0}}
@media(prefers-reduced-motion:reduce){.touch-show.on .touch-big,.touch-hearts .heart,.touch-fly,.touch-btn.pop{animation:none}}
/* small switch inside a card */
.mini-seg{display:flex;gap:4px;margin:12px 0 14px;padding:4px;border-radius:14px;background:var(--blush);overflow-x:auto}
.mini-seg button{flex:1 0 auto;min-height:38px;padding:0 12px;border:0;border-radius:11px;background:transparent;color:var(--sub);font:650 13.5px/1 var(--sans);cursor:pointer;white-space:nowrap}
.mini-seg button[aria-pressed=true]{background:var(--card);color:var(--ink);box-shadow:0 1px 3px #2a17261f}
/* Unutma beni */
.about-card[hidden],.map-card[hidden]{display:none}
.about-pane[hidden]{display:none}
.about-group{margin:0 0 14px}
.about-group h4{margin:0 0 8px;font:700 14.5px/1.2 var(--sans);color:var(--ink)}
.about-row{display:flex;justify-content:space-between;gap:12px;padding:9px 0;border-bottom:1px solid var(--line);font-size:14.5px}
.ab-k{color:var(--sub)}
.ab-v{font-weight:650;text-align:right}
.about-field{display:grid;grid-template-columns:minmax(0,40%) 1fr;align-items:center;gap:10px;margin:0 0 8px;font-size:14px;color:var(--sub)}
.about-field input{min-height:42px!important;padding:8px 12px!important}
.about-wish{margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:6px}
.about-wish li{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 12px;border-radius:12px;background:var(--blush);font-size:14.5px}
.about-add{display:flex;gap:8px;margin-top:8px}
.about-add input,.about-add textarea{flex:1;min-width:0}
.ab-x{flex:none;width:30px;height:30px;border:0;border-radius:50%;background:transparent;color:var(--sub);font-size:14px;cursor:pointer}
.about-notes{list-style:none;margin:12px 0 0;padding:0;display:flex;flex-direction:column;gap:6px}
.about-notes li{display:grid;grid-template-columns:1fr auto auto;align-items:center;gap:8px;padding:10px 12px;border-radius:12px;background:var(--blush);font-size:14.5px}
.about-notes small{color:var(--sub)}
.about-empty{display:flex;flex-direction:column;align-items:flex-start;gap:10px;padding:6px 0}
.about-empty p{margin:0;color:var(--sub)}
/* the map */
.map-box{height:min(62vh,420px);margin:12px 0 10px;border-radius:18px;overflow:hidden;background:var(--blush);border:1px solid var(--line);z-index:0}
.map-actions{display:flex;align-items:center;justify-content:space-between;gap:10px}
.map-count{color:var(--sub);font-size:14px}
.place-list{display:flex;flex-direction:column;gap:6px;margin-top:12px}
.place-row{display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:10px;width:100%;padding:11px 12px;border:0;border-radius:14px;background:var(--blush);color:var(--ink);text-align:left;cursor:pointer;font:600 14.5px/1.3 var(--sans)}
.pr-day{color:var(--sub);font-weight:500}
.heart-pin{display:grid;place-items:center}
.heart-pin span{display:grid;place-items:center;width:34px;height:34px;border-radius:50% 50% 50% 6px;transform:rotate(-45deg);background:linear-gradient(140deg,#ff8fc0,#c4407f);color:#fff;font-size:17px;box-shadow:0 6px 14px -4px #5b2150aa;border:2px solid #fff}
.heart-pin b{transform:rotate(45deg);font-weight:400;line-height:1}
.place-pop{display:flex;flex-direction:column;gap:4px;font-family:var(--sans)}
.place-pop strong{font-size:15px}
.place-pop small{color:#76606e}
.place-pop p{margin:4px 0}
.pp-pics{display:flex;gap:6px;margin-top:6px}
.pp-pics img{width:96px;height:96px;object-fit:cover;border-radius:10px}
.pp-del{margin-top:8px;align-self:flex-start;border:0;background:none;color:#b03a5b;font:600 13px var(--sans);cursor:pointer;padding:0}
.place-dialog{max-width:460px;width:calc(100vw - 24px)}
.place-search{display:flex;gap:8px;margin:12px 0 8px}
.place-search input{flex:1;min-width:0;min-height:46px;border:1px solid var(--line);border-radius:14px;padding:10px 14px;font:16px var(--sans);background:var(--card);color:var(--ink)}
.place-here{width:100%;min-height:46px;margin:0 0 8px;border:1px dashed var(--line);border-radius:14px;background:transparent;color:var(--ink);font:650 15px var(--sans);cursor:pointer}
.place-results{display:flex;flex-direction:column;gap:6px;max-height:34vh;overflow:auto}
.place-res{display:flex;flex-direction:column;align-items:flex-start;gap:2px;padding:10px 12px;border:0;border-radius:12px;background:var(--blush);color:var(--ink);text-align:left;cursor:pointer}
.place-res small{color:var(--sub);font-size:12.5px}
.place-form{display:flex;flex-direction:column;gap:10px;margin-top:8px}
.place-form[hidden]{display:none}
.place-form label{display:flex;flex-direction:column;gap:6px;font-size:14px;color:var(--sub)}
.place-form input,.place-form textarea{min-height:46px;border:1px solid var(--line);border-radius:14px;padding:10px 14px;font:16px var(--sans);background:var(--card);color:var(--ink)}
.place-picked{margin:0;font-size:13px;color:var(--sub)}
.leaflet-container{font-family:var(--sans)}
html[data-theme=dark] .map-box .leaflet-tile-pane{filter:invert(1) hue-rotate(180deg) brightness(.92) contrast(.9)}
.place-pics{display:flex;flex-wrap:wrap;gap:8px}
.pp-new{position:relative;display:block}
.pp-new img{width:72px;height:72px;object-fit:cover;border-radius:12px;display:block}
.pp-new .ab-x{position:absolute;top:-8px;right:-8px;background:var(--card);box-shadow:0 1px 4px #0003}
.place-addpic{display:flex;align-items:center;justify-content:center;min-height:46px;border:1px dashed var(--line);border-radius:14px;color:var(--ink);font:650 15px var(--sans);cursor:pointer}
.pp-pics{flex-wrap:wrap}
.pp-pics img{cursor:zoom-in}
.pp-pics img.pp-wait{background:#eee}
.pp-add{margin-top:8px;align-self:flex-start;padding:7px 12px;border-radius:999px;background:#f6e4ee;color:#5b2150;font:650 13px var(--sans);cursor:pointer}
.pp-status{margin:4px 0 0!important;font-size:12.5px;color:#76606e}
.place-view{position:relative;text-align:left;max-width:460px;width:calc(100vw - 24px);padding:18px 18px calc(16px + env(safe-area-inset-bottom))}
.pv-head{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin-bottom:12px}
.pv-head h3{text-align:left;margin:0;font:800 20px/1.2 var(--sans);color:var(--ink)}
.pv-sub{margin:4px 0 0;color:var(--sub);font-size:13.5px}
.pv-close{flex:none;width:36px;height:36px;border:0;border-radius:50%;background:var(--blush);color:var(--ink);font-size:15px;cursor:pointer}
.pv-gallery{display:flex;gap:8px;overflow-x:auto;scroll-snap-type:x mandatory;border-radius:16px;scrollbar-width:none}
.pv-gallery::-webkit-scrollbar{display:none}
.pv-slide{position:relative;flex:0 0 100%;scroll-snap-align:center;border-radius:16px;overflow:hidden;background:var(--blush)}
.pv-slide img{display:block;width:100%;height:min(52vh,380px);object-fit:contain;cursor:zoom-in}
.pv-trash{position:absolute;top:10px;right:10px;display:grid;place-items:center;width:38px;height:38px;border:0;border-radius:50%;background:#2a1026b3;color:#fff;cursor:pointer;backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px)}
.pv-tag{position:absolute;left:10px;bottom:10px;padding:4px 10px;border-radius:999px;background:#2a1026a6;color:#fff;font:600 12px var(--sans)}
.pv-ask{position:absolute;inset:0;z-index:5;display:grid;place-items:center;padding:20px;background:#2a102680;border-radius:inherit}
.pv-ask[hidden]{display:none}
.pv-ask-card{width:min(320px,100%);padding:20px;border-radius:20px;background:var(--card);text-align:center;box-shadow:0 20px 40px -16px #0007}
.pv-ask-icon{margin:0 0 6px;font-size:30px}
.pv-ask-card p{margin:0 0 16px;color:var(--ink);font-size:15.5px;line-height:1.45}
.pv-ask-btns{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.pv-ask-btns button{min-height:46px;margin:0}
.pv-ask-yes{background:#b03a5b!important}
.pv-count{margin:6px 0 0;text-align:center;color:var(--sub);font-size:12.5px}
.pv-empty{display:grid;place-items:center;min-height:120px;border:1px dashed var(--line);border-radius:16px;color:var(--sub);font-size:14px}
.pv-note{margin:12px 0 0;padding:12px 14px;border-radius:14px;background:var(--blush);color:var(--ink);font-size:15px;line-height:1.45}
.pv-actions{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:14px}
.pv-add{display:inline-flex;align-items:center;cursor:pointer}
.pv-add.busy{opacity:.6;pointer-events:none}
.pv-del{border:0;background:none;color:#b03a5b;font:600 14px var(--sans);cursor:pointer;padding:8px 4px}
.pv-status{min-height:0;margin:8px 0 0;color:var(--sub);font-size:13px}
.pv-status:empty{display:none}
html.chat-on,html.chat-on body{background:var(--paper)}
html.chat-on body>*:not(script){visibility:hidden}
html.chat-on #chatSheet,html.chat-on dialog[open],html.chat-on .xp-toast,html.chat-on .touch-show,html.chat-on .photo-zoom,html.chat-on .touch-fly{visibility:visible}
#chatSheet[open]{z-index:1000}
@media(max-width:699px){#chatSheet[open]{position:fixed;inset:0 auto auto 0;margin:0;width:100vw;max-width:100vw;height:var(--vvh,100dvh);max-height:none;transform:translateY(var(--vvt,0px));box-shadow:none}}
@media(min-width:700px){#chatSheet[open]{position:fixed;inset:0;margin:auto}}
.chat-probe{position:absolute;left:8px;right:8px;top:56px;z-index:9;margin:0;padding:6px 8px;border-radius:10px;background:#000c;color:#fff;font:12px/1.3 ui-monospace,monospace}
.pr-thumb{width:34px;height:34px;border-radius:10px;overflow:hidden;flex:none}
.pr-thumb img{width:100%;height:100%;object-fit:cover;display:block}
/* the lock */
.lock-screen{position:fixed;inset:0;width:100vw;max-width:100vw;height:100dvh;max-height:none;margin:0;padding:calc(40px + env(safe-area-inset-top)) 24px calc(24px + env(safe-area-inset-bottom));border:0;background:linear-gradient(160deg,#4a1f45,#2a1030);color:#fff;display:none;flex-direction:column;align-items:center;gap:8px}
.lock-screen[open]{display:flex}
.lock-screen::backdrop{background:#2a1030}
.lock-logo{width:84px;height:84px;border-radius:24px;box-shadow:0 14px 30px -12px #000}
.lock-title{margin:10px 0 0;font:800 24px/1.2 var(--sans)}
.lock-sub{margin:0;color:#f6dcea;font-size:15px}
.lock-dots{display:flex;gap:16px;margin:22px 0 6px}
.lock-dots i{width:15px;height:15px;border-radius:50%;border:2px solid #ffffffb3}
.lock-dots i.on{background:#fff;border-color:#fff}
.lock-dots.shake{animation:lock-shake .4s}
@keyframes lock-shake{0%,100%{transform:translateX(0)}25%{transform:translateX(-10px)}75%{transform:translateX(10px)}}
.lock-msg{min-height:20px;margin:0;color:#ffd774;font:600 14px/1.3 var(--sans);text-align:center}
.lock-pad{display:grid;grid-template-columns:repeat(3,76px);gap:14px 22px;margin:auto 0 0}
.lk{width:76px;height:76px;border:0;border-radius:50%;background:#ffffff1f;color:#fff;font:600 28px/1 var(--sans);cursor:pointer}
.lk:active{background:#ffffff40}
.lk.del,.lk.bio{background:transparent;font-size:24px}
.lock-foot{display:flex;gap:16px;margin-top:14px}
.lock-link{border:0;background:none;color:#f6dcea;font:600 14px var(--sans);text-decoration:underline;cursor:pointer}
.lock-link[hidden]{display:none}
.lock-actions{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
.lock-when{display:flex;align-items:center;gap:10px;color:var(--sub);font-size:14px}
.lock-when[hidden]{display:none}
.lock-when select{flex:1}
"""
rep('</style>', CSS + '</style>', count=s.count('</style>'))
assert len(re.findall(r"appVersion='[0-9]{12}'", s)) == 1
s = re.sub(r"appVersion='[0-9]{12}'", "appVersion='" + V + "'", s)
open(out, 'w', encoding='utf-8').write(s)
print('ok', len(s))
