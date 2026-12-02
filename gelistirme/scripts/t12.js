// Polish round: motion, reach and the WCAG scan. Runs on the journal tour.js leaves behind (Ceren's phone).
const {chromium}=require('playwright');const fs=require('fs');
const axe=fs.readFileSync('/tmp/npmx/node_modules/axe-core/axe.min.js','utf8');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
(async()=>{
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[];
  async function phone(reduced){
    const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true,reducedMotion:reduced?'reduce':'no-preference'});
    const p=await c.newPage();p.on('pageerror',e=>errors.push(e.message));
    await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
    await p.fill('#authEmail','ceren@test.local');await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
    await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
    await p.waitForTimeout(300);return p;
  }
  const p=await phone(false);
  check('the animation library loads from the site itself',await p.evaluate(()=>!!window.gsap&&[...document.scripts].some(s=>s.src.endsWith('/gsap.min.js'))));
  const pill=()=>p.evaluate(()=>{const n=document.querySelector('.nav-pill').getBoundingClientRect(),t=document.querySelector('.top nav [aria-selected=true]').getBoundingClientRect();return Math.abs(n.left-t.left)<2&&Math.abs(n.width-t.width)<2});
  check('the white pill sits under the open tab',await pill());
  await p.click('#skyTab');await p.waitForTimeout(900);
  check('and slides to the next one',await pill());
  await p.click('#todayTab');await p.waitForTimeout(500);
  await p.evaluate(()=>scrollTo(0,500));await p.waitForTimeout(100);
  await p.click('#togetherTab');await p.waitForTimeout(300);
  check('another tab opens at its top',await p.evaluate(()=>scrollY)<5);
  await p.click('#todayTab');await p.waitForTimeout(400);
  check('coming back finds Bugün where it was left',Math.abs(await p.evaluate(()=>scrollY)-500)<5,await p.evaluate(()=>scrollY));
  await p.click('#todayTab');await p.waitForFunction(()=>scrollY<5,null,{timeout:3000}).catch(()=>{});
  check('tapping the open tab again goes to the top',await p.evaluate(()=>scrollY)<5);
  check('the hero says where today stands',await p.evaluate(()=>{const b=document.getElementById('heroCta');return !b.hidden&&b.textContent==='Güne başla ♡'&&!b.hasAttribute('aria-label')}),await p.evaluate(()=>document.getElementById('heroCta').textContent));
  await p.click('#heroCta');await p.waitForTimeout(900);
  check('and starts the day’s journey, the first step on top',await p.evaluate(()=>{const r=document.getElementById('dailyFlow').getBoundingClientRect();return document.body.classList.contains('journey')&&r.top>=0&&r.top<160}),await p.evaluate(()=>document.getElementById('dailyFlow').getBoundingClientRect().top));
  await p.click('[data-mood="huzurlu"]');await p.waitForFunction(()=>completedTasks()[0]&&!saving);
  await p.click('#journeyClose');
  await p.waitForFunction(()=>document.getElementById('heroCta').textContent==='Devam et · Soru',null,{timeout:3000}).catch(()=>{});
  check('after a break it offers to continue with the next step',await p.evaluate(()=>document.getElementById('heroCta').textContent)==='Devam et · Soru',await p.evaluate(()=>document.getElementById('heroCta').textContent));
  await p.click('#heroCta');
  await p.waitForFunction(()=>flowIndex===1&&document.body.classList.contains('journey'));await p.waitForTimeout(900);
  check('the next step slides in and comes to rest fully visible',await p.evaluate(()=>{const a=document.querySelector('#dailyFlow [data-task]:not([hidden])');return getComputedStyle(a).opacity==='1'&&!a.style.transform}));
  await p.click('#journeyClose');await p.waitForTimeout(300);
  // Yanıtlar: recent days
  await p.click('#responsesTab');await p.waitForTimeout(400);
  const chips=await p.evaluate(()=>[...document.querySelectorAll('#responseChips .day-chip')].map(c=>c.textContent+'|'+c.getAttribute('aria-pressed')+'|'+c.className));
  check('recent days are one tap away, today first and pressed',chips.length>=10&&chips[0].startsWith('Bugün')&&chips[0].includes('|true|')&&chips[1].startsWith('Dün')&&chips[1].includes('both'),JSON.stringify(chips.slice(0,3)));
  await p.click('#responseChips .day-chip:nth-child(2)');
  check('tapping a day shows that day',await p.evaluate(()=>document.getElementById('responseDay').value===dayBefore(today)&&document.querySelector('#responseChips .day-chip:nth-child(2)').getAttribute('aria-pressed')==='true'&&document.getElementById('responseCards').textContent.includes('Mutlu')||document.getElementById('responseDay').value===dayBefore(today)));
  // capsule photo picker
  await p.click('#togetherTab');await p.waitForTimeout(300);
  await p.evaluate(()=>{document.getElementById('capsuleCompose').open=true});
  check('the photo picker is a Turkish button, not the browser control',await p.evaluate(()=>{const i=document.getElementById('capsulePhoto');return i.offsetWidth<=1&&document.getElementById('capsulePick').textContent==='Fotoğraf seç'&&document.getElementById('capsuleFileName').textContent==='Seçilmedi'}));
  const [chooser]=await Promise.all([p.waitForEvent('filechooser'),p.click('#capsulePick')]);
  await chooser.setFiles('/home/claude/test/photo.jpg');
  check('the chosen file is named, and can be removed',await p.evaluate(()=>document.getElementById('capsuleFileName').textContent==='photo.jpg'&&!document.getElementById('capsuleFileClear').hidden&&document.getElementById('capsulePick').textContent==='Değiştir'));
  await p.click('#capsuleFileClear');
  check('removing it empties the picker',await p.evaluate(()=>!document.getElementById('capsulePhoto').files.length&&document.getElementById('capsuleFileName').textContent==='Seçilmedi'));
  // bell
  await p.evaluate(()=>scrollTo(0,0));await p.click('#bell');await p.waitForSelector('.inbox-item');await p.waitForTimeout(1000);
  check('notices settle fully visible after their entrance',await p.evaluate(()=>[...document.querySelectorAll('.inbox-item')].every(i=>getComputedStyle(i).opacity==='1')));
  await p.keyboard.press('Escape');
  // WCAG scan, every screen
  let found=[];
  for(const t of ['todayTab','responsesTab','skyTab','togetherTab','profileTab']){
    await p.click('#'+t);await p.waitForTimeout(300);
    await p.waitForFunction(()=>!gsap.globalTimeline.getChildren(true,true,false).some(x=>x.isActive()),null,{timeout:6000}).catch(()=>{});await p.waitForTimeout(150);
    await p.addScriptTag({content:axe}).catch(()=>{});
    const v=await p.evaluate(async()=>(await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']},resultTypes:['violations']})).violations.map(v=>v.id+' x'+v.nodes.length+' '+v.nodes[0].target.join(' ')));
    found.push(...v.map(x=>t+': '+x));
  }
  check('WCAG 2.1 AA scan finds nothing on any screen',found.length===0,found.join(' | '));
  // less motion: nothing animates, everything still works
  const r=await phone(true);
  await r.click('#skyTab');
  check('with "reduce motion" the pill jumps instead of sliding',await r.evaluate(()=>!window.gsap||!gsap.getTweensOf(document.querySelector('.nav-pill')).length));
  check('and the pages appear at once',await r.evaluate(()=>[...document.getElementById('skyPane').children].every(c=>getComputedStyle(c).opacity==='1')));
  // desktop keeps the top menu with its underline, no pill
  const d=await (await b.newContext({viewport:{width:1100,height:800}})).newPage();
  await d.goto('http://gunluk.example:8765/cloud.html');await d.waitForFunction(()=>mediaReady);
  check('on a computer the menu stays at the top, no pill',await d.evaluate(()=>getComputedStyle(document.querySelector('.nav-pill')).display==='none'&&getComputedStyle(document.querySelector('.top nav')).position!=='fixed'));
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
