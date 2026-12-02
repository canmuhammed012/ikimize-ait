// Round 23: keepsake cards for photos, drawings, answers, notes, songs and the quiz score.
// Runs on what tour.js leaves behind.
const {chromium}=require('playwright');
const fs=require('fs');
const finishDay=require('./finishday.js');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
(async()=>{
  for(const who of ['ceren@test.local','yaso@test.local'])await finishDay(who);
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[];
  const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true});
  await c.route('**/functions/v1/ia-notify',route=>route.fulfill({status:200,contentType:'application/json',body:'{}'}));
  const p=await c.newPage();p.on('pageerror',e=>errors.push(e.message));
  await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
  await p.fill('#authEmail','ceren@test.local');await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
  await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
  await p.waitForFunction(()=>recordsOf('photo').some(x=>x.blob)&&recordsOf('sketch').length,null,{timeout:20000}).catch(()=>{});
  // ---------------- every card renders, 1080 × 1350
  const cards=await p.evaluate(async()=>{
    const photo=recordsOf('photo').find(x=>x.blob),sketch=recordsOf('sketch')[0];
    const made={
      photo:await photoCard({...photo,caption:photo.caption||'Sahilde gün batımı'}),
      sketch:await sketchCard(sketch,sketchImage(sketch)),
      answer:await answerCard(today,'Seninle Bali’de bir sabah, sahilde kahve ve uzun bir yürüyüş.','Motorla gün doğumunu izlemeye gitmek ♡'),
      note:await noteCard(today,[[role,'Akşam görüşürüz, seni çok özledim ♡'],[otherRole(),'Bugün seni çok düşündüm.']]),
      song:await songCard(today,[[role,{service:'Spotify',url:'https://open.spotify.com/track/abc123'}],[otherRole(),{service:'YouTube',url:'https://youtu.be/tilkiSarki1'}]]),
      quiz:await quizCard([{question:'Birlikte ilk hangi gece karesini çekelim?',mine:'Çatılar ve ay',theirs:'Çatılar ve ay',same:true},
        {question:'Kötü bir günün ardından bana ne iyi gelir?',mine:'Konuşmak',theirs:'Yürüyüşe çıkmak',same:false},
        {question:'Hafta sonu kahvaltısı nerede?',mine:'Evde',theirs:'Evde',same:true},
        {question:'Tahmin: “Kötü bir günün ardından…”',mine:'Tahminin: Konuşmak ✓',theirs:'Tahmini: Uyumak ✗',same:true,guess:1}])
    };
    const out={};
    for(const [k,blob] of Object.entries(made)){
      const bmp=await createImageBitmap(blob);
      out[k]={w:bmp.width,h:bmp.height,type:blob.type,size:blob.size,data:await new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result);f.readAsDataURL(blob)})};
    }
    return out;
  });
  for(const [k,v] of Object.entries(cards)){
    fs.writeFileSync('/tmp/card-'+k+'.jpg',Buffer.from(v.data.split(',')[1],'base64'));
    check('the '+k+' card is a 1080 × 1350 picture',v.w===1080&&v.h===1350&&v.type==='image/jpeg'&&v.size>15000,JSON.stringify({...v,data:undefined}));
  }
  // ---------------- from the album: the card first, the original one tap away
  await p.evaluate(()=>{for(const d of document.querySelectorAll('dialog[open]'))d.close();openPhotoViewer(recordsOf('photo').find(x=>x.blob))});
  await p.click('#savePhoto');
  await p.waitForFunction(()=>document.getElementById('saveDialog').open&&saveFile,null,{timeout:8000}).catch(()=>{});
  const a1=await p.evaluate(()=>({title:document.getElementById('saveTitle').textContent,name:saveFile?.name,alt:document.getElementById('saveAlt').textContent,altShown:!document.getElementById('saveAlt').hidden,btn:document.getElementById('savePhoto').textContent}));
  check('an album photo is offered as a card: “Kart olarak kaydet ⤓”',a1.btn==='Kart olarak kaydet ⤓'&&a1.title==='Fotoğraf kartı'&&/^ikimize-ait-kart-.*\.jpg$/.test(a1.name),JSON.stringify(a1));
  await p.click('#saveAlt');await p.waitForTimeout(300);
  const a2=await p.evaluate(()=>({name:saveFile?.name,alt:document.getElementById('saveAlt').textContent}));
  check('“Sadece fotoğrafı kaydet” switches to the original, and back again',a1.alt==='Sadece fotoğrafı kaydet'&&/^ikimize-ait-\d{4}-\d{2}-\d{2}\.(jpg|png)$/.test(a2.name)&&a2.alt==='Kartı kaydet',JSON.stringify([a1,a2]));
  await p.click('#saveAlt');await p.waitForTimeout(300);
  check('…the card again',await p.evaluate(()=>/^ikimize-ait-kart-/.test(saveFile?.name)));
  await p.evaluate(()=>{for(const d of document.querySelectorAll('dialog[open]'))d.close()});
  // ---------------- Yanıtlar: answers, notes, songs
  await p.evaluate(()=>{tab(tabs.indexOf(document.getElementById('responsesTab')));document.getElementById('responseDay').value=today;renderResponses()});
  await p.waitForTimeout(300);
  const r=await p.evaluate(()=>({answer:!document.getElementById('saveAnswerCard').hidden,notes:!!document.querySelector('#responseTopic-note .card-save')}));
  check('Yanıtlar has “Kartı kaydet ⤓” for the answers and the notes',r.answer&&r.notes,JSON.stringify(r));
  await p.click('#saveAnswerCard');
  await p.waitForFunction(()=>document.getElementById('saveDialog').open&&/^gunun-sorusu-/.test(saveFile?.name||''),null,{timeout:8000}).catch(()=>{});
  check('…which opens the preview with the question card',await p.evaluate(()=>document.getElementById('saveTitle').textContent==='Soru kartı'&&document.getElementById('savePreview').src.startsWith('blob:')&&document.getElementById('saveAlt').hidden));
  await p.waitForTimeout(600);await p.screenshot({path:'/tmp/card-preview.png'});
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
