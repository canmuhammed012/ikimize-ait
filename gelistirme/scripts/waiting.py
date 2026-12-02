"""Round 10: what is waiting for you, on the first screen; stars where the memories are;
slower, calmer motion.
usage: waiting.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ------------------------------------------------------------------ "Seni bekleyenler", right under the hero
rep('<button id="capsuleAlert" class="capsule-alert" type="button" hidden></button>\n', '')
i = s.index('<div class="hero">')
j = s.index('<div class="quote">', i)
s = s[:j] + ('<section class="waiting" id="waiting" aria-labelledby="waitingTitle" hidden>'
             '<div class="waiting-head"><h2 id="waitingTitle">Seni bekleyenler</h2><span class="waiting-count" id="waitingCount"></span></div>'
             '<button id="capsuleAlert" class="capsule-alert waiting-item" type="button" hidden></button>'
             '<div id="waitingList"></div></section>\n') + s[j:]

rep(" renderRelays();\n renderMemoryMonth();\n}", " renderRelays();\n renderMemoryMonth();\n renderWaiting();\n}")
rep(" renderTogether();", " renderTogether();renderWaiting();")

rep("const tabs=[$('todayTab')", r"""// ---- what the partner left for you, in one place on the first screen
let waitingSign='';
function waitingItem(icon,title,detail,action){
 const item=element('div','','waiting-item');
 const words=element('div','','waiting-words');
 words.append(element('strong',title));
 if(detail)words.append(element('p',detail,'waiting-detail'));
 item.append(element('span',icon,'waiting-icon'),words);
 if(action)item.append(action);
 return item;
}
function waitingButton(label,run){const button=element('button',label,'action waiting-go');button.type='button';button.onclick=()=>run(button);return button}
function renderWaiting(){
 if(!ready)return;
 const other=rows.find(row=>row.day===today&&!row.mine)||{};
 const mine=rows.find(row=>row.day===today&&row.mine)||{};
 const items=[],sign=[];
 for(const item of recordsOf('relay').filter(item=>!item.added&&item.person!==role).sort((a,b)=>b.day.localeCompare(a.day))){
  sign.push('relay'+item.id);
  items.push(waitingItem('✎','Partnerin bir çizime başladı','Tamamlama sırası sende · '+displayDay(item.day),waitingButton('Tamamla',button=>openRelay(item,button))));
 }
 if(other.note){
  sign.push('note'+other.note);
  items.push(waitingItem('💌','Partnerinin bugünkü notu','“'+other.note+'”'));
 }
 const song=songInfo(other.song||'');
 if(song){
  sign.push('song'+song.url);
  const link=element('a','Dinle','action waiting-go');
  link.href=song.url;link.target='_blank';link.rel='noopener noreferrer';
  link.setAttribute('aria-label','Partnerinin şarkısını '+song.service+'’da dinle');
  items.push(waitingItem('♪','Partnerin bugünün şarkısını seçti',song.service,link));
 }
 const theyAnswered=!!(other.answer||other.hasAnswer),iAnswered=!!mine.answer;
 if(theyAnswered&&!iAnswered){
  sign.push('answer');
  items.push(waitingItem('?','Partnerin bugünkü soruyu cevapladı','Sen de cevaplayınca ikinizinkini yan yana görürsünüz.',waitingButton('Cevapla',()=>goToTask(1))));
 }else if(theyAnswered&&iAnswered){
  sign.push('both');
  items.push(waitingItem('♡','İkinizin cevabı hazır','“'+questionFor(today)+'”',waitingButton('Oku',()=>openResponseDay(today))));
 }
 if((other.hasQuiz||isQuiz(other.choice))&&!isQuiz(mine.choice)){
  sign.push('quiz');
  items.push(waitingItem('✦','Partnerin bugünün quizini bitirdi','Sen de çöz, aynı cevapları görelim.',waitingButton('Çöz',()=>goToTask(2))));
 }
 const capsule=!$('capsuleAlert').hidden;
 const count=items.length+(capsule?1:0);
 $('waiting').hidden=!count;
 $('waitingCount').textContent=count?String(count):'';
 const key=sign.join('|');
 if(key===waitingSign)return;
 waitingSign=key;
 $('waitingList').replaceChildren(...items);
 const g=motion();
 if(g&&items.length)g.fromTo('#waitingList > *',{opacity:0,y:18},{opacity:1,y:0,duration:.55,stagger:.1,ease:'power3.out',clearProps:'opacity,transform'});
}
// a star on every photo in the album
function starToggle(day,person,type,label){
 const id=['star',day,person,type].join('/'),on=media.has(id);
 const button=element('button',on?'★':'☆','star-toggle'+(on?' on':''));
 button.type='button';
 button.setAttribute('aria-pressed',String(on));
 button.setAttribute('aria-label',label+' · Yıldızla');
 button.disabled=!mediaReady||mediaError;
 button.onclick=async event=>{
  event.stopPropagation();
  const g=motion();
  if(g)g.fromTo(button,{scale:1},{keyframes:{scale:[1,1.45,.9,1]},duration:.6,ease:'power2.out'});
  button.disabled=true;
  try{await changeExtras(on?[]:[{id,kind:'star',day,person,type}],on?[id]:[])}
  catch{button.disabled=false}
 };
 return button;
}
const tabs=[$('todayTab')""")
rep("  card.append(open);\n  return card;\n });\n $('collage').replaceChildren(...cards);",
    "  card.append(open);\n  card.append(starToggle(item.day,item.person,'photo',item.caption||'Günün karesi'));\n  return card;\n });\n $('collage').replaceChildren(...cards);")

# ------------------------------------------------------------------ Yanıtlar: starring sits right under the day's question
rep('<div class="star-actions" id="responseStars" role="group" aria-label="Anıları yıldızla"></div>\n', '')
rep('<p id="responseQuestion" class="question"></p>',
    '<p id="responseQuestion" class="question"></p>\n'
    ' <div class="star-bar" id="starBar" hidden><span class="star-bar-label" aria-hidden="true">★ Bu günden yıldızla</span>'
    '<div class="star-actions" id="responseStars" role="group" aria-label="Bu günden yıldızla"></div></div>')
rep(" stars.replaceChildren(...actions);", " stars.replaceChildren(...actions);\n $('starBar').hidden=!actions.length;")

# ------------------------------------------------------------------ calmer motion
rep("g.fromTo(items,{opacity:0,y:14},{opacity:1,y:0,duration:.36,ease:'power2.out',stagger:.045,clearProps:'opacity,transform'});",
    "g.fromTo(items,{opacity:0,y:28},{opacity:1,y:0,duration:.7,ease:'power3.out',stagger:.11,clearProps:'opacity,transform'});")
rep("g.to(navPill,{x,width,duration:.45,ease:'back.out(1.25)',overwrite:true});", "g.to(navPill,{x,width,duration:.6,ease:'back.out(1.2)',overwrite:true});")
rep("g.fromTo(steps[now],{opacity:0,x:from<now?28:-28},{opacity:1,x:0,duration:.34,ease:'power2.out',clearProps:'opacity,transform'});",
    "g.fromTo(steps[now],{opacity:0,x:from<now?48:-48},{opacity:1,x:0,duration:.6,ease:'power3.out',clearProps:'opacity,transform'});")
rep("g.from('#inboxList > *',{opacity:0,y:-6,duration:.25,stagger:.04,ease:'power2.out',clearProps:'opacity,transform'})",
    "g.from('#inboxList > *',{opacity:0,y:-10,duration:.45,stagger:.08,ease:'power3.out',clearProps:'opacity,transform'})")

# ------------------------------------------------------------------ styles
rep('</style>', (
    'html,body{overscroll-behavior-x:none}#dailyFlow{touch-action:pan-y pinch-zoom}#dailyFlow canvas{touch-action:none}'
    '.waiting{margin:-10px 0 24px;padding:16px 16px 6px;border-radius:20px;background:#fff;border:1px solid #ecd3e1;box-shadow:0 10px 28px #5a254b14}.waiting[hidden]{display:none}'
    '.waiting-head{display:flex;align-items:center;gap:9px;margin:0 2px 8px}.waiting-head h2{margin:0;font:600 20px var(--serif);color:var(--ink)}'
    '.waiting-count{min-width:24px;height:24px;padding:0 7px;border-radius:12px;background:#d6456f;color:#fff;font:700 12.5px/24px system-ui,sans-serif;text-align:center}'
    '.waiting-item{display:flex;align-items:center;gap:12px;width:100%;margin:0;padding:12px 2px;border:0;border-top:1px solid #f1e2ea;background:none;text-align:left;color:var(--ink);font:inherit}'
    '#waitingList .waiting-item:first-child{border-top:1px solid #f1e2ea}.waiting-head+.waiting-item[hidden]+#waitingList .waiting-item:first-child{border-top:0}'
    '.waiting-icon{flex:none;width:40px;height:40px;display:grid;place-items:center;border-radius:50%;background:#f8e2ee;color:var(--wine);font-size:18px}'
    '.waiting-words{flex:1;min-width:0}.waiting-words strong{display:block;font-size:14.5px;line-height:1.3}.waiting-detail{margin:3px 0 0;color:var(--sub);font-size:13.5px;line-height:1.4;overflow-wrap:anywhere}'
    '.waiting-go{flex:none;min-height:44px;padding:9px 16px;font-size:14px;text-decoration:none;display:inline-flex;align-items:center}'
    '.capsule-alert.waiting-item{font-weight:700;color:var(--wine);cursor:pointer;min-height:56px;padding-left:54px;position:relative}.capsule-alert.waiting-item[hidden]{display:none}'
    '.capsule-alert.waiting-item::before{content:"✉";position:absolute;left:2px;top:50%;width:40px;height:40px;margin-top:-20px;display:grid;place-items:center;border-radius:50%;background:#f8e2ee;font-size:18px}'
    ':root[data-theme=dark] .waiting{background:#211a24;border-color:#3a2b37;box-shadow:none}:root[data-theme=dark] .waiting-item,:root[data-theme=dark] #waitingList .waiting-item:first-child{border-color:#3a2b37}'
    ':root[data-theme=dark] .waiting-icon,:root[data-theme=dark] .capsule-alert.waiting-item::before{background:#3a2433;color:#f2a7c6}:root[data-theme=dark] .capsule-alert.waiting-item{color:#f2a7c6}'
    # stars
    '.polaroid{position:relative}.star-toggle,.polaroid .star-toggle{position:absolute;top:10px;right:10px;z-index:2;width:44px;height:44px;display:grid;place-items:center;padding:0;border:0;border-radius:50%;background:#fffffff0;color:#b57a12;font-size:21px;line-height:1;box-shadow:0 3px 10px #0000002e;cursor:pointer}'
    '.star-toggle.on,.polaroid .star-toggle.on{background:#fff4cf;color:#c98a00}:root[data-theme=dark] .polaroid .star-toggle{background:#1f1822f0;color:#f3d48a}:root[data-theme=dark] .polaroid .star-toggle.on{background:#5a4512;color:#fff2c9}.star-toggle:focus-visible{outline:2px solid var(--wine);outline-offset:2px}'
    '.star-bar{margin:4px 0 18px;padding:12px 14px;border-radius:16px;background:#fff8e6;border:1px solid #f0dfb0}.star-bar[hidden]{display:none}'
    '.star-bar-label{display:block;margin-bottom:8px;color:#8a5a00;font-size:12.5px;font-weight:700;letter-spacing:.04em;text-transform:uppercase}'
    '.star-bar .star-actions{display:flex;flex-wrap:wrap;gap:8px}.star-bar .star-actions button{border-color:#ead39a;background:#fff;color:#6b4500}'
    '.star-bar .star-actions button[aria-pressed=true]{background:#ffe9a8;border-color:#e2bd56;color:#5a3a00;font-weight:700}'
    ':root[data-theme=dark] .star-bar{background:#2e2615;border-color:#5a4a22}:root[data-theme=dark] .star-bar-label{color:#f3d48a}'
    ':root[data-theme=dark] .star-bar .star-actions button{background:#211a24;border-color:#5a4a22;color:#f3e2b8}:root[data-theme=dark] .star-bar .star-actions button[aria-pressed=true]{background:#5a4512;color:#fff2c9}'
    '</style>'))

open(dst, 'w', encoding='utf-8').write(s)
print('waiting ok', len(s))
