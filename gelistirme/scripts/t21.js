// Round 20: saving to the phone — a preview first, then Photos (share sheet) or a file.
// Runs on what tour.js leaves behind.
const {chromium}=require('playwright');
const fs=require('fs');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
(async()=>{
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[];
  const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true,acceptDownloads:true});
  await c.route('**/functions/v1/ia-notify',route=>route.fulfill({status:200,contentType:'application/json',body:'{}'}));
  const p=await c.newPage();p.on('pageerror',e=>errors.push(e.message));
  await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
  await p.fill('#authEmail','ceren@test.local');await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
  await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
  await p.evaluate(()=>{for(const d of document.querySelectorAll('dialog[open]'))d.close()});
  // ---------------- an album photo
  await p.waitForFunction(()=>recordsOf('photo').some(x=>x.blob),null,{timeout:20000}).catch(()=>{});
  const photoId=await p.evaluate(()=>{const item=recordsOf('photo').find(x=>x.blob);if(item)openPhotoViewer(item);return item?.id||''});
  check('there is an album photo to try',!!photoId);
  await p.click('#savePhoto');
  await p.waitForSelector('#saveDialog[open]');
  await p.waitForFunction(()=>document.getElementById('savePreview').complete&&document.getElementById('savePreview').naturalWidth>0,null,{timeout:5000}).catch(()=>{});
  const pv=await p.evaluate(()=>({w:document.getElementById('savePreview').naturalWidth,box:document.getElementById('savePreview').getBoundingClientRect().height,name:saveFile?.name,title:document.getElementById('saveTitle').textContent,download:!document.getElementById('saveDownload').hidden}));
  check('“Telefona kaydet” shows the photo itself as a preview first',pv.w>0&&pv.box>80&&/^ikimize-ait-.*\.(jpg|png)$/.test(pv.name)&&pv.title==='Fotoğrafı kaydet'&&pv.download,JSON.stringify(pv));
  const dl=p.waitForEvent('download');await p.click('#saveDownload');const file=await dl;
  check('and it downloads as a picture file',/\.(jpg|png)$/.test(file.suggestedFilename()),file.suggestedFilename());
  await p.click('#saveClose');await p.evaluate(()=>document.getElementById('photoViewer').close());
  // ---------------- a time capsule as one picture: letter and photo
  const photo=await p.evaluate(()=>recordsOf('photo').find(x=>x.blob)?.id);
  const size=await p.evaluate(async id=>{
    const blob=media.get(id).blob;
    const item={id:'capsule/test-save',kind:'capsule',person:otherRole(),day:'2026-11-02',release:'2026-12-02',opened:true,blob,
      note:'Bir ay önce bugün bu satırları yazdım.\nŞu an yanımda olmasan da seni düşünüyorum ♡ Bu akşam yıldızlara bakalım mı?'};
    const out=await capsuleImage(item);
    const bmp=await createImageBitmap(out);
    const r={type:out.type,w:bmp.width,h:bmp.height,bytes:out.size};
    window.__capsule=await new Promise(res=>{const fr=new FileReader();fr.onload=()=>res(fr.result);fr.readAsDataURL(out)});
    await saveCapsule(item,null);
    return r;
  },photo);
  check('a capsule becomes one tall picture (letter + photo)',size.type==='image/jpeg'&&size.w===1080&&size.h>1400&&size.bytes>20000,JSON.stringify(size));
  const sd=await p.evaluate(()=>({open:document.getElementById('saveDialog').open,title:document.getElementById('saveTitle').textContent,name:saveFile?.name}));
  check('it opens in the same preview, as “Zarfı kaydet”',sd.open&&sd.title==='Zarfı kaydet'&&sd.name==='zaman-kapsulu-2026-12-02.jpg',JSON.stringify(sd));
  fs.writeFileSync('/tmp/capsule-save.jpg',Buffer.from((await p.evaluate(()=>window.__capsule)).split(',')[1],'base64'));
  await p.waitForTimeout(800);await p.screenshot({path:'/tmp/save-dialog.png'});
  await p.click('#saveClose');
  // ---------------- cards no longer say PNG
  check('card buttons say “kaydet”',await p.evaluate(()=>document.getElementById('weeklyDownload').textContent==='Kartı kaydet ⤓'&&document.getElementById('downloadMonth').textContent==='Ay kartını kaydet ⤓'));
  // ---------------- on a phone that can share files, “Fotoğraflara kaydet” leads
  const shared=await p.evaluate(async()=>{
    navigator.canShare=()=>true;let got=null;navigator.share=async d=>{got=d.files?.[0]?.name};
    offerImage(new Blob(['x'],{type:'image/png'}),'deneme.png');
    const shown=!document.getElementById('saveShare').hidden;
    document.getElementById('saveShare').click();await new Promise(r=>setTimeout(r,50));
    return {shown,got,status:document.getElementById('saveStatus').textContent};
  });
  check('with a share sheet: “Fotoğraflara kaydet” hands the picture to it',shared.shown&&shared.got==='deneme.png'&&shared.status==='Tamam ♡',JSON.stringify(shared));
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
