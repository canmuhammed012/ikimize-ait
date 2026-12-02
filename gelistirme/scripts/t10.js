// Local mode: every day is dealt new content, nothing repeats, a day keeps what it was dealt.
const {chromium}=require('playwright');
let failures=0;const check=(name,ok,extra='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+name+(extra?' — '+extra:''))};
(async()=>{
  const bank=JSON.parse(require('fs').readFileSync('/home/claude/build/bank.json','utf8'));
  const texts=new Map(bank.items.map(i=>[i[0],i[2]]));
  const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome'});
  const page=await (await browser.newContext({viewport:{width:390,height:800}})).newPage();
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto('http://127.0.0.1:8765/'+(process.argv[2]||'live')+'.html');
  if(await page.locator('#tryDemo').isVisible().catch(()=>false))await page.click('#tryDemo');
  await page.waitForFunction(()=>document.getElementById('question').textContent.length>3);
  const shown=()=>page.evaluate(()=>({day:today,plan:plans[today],quote:document.getElementById('quote').textContent,question:document.getElementById('question').textContent,quiz:quizFor(today).map(q=>q[0]),activity:activityBodies.has(quizFor(today)[0])}));
  const first=await shown();
  check('first day is dealt from the set',first.plan?.length===5&&first.question==='“'+texts.get(first.plan[1])+'”'&&first.quote==='“'+texts.get(first.plan[0])+'”'&&first.quiz[0]===texts.get(first.plan[2])[0]&&first.activity,JSON.stringify(first));
  await page.reload();
  await page.waitForFunction(()=>document.getElementById('question').textContent.length>3);
  check('reloading keeps the day as it was dealt',JSON.stringify((await shown()).plan)===JSON.stringify(first.plan));
  const seen={quote:new Set([first.quote]),question:new Set([first.question]),quiz:new Set(first.quiz)};
  let repeats=0;const days=120;
  for(let i=1;i<=days;i++){
    await page.evaluate(n=>setDayShift(n),i);
    await page.waitForFunction(n=>dayShift===n&&plans[today],i);
    const d=await shown();
    for(const [k,v] of [['quote',[d.quote]],['question',[d.question]],['quiz',d.quiz]])for(const x of v){if(seen[k].has(x))repeats++;seen[k].add(x)}
  }
  check(days+' days forward: no quote, question or quiz question comes up twice',repeats===0&&seen.quiz.size===(days+1)*3,repeats+' repeats, '+seen.quiz.size+' quiz questions');
  await page.evaluate(()=>setDayShift(0));
  await page.waitForFunction(()=>dayShift===0);
  check('going back shows the first day unchanged',(await shown()).question===first.question);
  // running the set dry: the oldest comes back, never an empty day
  const dry=await page.evaluate(()=>{const ids=bank.kinds.quizB;plans={};let day='2030-01-01';const order=[];for(let i=0;i<ids.length+3;i++){drawPlan(day);order.push(plans[day][3]);day=new Date(Date.parse(day)+86400000).toISOString().slice(0,10)}return {n:ids.length,distinct:new Set(order.slice(0,ids.length)).size,wrap:order.slice(ids.length).map((id,i)=>id===order[i]),nulls:order.filter(x=>x===null).length}});
  check('when the set runs out the oldest returns first',dry.distinct===dry.n&&dry.wrap.every(Boolean)&&dry.nulls===0,JSON.stringify(dry));
  check('no page errors',errors.length===0,errors.join(' | '));
  await browser.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
