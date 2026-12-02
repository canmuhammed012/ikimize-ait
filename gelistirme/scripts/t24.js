// Round 24–25: songs with cover/title/artist, one-tap saving, the update bar.
// Runs on what tour.js leaves behind.
const {chromium}=require('playwright');
const fs=require('fs');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
const cover=fs.readFileSync('/home/claude/test/photo.jpg');
(async()=>{
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[];
  async function phone(opts){
    const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',acceptDownloads:true,...opts});
    await c.route('**/functions/v1/ia-notify',route=>route.fulfill({status:200,contentType:'application/json',body:'{}'}));
    await c.route('https://www.youtube.com/oembed**',route=>route.fulfill({status:200,contentType:'application/json',headers:{'access-control-allow-origin':'*'},
      body:JSON.stringify({title:'The Weeknd - Blinding Lights (Official Video)',author_name:'TheWeekndVEVO',thumbnail_url:'https://i.ytimg.com/vi/x/hqdefault.jpg'})}));
    await c.route('https://open.spotify.com/oembed**',route=>route.fulfill({status:200,contentType:'application/json',headers:{'access-control-allow-origin':'*'},
      body:JSON.stringify({title:'Kuzu Kuzu',thumbnail_url:'https://image-cdn-fa.spotifycdn.com/image/abc'})}));
    await c.route('https://itunes.apple.com/search**',route=>route.fulfill({status:200,contentType:'application/json',headers:{'access-control-allow-origin':'*'},
      body:JSON.stringify({results:[{trackName:'Kuzu Kuzu (Remix)',artistName:'Biri'},{trackName:'Kuzu Kuzu',artistName:'Tarkan'}]})}));
    for(const host of ['https://i.ytimg.com/**','https://image-cdn-fa.spotifycdn.com/**'])
      await c.route(host,route=>route.fulfill({status:200,contentType:'image/jpeg',headers:{'access-control-allow-origin':'*'},body:cover}));
    await c.route('**/version.json*',route=>route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({v:'209912312359',not:'Yepyeni kartlar geldi.'})}));
    const p=await c.newPage();p.on('pageerror',e=>errors.push(e.message));
    await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
    await p.fill('#authEmail','ceren@test.local');await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
    await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
    return p;
  }
  const p=await phone({});
  // ---------------- a song link shows the song, not the link
  const yt=await p.evaluate(async()=>{const a=songLink('https://youtu.be/abcDEF12345');document.body.append(a);await songMeta(songInfo('https://youtu.be/abcDEF12345'));await new Promise(r=>setTimeout(r,50));
    return {text:a.textContent,title:a.querySelector('.song-title').textContent,artist:a.querySelector('.song-artist').textContent,cover:!a.querySelector('.song-cover').hidden,href:a.href}});
  check('a YouTube link shows “Blinding Lights · The Weeknd” with its cover',yt.title==='Blinding Lights'&&yt.artist==='The Weeknd'&&yt.cover&&!yt.text.includes('http'),JSON.stringify(yt));
  const sp=await p.evaluate(async()=>{const a=songLink('https://open.spotify.com/track/7abc');document.body.append(a);await songMeta(songInfo('https://open.spotify.com/track/7abc'));await new Promise(r=>setTimeout(r,50));
    return {title:a.querySelector('.song-title').textContent,artist:a.querySelector('.song-artist').textContent,kept:!!JSON.parse(localStorage.getItem('ikimize-ait-sarki'))['https://open.spotify.com/track/7abc']}});
  check('a Spotify track: title from Spotify, artist from the exact match (“Tarkan”), kept on the phone',sp.title==='Kuzu Kuzu'&&sp.artist==='Tarkan'&&sp.kept,JSON.stringify(sp));
  // ---------------- the song card: cover, title, artist
  const card=await p.evaluate(async()=>{
    const blob=await songCard(today,[[role,songInfo('https://open.spotify.com/track/7abc')],[otherRole(),songInfo('https://youtu.be/abcDEF12345')]]);
    const one=await songCard(today,[[role,songInfo('https://youtu.be/abcDEF12345')]]);
    const read=x=>new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result);f.readAsDataURL(x)});
    return {two:await read(blob),one:await read(one),size:blob.size};
  });
  fs.writeFileSync('/tmp/card-song2.jpg',Buffer.from(card.two.split(',')[1],'base64'));fs.writeFileSync('/tmp/card-song1.jpg',Buffer.from(card.one.split(',')[1],'base64'));
  check('the song card is drawn with covers (no link text)',card.size>30000,card.size);
  // ---------------- on a computer, a save button downloads at once (no extra window)
  const dl=p.waitForEvent('download');
  await p.evaluate(()=>{offerCard(()=>songCard(today,[[role,songInfo('https://youtu.be/abcDEF12345')]]),'gunun-sarkisi-'+today+'.jpg','Şarkı kartı',null)});
  const file=await dl;
  check('one click saves the card straight away',file.suggestedFilename().startsWith('gunun-sarkisi-')&&!(await p.evaluate(()=>document.getElementById('saveDialog').open)),file.suggestedFilename());
  // ---------------- the update bar
  await p.evaluate(()=>{updateChecked=0;return checkUpdate()});await p.waitForTimeout(600);
  const bar=await p.evaluate(()=>({shown:!document.getElementById('updateBar').hidden,notes:document.getElementById('updateNotes').textContent,v:appVersion}));
  check('a newer version.json shows “✨ Yeni güncelleme hazır · Yenile”',bar.shown&&bar.notes==='Yepyeni kartlar geldi.'&&/^\d{12}$/.test(bar.v),JSON.stringify(bar));
  await p.screenshot({path:'/tmp/update-bar.png'});
  await p.click('#updateLater');
  await p.evaluate(()=>{updateChecked=0;return checkUpdate()});await p.waitForTimeout(400);
  check('“✕” puts it away for this visit',await p.evaluate(()=>document.getElementById('updateBar').hidden));
  // ---------------- on a phone that can share: straight to the share sheet
  const q=await phone({isMobile:true,hasTouch:true});
  const shared=await q.evaluate(async()=>{let got=null;navigator.share=async d=>{got=d.files[0].name};navigator.canShare=()=>true;
    await offerCard(()=>songCard(today,[[role,songInfo('https://youtu.be/abcDEF12345')]]),'gunun-sarkisi.jpg','Şarkı kartı',null);
    return {got,dialog:document.getElementById('saveDialog').open}});
  check('on a phone the tap goes straight to “Resmi Kaydet” (share sheet), no preview',shared.got==='gunun-sarkisi.jpg'&&!shared.dialog,JSON.stringify(shared));
  const fallback=await q.evaluate(async()=>{navigator.share=async()=>{throw new DOMException('no gesture','NotAllowedError')};
    await offerCard(()=>songCard(today,[[role,songInfo('https://youtu.be/abcDEF12345')]]),'gunun-sarkisi.jpg','Şarkı kartı',null);
    return document.getElementById('saveDialog').open});
  check('if the phone refuses, the preview opens with its button',fallback);
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
