// WCAG 2.1 AA scan (axe-core) of every screen, signed in, phone size. Needs the journal tour.js leaves behind.
const {chromium}=require('playwright');const fs=require('fs');
const axe=fs.readFileSync('/tmp/npmx/node_modules/axe-core/axe.min.js','utf8');
(async()=>{
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const p=await (await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true,colorScheme:process.argv[2]||'light'})).newPage();
  await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
  const scan=async label=>{await p.addScriptTag({content:axe}).catch(()=>{});await p.waitForTimeout(300);await p.waitForFunction(()=>!window.gsap||!gsap.globalTimeline.getChildren(true,true,false).some(x=>x.isActive()),null,{timeout:6000}).catch(()=>{});await p.waitForTimeout(150);
    const r=await p.evaluate(async()=>{const res=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']},resultTypes:['violations']});
      return res.violations.map(v=>({id:v.id,impact:v.impact,n:v.nodes.length,nodes:v.nodes.filter(n=>!n.target.join(' ').includes('#gate')||true).slice(0,6).map(n=>n.target.join(' ')+' :: '+(n.any[0]?.message||n.all[0]?.message||'').slice(0,140))}))});
    console.log('\n=== '+label);for(const v of r){console.log(`- ${v.id} [${v.impact}] x${v.n}`);v.nodes.forEach(n=>console.log('    '+n))}};
  await scan('gate');
  await p.fill('#authEmail','ceren@test.local');await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
  await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
  await p.waitForFunction(()=>!pulling,null,{timeout:8000}).catch(()=>{});await p.waitForTimeout(1500);
  for(const t of ['todayTab','responsesTab','skyTab','togetherTab','profileTab']){await p.click('#'+t);await scan(t)}
  await b.close();
})();
