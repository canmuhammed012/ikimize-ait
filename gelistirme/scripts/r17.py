"""Güncelleme 17 (23 Aralık 2026): bir yıl tekrar etmeyen içerik, 10 ruh hâli, renkli çizim
araçları, kalıcı mesaj geçmişi, bildirim merkezinin temizlenmesi, daha anlaşılır ortak planlar.
usage: r17.py <in index.html> <out index.html> <icerik rev2 json> <sketch.txt> <photo.txt> <version>
"""
import sys, json, re, random

src, dst, bank_path, sketch_path, photo_path, version = sys.argv[1:7]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:120])
    s = s.replace(old, new)


def js_list(values):
    return json.dumps(values, ensure_ascii=False)


# ---------------------------------------------------------------- content
def prompts(path, name):
    global s
    m = re.search(r'const ' + name + r'=(\[.*?\]);\n', s)
    old = re.findall(r"'((?:[^'\\]|\\.)*)'", m.group(1))
    new = [l.strip() for l in open(path, encoding='utf-8') if l.strip()]
    merged = old + [x for x in new if x not in old]
    assert len(set(merged)) == len(merged) and len(merged) >= 366, (name, len(merged))
    # a fixed shuffle, so neighbouring days do not get look-alike prompts; the first one stays first
    rest = merged[1:]
    random.Random(name + '-17').shuffle(rest)
    merged = merged[:1] + rest
    s = s[:m.start()] + 'const ' + name + '=' + js_list(merged) + ';\n' + s[m.end():]
    return len(merged)

n_photo = prompts(photo_path, 'photoIdeas')
n_sketch = prompts(sketch_path, 'sketchIdeas')

bank = open(bank_path, encoding='utf-8').read().strip()
assert '</script' not in bank.lower()
m = re.search(r'const bankSeed=(\{"rev":1,.*?\]\]\});\n', s)
assert m
s = s[:m.start()] + 'const bankSeed=' + bank + ';\n' + s[m.end():]

# ---------------------------------------------------------------- ten moods
old_moods = s[s.index('const moods=[\n'):s.index('];\nconst moodCode=') + 3]
new_moods = """const moods=[
 ['huzurlu','Huzurlu','#e0f1e5','M11 23q3 3 6 0m6 0q3 3 6 0m-12 6q3 3 6 0','<path d="M34 11q-6 1-6 7 6-1 6-7z" fill="#78ae8c"/>'],
 ['mutlu','Mutlu','#ffe0b9','M11 24q3-5 6 0m6 0q3-5 6 0m-13 4h8q-4 7-8 0z','<path d="M32 10c-4-4-7 1 0 5 7-4 4-9 0-5z" fill="#e97a9b" stroke="none"/>'],
 ['enerjik','Enerjik','#fff0a6','M11 22q3-4 6 0m6 0q3-4 6 0m-11 5q4 5 8 0z','<path d="M33 4l-5 8h4l-3 7" fill="none" stroke="#e0a31a" stroke-width="1.8"/>'],
 ['aşık','Aşık','#ffd5e5','M16 30q2 2 4 0','<path d="M10.5 20.5c-1.6-1.6.4-3.8 2.2-2.1 1.8-1.7 3.8.5 2.2 2.1l-2.2 2.2zm12 0c-1.6-1.6.4-3.8 2.2-2.1 1.8-1.7 3.8.5 2.2 2.1l-2.2 2.2z" fill="#e2557f" stroke="none"/><path d="M33 9c-1.4-1.4.3-3.3 1.9-1.8 1.6-1.5 3.3.4 1.9 1.8l-1.9 1.9z" fill="#e2557f" stroke="none"/>'],
 ['özlemli','Özlemli','#eee0ff','M11 23q3 2 6 0m6 0q3 2 6 0m-10 7q3-2 6 0','<path d="M31 9c-1.5-1.5.3-3.5 2-1.9 1.7-1.6 3.5.4 2 1.9l-2 2z" fill="#a77bd8" stroke="none"/><path d="M14 26q-1 3 0 4" stroke="#76b7e4"/>'],
 ['dalgın','Dalgın','#e8dffb','M14 23h.1m12 0h.1m-8 6h4','<circle cx="30" cy="12" r="1" fill="#9574bb"/><circle cx="35" cy="8" r="2" fill="#9574bb"/>'],
 ['yorgun','Yorgun','#e3e7ff','M11 24h6m6 0h6m-11 5q2-3 4 0-2 3-4 0z','<path d="M30 8h5l-5 5h5m-1-10h4l-4 4h4" stroke="#7976ba"/>'],
 ['stresli','Stresli','#ffe3d4','M11 22l5 2m13-2-5 2m-11 6q2-2 4 0t4 0 4 0','<path d="M33 10q-3 5 0 6 3-1 0-6z" fill="#7cc2e8" stroke="none"/>'],
 ['üzgün','Üzgün','#e2effb','M11 24l5-2m8 0 5 2m-13 7q4-5 8 0','<path d="M29 25q-5 6-1 7 4 0 1-7z" fill="#76b7e4" stroke="none"/>'],
 ['hasta','Hasta','#dff2e3','M11 23q3-2 6 0m6 0q3-2 6 0m-12 6h5','<path d="M20 29l10 4" stroke="#70455e"/><circle cx="30.5" cy="33.2" r="1.7" fill="#e2557f" stroke="none"/><path d="M29 6q-2 0-2 2v3h4V8q0-2-2-2z" fill="#9fd3b0" stroke="none"/>']
];"""
rep(old_moods, new_moods)

# ---------------------------------------------------------------- coloured pens, stickers, shapes
old_paint = s[s.index("function paintSketch(context,lines,width,height,color='#423b40',background=true){"):s.index('const sketchImages=new WeakMap();')]
new_paint = r"""// a line may start with a style mark: [-9999, ink*10+size] (ink 10 = eraser) or [-9998, sticker*10+size]
const inks=['#423b40','#e2557f','#d64545','#f08c2e','#e9b419','#3fa66b','#3d8fd6','#8a5ad6','#8b5a3c','#ffffff'];
const inkNames=['Grafit','Pembe','Kırmızı','Turuncu','Sarı','Yeşil','Mavi','Mor','Kahve','Beyaz'];
const paperColor='#fdf8ed',penSizes=[2.6,5.5,11],eraserSizes=[10,20,36],stickerSizes=[34,56,92];
const stickers=['❤️','⭐','🌙','☀️','🌸','🐰','🦊','☁️','🎈','✨','🍓','🐾','🌈','🎁','💌','🍀','🐶','🐱','🌷','🍰','☕','🎶','💋','👑'];
function lineStyle(line,color){
 const head=line[0];
 if(head&&head[0]===-9998){const code=Math.max(0,head[1]|0);return {sticker:stickers[Math.floor(code/10)]||'❤️',size:stickerSizes[code%10]||56,points:line.slice(1)}}
 if(head&&head[0]===-9999){
  const code=Math.max(0,head[1]|0),ink=Math.floor(code/10),size=code%10;
  return ink===10?{color:paperColor,width:eraserSizes[size]||20,points:line.slice(1)}:{color:inks[ink]||color,width:penSizes[size]||2.6,points:line.slice(1)};
 }
 return {color,width:2.6,points:line};
}
function paintSketch(context,lines,width,height,color='#423b40',background=true){
 if(background){
  context.fillStyle=paperColor;
  context.fillRect(0,0,width,height);
 }
 context.lineCap='round';
 context.lineJoin='round';
 for(const line of lines){
  const style=lineStyle(line,color),points=style.points;
  if(!points.length)continue;
  if(style.sticker){
   context.save();
   context.font=style.size+'px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif';
   context.textAlign='center';context.textBaseline='middle';
   context.fillText(style.sticker,points[0][0],points[0][1]);
   context.restore();
   continue;
  }
  context.strokeStyle=context.fillStyle=style.color;
  context.lineWidth=style.width;
  context.beginPath();
  if(points.length===1){
   context.arc(points[0][0],points[0][1],style.width/2,0,Math.PI*2);
   context.fill();
  }else{
   context.moveTo(...points[0]);
   for(const point of points.slice(1))context.lineTo(...point);
   context.stroke();
  }
 }
}
// what the pen does now; the same pen draws on the daily sketch and on a shared sketch
const pen={ink:0,size:0,mode:'draw',sticker:0,shape:'heart'};
const penKey='ikimize-ait-kalem';
try{Object.assign(pen,JSON.parse(localStorage.getItem(penKey)||'{}'))}catch{}
if(!['draw','erase','sticker','shape'].includes(pen.mode))pen.mode='draw';
const shapes={
 heart:t=>[16*Math.sin(t)**3,-(13*Math.cos(t)-5*Math.cos(2*t)-2*Math.cos(3*t)-Math.cos(4*t))],
 star:t=>{const k=Math.floor(t/(Math.PI/5)),r=k%2?7:17,a=k*Math.PI/5-Math.PI/2;return [r*Math.cos(a),r*Math.sin(a)]},
 circle:t=>[16*Math.cos(t),16*Math.sin(t)],
 cloud:t=>{const r=13+3.2*Math.abs(Math.sin(3*t));return [r*1.25*Math.cos(t),r*.8*Math.sin(t)]}
};
const shapeNames={heart:'Kalp',star:'Yıldız',circle:'Daire',cloud:'Bulut'};
function startLine(point){
 if(pen.mode==='sticker')return {line:[[-9998,pen.sticker*10+pen.size],point],stamp:true};
 if(pen.mode==='shape'){
  const scale=[1.6,3,5][pen.size]||3,form=shapes[pen.shape]||shapes.heart;
  const steps=pen.shape==='star'?10:64,points=[];
  for(let i=0;i<=steps;i++){const [x,y]=form(pen.shape==='star'?i*Math.PI/5:i/steps*Math.PI*2);points.push([Math.round((point[0]+x*scale)*10)/10,Math.round((point[1]+y*scale)*10)/10])}
  return {line:[[-9999,pen.ink*10+Math.min(pen.size,1)],...points],stamp:true};
 }
 if(pen.mode==='erase')return {line:[[-9999,100+pen.size],point],stamp:false};
 return {line:pen.ink||pen.size?[[-9999,pen.ink*10+pen.size],point]:[point],stamp:false};
}
const penBars=[];
function savePen(){try{localStorage.setItem(penKey,JSON.stringify(pen))}catch{}}
function renderPens(){
 for(const bar of penBars){
  bar.querySelectorAll('[data-ink]').forEach(b=>b.setAttribute('aria-pressed',String(pen.mode!=='erase'&&pen.mode!=='sticker'&&Number(b.dataset.ink)===pen.ink)));
  bar.querySelectorAll('[data-size]').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.size)===pen.size)));
  bar.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===pen.mode)));
  bar.querySelectorAll('[data-sticker]').forEach(b=>b.setAttribute('aria-pressed',String(pen.mode==='sticker'&&Number(b.dataset.sticker)===pen.sticker)));
  bar.querySelectorAll('[data-shape]').forEach(b=>b.setAttribute('aria-pressed',String(pen.mode==='shape'&&b.dataset.shape===pen.shape)));
  bar.querySelector('.pen-stickers').hidden=pen.mode!=='sticker';
  bar.querySelector('.pen-shapes').hidden=pen.mode!=='shape';
  bar.querySelector('.pen-hint').textContent=pen.mode==='sticker'?'Kâğıtta bir yere dokun, çıkartma oraya yapışsın.':pen.mode==='shape'?'Dokunduğun yere '+shapeNames[pen.shape].toLocaleLowerCase('tr')+' çizilir.':pen.mode==='erase'?'Silgi açık: silmek istediğin yerin üstünden geç.':'';
 }
}
function penBar(host){
 const bar=element('div','','pen-bar');
 const colors=element('div','','pen-colors');colors.setAttribute('role','group');colors.setAttribute('aria-label','Kalem rengi');
 inks.forEach((ink,index)=>{const b=element('button','','pen-ink');b.type='button';b.dataset.ink=index;b.style.setProperty('--ink',ink);b.setAttribute('aria-label',inkNames[index]+' kalem');b.onclick=()=>{pen.ink=index;if(pen.mode!=='shape')pen.mode='draw';savePen();renderPens()};colors.append(b)});
 const modes=element('div','','pen-modes');
 const sizeLabels=['İnce','Orta','Kalın'];
 penSizes.forEach((_,index)=>{const b=element('button','','pen-size');b.type='button';b.dataset.size=index;b.setAttribute('aria-label',sizeLabels[index]);b.append(element('i'));b.onclick=()=>{pen.size=index;savePen();renderPens()};modes.append(b)});
 for(const [mode,label,icon] of [['draw','Kalem','✏️'],['erase','Silgi','🧽'],['sticker','Çıkartma','⭐'],['shape','Şekil','♡']]){
  const b=element('button','','pen-mode');b.type='button';b.dataset.mode=mode;b.append(element('span',icon,'pen-icon'),element('span',label,'pen-word'));
  b.onclick=()=>{pen.mode=mode;savePen();renderPens()};modes.append(b);
 }
 const tray=element('div','','pen-stickers');tray.setAttribute('role','group');tray.setAttribute('aria-label','Çıkartmalar');
 stickers.forEach((sticker,index)=>{const b=element('button',sticker,'pen-sticker');b.type='button';b.dataset.sticker=index;b.onclick=()=>{pen.mode='sticker';pen.sticker=index;savePen();renderPens()};tray.append(b)});
 const forms=element('div','','pen-shapes');forms.setAttribute('role','group');forms.setAttribute('aria-label','Şekiller');
 for(const [shape,icon] of [['heart','♡'],['star','☆'],['circle','○'],['cloud','☁︎']]){const b=element('button','','pen-shape');b.type='button';b.dataset.shape=shape;b.append(element('span',icon,'pen-icon'),element('span',shapeNames[shape],'pen-word'));b.onclick=()=>{pen.mode='shape';pen.shape=shape;savePen();renderPens()};forms.append(b)}
 bar.append(colors,modes,tray,forms,element('p','','pen-hint'));
 host.replaceChildren(bar);
 penBars.push(bar);
 renderPens();
}
"""
rep(old_paint, new_paint)

# the daily sketch uses the pen
rep("paper.onpointerdown=e=>{if(pointer!==null||e.button!==0||flowMoving)return;pointer=e.pointerId;paper.setPointerCapture(pointer);strokes.push([pencil(e)]);redraw();renderFlow()};\npaper.onpointermove=e=>{if(e.pointerId!==pointer)return;strokes.at(-1).push(pencil(e));redraw()};",
    "let penStamp=false;\npaper.onpointerdown=e=>{if(pointer!==null||e.button!==0||flowMoving)return;pointer=e.pointerId;paper.setPointerCapture(pointer);const begun=startLine(pencil(e));penStamp=begun.stamp;strokes.push(begun.line);redraw();renderFlow();if(penStamp&&navigator.vibrate)try{navigator.vibrate(12)}catch{}};\npaper.onpointermove=e=>{if(e.pointerId!==pointer||penStamp)return;strokes.at(-1).push(pencil(e));redraw()};")
rep("$('undo').onclick=()=>{if(pointer===null&&!flowMoving){strokes.pop();redraw();renderFlow()}};",
    "$('undo').onclick=()=>{if(pointer===null&&!flowMoving){strokes.pop();redraw();renderFlow()}};\n"
    "let wipeArmed=0;\n$('wipeSketch').onclick=()=>{\n if(pointer!==null||flowMoving||!strokes.length)return;\n if(Date.now()-wipeArmed>3000){wipeArmed=Date.now();$('wipeSketch').textContent='Emin misin? Tekrar dokun';setTimeout(()=>{if(Date.now()-wipeArmed>=3000)$('wipeSketch').textContent='Hepsini temizle'},3100);return}\n wipeArmed=0;strokes.splice(0);$('wipeSketch').textContent='Hepsini temizle';redraw();renderFlow();\n};\npenBar($('penTools'));")
rep(" $('undo').disabled=$('saveSketch').disabled=!strokes.length;",
    " $('undo').disabled=$('saveSketch').disabled=$('wipeSketch').disabled=!strokes.length;")
# a shared sketch uses it too
rep(" relayDraft.lines.push([pencil(event,relayCanvas)]);\n redrawRelay();\n};\nrelayCanvas.onpointermove=event=>{\n if(event.pointerId!==relayPointer)return;",
    " const begun=startLine(pencil(event,relayCanvas));\n relayStamp=begun.stamp;\n relayDraft.lines.push(begun.line);\n redrawRelay();\n};\nlet relayStamp=false;\npenBar($('relayPenTools'));\nrelayCanvas.onpointermove=event=>{\n if(event.pointerId!==relayPointer||relayStamp)return;")
rep(" $('undoRelay').hidden=$('saveRelay').hidden=mode==='view';",
    " $('undoRelay').hidden=$('saveRelay').hidden=$('relayPenTools').hidden=mode==='view';")

# ---------------------------------------------------------------- love notes: twenty ready ones, a real conversation
rep("""const loveLines=['Seni çok seviyorum ❤️','Seni çok özlüyorum 🥺','Aklımdasın ♡','Sana sarılmak istiyorum 🤗','Sana bir öpücük gönderdim 😘',
 'Seni düşünüyorum 💭','Seninle gurur duyuyorum ✨','Günaydın sevgilim ☀️','İyi geceler sevgilim 🌙','Her şey yolunda mı? Buradayım 🫶'];
const loveKey='ikimize-ait-ask',loveGap=30*60*1000;""",
"""const loveLines=['Seni çok seviyorum ❤️','Seni çok özlüyorum 🥺','Aklımdasın ♡','Sana sarılmak istiyorum 🤗','Sana bir öpücük gönderdim 😘',
 'Seni düşünüyorum 💭','Seninle gurur duyuyorum ✨','Günaydın sevgilim ☀️','İyi geceler sevgilim 🌙','Her şey yolunda mı? Buradayım 🫶',
 'Bugün çok güzelsin 😍','Seninle her şey daha güzel 🌸','Bir kahve içelim mi? ☕','Sana bir sarılma borcum var 🫂','Gülüşünü özledim 😊',
 'Geçmiş olsun, hep yanındayım 🤍','Başaracaksın, sana inanıyorum 💪','Bu akşam film yapalım mı? 🍿','Eve varınca haber ver 🏡','Sen benim en güzel tesadüfümsün 🍀'];
// the order of the chips: the time of day first (morning, night), then the rest
const loveOrder=()=>{const h=new Date().getHours();const first=h>=5&&h<12?[7]:h>=21||h<5?[8]:[];return [...first,...loveLines.keys()].filter((v,i,a)=>a.indexOf(v)===i)};
const loveKey='ikimize-ait-ask',loveGap=10*1000;
const chat={items:[],more:false,loaded:false,busy:false};""")
rep(""" if(!chips.children.length)chips.append(...loveLines.map((line,index)=>{
  const chip=element('button',line,'love-chip');chip.type='button';chip.onclick=()=>sendLove('love:'+(index+1),loveLines[index],chip);return chip}));""",
""" if(!chips.children.length)chips.append(...loveOrder().map(index=>{
  const chip=element('button',loveLines[index],'love-chip');chip.type='button';chip.onclick=()=>sendLove('love:'+(index+1),loveLines[index],chip);return chip}));
 if(!chat.loaded&&!chat.busy)loadChat();""")
rep(" $('loveWait').textContent=left?Math.ceil(left/60000)+' dk sonra yeniden':'Dokun, hemen gitsin';\n clearTimeout(loveTimer);\n if(left)loveTimer=setTimeout(renderLove,Math.min(left+500,60000));",
    " $('loveWait').textContent=left?'Birkaç saniye…':'Dokun, hemen gitsin';\n clearTimeout(loveTimer);\n if(left)loveTimer=setTimeout(renderLove,left+300);")
rep("""  $('loveStatus').textContent=data.why==='already-today'?'Az önce bir mesaj gitti; yarım saatte bir gönderebilirsin.'
   :data.why==='no-device'?'Gönderildi ♡ Sevgilin bildirimleri açmamış; uygulamayı açınca zilde görecek.'
   :'Gönderildi ♡ “'+words+'” sevgilinin telefonunda.';""",
"""  $('loveStatus').textContent=data.why==='already-today'?'Biraz yavaş ♡ Birkaç saniye sonra tekrar gönder.'
   :data.why==='no-device'?'Gönderildi ♡ Sevgilin bildirimleri açmamış; uygulamayı açınca görecek.'
   :'Gönderildi ♡';
  if(data.why!=='already-today'){loadChat();setTimeout(()=>{if($('loveStatus').textContent==='Gönderildi ♡')$('loveStatus').textContent=''},2500)}""")

chat_js = r"""
// ---- the conversation: every little message, kept for both of you
const clock=stamp=>new Date(stamp).toLocaleTimeString('tr-TR',{hour:'2-digit',minute:'2-digit'});
function chatDayLabel(stamp){
 const day=new Date(stamp),now=new Date();
 const key=d=>d.getFullYear()+'-'+d.getMonth()+'-'+d.getDate();
 if(key(day)===key(now))return 'Bugün';
 const y=new Date(now);y.setDate(now.getDate()-1);
 if(key(day)===key(y))return 'Dün';
 return day.toLocaleDateString('tr-TR',{day:'numeric',month:'long',weekday:'long'});
}
async function loadChat(older=false){
 if(chat.busy||!cloudMode||!cloudStatus?.together)return;
 chat.busy=true;
 const box=$('chatList'),fromBottom=box.scrollHeight-box.scrollTop;
 try{
  const oldest=chat.items.length?chat.items[chat.items.length-1].id:null;
  const data=await rpc('ia_messages',{p_before:older?oldest:null});
  const got=Array.isArray(data?.items)?data.items:[];
  if(older)chat.items=chat.items.concat(got.filter(x=>!chat.items.some(y=>y.id===x.id)));
  else{const low=got.length?got[got.length-1].id:Infinity;chat.items=got.concat(chat.items.filter(x=>x.id<low))}
  if(older||!chat.loaded||chat.items.length<=got.length)chat.more=!!data?.more;
  const first=!chat.loaded;chat.loaded=true;
  renderChat();
  if(older)box.scrollTop=box.scrollHeight-fromBottom;else if(first||fromBottom-box.clientHeight<80)box.scrollTop=box.scrollHeight;
 }catch{if(!chat.loaded)$('chatList').replaceChildren(element('p','Mesajlar yüklenemedi. İnternetini kontrol et.','chat-empty'))}
 finally{chat.busy=false}
}
function renderChat(){
 const list=[...chat.items].sort((a,b)=>a.id-b.id),nodes=[];
 let lastDay='';
 const lastMine=[...list].reverse().find(item=>item.mine);
 for(const item of list){
  const day=chatDayLabel(item.at);
  if(day!==lastDay){nodes.push(element('p',day,'chat-day'));lastDay=day}
  const bubble=element('div','','bubble '+(item.mine?'mine':'theirs'));
  bubble.append(element('span',item.body,'bubble-text'));
  const meta=element('span',clock(item.at),'bubble-time');
  if(item===lastMine)meta.textContent+=item.seen?' · ✓✓ görüldü':' · ✓ gönderildi';
  bubble.append(meta);
  nodes.push(bubble);
 }
 $('chatMore').hidden=!chat.more;
 $('chatList').replaceChildren(...(nodes.length?nodes:[element('p','Henüz mesajınız yok. İlk tatlı sözü sen gönder ♡','chat-empty')]));
}
$('chatMore').onclick=()=>loadChat(true);
setInterval(()=>{if(document.visibilityState==='visible'&&ready&&!$('loveCard').hidden)loadChat()},20000);
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'&&ready&&chat.loaded&&!$('loveCard').hidden)loadChat()});
// ---- a care button under the partner's mood, when the day is not an easy one
function renderMoodCare(other){
 const moodCare={hasta:[16,'🤒 Geçmiş olsun de'],üzgün:[4,'🫂 Ona sarılma gönder'],stresli:[17,'💪 Moral ver'],yorgun:[13,'☕ Kahve teklif et'],özlemli:[2,'🥺 Ben de özledim de']};
 const care=cloudMode&&cloudStatus?.together&&other?.mood&&moodCare[moodCode(other.mood)];
 const button=$('moodCare');
 button.hidden=!care;
 if(!care)return;
 button.textContent=care[1];
 button.onclick=()=>{sendLove('love:'+care[0],loveLines[care[0]-1],button);$('loveCard').scrollIntoView({behavior:'smooth',block:'center'})};
}
// ---- notifications already read in the app leave the phone's notification centre too
async function clearShownNotifications(){
 try{
  const registration=await navigator.serviceWorker?.getRegistration();
  const shown=await registration?.getNotifications?.();
  for(const notice of shown||[])notice.close();
 }catch{}
}
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')clearShownNotifications()});
addEventListener('pageshow',()=>setTimeout(clearShownNotifications,600));
"""
rep("$('doneNudge').onclick=()=>sendNudge($('doneNudge'));",
    "$('doneNudge').onclick=()=>sendNudge($('doneNudge'));" + chat_js)
rep(" $('partnerMood').textContent=other.mood?'Sevgilin bugün: '+moodName(other.mood):",
    " renderMoodCare(other);\n $('partnerMood').textContent=other.mood?'Sevgilin bugün: '+moodName(other.mood):")
# a push that arrives while the page is open: the conversation refreshes with it
rep("if(event.data?.fresh&&ready&&cloudStatus?.member){chime();",
    "if(event.data?.fresh&&ready&&cloudStatus?.member){chime();if(chat.loaded)loadChat();setTimeout(clearShownNotifications,4000);")

# ---------------------------------------------------------------- plans that say what to do
rep("""   const activity=question[1+Number(mine.choice[index])];
   const id=['plan',day,index].join('/');
   const saved=media.get(id);
   if(saved){suggestions.push(planCard(saved,albumPhotos()));return}
   const button=extraButton(activity+' · Planlara ekle',async()=>{
    button.disabled=true;
    try{
     await changeExtras([{id,kind:'plan',day,title:activity,photoId:''}]);""",
"""   const activity=question[1+Number(mine.choice[index])];
   const id=['plan',day,index].join('/');
   const saved=media.get(id);
   if(saved){suggestions.push(planCard(saved,albumPhotos()));return}
   const button=extraButton('',async()=>{
    button.disabled=true;
    try{
     await changeExtras([{id,kind:'plan',day,title:activity,photoId:'',ask:question[0]}]);
     confetti(30);""")
rep("""   button.disabled=!mediaReady||mediaError;
   suggestions.push(button);""",
"""   button.classList.add('plan-suggest');
   button.append(element('span','İkiniz de aynısını seçtiniz ♡','plan-suggest-kicker'),element('strong','“'+activity+'”'),element('span',question[0],'plan-suggest-ask'),element('span','＋ Ortak planlara ekle','plan-suggest-go'));
   button.disabled=!mediaReady||mediaError;
   suggestions.push(button);""")

old_plan_head = """function planCard(item,photos){
  const card=element('article','','extra-item');
  card.dataset.planId=item.id;
  card.tabIndex=-1;
  card.append(element('strong',item.title),element('p','Planlara eklendi · '+displayDay(item.day),'muted'));"""
new_plan_head = """// which quiz question a plan came from (plans saved before 23 December 2026 carry only the answer)
function planAsk(item){
 if(item.ask)return item.ask;
 const index=Number(item.id.split('/')[2]);
 if(!Number.isInteger(index))return '';
 for(const legacy of [false,true]){const q=quizFor(item.day,legacy)?.[index];if(q&&q.slice(1).includes(item.title))return q[0]}
 return '';
}
function planCard(item,photos){
  const card=element('article','','extra-item plan-card'+(item.done?' done':''));
  card.dataset.planId=item.id;
  card.tabIndex=-1;
  const ask=planAsk(item);
  const words=element('div','','plan-words');
  words.append(element('strong',(item.done?'✓ ':'')+item.title,'plan-title'));
  if(ask)words.append(element('p','“'+ask+'”','plan-ask'));
  words.append(element('p',(item.id.includes('/m')?'Kendi planınız':'Quizde ikiniz de seçtiniz')+' · '+displayDay(item.day)+(item.when?' · 📅 '+displayDay(item.when):''),'muted'));
  card.append(words);
  const actions=element('div','','plan-actions');
  const done=extraButton(item.done?'↺ Yapılmadı say':'✓ Yaptık!',async()=>{
   done.disabled=true;
   try{await changeExtras([{...item,done:!item.done}]);if(!item.done){confetti(60);cheer('Bir plan daha gerçek oldu ♡')}}catch{done.disabled=false}
  });
  const when=element('input');when.type='date';when.value=item.when||'';when.className='plan-when';when.setAttribute('aria-label','“'+item.title+'” için tarih seç');
  when.onchange=async()=>{when.disabled=true;try{await changeExtras([{...item,when:dayIsValid(when.value)?when.value:''}])}catch{when.disabled=false}};
  const whenLabel=element('label','','plan-when-label');whenLabel.append(element('span','📅 Ne zaman?'),when);
  const remove=extraButton('Kaldır',async()=>{
   if(remove.dataset.armed!=='1'){remove.dataset.armed='1';remove.textContent='Emin misin?';setTimeout(()=>{remove.dataset.armed='';remove.textContent='Kaldır'},3000);return}
   remove.disabled=true;
   try{await changeExtras([],[item.id])}catch{remove.disabled=false}
  });
  remove.classList.add('plan-remove');
  actions.append(done,whenLabel,remove);
  const note=element('input');note.type='text';note.maxLength=200;note.className='plan-note';note.value=item.note||'';
  note.placeholder='Detay ekle: nerede, ne getirelim, kim ne yapacak…';note.setAttribute('aria-label','“'+item.title+'” için detay');note.enterKeyHint='done';
  note.onchange=async()=>{const value=note.value.replace(/\\s+/g,' ').trim();if(value===(item.note||''))return;note.disabled=true;try{await changeExtras([{...item,note:value}])}catch{note.disabled=false}};
  note.onkeydown=event=>{if(event.key==='Enter')note.blur()};
  card.append(actions,note);"""
rep(old_plan_head, new_plan_head)
rep(""" const plans=recordsOf('plan').sort((a,b)=>b.day.localeCompare(a.day));
 const cards=plans.map(item=>planCard(item,photos));
 $('planList').replaceChildren(...(cards.length?cards:[element('p','Henüz plan eklemediniz.','muted')]));""",
""" const plans=recordsOf('plan').sort((a,b)=>(!!a.done-!!b.done)||(a.when||'9').localeCompare(b.when||'9')||b.day.localeCompare(a.day));
 const cards=plans.map(item=>planCard(item,photos));
 const doneCount=plans.filter(item=>item.done).length;
 $('planScore').textContent=plans.length?plans.length+' plan · '+doneCount+' tanesi yapıldı'+(doneCount&&doneCount===plans.length?' 🏆':''):'';
 $('planList').replaceChildren(...(cards.length?cards:[element('p','Henüz plan yok. Quizde aynı etkinliği seçtiğinizde ya da aşağıdan kendiniz ekleyebilirsiniz.','muted')]));
 $('planAddBtn').disabled=!mediaReady||mediaError||!$('planAddText').value.trim();""")
plan_add_js = """
$('planAddText').oninput=()=>{$('planAddBtn').disabled=!mediaReady||mediaError||!$('planAddText').value.trim()};
$('planAdd').onsubmit=async event=>{
 event.preventDefault();
 const title=$('planAddText').value.replace(/\\s+/g,' ').trim().slice(0,150);
 if(!title)return;
 $('planAddBtn').disabled=true;
 try{
  await changeExtras([{id:'plan/'+today+'/m'+Date.now().toString(36),kind:'plan',day:today,title,photoId:'',ask:''}]);
  $('planAddText').value='';confetti(30);
 }catch{$('planAddStatus').textContent='Plan kaydedilemedi. Tekrar dene.'}
 $('planAddBtn').disabled=!$('planAddText').value.trim();
};
function weekStart(day){"""
rep("\nfunction weekStart(day){", plan_add_js)
rep(" if(kind==='plan'&&new RegExp('^plan/'+day+'/[0-2]$').test(id)&&isText(record.title,160)&&isText(record.photoId,110))return {...base,title:record.title,photoId:record.photoId};",
    " if(kind==='plan'&&new RegExp('^plan/'+day+'/([0-2]|m[a-z0-9]{1,16})$').test(id)&&isText(record.title,160)&&isText(record.photoId,110))return {...base,title:record.title,photoId:record.photoId,ask:isText(record.ask,300)?record.ask:'',done:record.done===true,when:dayIsValid(record.when||'')?record.when:'',note:isText(record.note,200)?record.note:''};")


# ---------------------------------------------------------------- small fixes found on the way
# the quiz result and its plan ideas were folded away; they open by themselves when there is an idea to add
rep(""" $('responseQuiz').replaceChildren(...(quiz?[quiz]:[]));
 renderResponseExtras(day,mine,other);
}""", """ $('responseQuiz').replaceChildren(...(quiz?[quiz]:[]));
 renderResponseExtras(day,mine,other);
 const ideas=$('responsePlans').querySelectorAll('.plan-suggest').length;
 quizDetails.querySelector('summary').textContent=ideas?'Quiz sonucu · '+ideas+' ortak plan fikri ♡':'Quiz sonucu ve ortak fikirler';
 if(ideas&&quizDetails.dataset.auto!==day){quizDetails.dataset.auto=day;quizDetails.open=true}
}""")
# “Seni bekleyenler” showed the partner's finished quiz twice
rep(""" if((other.hasQuiz||isQuiz(other.choice))&&!isQuiz(mine.choice)){
  sign.push('quiz');
  items.push(waitingItem('✦','Sevgilin bugünün quizini bitirdi','Sen de çöz, aynı cevapları görelim.',waitingButton('Çöz',()=>goToTask(2))));
 }
""", "")
# the shared sketches (start one, see the old ones) were on the page but never shown
rep('<section class="card extras-card" id="sharedSketches" hidden>', '<section class="card extras-card" id="sharedSketches">')
rep('<h3>Çizimi tamamla</h3><p class="muted">Birkaç', '<h3>Birlikte çizelim</h3><p class="muted">Birkaç')

# ---------------------------------------------------------------- version
rep("const appVersion='202612030424';", "const appVersion='" + version + "';")

# ---------------------------------------------------------------- page
rep('<div class="step">06 · Günün karakalemi</div>', '<div class="step">06 · Günün çizimi</div>')
rep('aria-label="Fare veya dokunmayla kullanılabilen karakalem çizim alanı"></canvas><div class="tools-row"><button type="button" id="undo" disabled>Son çizgiyi sil</button>',
    'aria-label="Fare veya dokunmayla kullanılabilen çizim alanı"></canvas><div class="pen-tools" id="penTools"></div><div class="tools-row"><button type="button" id="undo" disabled>↶ Geri al</button><button type="button" id="wipeSketch" disabled>Hepsini temizle</button>')
rep('<p class="creative-small">Parmağınla veya fareyle çiz. “Çizimi kaydet ve ilerle” ile çizimini günlüğe ekle.</p>',
    '<p class="creative-small">Renk, kalınlık, silgi, çıkartma ve şekillerle çiz. “Çizimi kaydet ve ilerle” ile günlüğe ekle.</p>')
rep('<canvas id="relayPaper" class="paper" width="720" height="360" aria-label="Ortak çizim kâğıdı"></canvas></div>',
    '<canvas id="relayPaper" class="paper" width="720" height="360" aria-label="Ortak çizim kâğıdı"></canvas></div><div class="pen-tools" id="relayPenTools"></div>')
rep('<button id="undoRelay" type="button">Son çizgimi sil</button>', '<button id="undoRelay" type="button">↶ Geri al</button>')
rep('<div class="love-head"><strong id="loveTitle">Sevgiline anlık mesaj 💌</strong><span class="love-wait" id="loveWait"></span></div><div class="love-chips" id="loveChips"></div>',
    '<div class="love-head"><strong id="loveTitle">Mesajlarımız 💌</strong><span class="love-wait" id="loveWait"></span></div>'
    '<div class="chat" id="chatList" role="log" aria-label="Mesaj geçmişi" tabindex="0"></div><button type="button" class="chat-more" id="chatMore" hidden>↑ Daha eski mesajlar</button>'
    '<div class="love-chips" id="loveChips" role="group" aria-label="Hazır mesajlar"></div>')
rep('<input type="text" id="loveText" aria-label="Kendi mesajın" maxlength="240" placeholder="Ya da kendi mesajını yaz…"',
    '<input type="text" id="loveText" aria-label="Kendi mesajın" maxlength="200" placeholder="Bir mesaj yaz…"')
rep('<div id="partnerMood" class="pill">♡ Partnerin henüz ruh halini paylaşmadı.</div>',
    '<div id="partnerMood" class="pill">♡ Partnerin henüz ruh halini paylaşmadı.</div><button type="button" class="mood-care" id="moodCare" hidden></button>')
rep('<p class="muted">Quizde aynı etkinliği seçtiğiniz günlerde Yanıtlarımız’dan buraya bir fikir ekleyin.</p><div id="planList" class="extra-list"></div></section>',
    '<p class="muted">Quizde aynı etkinliği seçtiğinizde fikir buraya gelir. Tarih koyun, yapınca “✓ Yaptık!” deyin.</p><p class="plan-score" id="planScore"></p><div id="planList" class="extra-list"></div>'
    '<form class="plan-add" id="planAdd"><input type="text" id="planAddText" maxlength="150" placeholder="Kendi planınızı yazın: ör. Cumartesi sahilde kahvaltı" aria-label="Yeni ortak plan" autocomplete="off" enterkeyhint="done"><button type="submit" class="action" id="planAddBtn" disabled>＋ Ekle</button></form><p class="creative-small" id="planAddStatus" role="status"></p></section>')

css = """
.moods{grid-template-columns:repeat(5,minmax(0,1fr))}.moods button{padding:8px 2px}
.mood-care{display:inline-flex;align-items:center;gap:6px;margin-top:9px;min-height:42px;padding:8px 14px;border:1px solid #efb8d0;border-radius:999px;background:#fff;color:#7a2d55;font:650 13.5px system-ui,sans-serif;cursor:pointer}.mood-care[hidden]{display:none}
.pen-bar{display:grid;gap:8px;margin-top:10px}
.pen-colors{display:flex;flex-wrap:wrap;gap:6px}
.pen-ink{width:32px;height:32px;min-height:32px;padding:0;border-radius:50%;border:2px solid #fff;background:var(--ink);box-shadow:0 0 0 1px #d9c3d2;cursor:pointer;transition:transform .15s}
.pen-ink[aria-pressed=true]{transform:scale(1.15);box-shadow:0 0 0 2px var(--wine)}
.pen-modes,.pen-shapes{display:flex;flex-wrap:wrap;gap:5px}
.pen-size,.pen-mode,.pen-shape{display:inline-flex;align-items:center;justify-content:center;gap:5px;min-height:40px;min-width:40px;padding:6px 11px;border:1px solid #e2cada;border-radius:19px;background:#fff7fc;color:#702e58;font:650 13px system-ui,sans-serif;cursor:pointer}
.pen-size i{display:block;border-radius:50%;background:currentColor}.pen-size[data-size="0"] i{width:5px;height:5px}.pen-size[data-size="1"] i{width:9px;height:9px}.pen-size[data-size="2"] i{width:15px;height:15px}
.pen-mode[aria-pressed=true],.pen-shape[aria-pressed=true]{background:var(--wine);border-color:var(--wine);color:#fff}.pen-size[aria-pressed=true]{border-color:var(--wine);box-shadow:inset 0 0 0 2px var(--wine);background:#fff}.pen-size{color:#702e58}.pen-mode:first-of-type{margin-left:6px}
.pen-stickers{display:grid;grid-template-columns:repeat(auto-fill,minmax(42px,1fr));gap:4px;padding:8px;border-radius:14px;background:#fff7fc;border:1px solid #f0dbe7}.pen-stickers[hidden],.pen-shapes[hidden]{display:none}
.pen-sticker{min-height:42px;border:0;border-radius:12px;background:none;font-size:24px;cursor:pointer;transition:transform .15s}.pen-sticker[aria-pressed=true]{background:#f8dcea;transform:scale(1.12)}
.pen-hint{margin:0;color:var(--sub);font-size:12.5px}.pen-hint:empty{display:none}
.pen-tools[hidden]{display:none}
.chat{max-height:min(46vh,340px);min-height:72px;overflow-y:auto;margin:0 -4px 10px;padding:6px 4px;display:flex;flex-direction:column;gap:6px;overscroll-behavior:contain;scroll-behavior:smooth}
.chat-day{align-self:center;margin:6px 0 2px;padding:2px 10px;border-radius:999px;background:#ffffffb3;color:var(--sub);font-size:11.5px;font-weight:650}
.bubble{max-width:82%;padding:8px 12px 6px;border-radius:18px;font-size:14.5px;line-height:1.35;overflow-wrap:anywhere;box-shadow:0 2px 6px #5a254b12;animation:ia-rise .25s both}
.bubble.mine{align-self:flex-end;background:var(--wine);color:#fff;border-bottom-right-radius:6px}
.bubble.theirs{align-self:flex-start;background:#fff;color:var(--ink);border:1px solid #f1d4e3;border-bottom-left-radius:6px}
.bubble-text{display:block;white-space:pre-wrap}.bubble-time{display:block;margin-top:3px;font-size:11px;opacity:.72;text-align:right}
.chat-empty{margin:auto;padding:12px;text-align:center;color:var(--sub);font-size:13.5px}
.chat-more{display:block;margin:-4px auto 10px;min-height:36px;padding:5px 14px;border:1px solid #efb8d0;border-radius:999px;background:#fff;color:#7a2d55;font:600 12.5px system-ui,sans-serif;cursor:pointer}.chat-more[hidden]{display:none}
.love-chips{flex-wrap:nowrap;overflow-x:auto;padding:2px 2px 6px;margin:0 -2px;scroll-snap-type:x proximity;scrollbar-width:none}.love-chips::-webkit-scrollbar{display:none}.love-chip{flex:none;scroll-snap-align:start;white-space:nowrap}
.plan-suggest{display:flex;flex-direction:column;align-items:flex-start;gap:3px;width:100%;padding:12px 14px;text-align:left;border-radius:16px;background:linear-gradient(135deg,#fff5fa,#fff9ef)}
.plan-suggest strong{font:600 19px var(--serif);color:var(--wine)}.plan-suggest-kicker{font-size:11.5px;font-weight:750;letter-spacing:.06em;text-transform:uppercase;color:#a2557f}.plan-suggest-ask{color:var(--sub);font-size:13px}.plan-suggest-go{margin-top:4px;font-weight:700;color:var(--wine)}
.plan-card{flex-direction:column;align-items:stretch}.plan-words{display:grid;gap:2px}.plan-title{font:600 18px var(--serif);color:var(--wine)}.plan-ask{margin:0;font:italic 14px/1.35 var(--serif);color:var(--ink)}
.plan-card.done{opacity:.78}.plan-card.done .plan-title{color:#3f7a55}
.plan-actions{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-top:6px}.plan-actions .quiz-back{min-height:40px;padding:6px 12px;font-size:13.5px}.extras-card .plan-when-label{display:flex;flex:1 0 100%;order:3;align-items:center;gap:6px;margin:0;font-size:13px;color:var(--sub)}.plan-actions .plan-remove{order:2}.plan-when-label span{white-space:nowrap}.plan-when-label .plan-when{flex:0 1 11em}.plan-when{width:9.5em;min-height:40px;border:1px solid #e2cada;border-radius:12px;padding:4px 6px;background:#fff;color:var(--ink);font:13.5px system-ui,sans-serif}.plan-card label:not(.plan-when-label){margin-top:6px}
.plan-remove{margin-left:auto;opacity:.75}.plan-note{width:100%;min-height:40px;margin-top:6px;padding:8px 10px;border:1px dashed #e2bcd2;border-radius:12px;background:#fffafd;color:var(--ink);font:14px system-ui,sans-serif}.plan-note:focus{border-style:solid}:root[data-theme=dark] .plan-note{background:#1d1620;border-color:#5a3a4c;color:#f1e6ee}
.plan-score{margin:4px 0 0;font-weight:700;color:var(--wine);font-size:14px}.plan-score:empty{display:none}
.plan-add{display:flex;gap:8px;margin-top:12px}.plan-add input{flex:1;min-width:0;min-height:44px;padding:10px 12px;border-radius:14px;border:1px solid #e2cada;background:#fff;font:16px system-ui,sans-serif;color:var(--ink)}.plan-add button{flex:none}
:root[data-theme=dark] .pen-size,:root[data-theme=dark] .pen-mode,:root[data-theme=dark] .pen-shape,:root[data-theme=dark] .chat-more,:root[data-theme=dark] .mood-care{background:#220a19;border-color:#463440;color:#f2c6dc}
:root[data-theme=dark] .pen-mode[aria-pressed=true],:root[data-theme=dark] .pen-shape[aria-pressed=true]{background:#a8476f;border-color:#a8476f;color:#fff}:root[data-theme=dark] .pen-size[aria-pressed=true]{background:#3a2433;border-color:#f2a7c6;box-shadow:inset 0 0 0 2px #f2a7c6;color:#f2a7c6}:root[data-theme=dark] .pen-ink{border-color:#1f1822}
:root[data-theme=dark] .pen-stickers{background:#1d1620;border-color:#3a2b37}:root[data-theme=dark] .pen-sticker[aria-pressed=true]{background:#3a2433}
:root[data-theme=dark] .bubble.theirs{background:#211a24;border-color:#3a2b37;color:#f1e6ee}:root[data-theme=dark] .chat-day{background:#ffffff14}
:root[data-theme=dark] .plan-suggest{background:linear-gradient(135deg,#2a1b26,#241d1f)}:root[data-theme=dark] .plan-when,:root[data-theme=dark] .plan-add input{background:#1d1620;border-color:#463440;color:#f1e6ee}
:root[data-theme=dark] .plan-card.done .plan-title{color:#9fdcb4}
@media(max-width:480px){.pen-word{display:none}.pen-size,.pen-mode,.pen-shape{min-width:38px;padding:6px 8px;font-size:17px}.pen-ink{width:26px;height:26px;min-height:26px}.pen-colors{gap:5px}.pen-mode:first-of-type{margin-left:2px}.moods{gap:4px}.moods button{font-size:10.5px}}
@media(prefers-reduced-motion:reduce){.bubble{animation:none}.chat{scroll-behavior:auto}}
"""
rep('</style>', css + '</style>')

open(dst, 'w', encoding='utf-8').write(s)
print('OK photo', n_photo, 'sketch', n_sketch, len(s))
