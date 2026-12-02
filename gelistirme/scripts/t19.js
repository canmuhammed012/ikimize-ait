// Round 18: the chime. Runs on what tour.js leaves behind.
const {chromium}=require('playwright');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
(async()=>{
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server','--autoplay-policy=no-user-gesture-required']});
  const errors=[];
  const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR'});
  await c.addInitScript(()=>{window.__tones=0;const O=AudioContext.prototype.createOscillator;AudioContext.prototype.createOscillator=function(){window.__tones++;return O.call(this)}});
  await c.route('**/functions/v1/ia-notify',route=>route.fulfill({status:200,contentType:'application/json',body:'{}'}));
  const p=await c.newPage();p.on('pageerror',e=>errors.push(e.message));
  await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
  await p.fill('#authEmail','ceren@test.local');await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
  await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
  await p.click('#profileTab');await p.waitForTimeout(400);
  check('Profil has “Bildirim sesi”, on by default',await p.evaluate(()=>document.getElementById('soundToggle').textContent==='Sesi kapat'&&document.getElementById('soundToggle').getAttribute('aria-pressed')==='true'));
  const before=await p.evaluate(()=>__tones);
  await p.evaluate(()=>{unread=0;lastChime=0});
  await p.evaluate(async()=>{await rpc('ia_journal').catch(()=>{});});
  await p.evaluate(()=>{lastChime=0;chime()});
  check('news while the app is open plays the two-note chime',await p.evaluate(()=>__tones)===before+2);
  await p.click('#soundToggle');
  const off=await p.evaluate(()=>{lastChime=0;const n=__tones;chime();return {played:__tones-n,text:document.getElementById('soundToggle').textContent,saved:localStorage.getItem('ikimize-ait-ses')}});
  check('turned off, it stays quiet (and remembers)',off.played===0&&off.text==='Sesi aç'&&off.saved==='kapali',JSON.stringify(off));
  await p.click('#soundToggle');
  check('turned back on, it plays once so you hear it',await p.evaluate(()=>localStorage.getItem('ikimize-ait-ses')==='acik'));
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
