"""Apply the fixes to the journal page. Every replacement must match exactly once."""
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    found = s.count(old)
    assert found == count, (found, old[:90])
    s = s.replace(old, new)


# --- CSS: shared drawing canvas was squashed on short screens -------------
rep(".relay-preview .paper{max-height:42dvh}",
    ".relay-preview .paper{width:auto;max-width:100%;max-height:42dvh;margin:0 auto}")

# --- Capsule photo picker sat glued to its label ---------------------------
rep(".backup-info{max-width:650px}",
    ".backup-info{max-width:650px}.extras-card input[type=file]{display:block;max-width:100%;margin-top:5px;font:inherit;font-size:13px}")

# --- Banner names the active role ----------------------------------------
rep('<span><b>Deneme modu.</b> Kayıtlar bu tarayıcıda kalır.</span>',
    '<span id="demoText"><b>Deneme modu.</b> Kayıtlar bu tarayıcıda kalır.</span>')

# --- Sketch download goes through the shared download helper --------------
rep("$('saveSketch').onclick=()=>{const a=document.createElement('a');a.href=paper.toDataURL('image/png');a.download='ikimize-ait-karakalem-'+today+'.png';a.click()};",
    "$('saveSketch').onclick=async()=>{\n"
    " try{$('dailyRelayStatus').textContent=downloadNote(await downloadBlob(await canvasBlob(paper),'ikimize-ait-karakalem-'+today+'.png'),'Çizim indirildi.')}\n"
    " catch{$('dailyRelayStatus').textContent='Çizim indirilemedi. Tekrar dene.'}\n"
    "};")

# --- Mode detection: local mode wherever there is no journal server -------
rep("const demo=location.protocol==='file:' || ['localhost','127.0.0.1'].includes(location.hostname);",
    "const apiPath='/api/journal',liveKey='ikimize-ait-live';\n"
    "const hosted=typeof window.claude?.use==='function';\n"
    "const saverReady=hosted?Promise.resolve().then(()=>window.claude.use('downloads')).catch(()=>null):null;\n"
    "let demo=hosted||!/^https?:$/.test(location.protocol)||['localhost','127.0.0.1'].includes(location.hostname);")

# --- Journal storage that survives a browser refusing localStorage --------
rep("let memory={};\nfunction demoData(){try{return JSON.parse(localStorage.getItem(key)||'{}')}catch{return memory}}",
    "let memory={},storageFailed=false;\n"
    "function demoData(){\n"
    " if(!storageFailed){\n"
    "  let raw;\n"
    "  try{raw=localStorage.getItem(key)}catch{storageFailed=true}\n"
    "  if(!storageFailed){\n"
    "   try{const data=JSON.parse(raw||'{}');return data&&typeof data==='object'&&!Array.isArray(data)?data:{}}catch{return {}}\n"
    "  }\n"
    " }\n"
    " return structuredClone(memory);\n"
    "}\n"
    "function storeJournal(data){\n"
    " memory=data;\n"
    " if(storageFailed)return;\n"
    " try{localStorage.setItem(key,JSON.stringify(data))}catch{storageFailed=true}\n"
    "}")
rep("memory=data;try{localStorage.setItem(key,JSON.stringify(data))}catch{}rows=demoRows()",
    "storeJournal(data);rows=demoRows()")
rep(" localStorage.setItem(key,JSON.stringify(merged));\n memory=merged;\n",
    " storeJournal(merged);\n")

# --- Saved sketch shared its array with the live canvas -------------------
rep("if(task==='sketch')await storeMoment('sketch',{strokes});",
    "if(task==='sketch')await storeMoment('sketch',{strokes:structuredClone(strokes)});")

# --- A finished step whose field was emptied left no way forward ----------
rep("$('flowSkip').hidden=finished||completion[flowIndex];",
    "$('flowSkip').hidden=finished||(completion[flowIndex]&&canContinue[task]);")

# --- Banner text ----------------------------------------------------------
rep(" $('partnerNote').textContent=other.note?'♡ Partnerinden: '+other.note:'';\n",
    " $('partnerNote').textContent=other.note?'♡ Partnerinden: '+other.note:'';\n"
    " renderBanner();\n")

# --- Loading: probe the server once, fall back to local mode --------------
rep("async function fetchData(body){const response=await fetch('/api/journal',body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'});const data=await response.json();if(!response.ok)throw Error(data.error||'Bir sorun oluştu.');return data}",
    "async function fetchData(body){\n"
    " const options=body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'};\n"
    " if(!ready&&typeof AbortSignal.timeout==='function')options.signal=AbortSignal.timeout(8000);\n"
    " const response=await fetch(apiPath,options);\n"
    " const missing=[404,405].includes(response.status);\n"
    " const data=await response.json();\n"
    " if(!response.ok)throw Object.assign(Error(data?.error||'Bir sorun oluştu.'),{api:!missing});\n"
    " if(!dayIsValid(data?.today)||!Array.isArray(data.rows))throw new SyntaxError('Beklenmeyen yanıt.');\n"
    " return data;\n"
    "}\n"
    "function everLive(){try{return localStorage.getItem(liveKey)==='1'}catch{return false}}\n"
    "function useLocalMode(){demo=true;ready=true;$('demoBanner').hidden=false}\n"
    "function renderBanner(){\n"
    " $('switch').textContent=role==='self'?'Partner olarak dene':'Kendin olarak dene';\n"
    " const who=role==='self'?'kendin (Tilki)':'partnerin (Tavşan)';\n"
    " const kept=storageFailed?'Bu tarayıcı kayıt saklamıyor; sayfa kapanınca yazdıkların silinir.':'Kayıtlar bu tarayıcıda kalır.';\n"
    " $('demoText').replaceChildren(element('b','Deneme modu.'),' Şu an '+who+' olarak yazıyorsun. '+kept);\n"
    "}\n"
    "let lastView='';")
rep("async function refresh(first=false){const token=++revision;const previous=today;try{if(demo){today=localDay();rows=demoRows()}else{const data=await fetchData();if(token!==revision||saving)return;first=first||!ready;({today,rows}=data);ready=true}if(!saving){render(first||previous!==today);error('')}controls()}catch(e){if(first&&token===revision)error(e instanceof SyntaxError?'Günlük yüklenemedi. Sayfayı yenileyip tekrar dene.':e.message)}}",
    "async function refresh(first=false,force=true){\n"
    " const token=++revision;\n"
    " const previous=today;\n"
    " try{\n"
    "  if(demo){today=localDay();rows=demoRows()}\n"
    "  else{\n"
    "   const data=await fetchData();\n"
    "   if(token!==revision||saving)return;\n"
    "   first=first||!ready;\n"
    "   ({today,rows}=data);\n"
    "   ready=true;\n"
    "   try{localStorage.setItem(liveKey,'1')}catch{}\n"
    "  }\n"
    "  if(!saving){\n"
    "   const view=JSON.stringify([today,role,rows]);\n"
    "   if(force||first||previous!==today||view!==lastView){lastView=view;render(first||previous!==today)}\n"
    "   error('');\n"
    "  }\n"
    "  controls();\n"
    " }catch(e){\n"
    "  if(token!==revision)return;\n"
    "  if(!demo&&!ready&&!e.api&&!everLive()){useLocalMode();return refresh(true)}\n"
    "  if(first)error(e instanceof SyntaxError||e.name==='TimeoutError'||e.name==='TypeError'?'Günlük yüklenemedi. Sayfayı yenileyip tekrar dene.':e.message);\n"
    " }\n"
    "}")
rep("if(demo){$('demoBanner').hidden=false;$('switch').onclick=()=>{role=role==='self'?'partner':'self';$('switch').textContent=role==='self'?'Partner olarak dene':'Kendin olarak dene';$('status').textContent='';refresh(true)}}",
    "$('switch').onclick=()=>{role=role==='self'?'partner':'self';$('status').textContent='';refresh(true)};\n"
    "if(demo)useLocalMode();")
rep("document.addEventListener('visibilitychange',()=>{if(!document.hidden&&!saving)refresh()});\nsetInterval(()=>{if(!document.hidden&&!saving)refresh()},30000);",
    "document.addEventListener('visibilitychange',()=>{if(!document.hidden&&!saving)refresh(false,false)});\nsetInterval(()=>{if(!document.hidden&&!saving)refresh(false,false)},30000);")

# --- Star buttons read as sentences ---------------------------------------
rep(" const people=[{person:role,label:'kendi',entry:mine},{person:role==='self'?'partner':'self',label:'partnerinin',entry:other}];\n"
    " for(const {person,label,entry} of people){\n"
    "  const available=[\n"
    "   ['answer','cevabı',entry?.answer],\n"
    "   ['photo','fotoğrafı',media.has(mediaKey('photo',day,person))],\n"
    "   ['sketch','çizimi',media.has(mediaKey('sketch',day,person))]\n"
    "  ];\n"
    "  for(const [type,description,hasValue] of available){\n",
    " const people=[{person:role,own:true,entry:mine},{person:role==='self'?'partner':'self',own:false,entry:other}];\n"
    " for(const {person,own,entry} of people){\n"
    "  const available=[\n"
    "   ['answer','Cevabın','Partnerinin cevabı',entry?.answer],\n"
    "   ['photo','Fotoğrafın','Partnerinin fotoğrafı',media.has(mediaKey('photo',day,person))],\n"
    "   ['sketch','Çizimin','Partnerinin çizimi',media.has(mediaKey('sketch',day,person))]\n"
    "  ];\n"
    "  for(const [type,mineLabel,theirLabel,hasValue] of available){\n")
rep("const button=extraButton((starred?'★ ':'☆ ')+label+' '+description,async()=>{",
    "const button=extraButton((starred?'★ ':'☆ ')+(own?mineLabel:theirLabel),async()=>{")

# --- Capsule ids on pages that are not a secure context -------------------
rep("{id:'capsule/'+crypto.randomUUID(),kind:'capsule'", "{id:'capsule/'+newId(),kind:'capsule'")

# --- Downloads: one helper, also usable where the page is hosted ----------
rep("function downloadBlob(blob,name){\n"
    " const url=URL.createObjectURL(blob);\n"
    " const anchor=element('a');\n"
    " anchor.href=url;\n"
    " anchor.download=name;\n"
    " anchor.click();\n"
    " setTimeout(()=>URL.revokeObjectURL(url),10000);\n"
    "}",
    "const newId=()=>typeof crypto.randomUUID==='function'?crypto.randomUUID():[...crypto.getRandomValues(new Uint8Array(16))].map((byte,index)=>(index===6?byte&15|64:index===8?byte&63|128:byte).toString(16).padStart(2,'0')+([3,5,7,9].includes(index)?'-':'')).join('');\n"
    "async function downloadBlob(blob,name){\n"
    " if(saverReady){\n"
    "  const saver=await saverReady;\n"
    "  if(!saver)return 'unavailable';\n"
    "  try{await saver.save({filename:name,data:blob});return 'saved'}\n"
    "  catch(e){\n"
    "   if(e?.code==='declined')return 'declined';\n"
    "   if(['unavailable','host_unavailable','not_granted','capability_disabled','capability_removed'].includes(e?.code))return 'unavailable';\n"
    "   throw e;\n"
    "  }\n"
    " }\n"
    " const url=URL.createObjectURL(blob);\n"
    " const anchor=element('a');\n"
    " anchor.href=url;\n"
    " anchor.download=name;\n"
    " anchor.click();\n"
    " setTimeout(()=>URL.revokeObjectURL(url),10000);\n"
    " return 'saved';\n"
    "}\n"
    "const downloadNote=(result,done)=>result==='saved'?done:result==='declined'?'İndirme iptal edildi.':'Bu görünüm dosya kaydedemiyor. Sayfayı bir tarayıcıda açıp tekrar dene.';\n"
    "const canvasBlob=canvas=>new Promise((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(Error('Görsel oluşturulamadı.')),'image/png'));")
rep("  downloadBlob(card,'haftanin-polaroidi-'+weekStart(photo.day)+'.png');\n  $('weeklyStatus').textContent='Polaroid hazır.';",
    "  $('weeklyStatus').textContent=downloadNote(await downloadBlob(card,'haftanin-polaroidi-'+weekStart(photo.day)+'.png'),'Polaroid hazır.');")
rep("  downloadBlob(await exportBackup(),'ikimize-ait-yedek-'+today+'.json');\n  $('backupStatus').textContent='Yedek dosyası hazır.';",
    "  $('backupStatus').textContent=downloadNote(await downloadBlob(await exportBackup(),'ikimize-ait-yedek-'+today+'.json'),'Yedek dosyası hazır.');")
rep("$('downloadRelay').onclick=()=>{\n"
    " const day=relayDraft.item?.day||relayDraft.day;\n"
    " relayCanvas.toBlob(blob=>{if(blob)downloadBlob(blob,'ortak-cizim-'+day+'.png')},'image/png');\n"
    "};",
    "$('downloadRelay').onclick=async()=>{\n"
    " const day=relayDraft.item?.day||relayDraft.day;\n"
    " try{$('relayDialogStatus').textContent=downloadNote(await downloadBlob(await canvasBlob(relayCanvas),'ortak-cizim-'+day+'.png'),'Çizim indirildi.')}\n"
    " catch{$('relayDialogStatus').textContent='Çizim indirilemedi. Tekrar dene.'}\n"
    "};")
rep("  downloadBlob(await monthlyCard(month,monthlySummary(month)),'ayin-ani-haritasi-'+month+'.png');\n  $('monthStatus').textContent='Ay kartı hazır.';",
    "  $('monthStatus').textContent=downloadNote(await downloadBlob(await monthlyCard(month,monthlySummary(month)),'ayin-ani-haritasi-'+month+'.png'),'Ay kartı hazır.');")

open(dst, 'w', encoding='utf-8').write(s)
print('ok', len(s))

# ======================= Mobile testing round ============================
s = open(dst, encoding='utf-8').read()

# --- Touch: no zoom-on-focus, bigger tap targets, no text selection while drawing
rep("</style>",
    "html{touch-action:manipulation}.paper{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}\n"
    "@media(pointer:coarse){textarea,select,input:not([type=file]){font-size:16px!important}nav button,.quiz-back,.flow-skip,.tools-row button,.action,.sky-switch,.banner button{min-height:42px}.polaroid figcaption button{width:42px;height:42px}}\n"
    ".test-tools{background:#f6f0e2;border:1px dashed #cdbba4;border-radius:12px;padding:6px 14px;margin-top:8px;color:#57473d;font-size:13px}.test-tools summary{cursor:pointer;font-weight:650;padding:6px 0}.test-tools .extra-actions{margin:8px 0}.test-tools p{margin:6px 0}\n"
    "</style>")

# --- Test tools for whoever tries the page out ---------------------------
rep('<div id="error" class="notice" role="alert" hidden></div>',
    '<details id="testTools" class="test-tools" hidden><summary>Test araçları · günü değiştir, örnek kayıt ekle, sıfırla</summary>\n'
    ' <p id="testDay"></p>\n'
    ' <div class="extra-actions"><button type="button" class="quiz-back" id="dayBack">← Önceki gün</button><button type="button" class="quiz-back" id="dayNext">Sonraki gün →</button><button type="button" class="quiz-back" id="dayReset">Gerçek güne dön</button></div>\n'
    ' <p>Zaman kapsülünü denemek için: zarfı kapat, “Sonraki gün”e dokun, sonra diğer role geçip zarfı aç.</p>\n'
    ' <div class="extra-actions"><button type="button" class="quiz-back" id="seedHistory">Son 6 güne örnek kayıt ekle</button><button type="button" class="quiz-back photo-delete" id="resetAll">Tüm kayıtları sil</button></div>\n'
    ' <p id="testStatus" role="status"></p>\n'
    '</details>\n'
    '<div id="error" class="notice" role="alert" hidden></div>')

# --- File pickers stay in the layout tree so older phones open them ------
rep('<input type="file" id="photoInput" accept="image/*" hidden>',
    '<input type="file" id="photoInput" class="sr" accept="image/*" tabindex="-1" aria-hidden="true">')
rep('<input id="journalFile" type="file" accept=".json,application/json" hidden>',
    '<input id="journalFile" class="sr" type="file" accept=".json,application/json" tabindex="-1" aria-hidden="true">')

# --- Phone photos: decode through an <img> so the camera's rotation is kept
rep("async function preparePhoto(file){\n"
    " const bitmap=await createImageBitmap(file);\n"
    " try{\n"
    "  const scale=Math.min(1,1400/Math.max(bitmap.width,bitmap.height));\n"
    "  const canvas=document.createElement('canvas');\n"
    "  canvas.width=Math.max(1,Math.round(bitmap.width*scale));\n"
    "  canvas.height=Math.max(1,Math.round(bitmap.height*scale));\n"
    "  const context=canvas.getContext('2d');\n"
    "  context.fillStyle='#fff';\n"
    "  context.fillRect(0,0,canvas.width,canvas.height);\n"
    "  context.drawImage(bitmap,0,0,canvas.width,canvas.height);\n"
    "  return await new Promise((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(Error('Fotoğraf dönüştürülemedi.')),'image/jpeg',.87));\n"
    " }finally{bitmap.close()}\n"
    "}",
    "async function loadPicture(file){\n"
    " const url=URL.createObjectURL(file);\n"
    " try{\n"
    "  const image=new Image();\n"
    "  image.src=url;\n"
    "  await image.decode();\n"
    "  if(!image.naturalWidth)throw Error('Boş görsel.');\n"
    "  return {source:image,width:image.naturalWidth,height:image.naturalHeight,close(){}};\n"
    " }catch{\n"
    "  const bitmap=await createImageBitmap(file);\n"
    "  return {source:bitmap,width:bitmap.width,height:bitmap.height,close(){bitmap.close()}};\n"
    " }finally{URL.revokeObjectURL(url)}\n"
    "}\n"
    "async function preparePhoto(file){\n"
    " const picture=await loadPicture(file);\n"
    " try{\n"
    "  const scale=Math.min(1,1400/Math.max(picture.width,picture.height));\n"
    "  const canvas=document.createElement('canvas');\n"
    "  canvas.width=Math.max(1,Math.round(picture.width*scale));\n"
    "  canvas.height=Math.max(1,Math.round(picture.height*scale));\n"
    "  const context=canvas.getContext('2d');\n"
    "  context.fillStyle='#fff';\n"
    "  context.fillRect(0,0,canvas.width,canvas.height);\n"
    "  context.drawImage(picture.source,0,0,canvas.width,canvas.height);\n"
    "  return await new Promise((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(Error('Fotoğraf dönüştürülemedi.')),'image/jpeg',.87));\n"
    " }finally{picture.close()}\n"
    "}")

# --- The app day can be moved in local mode ------------------------------
rep("const localDay=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Istanbul'}).format(new Date());",
    "const shiftKey='ikimize-ait-test-gun';\n"
    "let dayShift=0;\n"
    "try{dayShift=Math.max(-400,Math.min(400,Math.trunc(Number(localStorage.getItem(shiftKey)))||0))}catch{}\n"
    "const realDay=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Istanbul'}).format(new Date());\n"
    "const localDay=()=>demo&&dayShift?new Date(Date.parse(realDay())+dayShift*86400000).toISOString().slice(0,10):realDay();")
rep("function useLocalMode(){demo=true;ready=true;$('demoBanner').hidden=false}",
    "function useLocalMode(){demo=true;ready=true;$('demoBanner').hidden=$('testTools').hidden=false}")
rep(" $('switch').disabled=busy;\n}", " $('switch').disabled=busy;\n renderTestTools(busy);\n}")
rep("render();controls();refresh(true);loadMedia();",
    "let testBusy=false,resetTimer=0;\n"
    "function renderTestTools(busy=false){\n"
    " $('testDay').textContent='Uygulama günü: '+displayDay(today)+(dayShift>0?' · gerçek günden '+dayShift+' gün ileride':dayShift<0?' · gerçek günden '+(-dayShift)+' gün geride':' · gerçek gün');\n"
    " const locked=busy||testBusy;\n"
    " for(const id of ['dayBack','dayNext','seedHistory','resetAll'])$(id).disabled=locked;\n"
    " $('dayReset').disabled=locked||!dayShift;\n"
    "}\n"
    "function setDayShift(value){\n"
    " dayShift=Math.max(-400,Math.min(400,value));\n"
    " try{if(dayShift)localStorage.setItem(shiftKey,String(dayShift));else localStorage.removeItem(shiftKey)}catch{}\n"
    " $('status').textContent='';\n"
    " $('testStatus').textContent=dayShift?'Gün değişti. Kapsüller, seri ve günün soruları bu güne göre çalışır.':'Gerçek güne dönüldü.';\n"
    " refresh(true);\n"
    "}\n"
    "$('dayBack').onclick=()=>setDayShift(dayShift-1);\n"
    "$('dayNext').onclick=()=>setDayShift(dayShift+1);\n"
    "$('dayReset').onclick=()=>setDayShift(0);\n"
    "$('seedHistory').onclick=()=>{\n"
    " const data=demoData();\n"
    " let day=today,added=0;\n"
    " for(let back=1;back<=6;back++){\n"
    "  day=prior(day);\n"
    "  const people=data[day]??={};\n"
    "  const first=String(back%4)+String((back+1)%4);\n"
    "  const mine=String(back%4),theirs=String((back+back%2)%4);\n"
    "  const samples={self:{mood:moods[back%moods.length][0],choice:first+mine+theirs},partner:{mood:moods[(back+2)%moods.length][0],choice:first+theirs+String((back+(back%3?0:1))%4)}};\n"
    "  for(const [person,sample] of Object.entries(samples)){\n"
    "   if(people[person])continue;\n"
    "   people[person]={...sample,answer:'Örnek cevap · '+roleName(person),note:'Örnek not · '+roleName(person)};\n"
    "   added++;\n"
    "  }\n"
    " }\n"
    " storeJournal(data);\n"
    " $('testStatus').textContent=added?'Son 6 güne örnek kayıt eklendi. Yanıtlarımız ve Gökyüzümüz sekmelerine bak.':'Son 6 günün kayıtları zaten dolu.';\n"
    " refresh(true);\n"
    "};\n"
    "$('resetAll').onclick=async()=>{\n"
    " if(!resetTimer){\n"
    "  $('resetAll').textContent='Emin misin? Silmek için tekrar dokun';\n"
    "  resetTimer=setTimeout(()=>{resetTimer=0;$('resetAll').textContent='Tüm kayıtları sil'},5000);\n"
    "  return;\n"
    " }\n"
    " clearTimeout(resetTimer);\n"
    " resetTimer=0;\n"
    " $('resetAll').textContent='Tüm kayıtları sil';\n"
    " testBusy=true;\n"
    " renderTestTools();\n"
    " try{\n"
    "  if(!mediaError){\n"
    "   const database=await openMedia();\n"
    "   await new Promise((resolve,reject)=>{\n"
    "    const transaction=database.transaction('moments','readwrite');\n"
    "    transaction.objectStore('moments').clear();\n"
    "    transaction.oncomplete=resolve;\n"
    "    transaction.onabort=()=>reject(transaction.error);\n"
    "   });\n"
    "  }\n"
    "  media.clear();\n"
    "  storeJournal({});\n"
    "  dayShift=0;\n"
    "  try{localStorage.removeItem(shiftKey)}catch{}\n"
    "  role='self';\n"
    "  quizDrafts.clear();\n"
    "  shownQuizResults.clear();\n"
    "  creativeContext=flowContext='';\n"
    "  for(const id of ['status','capsuleStatus','relayStatus','backupStatus','weeklyStatus','monthStatus','dailyRelayStatus'])$(id).textContent='';\n"
    "  $('capsuleForm').reset();\n"
    "  await refresh(true);\n"
    "  renderAlbum();\n"
    "  $('testStatus').textContent='Tüm kayıtlar silindi. Baştan başlayabilirsin.';\n"
    " }catch{$('testStatus').textContent='Kayıtlar silinemedi. Tekrar dene.'}\n"
    " finally{testBusy=false;renderTestTools()}\n"
    "};\n"
    "render();controls();refresh(true);loadMedia();")

open(dst, 'w', encoding='utf-8').write(s)
print('mobile round ok', len(s))

# ======================= Shared mode: accounts + invite code =============
s = open(dst, encoding='utf-8').read()
CLOUD_URL = sys.argv[3] if len(sys.argv) > 3 else 'https://olobltglmbeazloffydf.supabase.co'
CLOUD_KEY = sys.argv[4] if len(sys.argv) > 4 else 'sb_publishable_-jKPUHzzcP_a7xQyVh4UMw_HjtblugL'

rep("</style>",
    ".gate{max-width:440px;margin:26px auto}.gate label{display:block;margin:10px 0;color:#684459;font-size:13px}.gate input{display:block;width:100%;margin-top:4px;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--white);color:var(--ink);font:inherit}.gate .action{width:100%}.gate .quiz-back{margin-top:10px}.gate-or{margin:16px 0 4px;color:var(--sub);font-size:13px;text-align:center}.gated .top nav,.gated main,.gated #demoBanner,.gated #testTools,.gated #cloudBanner,.gated #inviteBox{display:none!important}\n"
    ".invite{background:#f1e8f5;border-radius:12px;padding:10px 14px;margin-top:8px;color:#4b3353;font-size:13px}.invite code{font:600 15px ui-monospace,monospace;letter-spacing:.06em}.invite input{width:100%;margin:6px 0;padding:8px 10px;border:1px solid var(--line);border-radius:9px;background:var(--white);color:var(--ink);font:13px ui-monospace,monospace}\n"
    "</style>")

rep('<div id="demoBanner" class="banner" hidden><span id="demoText"><b>Deneme modu.</b> Kayıtlar bu tarayıcıda kalır.</span><button id="switch" type="button">Partner olarak dene</button></div>',
    '<section id="gate" class="card gate" hidden>\n'
    ' <div class="step" id="gateStep">Ortak günlük</div>\n'
    ' <h3 id="gateTitle" tabindex="-1">Günlüğüne giriş yap</h3>\n'
    ' <p class="muted" id="gateHint"></p>\n'
    ' <form id="authForm">\n'
    '  <label>E-posta<input id="authEmail" type="email" autocomplete="email" inputmode="email" autocapitalize="none" spellcheck="false" required></label>\n'
    '  <label>Şifre<input id="authPassword" type="password" autocomplete="current-password" minlength="8" maxlength="72" required></label>\n'
    '  <button class="action" id="authSubmit">Giriş yap</button>\n'
    '  <button type="button" class="quiz-back" id="authToggle">Hesabın yok mu? Kayıt ol</button>\n'
    ' </form>\n'
    ' <div id="joinBox" hidden>\n'
    '  <button type="button" class="action" id="createSpace">Yeni günlük başlat</button>\n'
    '  <p class="gate-or">ya da partnerinin gönderdiği kodla</p>\n'
    '  <form id="joinForm"><label>Davet kodu<input id="joinCode" type="text" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="20" placeholder="XXXX-XXXX-XXXX" required></label><button class="action" id="joinSubmit">Günlüğe katıl</button></form>\n'
    '  <button type="button" class="quiz-back" id="gateSignOut">Çıkış yap</button>\n'
    ' </div>\n'
    ' <p id="gateStatus" class="creative-small" role="alert"></p>\n'
    ' <button type="button" class="quiz-back" id="tryDemo">Önce tek başıma denemek istiyorum</button>\n'
    '</section>\n'
    '<div id="demoBanner" class="banner" hidden><span id="demoText"><b>Deneme modu.</b> Kayıtlar bu tarayıcıda kalır.</span><button id="switch" type="button">Partner olarak dene</button><button id="openGate" type="button" hidden>Giriş yap · Kayıt ol</button></div>\n'
    '<div class="banner" id="cloudBanner" hidden><span id="cloudText"></span><button id="signOut" type="button">Çıkış yap</button></div>\n'
    '<div class="invite" id="inviteBox" hidden><b>Partnerin henüz katılmadı.</b> Ona bu kodu ya da bağlantıyı gönder; kayıt olunca doğrudan bu günlüğe katılır.<br>Davet kodu: <code id="inviteCode"></code><input id="inviteLink" type="text" readonly aria-label="Davet bağlantısı"><div class="extra-actions"><button type="button" class="quiz-back" id="copyInvite">Bağlantıyı kopyala</button><button type="button" class="quiz-back" id="copyCode">Kodu kopyala</button></div><span id="inviteStatus" role="status"></span></div>')

rep("let demo=hosted||!/^https?:$/.test(location.protocol)||['localhost','127.0.0.1'].includes(location.hostname);",
    "const cloud={url:'" + CLOUD_URL + "',key:'" + CLOUD_KEY + "'};\n"
    "const sessionKey='ikimize-ait-oturum',inviteKey='ikimize-ait-davet',noticeKey='ikimize-ait-mesaj',demoChoiceKey='ikimize-ait-deneme';\n"
    "const normalSession=data=>data?.access_token&&data.refresh_token&&data.user?.id?{access_token:data.access_token,refresh_token:data.refresh_token,expires_at:Number(data.expires_at)||Math.floor(Date.now()/1000)+(Number(data.expires_in)||3600),user:{id:data.user.id,email:data.user.email||''}}:null;\n"
    "function readSession(){try{return normalSession(JSON.parse(localStorage.getItem(sessionKey)||'null'))}catch{return null}}\n"
    "function writeSession(value){try{if(value)localStorage.setItem(sessionKey,JSON.stringify(value));else localStorage.removeItem(sessionKey)}catch{}}\n"
    "const stash={get(name){try{return sessionStorage.getItem(name)||''}catch{return ''}},set(name,value){try{if(value)sessionStorage.setItem(name,value);else sessionStorage.removeItem(name)}catch{}}};\n"
    "let session=hosted?null:readSession();\n"
    "const invitedByLink=/^#davet=([A-Za-z0-9-]{12,20})$/.exec(location.hash)?.[1]||'';\n"
    "if(invitedByLink&&!hosted){stash.set(inviteKey,invitedByLink);try{history.replaceState(null,'',location.pathname+location.search)}catch{}}\n"
    "let pendingInvite=hosted?'':(invitedByLink||stash.get(inviteKey));\n"
    "const cloudMode=!!session;\n"
    "const cloudTag=session?session.user.id.slice(0,12):'';\n"
    "const cacheName='ikimize-ait-ortak-'+cloudTag;\n"
    "const sentBlobs=new WeakSet();\n"
    "let cloudRev=0,pulling=false,pullAgain=false,cloudStatus=null,entering=false,refreshing=null;\n"
    "try{if(cloudMode)cloudRev=Number(localStorage.getItem('ikimize-ait-rev-'+cloudTag))||0}catch{}\n"
    "function noteRev(rev){cloudRev=rev;try{localStorage.setItem('ikimize-ait-rev-'+cloudTag,String(rev))}catch{}}\n"
    "const authMessages={invalid_credentials:'E-posta ya da şifre hatalı.',user_already_exists:'Bu e-postayla zaten bir hesap var. Giriş yapmayı dene.',email_exists:'Bu e-postayla zaten bir hesap var. Giriş yapmayı dene.',weak_password:'Şifre çok zayıf. En az 8 karakterli, tahmini zor bir şifre seç.',email_address_invalid:'E-posta adresi geçersiz görünüyor.',signup_disabled:'Şu an yeni kayıt alınmıyor.',over_request_rate_limit:'Çok fazla deneme yapıldı. Biraz bekleyip tekrar dene.',over_email_send_rate_limit:'Çok fazla deneme yapıldı. Biraz bekleyip tekrar dene.',email_not_confirmed:'Bu hesabın e-postası henüz doğrulanmamış.'};\n"
    "async function authCall(path,body,bearer){\n"
    " let response;\n"
    " try{response=await fetch(cloud.url+'/auth/v1/'+path,{method:'POST',headers:{'Content-Type':'application/json',apikey:cloud.key,...(bearer?{Authorization:'Bearer '+bearer}:{})},body:JSON.stringify(body)})}\n"
    " catch{throw Error('Sunucuya ulaşılamadı. İnternetini kontrol edip tekrar dene.')}\n"
    " const data=await response.json().catch(()=>null);\n"
    " if(!response.ok)throw Object.assign(Error(authMessages[data?.error_code]||'İşlem tamamlanamadı. Tekrar dene.'),{code:data?.error_code||'unknown'});\n"
    " return data;\n"
    "}\n"
    "function endSession(message){\n"
    " writeSession(null);\n"
    " stash.set(noticeKey,message||'');\n"
    " location.reload();\n"
    "}\n"
    "async function freshToken(force=false){\n"
    " if(!session)throw Object.assign(Error('Giriş yapman gerekiyor.'),{api:true});\n"
    " const stored=readSession();\n"
    " if(stored&&stored.user.id===session.user.id&&stored.expires_at>session.expires_at){session=stored;force=false}\n"
    " if(!force&&session.expires_at-Date.now()/1000>60)return session.access_token;\n"
    " refreshing??=(async()=>{\n"
    "  try{\n"
    "   const next=normalSession(await authCall('token?grant_type=refresh_token',{refresh_token:session.refresh_token}));\n"
    "   if(!next)throw Object.assign(Error('Oturum yenilenemedi.'),{code:'unknown'});\n"
    "   session=next;\n"
    "   writeSession(session);\n"
    "  }finally{refreshing=null}\n"
    " })();\n"
    " try{await refreshing}\n"
    " catch(e){\n"
    "  if('code' in e&&!String(e.code).startsWith('over_'))endSession('Oturumun kapandı. Tekrar giriş yap.');\n"
    "  throw Object.assign(Error(e.message),{api:true});\n"
    " }\n"
    " return session.access_token;\n"
    "}\n"
    "async function rpc(name,args={},retry=true){\n"
    " const token=await freshToken();\n"
    " let response;\n"
    " try{response=await fetch(cloud.url+'/rest/v1/rpc/'+name,{method:'POST',headers:{'Content-Type':'application/json',apikey:cloud.key,Authorization:'Bearer '+token},body:JSON.stringify(args)})}\n"
    " catch{throw Object.assign(Error('Sunucuya ulaşılamadı. İnternetini kontrol edip tekrar dene.'),{api:true})}\n"
    " const data=await response.json().catch(()=>null);\n"
    " if(response.status===401&&retry&&String(data?.code||'').startsWith('PGRST30')){await freshToken(true);return rpc(name,args,false)}\n"
    " if(!response.ok)throw Object.assign(Error(data?.code==='P0001'&&data.message?data.message:'Sunucu isteği tamamlayamadı. Tekrar dene.'),{api:true});\n"
    " return data;\n"
    "}\n"
    "async function fromCloud(remote,known){\n"
    " const record={...remote.data};\n"
    " if(remote.hasBlob){\n"
    "  const cached=media.get(remote.id);\n"
    "  record.blob=known||(cached?.blob&&cached.blobRev===remote.blobRev?cached.blob:decodeBackupPhoto(await rpc('ia_blob',{p_id:remote.id})));\n"
    "  record.blobRev=remote.blobRev;\n"
    "  sentBlobs.add(record.blob);\n"
    " }\n"
    " return record;\n"
    "}\n"
    "async function cloudPut(item,keep=false,retried=false){\n"
    " const {blob,blobRev,sealed,...data}=item;\n"
    " const send=!!blob&&!sentBlobs.has(blob);\n"
    " const result=await rpc('ia_put',{p_record:data,p_blob:send?(await recordToBackup({blob})).blob:null,p_keep:keep});\n"
    " const remote=result.record;\n"
    " if(result.stored&&remote.rev===cloudRev+1)noteRev(remote.rev);\n"
    " if(blob&&result.stored&&!send&&!remote.hasBlob&&!remote.data.sealed&&!retried){sentBlobs.delete(blob);return cloudPut(item,keep,true)}\n"
    " return fromCloud(remote,result.stored&&send?blob:undefined);\n"
    "}\n"
    "async function cloudDelete(id){\n"
    " const result=await rpc('ia_delete',{p_id:id});\n"
    " if(result.deleted&&result.rev===cloudRev+1)noteRev(result.rev);\n"
    "}\n"
    "async function cloudPull(){\n"
    " if(!cloudMode||!cloudStatus?.member||!mediaReady||mediaError)return;\n"
    " if(pulling){pullAgain=true;return}\n"
    " pulling=true;\n"
    " try{\n"
    "  do{\n"
    "   pullAgain=false;\n"
    "   const data=await rpc('ia_pull',{p_since:media.size?cloudRev:0});\n"
    "   const changes=[];\n"
    "   for(const remote of data.records){\n"
    "    if(remote.deleted){if(media.has(remote.id))changes.push([remote.id,null]);continue}\n"
    "    const record=await fromCloud(remote);\n"
    "    if(record.kind==='photo'&&!record.blob)continue;\n"
    "    changes.push([remote.id,record]);\n"
    "   }\n"
    "   if(changes.length){\n"
    "    const database=await openMedia();\n"
    "    await new Promise((resolve,reject)=>{\n"
    "     const transaction=database.transaction('moments','readwrite');\n"
    "     const store=transaction.objectStore('moments');\n"
    "     for(const [id,record] of changes)record?store.put(record):store.delete(id);\n"
    "     transaction.oncomplete=resolve;\n"
    "     transaction.onabort=()=>reject(transaction.error);\n"
    "    });\n"
    "    for(const [id,record] of changes)record?media.set(id,record):media.delete(id);\n"
    "    const mine=[mediaKey('photo'),mediaKey('sketch')];\n"
    "    if(changes.some(([id])=>mine.includes(id))&&!pendingPhoto&&pointer===null&&!(flowTasks[flowIndex]==='sketch'&&strokes.length)){creativeContext='';syncCreative()}\n"
    "    renderAlbum();\n"
    "    renderFlow();\n"
    "    renderResponses();\n"
    "    renderExtras();\n"
    "   }\n"
    "   noteRev(data.rev);\n"
    "  }while(pullAgain);\n"
    " }catch{}\n"
    " finally{pulling=false}\n"
    "}\n"
    "function cloudJournal(){\n"
    " const other=role==='self'?'partner':'self',journal={};\n"
    " for(const row of rows){\n"
    "  const entry={};\n"
    "  for(const field of ['mood','answer','note','choice'])if(row[field])entry[field]=row[field];\n"
    "  (journal[row.day]??={})[row.mine?role:other]=entry;\n"
    " }\n"
    " return journal;\n"
    "}\n"
    "let demo=!cloudMode;")

# local cache is kept per account, apart from the test-mode album
rep("indexedDB.open('ikimize-ait-album',1)", "indexedDB.open(cloudMode?cacheName:'ikimize-ait-album',1)")
rep("  for(const record of records)media.set(record.id,record);\n }catch{mediaError=true}",
    "  for(const record of records){media.set(record.id,record);if(cloudMode&&record.blob)sentBlobs.add(record.blob)}\n }catch{mediaError=true}")
rep(" mediaReady=true;\n syncCreative();\n renderAlbum();\n renderFlow();\n renderResponses();\n renderExtras();\n}",
    " mediaReady=true;\n syncCreative();\n renderAlbum();\n renderFlow();\n renderResponses();\n renderExtras();\n cloudPull();\n}")

# every local write goes to the server first
rep(" const record={id:mediaKey(kind),kind,day:today,person:role,...data};\n const database=await openMedia();",
    " let record={id:mediaKey(kind),kind,day:today,person:role,...data};\n if(cloudMode)record=await cloudPut(record);\n const database=await openMedia();")
rep(" try{\n  const database=await openMedia();\n  const updated=await new Promise((resolve,reject)=>{",
    " try{\n  if(cloudMode&&media.get(id)?.kind==='photo'){\n   if(remove)await cloudDelete(id);\n   else await cloudPut({...media.get(id),caption});\n  }\n  const database=await openMedia();\n  const updated=await new Promise((resolve,reject)=>{")
rep("async function changeExtras(put=[],remove=[],preserveExisting=false){\n const database=await openMedia();",
    "async function changeExtras(put=[],remove=[],preserveExisting=false){\n"
    " if(cloudMode){\n"
    "  const synced=[];\n"
    "  for(const item of put)synced.push(await cloudPut(item,preserveExisting));\n"
    "  for(const id of remove)await cloudDelete(id);\n"
    "  put=synced;\n"
    "  preserveExisting=false;\n"
    " }\n"
    " const database=await openMedia();")
rep("  if(mode==='finish'){\n   const database=await openMedia();",
    "  if(mode==='finish'){\n"
    "   const current=media.get(item.id);\n"
    "   if(cloudMode&&current?.kind==='relay'&&current.person!==person&&!current.added)await cloudPut({...current,added:structuredClone(lines)});\n"
    "   const database=await openMedia();")

# journal calls
rep("async function fetchData(body){\n const options=",
    "async function fetchData(body){\n"
    " if(cloudMode){\n"
    "  const data=await rpc(body?'ia_save':'ia_journal',body?{p_day:body.day,p_field:body.field,p_value:body.value}:{});\n"
    "  if(!dayIsValid(data?.today)||!Array.isArray(data.rows))throw new SyntaxError('Beklenmeyen yanıt.');\n"
    "  if(isPerson(data.person))role=data.person;\n"
    "  return data;\n"
    " }\n"
    " const options=")
rep("async function refresh(first=false,force=true){\n const token=++revision;",
    "async function refresh(first=false,force=true){\n"
    " if(cloudMode&&!cloudStatus?.member)return enterCloud();\n"
    " const token=++revision;")
rep("  controls();\n }catch(e){\n  if(token!==revision)return;\n  if(!demo&&!ready&&!e.api&&!everLive()){useLocalMode();return refresh(true)}",
    "  controls();\n  if(cloudMode){cloudPull();if(!cloudStatus.together)rpc('ia_status').then(status=>{if(status?.member){cloudStatus=status;renderBanner()}}).catch(()=>{})}\n }catch(e){\n  if(token!==revision)return;\n  if(!cloudMode&&!demo&&!ready&&!e.api&&!everLive()){useLocalMode();return refresh(true)}")

# who am I, in shared mode; invite strip while the second seat is empty
rep("function renderBanner(){\n",
    "function renderBanner(){\n"
    " if(cloudMode){\n"
    "  $('cloudBanner').hidden=!ready;\n"
    "  $('cloudText').replaceChildren(element('b','Ortak günlük.'),' '+roleName(role)+' olarak bağlısın'+(session.user.email?' ('+session.user.email+')':'')+'. Yazdıkların partnerinle paylaşılır.');\n"
    "  const code=cloudStatus?.invite||'';\n"
    "  $('inviteBox').hidden=!ready||!code;\n"
    "  if(code){\n"
    "   $('inviteCode').textContent=prettyCode(code);\n"
    "   $('inviteLink').value=inviteUrl(code);\n"
    "  }\n"
    " }\n")
rep("saved.length+' kare · Bu tarayıcıda saklanıyor'", "saved.length+' kare · '+(cloudMode?'İkinizin ortak albümü':'Bu tarayıcıda saklanıyor')")

# backups in shared mode take the journal from the server copy and skip sealed envelopes
rep("journal:restoreJournal(demoData()),records:await Promise.all([...media.values()].map(recordToBackup))",
    "journal:restoreJournal(cloudMode?cloudJournal():demoData()),records:await Promise.all([...media.values()].filter(item=>!item.sealed).map(({blobRev,...item})=>recordToBackup(item)))")

# the gate: sign in, sign up, start or join a journal
rep("render();controls();refresh(true);loadMedia();",
    "const prettyCode=code=>code.replace(/[^A-Za-z0-9]/g,'').toUpperCase().match(/.{1,4}/g)?.join('-')||'';\n"
    "const inviteUrl=code=>location.href.split('#')[0]+'#davet='+code;\n"
    "let registering=false,gateBusy=false;\n"
    "function showGate(mode,message=''){\n"
    " document.querySelector('.shell').classList.add('gated');\n"
    " $('gate').hidden=false;\n"
    " $('authForm').hidden=mode!=='auth';\n"
    " $('joinBox').hidden=mode!=='join';\n"
    " $('tryDemo').hidden=mode!=='auth';\n"
    " if(mode==='auth'){\n"
    "  $('gateTitle').textContent=registering?'Hesap oluştur':'Günlüğüne giriş yap';\n"
    "  $('gateHint').textContent=pendingInvite?'Bir günlüğe davet edildin. '+(registering?'Kayıt olunca':'Giriş yapınca')+' doğrudan o günlüğe katılacaksın.':registering?'E-postan yalnızca giriş için kullanılır; doğrulama postası gönderilmez. Şifreni unutursan e-postayla sıfırlanamaz, iyi sakla.':'İki kişilik günlüğünüz her cihazda sizi bekler.';\n"
    "  $('authSubmit').textContent=registering?'Kayıt ol':'Giriş yap';\n"
    "  $('authToggle').textContent=registering?'Zaten hesabın var mı? Giriş yap':'Hesabın yok mu? Kayıt ol';\n"
    "  $('authPassword').autocomplete=registering?'new-password':'current-password';\n"
    " }else{\n"
    "  $('gateTitle').textContent='Günlüğünü seç';\n"
    "  $('gateHint').textContent='Hesabın hazır'+(session?.user.email?' ('+session.user.email+')':'')+'. Yeni bir günlük başlatabilir ya da partnerinin davet koduyla onunkine katılabilirsin.';\n"
    " }\n"
    " $('gateStatus').textContent=message;\n"
    "}\n"
    "function hideGate(){\n"
    " document.querySelector('.shell').classList.remove('gated');\n"
    " $('gate').hidden=true;\n"
    "}\n"
    "function setGateBusy(busy){\n"
    " gateBusy=busy;\n"
    " for(const control of $('gate').querySelectorAll('button,input'))control.disabled=busy;\n"
    "}\n"
    "async function enterCloud(){\n"
    " if(entering)return;\n"
    " entering=true;\n"
    " try{\n"
    "  let status=await rpc('ia_status');\n"
    "  let message='';\n"
    "  if(!status.member&&pendingInvite){\n"
    "   try{status=await rpc('ia_join',{p_code:pendingInvite})}catch(e){message=e.message}\n"
    "  }\n"
    "  pendingInvite='';\n"
    "  stash.set(inviteKey,'');\n"
    "  if(!status.member){showGate('join',message);return}\n"
    "  cloudStatus=status;\n"
    "  hideGate();\n"
    "  error('');\n"
    "  await refresh(true);\n"
    "  cloudPull();\n"
    " }catch(e){error(e.message)}\n"
    " finally{entering=false}\n"
    "}\n"
    "async function signOut(){\n"
    " const leaving=session;\n"
    " try{await authCall('logout',{},leaving.access_token)}catch{}\n"
    " try{(await mediaDatabase)?.close()}catch{}\n"
    " try{indexedDB.deleteDatabase(cacheName)}catch{}\n"
    " try{localStorage.removeItem('ikimize-ait-rev-'+cloudTag)}catch{}\n"
    " endSession('');\n"
    "}\n"
    "$('authToggle').onclick=()=>{registering=!registering;showGate('auth')};\n"
    "$('authForm').onsubmit=async event=>{\n"
    " event.preventDefault();\n"
    " if(gateBusy)return;\n"
    " const email=$('authEmail').value.trim(),password=$('authPassword').value;\n"
    " setGateBusy(true);\n"
    " $('gateStatus').textContent='';\n"
    " try{\n"
    "  const data=await authCall(registering?'signup':'token?grant_type=password',{email,password});\n"
    "  const next=normalSession(data);\n"
    "  if(!next)throw Error('Kayıt alındı ama e-posta doğrulaması bekleniyor. Gelen kutunu kontrol et, sonra giriş yap.');\n"
    "  writeSession(next);\n"
    "  if(!readSession())throw Error('Bu tarayıcı oturumu saklayamıyor. Gizli sekmedeysen normal sekmede tekrar dene.');\n"
    "  $('authPassword').value='';\n"
    "  stash.set(demoChoiceKey,'');\n"
    "  location.reload();\n"
    " }catch(e){$('gateStatus').textContent=e.message;setGateBusy(false)}\n"
    "};\n"
    "$('createSpace').onclick=async()=>{\n"
    " if(gateBusy)return;\n"
    " setGateBusy(true);\n"
    " try{await rpc('ia_create');location.reload()}\n"
    " catch(e){$('gateStatus').textContent=e.message;setGateBusy(false)}\n"
    "};\n"
    "$('joinForm').onsubmit=async event=>{\n"
    " event.preventDefault();\n"
    " if(gateBusy)return;\n"
    " setGateBusy(true);\n"
    " try{await rpc('ia_join',{p_code:$('joinCode').value});location.reload()}\n"
    " catch(e){$('gateStatus').textContent=e.message;setGateBusy(false)}\n"
    "};\n"
    "$('gateSignOut').onclick=$('signOut').onclick=()=>signOut();\n"
    "$('tryDemo').onclick=()=>{stash.set(demoChoiceKey,'1');hideGate()};\n"
    "$('openGate').onclick=()=>{registering=false;showGate('auth');$('gateTitle').focus()};\n"
    "async function copyText(text,done){\n"
    " try{await navigator.clipboard.writeText(text);$('inviteStatus').textContent=done}\n"
    " catch{$('inviteLink').select();$('inviteStatus').textContent='Kopyalanamadı; bağlantıyı seçip elle kopyala.'}\n"
    "}\n"
    "$('copyInvite').onclick=()=>copyText($('inviteLink').value,'Bağlantı kopyalandı.');\n"
    "$('copyCode').onclick=()=>copyText($('inviteCode').textContent,'Kod kopyalandı.');\n"
    "$('openGate').hidden=hosted;\n"
    "if(!cloudMode&&!hosted){\n"
    " const notice=stash.get(noticeKey);\n"
    " stash.set(noticeKey,'');\n"
    " const onTheWeb=/^https?:$/.test(location.protocol)&&!['localhost','127.0.0.1'].includes(location.hostname);\n"
    " if(pendingInvite||notice||(onTheWeb&&!stash.get(demoChoiceKey))){registering=!!pendingInvite;showGate('auth',notice)}\n"
    "}\n"
    "render();controls();refresh(true);loadMedia();")

open(dst, 'w', encoding='utf-8').write(s)
print('shared mode ok', len(s))

# ======================= App feel: install, notifications, motion ========
s = open(dst, encoding='utf-8').read()

rep('<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<meta name="theme-color" content="#faf6ed">',
    '<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
    '<meta name="theme-color" content="#fff6fa">\n'
    '<link rel="manifest" href="manifest.webmanifest">\n'
    '<link rel="apple-touch-icon" href="icon-180.png">\n'
    '<link rel="icon" type="image/png" href="icon-192.png">\n'
    '<meta name="apple-mobile-web-app-capable" content="yes">\n'
    '<meta name="mobile-web-app-capable" content="yes">\n'
    '<meta name="apple-mobile-web-app-title" content="İkimize Ait">\n'
    '<meta name="apple-mobile-web-app-status-bar-style" content="default">')

rep("</style>",
    ".shell{padding-left:max(30px,env(safe-area-inset-left));padding-right:max(30px,env(safe-area-inset-right));padding-bottom:env(safe-area-inset-bottom)}\n"
    "@media(max-width:720px){.shell{padding-left:max(15px,env(safe-area-inset-left));padding-right:max(15px,env(safe-area-inset-right))}}\n"
    "html{-webkit-tap-highlight-color:transparent}[id]{scroll-margin-top:92px}\n"
    ".top{position:sticky;top:0;z-index:20;background:#fff6faf0;-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px)}\n"
    "@keyframes ia-rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}\n"
    "@keyframes ia-fade{from{opacity:0}to{opacity:1}}\n"
    "@keyframes ia-pop{from{opacity:0;transform:scale(.95) translateY(10px)}to{opacity:1;transform:none}}\n"
    "@keyframes ia-float{0%{opacity:0;transform:translateY(0) scale(.6)}18%{opacity:1}100%{opacity:0;transform:translateY(-96px) scale(1.2) rotate(8deg)}}\n"
    "main>section:not([hidden]){animation:ia-fade .32s ease both}\n"
    "[data-task]:not([hidden]),#flowFinish:not([hidden]){animation:ia-rise .36s cubic-bezier(.2,.7,.2,1) both}\n"
    ".gate:not([hidden]),.banner:not([hidden]),.invite:not([hidden]),.hero{animation:ia-rise .4s cubic-bezier(.2,.7,.2,1) both}\n"
    "dialog[open]{animation:ia-pop .28s cubic-bezier(.2,.8,.2,1) both}dialog[open]::backdrop{animation:ia-fade .28s ease both}\n"
    "button{transition:transform .12s ease,background-color .18s ease,border-color .18s ease,color .18s ease,box-shadow .2s ease,opacity .18s ease}\n"
    "button:active:not(:disabled){transform:scale(.96)}\n"
    ".action:hover:not(:disabled){box-shadow:0 8px 20px #88365e33}\n"
    ".moods button[aria-pressed=true]{transform:translateY(-2px);box-shadow:0 6px 14px #b5649133}\n"
    ".task-track li{transition:background-color .3s ease,color .3s ease,border-color .3s ease}\n"
    "textarea,input,select{transition:border-color .18s ease,box-shadow .18s ease}textarea:focus,input:focus,select:focus{box-shadow:0 0 0 3px #b5649126}\n"
    ".flow-finish{position:relative;overflow:hidden}.finish-hearts{position:absolute;inset:0;pointer-events:none}.finish-hearts i{position:absolute;bottom:8px;font-style:normal;color:#c2558d;opacity:0;animation:ia-float 1.9s ease-out both}\n"
    ".banner{flex-wrap:wrap}.banner span{flex:1 1 180px;min-width:0}.banner button{flex:none}\n"
    ".account-row{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:11px 0;border-top:1px solid var(--line)}.account-row>div{min-width:0}@media(max-width:480px){.account-row{flex-wrap:wrap}}.account-row p{margin:2px 0 0}.account-row button{flex:none}\n"
    "@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}\n"
    "</style>")

# gate: a pointer for iPhone users about installing first
rep(' <p id="gateStatus" class="creative-small" role="alert"></p>\n',
    ' <p id="gateStatus" class="creative-small" role="alert"></p>\n'
    ' <p id="gateInstall" class="invite" hidden></p>\n')

# account card on the Together page
rep(' <section class="card extras-card backup-info"><div class="step">♡ Anılar yanınızda</div>',
    ' <section class="card extras-card backup-info" id="accountCard" hidden><div class="step">♡ Hesap ve bildirimler</div><h3>Bu cihaz</h3>\n'
    '  <p class="muted" id="accountInfo"></p>\n'
    '  <div class="account-row"><div><strong>Bildirimler</strong><p class="creative-small" id="pushInfo"></p></div><button type="button" class="quiz-back" id="pushToggle">Bildirimleri aç</button></div>\n'
    '  <div class="account-row" id="installRow" hidden><div><strong>Ana ekrana ekle</strong><p class="creative-small" id="installInfo"></p></div><button type="button" class="quiz-back" id="installButton" hidden>Uygulamayı yükle</button></div>\n'
    '  <details class="polaroid-tools"><summary>Şifreyi değiştir</summary><form id="passwordForm"><label>Yeni şifre<input id="newPassword" type="password" autocomplete="new-password" minlength="8" maxlength="72" required></label><button class="action">Şifreyi güncelle</button></form></details>\n'
    '  <p class="creative-small" id="accountStatus" role="status"></p>\n'
    ' </section>\n'
    ' <section class="card extras-card backup-info"><div class="step">♡ Anılar yanınızda</div>')

# auth calls can also update the account
rep("async function authCall(path,body,bearer){\n let response;\n try{response=await fetch(cloud.url+'/auth/v1/'+path,{method:'POST',",
    "async function authCall(path,body,bearer,method='POST'){\n let response;\n try{response=await fetch(cloud.url+'/auth/v1/'+path,{method,")
rep("email_not_confirmed:'Bu hesabın e-postası henüz doğrulanmamış.'};",
    "email_not_confirmed:'Bu hesabın e-postası henüz doğrulanmamış.',same_password:'Yeni şifre eskisiyle aynı olamaz.',reauthentication_needed:'Güvenlik için çıkış yapıp tekrar giriş yap, sonra yeniden dene.'};")

# when to tell the partner
rep("  if(task==='sketch')await storeMoment('sketch',{strokes:structuredClone(strokes)});\n  goToTask(flowIndex+1);",
    "  if(task==='sketch')await storeMoment('sketch',{strokes:structuredClone(strokes)});\n  goToTask(flowIndex+1);\n  pageMaybeDone();")
rep("render();$('status').textContent=({mood:'Ruh halin kaydedildi.'",
    "render();if(field==='note')notifyPartner('note');pageMaybeDone();$('status').textContent=({mood:'Ruh halin kaydedildi.'")
rep("  $('capsuleStatus').textContent='Zarf kapatıldı. Seçtiğin gün partnerin açabilecek.';",
    "  $('capsuleStatus').textContent='Zarf kapatıldı. Seçtiğin gün partnerin açabilecek.';\n  notifyPartner('capsule');")
rep("  await startSketchRelay(strokes);\n  $('dailyRelayStatus').textContent='Çizim Birlikte sekmesinde partnerini bekliyor.';",
    "  await startSketchRelay(strokes);\n  notifyPartner('relay');\n  $('dailyRelayStatus').textContent='Çizim Birlikte sekmesinde partnerini bekliyor.';")
rep("  $('relayStatus').textContent=mode==='start'?'Çizim partnerine bırakıldı.':'Ortak çiziminiz tamamlandı! ♡';",
    "  $('relayStatus').textContent=mode==='start'?'Çizim partnerine bırakıldı.':'Ortak çiziminiz tamamlandı! ♡';\n  notifyPartner(mode==='start'?'relay':'relayDone');")

rep("function renderBanner(){\n if(cloudMode){\n",
    "function renderBanner(){\n if(cloudMode){\n  renderAccount();\n")

rep("let registering=false,gateBusy=false;\n",
    "let registering=false,gateBusy=false;\n"
    "const isApple=/iPad|iPhone|iPod/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);\n"
    "const installed=()=>navigator.standalone===true||matchMedia('(display-mode: standalone)').matches;\n"
    "const pushCapable=()=>'serviceWorker' in navigator&&'PushManager' in window&&'Notification' in window&&isSecureContext;\n"
    "const keyBytes=text=>Uint8Array.from(atob(text.replace(/-/g,'+').replace(/_/g,'/')),letter=>letter.charCodeAt(0));\n"
    "let pushBusy=false,pushOn=false,installPrompt=null;\n"
    "const celebrated=new Set();\n"
    "async function callNotifier(body){\n"
    " const token=await freshToken();\n"
    " let response;\n"
    " try{response=await fetch(cloud.url+'/functions/v1/ia-notify',{method:'POST',headers:{'Content-Type':'application/json',apikey:cloud.key,Authorization:'Bearer '+token},body:JSON.stringify(body)})}\n"
    " catch{throw Error('Bildirim servisine ulaşılamadı. Tekrar dene.')}\n"
    " const data=await response.json().catch(()=>null);\n"
    " if(!response.ok||!data)throw Error('Bildirim servisine ulaşılamadı. Tekrar dene.');\n"
    " return data;\n"
    "}\n"
    "function notifyPartner(kind){\n"
    " if(cloudMode&&cloudStatus?.together)callNotifier({action:'notify',kind}).catch(()=>{});\n"
    "}\n"
    "function pageMaybeDone(){\n"
    " if(!completedTasks().every(Boolean))return;\n"
    " notifyPartner('flow');\n"
    " const id=today+'/'+role;\n"
    " if(celebrated.has(id)||matchMedia('(prefers-reduced-motion: reduce)').matches)return;\n"
    " celebrated.add(id);\n"
    " const hearts=element('div','','finish-hearts');\n"
    " hearts.setAttribute('aria-hidden','true');\n"
    " for(let index=0;index<9;index++){\n"
    "  const heart=element('i',index%3?'♡':'✦');\n"
    "  heart.style.left=(8+index*10.5)+'%';\n"
    "  heart.style.fontSize=(15+(index*7)%13)+'px';\n"
    "  heart.style.animationDelay=(index*.11)+'s';\n"
    "  hearts.append(heart);\n"
    " }\n"
    " $('flowFinish').append(hearts);\n"
    " setTimeout(()=>hearts.remove(),3200);\n"
    "}\n"
    "async function currentSubscription(){\n"
    " const registration=await navigator.serviceWorker.getRegistration();\n"
    " return registration?registration.pushManager.getSubscription():null;\n"
    "}\n"
    "async function saveSubscription(subscription){\n"
    " const {endpoint,keys}=subscription.toJSON();\n"
    " await rpc('ia_push_save',{p_endpoint:endpoint,p_p256dh:keys.p256dh,p_auth:keys.auth});\n"
    "}\n"
    "async function renderAccount(){\n"
    " if(!cloudMode)return;\n"
    " $('accountCard').hidden=!ready;\n"
    " $('accountInfo').textContent=(session.user.email||'Hesabın')+' · '+roleName(role)+' olarak bağlısın.';\n"
    " const needsInstall=isApple&&!installed();\n"
    " $('installRow').hidden=!(needsInstall||installPrompt);\n"
    " $('installInfo').textContent=needsInstall?'Safari’de Paylaş düğmesine dokun ve “Ana Ekrana Ekle”yi seç. Sonra günlüğü ana ekrandaki simgeden açıp orada bir kez giriş yap.':'Günlüğü kendi penceresinde, bir uygulama gibi aç.';\n"
    " $('installButton').hidden=!installPrompt;\n"
    " let info,label='Bildirimleri aç',locked=false;\n"
    " if(!pushCapable()){\n"
    "  info=needsInstall?'iPhone ve iPad’de bildirimler yalnızca ana ekrana eklenen uygulamada çalışır. Önce aşağıdaki adımı yap.':'Bu tarayıcı bildirimleri desteklemiyor.';\n"
    "  locked=true;\n"
    " }else if(Notification.permission==='denied'){\n"
    "  info='Bu cihazda bildirim izni kapalı. Cihaz ayarlarından İkimize Ait için bildirimlere izin ver.';\n"
    "  locked=true;\n"
    " }else{\n"
    "  pushOn=Notification.permission==='granted'&&!!(await currentSubscription().catch(()=>null));\n"
    "  info=pushOn?'Açık. Partnerin sayfasını tamamlayınca, not ya da kapsül bırakınca bu cihaza haber gelir.':'Partnerin sayfasını tamamlayınca, not ya da kapsül bırakınca haber al.';\n"
    "  label=pushOn?'Bildirimleri kapat':'Bildirimleri aç';\n"
    " }\n"
    " $('pushInfo').textContent=info;\n"
    " $('pushToggle').textContent=label;\n"
    " $('pushToggle').disabled=locked||pushBusy;\n"
    "}\n"
    "$('pushToggle').onclick=async()=>{\n"
    " if(pushBusy)return;\n"
    " pushBusy=true;\n"
    " $('pushToggle').disabled=true;\n"
    " $('accountStatus').textContent='';\n"
    " try{\n"
    "  if(pushOn){\n"
    "   const subscription=await currentSubscription();\n"
    "   if(subscription){\n"
    "    await rpc('ia_push_remove',{p_endpoint:subscription.endpoint});\n"
    "    await subscription.unsubscribe();\n"
    "   }\n"
    "   $('accountStatus').textContent='Bu cihazda bildirimler kapatıldı.';\n"
    "  }else{\n"
    "   if(await Notification.requestPermission()!=='granted')throw Object.assign(Error('Bildirim izni verilmedi.'),{shown:true});\n"
    "   const registration=await navigator.serviceWorker.register('sw.js');\n"
    "   await navigator.serviceWorker.ready;\n"
    "   const {publicKey}=await callNotifier({action:'key'});\n"
    "   const old=await registration.pushManager.getSubscription();\n"
    "   if(old)await old.unsubscribe();\n"
    "   const subscription=await registration.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:keyBytes(publicKey)});\n"
    "   await saveSubscription(subscription);\n"
    "   $('accountStatus').textContent='Bildirimler açıldı.';\n"
    "  }\n"
    " }catch(e){$('accountStatus').textContent=e.shown||e.api?e.message:'Bildirim ayarı değiştirilemedi. Tekrar dene.'}\n"
    " finally{pushBusy=false;renderAccount()}\n"
    "};\n"
    "async function keepPushFresh(){\n"
    " if(!pushCapable()||Notification.permission!=='granted')return;\n"
    " try{\n"
    "  await navigator.serviceWorker.register('sw.js');\n"
    "  const subscription=await currentSubscription();\n"
    "  if(subscription)await saveSubscription(subscription);\n"
    " }catch{}\n"
    "}\n"
    "addEventListener('beforeinstallprompt',event=>{event.preventDefault();installPrompt=event;renderAccount()});\n"
    "$('installButton').onclick=async()=>{\n"
    " const prompt=installPrompt;\n"
    " installPrompt=null;\n"
    " try{await prompt?.prompt()}catch{}\n"
    " renderAccount();\n"
    "};\n"
    "$('passwordForm').onsubmit=async event=>{\n"
    " event.preventDefault();\n"
    " const button=$('passwordForm').querySelector('button');\n"
    " button.disabled=true;\n"
    " $('accountStatus').textContent='';\n"
    " try{\n"
    "  await authCall('user',{password:$('newPassword').value},await freshToken(),'PUT');\n"
    "  $('newPassword').value='';\n"
    "  $('accountStatus').textContent='Şifren güncellendi.';\n"
    " }catch(e){$('accountStatus').textContent=e.message}\n"
    " finally{button.disabled=false}\n"
    "};\n")

# iPhone pointer on the gate, with the invite code to type inside the installed app
rep(" $('gateStatus').textContent=message;\n}\nfunction hideGate(){",
    " $('gateStatus').textContent=message;\n"
    " const tip=isApple&&!installed()&&!hosted;\n"
    " $('gateInstall').hidden=!tip;\n"
    " if(tip)$('gateInstall').textContent='iPhone ipucu: bildirim alabilmek için önce Paylaş → “Ana Ekrana Ekle” ile günlüğü ana ekranına koy, sonra oradan açıp '+(registering?'kayıt ol':'giriş yap')+'.'+(pendingInvite?' Uygulamada kayıt olduktan sonra davet kodunu yaz: '+prettyCode(pendingInvite):'');\n"
    "}\nfunction hideGate(){")
rep("  await refresh(true);\n  cloudPull();\n }catch(e){error(e.message)}",
    "  await refresh(true);\n  cloudPull();\n  keepPushFresh();\n }catch(e){error(e.message)}")

open(dst, 'w', encoding='utf-8').write(s)
print('app feel ok', len(s))

# ======================= Song of the day + evening reminder ==============
s = open(dst, encoding='utf-8').read()

rep("</style>",
    ".task-track{grid-template-columns:repeat(7,1fr);gap:4px}.task-track li{overflow:hidden;white-space:nowrap}@media(max-width:420px){.task-track li{font-size:9.5px}}\n"
    "#song{display:block;width:100%;border:1px solid var(--line);background:#fdf6fa;border-radius:11px;padding:11px 12px;color:var(--ink);font:inherit}\n"
    ".song-link{display:inline-flex;align-items:center;gap:6px;padding:6px 12px;border:1px solid #e4cddd;border-radius:999px;background:var(--white);color:#79345c;font-weight:650;text-decoration:none;font-size:13px}.song-link:hover{background:#f9e3ef}\n"
    "</style>")
rep('<span id="progressText">0 / 6 görev</span>', '<span id="progressText">0 / 7 görev</span>')
rep('<article class="card flow-finish" id="flowFinish" hidden>',
    '<article class="card" data-task="song" hidden><div class="step">07 · Günün şarkısı</div><h3>Bugün bunu dinle</h3>'
    '<p class="muted">Aklına takılan ya da birlikte dinlemek istediğin şarkının YouTube ya da Spotify bağlantısını bırak. İstersen bu adımı geçebilirsin.</p>'
    '<p class="partner" id="partnerSong"></p>'
    '<form class="form" id="songForm"><label class="sr" for="song">Şarkı bağlantısı</label><input id="song" type="url" inputmode="url" autocapitalize="none" autocomplete="off" spellcheck="false" maxlength="300" placeholder="https://open.spotify.com/… ya da https://youtu.be/…"></form>'
    '<p class="creative-small" id="songHint" role="status"></p></article>\n'
    '<article class="card flow-finish" id="flowFinish" hidden>')

rep(" ['mood','Ruh hali'],['answer','Soru'],['quiz','Quiz'],['note','Not'],['photo','Fotoğraf'],['sketch','Çizim']\n];",
    " ['mood','Ruh hali'],['answer','Soru'],['quiz','Quiz'],['note','Not'],['photo','Fotoğraf'],['sketch','Çizim'],['song','Şarkı']\n];\n"
    "const requiredTasks=6;\n"
    "const songHosts={'youtube.com':'YouTube','www.youtube.com':'YouTube','m.youtube.com':'YouTube','music.youtube.com':'YouTube','youtu.be':'YouTube','open.spotify.com':'Spotify','spotify.link':'Spotify','spotify.app.link':'Spotify'};\n"
    "// Accepts a pasted share text too: the first link in it is what counts.\n"
    "function songInfo(text){\n"
    " for(const token of String(text||'').split(/\\s+/)){\n"
    "  const raw=token.replace(/^[(\"'<\\[]+|[)\"'>\\],.;!]+$/g,'');\n"
    "  if(!raw)continue;\n"
    "  let url;\n"
    "  try{url=new URL(/^https?:\\/\\//i.test(raw)?raw:'https://'+raw)}catch{continue}\n"
    "  const service=songHosts[url.hostname.toLowerCase()];\n"
    "  if(!service||url.pathname.length<2||url.href.length>300)continue;\n"
    "  url.protocol='https:';\n"
    "  return {service,url:url.href};\n"
    " }\n"
    " return null;\n"
    "}\n"
    "function songLink(value,label){\n"
    " const info=songInfo(value);\n"
    " if(!info)return null;\n"
    " const link=element('a','♪ '+(label||info.service+'’da aç')+' ↗','song-link');\n"
    " link.href=info.url;\n"
    " link.target='_blank';\n"
    " link.rel='noopener noreferrer';\n"
    " return link;\n"
    "}")
rep(" return [mine.mood,mine.answer,isQuiz(mine.choice),mine.note,media.has(mediaKey('photo')),media.has(mediaKey('sketch'))].map(Boolean);",
    " return [mine.mood,mine.answer,isQuiz(mine.choice),mine.note,media.has(mediaKey('photo')),media.has(mediaKey('sketch')),mine.song].map(Boolean);")
# the optional step never pulls you back into the flow
rep("  const firstIncomplete=completion.indexOf(false);\n  flowIndex=firstIncomplete<0?flowTasks.length:firstIncomplete;",
    "  const firstIncomplete=completion.slice(0,requiredTasks).indexOf(false);\n  flowIndex=firstIncomplete<0?flowTasks.length:firstIncomplete;")
rep(" $('finishMessage').textContent=count===flowTasks.length?'Altı görevi de tamamladın!':count+' görev tamamlandı. Geri dönüp kalanları istediğin zaman yapabilirsin.';",
    " $('finishMessage').textContent=count===flowTasks.length?'Yedi adımın hepsi tamam!':completion.slice(0,requiredTasks).every(Boolean)?'Sayfan tamam. İstersen “Geri” ile günün şarkısını da ekleyebilirsin.':count+' görev tamamlandı. Geri dönüp kalanları istediğin zaman yapabilirsin.';\n"
    " const typedSong=$('song').value.trim();\n"
    " $('songHint').textContent=typedSong&&!songInfo(typedSong)?'Bu bir YouTube ya da Spotify bağlantısına benzemiyor.':'';")
rep("  sketch:!mediaError&&strokes.length>0\n };",
    "  sketch:!mediaError&&strokes.length>0,\n  song:!!songInfo($('song').value)\n };")
rep(" $('flowNext').textContent=task==='sketch'?'Bitir ♡':", " $('flowNext').textContent=task==='song'?'Bitir ♡':")
rep("  if(task==='photo'){\n   const saved=media.get(mediaKey('photo'));",
    "  if(task==='song'){\n"
    "   const info=songInfo($('song').value);\n"
    "   if(!info)return;\n"
    "   if(ownEntry().song!==info.url){\n"
    "    await save('song',info.url);\n"
    "    if(ownEntry().song!==info.url)return;\n"
    "   }\n"
    "  }\n"
    "  if(task==='photo'){\n   const saved=media.get(mediaKey('photo'));")
rep("$('flowSkip').onclick=()=>goToTask(flowIndex+1);", "$('flowSkip').onclick=()=>{goToTask(flowIndex+1);pageMaybeDone()};")
rep("for(const field of ['answer','note'])$(field).addEventListener('input',renderFlow);",
    "for(const field of ['answer','note','song'])$(field).addEventListener('input',renderFlow);\n$('songForm').onsubmit=event=>{event.preventDefault();advanceFlow()};")
rep("if(sync){$('answer').value=mine.answer||'';$('note').value=mine.note||''}",
    "if(sync){$('answer').value=mine.answer||'';$('note').value=mine.note||'';$('song').value=mine.song||''}")
rep(" $('partnerNote').textContent=other.note?'♡ Partnerinden: '+other.note:'';\n",
    " $('partnerNote').textContent=other.note?'♡ Partnerinden: '+other.note:'';\n"
    " const theirSong=songLink(other.song,'Partnerinin bugünkü şarkısı');\n"
    " $('partnerSong').replaceChildren(...(theirSong?[theirSong]:[]));\n")
rep("render();if(field==='note')notifyPartner('note');pageMaybeDone();$('status').textContent=({mood:'Ruh halin kaydedildi.'",
    "render();if(field==='note'||field==='song')notifyPartner(field);pageMaybeDone();$('status').textContent=({song:'Şarkın paylaşıldı. ♪',mood:'Ruh halin kaydedildi.'")
# Yanıtlarımız shows both songs
rep(" card.append(heading,fields);\n return card;\n}\nconst responsePhotoUrls=[];",
    " const songTerm=document.createElement('dt');\n"
    " songTerm.textContent='Günün şarkısı';\n"
    " const songDetail=document.createElement('dd');\n"
    " const song=songLink(row?.song);\n"
    " if(song)songDetail.append(song);else songDetail.textContent='Paylaşılmadı.';\n"
    " fields.append(songTerm,songDetail);\n"
    " card.append(heading,fields);\n return card;\n}\nconst responsePhotoUrls=[];")
# backups carry the song too
rep("   if(isText(entry.note,240)&&entry.note)fields.note=entry.note;",
    "   if(isText(entry.note,240)&&entry.note)fields.note=entry.note;\n   if(songInfo(entry.song))fields.song=songInfo(entry.song).url;")
rep("  for(const field of ['mood','answer','note','choice'])if(row[field])entry[field]=row[field];",
    "  for(const field of ['mood','answer','note','choice','song'])if(row[field])entry[field]=row[field];")
# the page counts as done without the optional song; hearts play when the finish card is on screen
rep(" if(!completedTasks().every(Boolean))return;\n notifyPartner('flow');\n const id=today+'/'+role;\n if(celebrated.has(id)||matchMedia('(prefers-reduced-motion: reduce)').matches)return;",
    " if(!completedTasks().slice(0,requiredTasks).every(Boolean))return;\n notifyPartner('flow');\n const id=today+'/'+role;\n if(flowIndex!==flowTasks.length||celebrated.has(id)||matchMedia('(prefers-reduced-motion: reduce)').matches)return;")

# evening reminder switch on the account card
rep('  <div class="account-row" id="installRow" hidden>',
    '  <div class="account-row"><div><strong>Akşam hatırlatması</strong><p class="creative-small" id="remindInfo"></p></div><button type="button" class="quiz-back" id="remindToggle">Kapat</button></div>\n'
    '  <div class="account-row" id="installRow" hidden>')
rep(" $('pushInfo').textContent=info;\n $('pushToggle').textContent=label;\n $('pushToggle').disabled=locked||pushBusy;\n}",
    " $('pushInfo').textContent=info;\n $('pushToggle').textContent=label;\n $('pushToggle').disabled=locked||pushBusy;\n"
    " const reminding=cloudStatus?.remind!==false;\n"
    " $('remindInfo').textContent=reminding?'Açık. Sayfan eksikse her akşam 21:00’de (İstanbul saatiyle) bildirimleri açık cihazlarına bir hatırlatma gelir.':'Kapalı. Akşamları hatırlatma gönderilmez.';\n"
    " $('remindToggle').textContent=reminding?'Kapat':'Aç';\n"
    " $('remindToggle').disabled=remindBusy||!cloudStatus?.member;\n"
    "}\n"
    "let remindBusy=false;\n"
    "$('remindToggle').onclick=async()=>{\n"
    " if(remindBusy||!cloudStatus)return;\n"
    " remindBusy=true;\n"
    " $('remindToggle').disabled=true;\n"
    " $('accountStatus').textContent='';\n"
    " try{\n"
    "  cloudStatus=await rpc('ia_set_remind',{p_on:cloudStatus.remind===false});\n"
    "  $('accountStatus').textContent=cloudStatus.remind===false?'Akşam hatırlatması kapatıldı.':'Akşam hatırlatması açıldı.';\n"
    " }catch(e){$('accountStatus').textContent=e.message}\n"
    " finally{remindBusy=false;renderAccount()}\n"
    "};")

open(dst, 'w', encoding='utf-8').write(s)
print('song + reminder ok', len(s))
