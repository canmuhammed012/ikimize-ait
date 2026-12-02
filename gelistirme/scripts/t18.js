// Round 17: time capsules announce themselves, open in a window, and the morning they are due
// the server tells the one they were written for. Runs on what tour.js leaves behind.
const {chromium}=require('playwright');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
const post=(p,t)=>fetch('http://127.0.0.1:8787'+p,{method:'POST',body:t});
const q=async t=>(await (await post('/__q',t)).json()).value;
(async()=>{
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[];
  // Yaso writes two envelopes for Ceren: one due today, one for later
  const space=await q("select space_id::text from public.ia_members m join auth.users u on u.id=m.user_id where u.email='yaso@test.local'");
  const yaso=await q("select person from public.ia_members m join auth.users u on u.id=m.user_id where u.email='yaso@test.local'");
  const today=await q("select to_char(public.ia_today(),'YYYY-MM-DD')");
  const later=await q("select to_char(public.ia_today()+12,'YYYY-MM-DD')");
  const put=async(id,release,note,sealedOn)=>post('/__sql',`with r as (update public.ia_spaces set rev=rev+1 where id='${space}' returning rev)
    insert into public.ia_records(space_id,id,kind,person,data,rev,deleted,updated_at) select '${space}','${id}','capsule','${yaso}',
    jsonb_build_object('id','${id}','kind','capsule','day','${sealedOn}','person','${yaso}','release','${release}','note','${note}','opened',false),r.rev,false,now() from r`);
  await put('capsule/t18-due',today,'Bugün seni çok seviyorum ♡',await q("select to_char(public.ia_today()-20,'YYYY-MM-DD')"));
  await put('capsule/t18-later',later,'Daha sonra açılacak',today);
  async function phone(email){
    const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true});
    await c.addInitScript(()=>{Object.defineProperty(Navigator.prototype,'webdriver',{get:()=>false});const d=new Date();localStorage.setItem('ikimize-ait-karsilama',d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0'))});
    await c.route('**/functions/v1/ia-notify',route=>route.fulfill({status:200,contentType:'application/json',body:'{}'}));
    const p=await c.newPage();p.on('pageerror',e=>errors.push(email+' '+e.message));
    await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
    await p.fill('#authEmail',email);await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
    await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
    return p;
  }
  const C=await phone('ceren@test.local');
  await C.waitForFunction(()=>document.getElementById('capsuleDialog').open,null,{timeout:10000}).catch(()=>{});
  await C.waitForTimeout(800);
  // badges are not this test's subject: mark what is open as seen once the envelope is up
  const quiet=()=>C.evaluate(()=>{try{localStorage.setItem('ikimize-ait-rozet-gordu',JSON.stringify(['shared','mine','theirs'].flatMap(collectionFor).filter(isOpen).map(x=>x.key)))}catch{}badgeQueue=[]});
  const w=await C.evaluate(()=>({open:document.getElementById('capsuleDialog').open,others:[...document.querySelectorAll('dialog[open]')].map(d=>d.id),title:document.getElementById('capsuleDialogTitle').textContent,when:document.getElementById('capsuleWhen').textContent,main:document.getElementById('capsuleMain').textContent,later:document.getElementById('capsuleLater').textContent}));
  await quiet();
  check('opening the app, the due envelope comes first (before welcome and badges)',w.open&&w.others.length===1&&w.title==='Zarfın açılma zamanı geldi!'&&/kapattı\. Açmak için önce mührü kır\.$/.test(w.when),JSON.stringify(w));
  check('with “Mührü kır ♡” and “Sonra açarım”',w.main==='Mührü kır ♡'&&w.later==='Sonra açarım');
  await C.click('#capsuleMain');
  await C.waitForFunction(()=>!document.getElementById('capsuleLetter').hidden&&document.getElementById('capsuleMain').textContent==='Mektubu aç ✉'&&!document.getElementById('capsuleMain').disabled,null,{timeout:8000}).catch(()=>{});
  const f=await C.evaluate(()=>({folded:document.getElementById('capsuleLetter').classList.contains('folded'),seal:document.getElementById('waxSeal').hidden,when:document.getElementById('capsuleWhen').textContent}));
  check('step 2: the seal is broken and the letter waits folded, “Mektubu aç ✉”',f.folded&&f.seal&&/açmak için dokun/.test(f.when),JSON.stringify(f));
  await C.click('#capsuleLetter',{force:true});await C.waitForTimeout(400);
  const r=await C.evaluate(()=>({text:document.getElementById('capsuleLetterText').textContent,title:document.getElementById('capsuleDialogTitle').textContent,flap:document.getElementById('capsuleEnvelope').classList.contains('open'),main:document.getElementById('capsuleMain').textContent,bits:document.querySelectorAll('.confetti-bit').length}));
  check('step 3: tapping the letter unfolds it, then “Kapat ♡”',r.text==='Bugün seni çok seviyorum ♡'&&r.title==='Partnerinden sana'&&r.flap&&r.bits>0&&r.main==='Kapat ♡',JSON.stringify(r));
  check('and the server knows it was opened',await q("select data->>'opened' from public.ia_records where id='capsule/t18-due'")==='true');
  await C.click('#capsuleMain');
  await C.waitForFunction(()=>document.getElementById('capsuleDialog').open&&document.getElementById('capsuleMain').textContent==='Sabırsızlanıyorum ♡',null,{timeout:6000}).catch(()=>{});
  const n=await C.evaluate(()=>({title:document.getElementById('capsuleDialogTitle').textContent,when:document.getElementById('capsuleWhen').textContent}));
  check('next, the envelope just sealed for later: when it opens, how many days left',n.title==='Partnerin sana bir zarf kapattı ✉'&&/· \d+ gün kaldı\. O gün sana haber vereceğiz\.$/.test(n.when),JSON.stringify(n));
  await C.click('#capsuleMain');await C.waitForTimeout(600);
  await C.reload();await C.waitForFunction(()=>ready&&cloudStatus?.member&&mediaReady,null,{timeout:15000});await C.waitForTimeout(2500);
  check('each is announced once: nothing pops up again',await C.evaluate(()=>!document.getElementById('capsuleDialog').open));
  // ---------------- a due envelope put off for later
  await put('capsule/t18-snooze',today,'Sonraya kalan zarf',today);
  await C.evaluate(async()=>{await refresh(false,true);cloudPull()});
  await C.waitForFunction(()=>document.getElementById('capsuleDialog').open,null,{timeout:10000}).catch(()=>{});
  await C.keyboard.press('Escape');await C.waitForTimeout(1500);
  check('Escape (or “Sonra açarım”) puts it off: it does not come right back',await C.evaluate(()=>!document.getElementById('capsuleDialog').open&&!document.getElementById('capsuleAlert').hidden));
  await C.click('#capsuleAlert');await C.waitForTimeout(400);
  check('it waits in “Seni bekleyenler”, which opens the same window',await C.evaluate(()=>document.getElementById('capsuleDialog').open&&document.getElementById('capsuleMain').textContent==='Mührü kır ♡'));
  await C.click('#capsuleLater');await C.waitForTimeout(400);
  // ---------------- the morning it is due, the server sends a notification
  await post('/__sql',"delete from public.ia_notified where kind='capsuleDue'");
  await post('/__sql',"select public.ia_special_plan()");
  const inbox=await q("select count(*)::int from public.ia_inbox i join auth.users u on u.id=i.user_id where u.email='ceren@test.local' and i.kind='capsuleDue' and i.body='Zamanı geldi ✉ Partnerinin kapattığı zaman kapsülü bugün açılabilir.'");
  check('the morning it is due, the one it was written for is told (once)',inbox===1,inbox);
  await post('/__sql',"select public.ia_special_plan()");
  check('and only once that day',await q("select count(*)::int from public.ia_inbox i join auth.users u on u.id=i.user_id where u.email='ceren@test.local' and i.kind='capsuleDue'")===1);
  check('the writer is not told about their own envelope',await q("select count(*)::int from public.ia_inbox i join auth.users u on u.id=i.user_id where u.email='yaso@test.local' and i.kind='capsuleDue'")===0);
  check('the notification leads to the waiting envelope',await C.evaluate(()=>inboxRoutes.capsuleDue[0]==='todayTab'));
  // ---------------- writing a new one: a clear button, the form in its own window, two groups
  await C.click('#togetherTab');await C.waitForTimeout(600);
  const btn=await C.evaluate(()=>{const r=document.getElementById('capsuleNew').getBoundingClientRect();return {h:r.height,above:r.top<document.getElementById('capsuleList').getBoundingClientRect().top,text:document.getElementById('capsuleNew').textContent}});
  check('Birlikte: a big “Yeni zarf hazırla” button, above the envelopes',btn.h>=60&&btn.above&&btn.text.includes('Yeni zarf hazırla'),JSON.stringify(btn));
  check('the envelopes in two groups: from my partner, mine',await C.evaluate(()=>[...document.querySelectorAll('#capsuleList .capsule-group-title')].map(h=>h.textContent.replace(/ · \d+$/,'')).join('|')==='Partnerimden gelen zarflar|Benim zarflarım'));
  await C.click('#capsuleNew');await C.waitForTimeout(500);
  check('the button opens the form in a window, the note ready to type',await C.evaluate(()=>document.getElementById('capsuleCompose').open&&document.activeElement.id==='capsuleNote'));
  await C.fill('#capsuleNote','Yılbaşında aç ✨');
  await C.click('#capsuleForm button.action');
  await C.waitForFunction(()=>!document.getElementById('capsuleCompose').open,null,{timeout:8000}).catch(()=>{});
  check('sealing it closes the window; it shows under “Benim zarflarım”',await C.evaluate(()=>!document.getElementById('capsuleCompose').open&&/^Benim zarflarım · \d+$/.test(document.querySelectorAll('#capsuleList .capsule-group-title')[1].textContent)&&document.getElementById('capsuleStatus').textContent.startsWith('Zarf kapatıldı')));
  // ---------------- the bell can be cleared
  await C.click('#bell');await C.waitForTimeout(700);
  check('the bell has a “Temizle” button when there is something in it',await C.evaluate(()=>!document.getElementById('inboxClear').hidden&&document.querySelectorAll('#inboxList .inbox-item').length>0));
  await C.click('#inboxClear');await C.waitForTimeout(600);
  check('“Temizle” empties it, on the server too',await C.evaluate(()=>!document.querySelector('#inboxList .inbox-item')&&document.getElementById('inboxClear').hidden&&document.getElementById('bellCount').hidden)&&await q("select count(*)::int from public.ia_inbox i join auth.users u on u.id=i.user_id where u.email='ceren@test.local'")===0&&await q("select count(*)::int from public.ia_inbox i join auth.users u on u.id=i.user_id where u.email='yaso@test.local'")>=0);
  await C.click('#togetherTab');await C.waitForTimeout(400);
  const hist=await C.evaluate(()=>({n:document.querySelector('#capsuleHistory b')?.textContent,shown:!document.getElementById('capsuleHistory').hidden,inList:document.getElementById('capsuleList').textContent.includes('Bugün seni çok seviyorum')}));
  check('opened envelopes leave the list and wait under “Geçmiş zarflar · N”',hist.shown&&Number(hist.n)>=1&&!hist.inList,JSON.stringify(hist));
  await C.click('#capsuleHistory');await C.waitForTimeout(500);
  check('the button opens them all as letters, newest first',await C.evaluate(()=>document.getElementById('capsuleArchive').open&&[...document.querySelectorAll('#capsuleArchiveList .archive-note')].some(n=>n.textContent==='Bugün seni çok seviyorum ♡')));
  await C.click('#archiveClose');
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
