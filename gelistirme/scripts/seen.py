"""Round 12: starring moves into its own window, opened from a quiet card under the day's
answers; the app-icon number counts only what you have not seen yet.
usage: seen.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ------------------------------------------------------------------ markup: no yellow bar on top; a card under the answers, a window
rep(' <div class="star-bar" id="starBar" hidden><span class="star-bar-label" aria-hidden="true">★ Bu günden yıldızla</span>'
    '<div class="star-actions" id="responseStars" role="group" aria-label="Bu günden yıldızla"></div></div>\n', '')
rep(' <div class="response-moments" id="responseMoments"></div>\n',
    ' <div class="response-moments" id="responseMoments"></div>\n'
    ' <button type="button" class="star-pick" id="starPick" aria-haspopup="dialog" hidden><span class="star-pick-icon" aria-hidden="true">★</span>'
    '<span class="star-pick-words"><strong>Bu günden anı seç</strong><span id="starPickCount"></span></span><span class="star-pick-go" aria-hidden="true">›</span></button>\n')
rep('<section id="responsesPane" role="tabpanel"',
    '<dialog class="star-dialog" id="starDialog" aria-labelledby="starDialogTitle">\n'
    ' <div class="star-dialog-head"><div><div class="kicker">★ Anı takımyıldızı</div><h3 id="starDialogTitle">Bu günden anı seç</h3><p class="star-dialog-day" id="starDialogDay"></p></div>'
    '<button type="button" class="memory-close" id="starClose" aria-label="Kapat">×</button></div>\n'
    ' <p class="star-dialog-hint">Saklamak istediklerinize dokunun. Yıldızladıklarınız Gökyüzü’ndeki anılarınıza eklenir.</p>\n'
    ' <div class="star-tiles" id="responseStars" role="group" aria-label="Bu günden yıldızla"></div>\n'
    ' <p class="creative-small" id="starStatus" role="status"></p>\n'
    ' <button type="button" class="action star-done" id="starDone">Bitti</button>\n'
    '</dialog>\n<section id="responsesPane" role="tabpanel"')

# ------------------------------------------------------------------ the tiles: the actual answer, the actual picture
i = s.index(" for(const {person,own,entry} of people){\n  const available=[\n   ['answer','Cevabın','Partnerinin cevabı',entry?.answer],")
j = s.index(" $('starBar').hidden=!actions.length;\n", i) + len(" $('starBar').hidden=!actions.length;\n")
s = s[:i] + r""" for(const url of starTileUrls.splice(0))URL.revokeObjectURL(url);
 const focused=document.activeElement?.dataset?.star||($('starDialog').open?starFocus:'');
 const labels={answer:['Cevabın','Partnerinin cevabı'],photo:['Fotoğrafın','Partnerinin fotoğrafı'],sketch:['Çizimin','Partnerinin çizimi']};
 for(const type of ['answer','photo','sketch'])for(const {person,own,entry} of people){
  const record=type==='answer'?null:media.get(mediaKey(type,day,person));
  if(type==='answer'?!entry?.answer:!record)continue;
  const id=['star',day,person,type].join('/');
  const starred=media.has(id);
  const tile=element('button','','star-tile star-'+type+(starred?' on':''));
  tile.type='button';
  tile.dataset.star=id;
  tile.setAttribute('aria-pressed',String(starred));
  if(type==='answer')tile.append(element('span','“'+entry.answer+'”','star-tile-text'));
  else{
   const img=element('img','','star-tile-img');img.alt='';
   if(type==='photo'&&record.blob){img.src=URL.createObjectURL(record.blob);starTileUrls.push(img.src)}else if(type==='sketch')img.src=sketchImage(record);
   tile.append(img);
  }
  tile.append(element('span',labels[type][own?0:1],'star-tile-label'),element('span',starred?'★':'☆','star-tile-mark'));
  tile.disabled=!mediaReady||mediaError;
  tile.onclick=async()=>{
   starFocus=id;tile.disabled=true;$('starStatus').textContent='';
   const g=motion();
   if(g)g.fromTo(tile.querySelector('.star-tile-mark'),{scale:1},{keyframes:{scale:[1,1.5,.9,1]},duration:.55,ease:'power2.out'});
   try{await changeExtras(starred?[]:[{id,kind:'star',day,person,type}],starred?[id]:[]);$('starStatus').textContent=starred?'Yıldız kaldırıldı.':'Anılarınıza eklendi ★'}
   catch{tile.disabled=false;$('starStatus').textContent='Yıldız kaydedilemedi · tekrar dene'}
  };
  actions.push(tile);
 }
 stars.replaceChildren(...actions);
 if(focused)stars.querySelector('[data-star="'+CSS.escape(focused)+'"]')?.focus({preventScroll:true});
 const lit=actions.filter(tile=>tile.classList.contains('on')).length;
 $('starPick').hidden=!actions.length;
 $('starPickCount').textContent=lit?lit+' yıldızlı anı · değiştir':'Sevdiğiniz cevabı ya da kareyi saklayın';
 $('starPick').classList.toggle('on',!!lit);
 if(!actions.length&&$('starDialog').open)$('starDialog').close();
 if(day===today&&mine?.answer&&other?.answer&&!$('responsesPane').hidden&&!answersRead()){markAnswersRead();setTimeout(renderWaiting)}
""" + s[j:]
rep("function renderResponseExtras(day,mine,other){", r"""const starTileUrls=[];
let starFocus='';
function openStarDialog(){
 const dialog=$('starDialog');
 $('starDialogDay').textContent=displayDay($('responseDay').value||today);
 $('starStatus').textContent='';
 dialog.showModal();
 const g=motion();
 if(g)g.fromTo(dialog,{opacity:0,y:30,scale:.97},{opacity:1,y:0,scale:1,duration:.5,ease:'power3.out',clearProps:'opacity,transform'});
 if(g)g.fromTo('#responseStars > *',{opacity:0,y:14},{opacity:1,y:0,duration:.45,stagger:.06,delay:.1,ease:'power3.out',clearProps:'opacity,transform'});
 ($('responseStars').querySelector('.star-tile:not(:disabled)')||$('starDone')).focus({preventScroll:true});
}
$('starPick').onclick=openStarDialog;
$('starDone').onclick=$('starClose').onclick=()=>$('starDialog').close();
$('starDialog').addEventListener('click',event=>{if(event.target===$('starDialog'))$('starDialog').close()});
$('starDialog').addEventListener('close',()=>$('starPick').focus({preventScroll:true}));
function renderResponseExtras(day,mine,other){""")

# ------------------------------------------------------------------ "İkinizin cevabı hazır" goes away once read
rep("}else if(theyAnswered&&iAnswered){", "}else if(theyAnswered&&iAnswered&&!answersRead()){")
rep("waitingButton('Oku',()=>openResponseDay(today))", "waitingButton('Oku',()=>{markAnswersRead();openResponseDay(today);renderWaiting()})")

# ------------------------------------------------------------------ the app icon counts only what is new to you
rep(" setBadge(count);\n renderStreak();", """ waitingKeys=[...items,...(capsule?[$('capsuleAlert')]:[])].map(waitingKey);
 showUnseen();
 if(waitingInView)scheduleSeen();
 renderStreak();""")
rep("// ---- one emoji on something the partner shared", r"""// ---- seen: the icon number is only what you have not looked at yet
const seenWaitKey='ikimize-ait-goruldu',readKey='ikimize-ait-okundu';
let waitingKeys=[],waitingInView=false,seenTimer=0;
const answersRead=()=>{try{return localStorage.getItem(readKey)===today}catch{return false}};
function markAnswersRead(){try{localStorage.setItem(readKey,today)}catch{}}
function waitingKey(node){return today+'|'+(node.querySelector('strong')?.textContent||node.textContent)+'|'+(node.querySelector('.waiting-detail')?.textContent||'')}
function seenWaiting(){try{return new Set(JSON.parse(localStorage.getItem(seenWaitKey)||'[]'))}catch{return new Set()}}
const unseenWaiting=()=>{const seen=seenWaiting();return waitingKeys.filter(key=>!seen.has(key)).length};
function markWaitingSeen(){
 const seen=seenWaiting();
 for(const key of waitingKeys)seen.add(key);
 try{localStorage.setItem(seenWaitKey,JSON.stringify([...seen].slice(-200)))}catch{}
 badgeShown=-1;
 showUnseen();
}
// the red number beside "Seni bekleyenler" and on the app icon: only what is new to you
function showUnseen(){
 const fresh=unseenWaiting();
 $('waitingCount').textContent=fresh?String(fresh):'';
 $('waitingCount').hidden=!fresh;
 $('waitingCount').setAttribute('aria-label',fresh?fresh+' yeni':'');
 setBadge(fresh);
}
function scheduleSeen(){
 clearTimeout(seenTimer);
 seenTimer=setTimeout(()=>{if(waitingInView&&document.visibilityState==='visible'&&!$('waiting').hidden&&!$('todayPane').hidden)markWaitingSeen()},1200);
}
try{new IntersectionObserver(entries=>{waitingInView=entries.at(-1).isIntersecting;if(waitingInView)scheduleSeen();else clearTimeout(seenTimer)},{threshold:.35}).observe($('waiting'))}catch{}
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'&&ready){badgeShown=-1;renderWaiting();if(waitingInView)scheduleSeen()}});
// ---- one emoji on something the partner shared""")
rep("async function openInbox(){\n $('inbox').hidden=false;", "async function openInbox(){\n markWaitingSeen();\n $('inbox').hidden=false;")
# a notification that arrives while the journal is open on screen: fetch it, do not count it
rep("try{navigator.serviceWorker?.addEventListener('message',event=>{if(event.data?.go&&ready&&cloudStatus?.member)goTo(String(event.data.go))})}catch{}",
    "try{navigator.serviceWorker?.addEventListener('message',event=>{if(event.data?.go&&ready&&cloudStatus?.member)goTo(String(event.data.go));if(event.data?.fresh&&ready&&cloudStatus?.member){refresh(false,true).catch(()=>{});try{cloudPull()}catch{}}})}catch{}")

# the emoji sits left of "Dinle", so every action button lines up on the right edge
rep("song.service,[link,reactControl(today,otherRole(),'song','Şarkı')]", "song.service,[reactControl(today,otherRole(),'song','Şarkı'),link]")

# ------------------------------------------------------------------ styles
rep('</style>', (
    '.waiting-count[hidden]{display:none}.waiting-item .react-button{width:44px;height:44px;padding:0;justify-content:center;flex:none}.waiting-item .react-word{display:none}.waiting-item .react-face{font-size:19px}'
    '.star-pick{display:flex;align-items:center;gap:14px;width:100%;margin:6px 0 22px;padding:14px 16px;border:1px solid #f0dfb0;border-radius:18px;background:linear-gradient(135deg,#fffaf0,#fff3d6);color:var(--ink);text-align:left;font:inherit;cursor:pointer;box-shadow:0 8px 22px #8a5a0012}'
    '.star-pick[hidden]{display:none}.star-pick:focus-visible{outline:2px solid var(--wine);outline-offset:3px}'
    '.star-pick-icon{flex:none;width:44px;height:44px;display:grid;place-items:center;border-radius:14px;background:#fff;color:#c98a00;font-size:22px;box-shadow:0 2px 8px #c98a0024}'
    '.star-pick.on .star-pick-icon{background:#ffe9a8;color:#a56f00}'
    '.star-pick-words{flex:1;display:flex;flex-direction:column;gap:2px;min-width:0}.star-pick-words strong{font-size:15px}.star-pick-words span{color:#7a5a20;font-size:13px}'
    '.star-pick-go{flex:none;color:#a56f00;font-size:26px;line-height:1}'
    '.star-dialog{width:min(520px,calc(100% - 24px));max-height:calc(100dvh - 32px);overflow:auto;padding:20px;border:1px solid #ecd3e1;border-radius:26px;background:var(--paper);color:var(--ink);box-shadow:0 24px 80px #40163255}'
    '.star-dialog::backdrop{background:#32142b8c;backdrop-filter:blur(3px);-webkit-backdrop-filter:blur(3px)}'
    '.star-dialog-head{display:flex;align-items:flex-start;gap:10px}.star-dialog-head>div{flex:1}.star-dialog-head h3{margin:3px 0 2px;font:600 24px/1.15 var(--serif)}'
    '.star-dialog-day{margin:0;color:var(--sub);font-size:13px}.star-dialog-hint{margin:12px 0 14px;color:var(--sub);font-size:13.5px;line-height:1.45}'
    '.star-tiles{display:grid;grid-template-columns:1fr 1fr;gap:10px}'
    '.star-tile{position:relative;display:flex;flex-direction:column;gap:8px;min-height:44px;padding:10px;border:1.5px solid #ecd3e1;border-radius:18px;background:#fff;color:var(--ink);text-align:left;font:inherit;cursor:pointer;transition:border-color .25s,background .25s,box-shadow .25s}'
    '.star-tile.star-answer{grid-column:1/-1;padding:14px 48px 12px 14px}'
    '.star-tile:focus-visible{outline:2px solid var(--wine);outline-offset:2px}'
    '.star-tile.on{border-color:#e2bd56;background:#fffaea;box-shadow:0 6px 18px #c98a0026}'
    '.star-tile-text{font:italic 16px/1.4 var(--serif);color:var(--ink);overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}'
    '.star-tile-img{display:block;width:100%;aspect-ratio:1;object-fit:cover;border-radius:12px;background:#f7eef3}'
    '.star-tile-label{color:var(--sub);font-size:12.5px;font-weight:650}'
    '.star-tile-mark{position:absolute;top:8px;right:8px;width:34px;height:34px;display:grid;place-items:center;border-radius:50%;background:#ffffffee;color:#b57a12;font-size:19px;box-shadow:0 2px 8px #0000001f}'
    '.star-tile.on .star-tile-mark{background:#ffe9a8;color:#a56f00}.star-tile:disabled{cursor:progress}'
    '.star-done{display:block;width:100%;margin-top:14px;min-height:48px}'
    ':root[data-theme=dark] .star-pick{background:linear-gradient(135deg,#2a2216,#2e2615);border-color:#5a4a22;box-shadow:none}:root[data-theme=dark] .star-pick-words span,:root[data-theme=dark] .star-pick-go{color:#e8cf95}'
    ':root[data-theme=dark] .star-pick-icon{background:#211a24;color:#f3d48a;box-shadow:none}:root[data-theme=dark] .star-pick.on .star-pick-icon{background:#5a4512;color:#fff2c9}'
    ':root[data-theme=dark] .star-dialog{border-color:#3a2b37;box-shadow:0 24px 80px #000c}:root[data-theme=dark] .star-tile{background:#211a24;border-color:#3a2b37}'
    ':root[data-theme=dark] .star-tile.on{background:#2e2615;border-color:#8a6a24;box-shadow:none}:root[data-theme=dark] .star-tile-mark{background:#1f1822ee;color:#f3d48a}'
    ':root[data-theme=dark] .star-tile.on .star-tile-mark{background:#5a4512;color:#fff2c9}:root[data-theme=dark] .star-tile-img{background:#2a2030}'
    '</style>'))

open(dst, 'w', encoding='utf-8').write(s)
print('seen ok', len(s))
