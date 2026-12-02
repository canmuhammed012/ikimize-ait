// Phone walk-through: touch input, every tab, every dialog, the test tools.
const {chromium}=require('playwright');
const which=process.argv[2]||'live';
const width=Number(process.argv[3]||390),height=Number(process.argv[4]||780);
const shots='/home/claude/test/shots/m'+width+'-';
let failures=0,step=0;
const log=(...a)=>console.log(...a);
const check=(name,ok,extra='')=>{if(!ok)failures++;log((ok?'PASS ':'FAIL ')+name+(extra?' — '+extra:''))};

(async()=>{
  const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome'});
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:2,userAgent:'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36'});
  const page=await ctx.newPage();
  const cdp=await ctx.newCDPSession(page);
  const errors=[];
  page.on('pageerror',e=>errors.push('PAGEERROR '+e.message));
  page.on('console',m=>{if(m.type()==='error')errors.push('CONSOLE '+m.text())});
  await page.goto('file:///home/claude/test/www/'+which+'.html');
  await page.waitForFunction(()=>mediaReady);
  const text=id=>page.evaluate(i=>document.getElementById(i).textContent,id);
  const snap=async name=>{await page.screenshot({path:shots+String(++step).padStart(2,'0')+'-'+name+'.png'})};
  const overflow=async where=>{const o=await page.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth);check('no sideways scroll · '+where,o<=0,'overflow='+o)};
  const tap=sel=>page.locator(sel).first().tap();
  const next=()=>tap('#flowNext');
  const touchDraw=async(sel,pts)=>{
    await page.locator(sel).scrollIntoViewIfNeeded();
    const box=await page.locator(sel).boundingBox();
    const at=([x,y])=>({x:box.x+box.width*x,y:box.y+box.height*y});
    await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[at(pts[0])]});
    for(const p of pts.slice(1)){
      const from=at(pts[pts.indexOf(p)-1]),to=at(p);
      for(let i=1;i<=6;i++){await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:from.x+(to.x-from.x)*i/6,y:from.y+(to.y-from.y)*i/6}]});await page.waitForTimeout(30)}
    }
    await page.waitForTimeout(80);
    await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
    await page.waitForTimeout(150);
  };

  check('coarse pointer styles active',await page.evaluate(()=>matchMedia('(pointer:coarse)').matches));
  check('text fields are 16px (no zoom on focus)',await page.evaluate(()=>['answer','note','frameCaption','capsuleNote','capsuleDate','responseDay','albumCaption'].every(id=>getComputedStyle(document.getElementById(id)).fontSize==='16px')));
  await overflow('today, empty');
  await tap('#testTools summary');
  await snap('test-tools');

  async function daily(who,a){
    await tap('[data-mood="'+a.mood+'"]');
    await page.waitForFunction(()=>!document.getElementById('flowNext').disabled);
    if(who==='self')await snap('mood');
    await next();
    await page.fill('#answer',a.answer);
    if(who==='self')await snap('answer');
    await next();
    for(const [i,option] of a.quiz.entries()){
      await tap('#quizOptions [data-option="'+option+'"]');
      if(who==='self'&&(i===0||i===3))await snap('quiz-'+(i+1));
      await next();
    }
    await page.waitForSelector('#quizDialog[open]');
    await snap('quiz-dialog-'+who);
    await tap('#quizDialog button');
    await page.waitForFunction(()=>flowTasks[flowIndex]?.[0]==='note'&&!flowMoving);
    await page.fill('#note',a.note);
    await next();
    await page.setInputFiles('#photoInput','/home/claude/test/photo-exif.jpg');
    await page.waitForFunction(()=>!document.getElementById('framePhoto').hidden);
    await page.fill('#frameCaption',a.caption);
    if(who==='self')await snap('photo');
    await next();
    await page.waitForSelector('[data-task="sketch"]:not([hidden])');
    const before=await page.evaluate(()=>scrollY);
    await touchDraw('#paper',[[.2,.3],[.5,.75],[.8,.3]]);
    await touchDraw('#paper',[[.3,.85],[.7,.85]]);
    const drawn=await page.evaluate(()=>({strokes:strokes.length,points:strokes.reduce((n,s)=>n+s.length,0),scroll:scrollY}));
    if(who==='self'){
      check('finger drawing makes strokes',drawn.strokes===2&&drawn.points>10,JSON.stringify(drawn));
      check('page does not scroll while drawing',Math.abs(drawn.scroll-before)<2,before+' → '+drawn.scroll);
      await snap('sketch');
    }
    await next();
    await page.waitForSelector('[data-task="song"]:not([hidden])');
    if(who==='self'){
      await page.fill('#song','bu bir bağlantı değil');
      check('a non-link is refused with a hint',await page.evaluate(()=>document.getElementById('flowNext').disabled&&document.getElementById('songHint').textContent.includes('benzemiyor')&&!document.getElementById('flowSkip').hidden));
      await page.fill('#song','https://music.youtube.com/watch?v=abc123');
      await snap('song');
      await next();
    }else await tap('#flowSkip');
    await page.waitForSelector('#flowFinish:not([hidden])');
  }

  await daily('self',{mood:'mutlu',answer:'Birlikte kahve içmek.',quiz:[0,1,2,3],note:'İyi ki varsın.',caption:'Dik çekilmiş kare'});
  check('self finished 7/7',(await text('progressText'))==='7 / 7 görev');
  const stored=await page.evaluate(async()=>{const b=await createImageBitmap(media.get(today+'/self/photo').blob);return b.width+'x'+b.height});
  check('upright phone photo stays upright',stored==='1050x1400',stored);
  await tap('#skyTab');
  await page.locator('#personalAlbum').scrollIntoViewIfNeeded();
  await snap('album');
  await tap('#collage .photo-open');
  await page.waitForSelector('#photoViewer[open]');
  await snap('photo-viewer');
  check('photo viewer fits the screen',await page.evaluate(()=>{const r=document.getElementById('photoViewer').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight}));
  await tap('#closePhotoViewer');

  // capsule written by self, for tomorrow
  await tap('#togetherTab');
  await overflow('together');
  await page.evaluate(()=>{document.getElementById('capsuleCompose').open=true});
  await page.fill('#capsuleNote','Yarın açınca gülümse.');
  await page.setInputFiles('#capsulePhoto','/home/claude/test/photo.jpg');
  await tap('#capsuleForm button.action');
  await page.waitForFunction(()=>recordsOf('capsule').length===1);
  await snap('capsule-sealed');

  // partner's day
  await tap('#switch');
  await page.waitForFunction(()=>role==='partner');
  await tap('#todayTab');
  await daily('partner',{mood:'huzurlu',answer:'Sahilde yürümek.',quiz:[0,1,3,2],note:'Seni özledim.',caption:'Akşam'});
  await tap('#responsesTab');
  await overflow('responses');
  await page.locator('#starPick').scrollIntoViewIfNeeded();
  await tap('#starPick');
  await tap('#responseStars button');
  await page.waitForFunction(()=>document.querySelector('#responseStars button').getAttribute('aria-pressed')==='true');
  await snap('responses-star-window');
  await tap('#starDone');
  await page.evaluate(()=>{document.getElementById('responseQuizDetails').open=true});
  if(await page.locator('#responsePlans button').count()){await tap('#responsePlans button');await page.waitForFunction(()=>recordsOf('plan').length===1)}
  await snap('responses-stars');

  // shared drawing: partner starts, self finishes
  await tap('#togetherTab');
  await page.evaluate(()=>{document.getElementById('sharedSketches').hidden=false}); // the card is off Birlikte; its drawing code still finishes a partner's started drawing
  await tap('#startRelay');
  await page.waitForSelector('#relayDialog[open]');
  await touchDraw('#relayPaper',[[.2,.2],[.4,.6],[.6,.2]]);
  check('finger drawing works in the shared sketch',await page.evaluate(()=>relayDraft.lines.length===1&&relayDraft.lines[0].length>5));
  const rp=await page.locator('#relayPaper').boundingBox();
  check('shared canvas keeps 2:1',Math.abs(rp.width/rp.height-2)<.05,(rp.width/rp.height).toFixed(2));
  await snap('relay-dialog');
  await tap('#saveRelay');
  await page.waitForFunction(()=>recordsOf('relay').length===1);
  await tap('#switch');
  await page.waitForFunction(()=>role==='self');
  await tap('#relayList button');
  await page.waitForSelector('#relayDialog[open]');
  await touchDraw('#relayPaper',[[.2,.8],[.8,.8]]);
  await tap('#saveRelay');
  await page.waitForFunction(()=>recordsOf('relay')[0].added);
  check('shared drawing completed',true);

  // ---- test tools: move one day forward, the partner opens the capsule
  await page.evaluate(()=>scrollTo(0,0));
  await tap('#dayNext');
  await page.waitForFunction(()=>dayShift===1);
  log('test day:',await text('testDay'));
  await tap('#switch');
  await page.waitForFunction(()=>role==='partner');
  await tap('#todayTab');
  check('capsule alert appears next day',await page.evaluate(()=>!document.getElementById('capsuleAlert').hidden),await text('capsuleAlert'));
  await snap('capsule-alert');
  await tap('#capsuleAlert');
  await page.waitForSelector('#capsuleDialog[open]');
  check('the alert opens the capsule window',(await page.textContent('#capsuleMain'))==='Mührü kır ♡');
  await tap('#capsuleMain');
  await page.waitForFunction(()=>recordsOf('capsule')[0].opened&&!document.getElementById('capsuleLetter').hidden&&document.getElementById('capsuleMain').textContent==='Mektubu aç ✉'&&!document.getElementById('capsuleMain').disabled);
  await tap('#capsuleMain');
  await page.waitForTimeout(1800);
  await snap('capsule-open');
  check('opened capsule shows note and photo right in the window',await page.evaluate(()=>document.getElementById('capsuleLetterText').textContent==='Yarın açınca gülümse.'&&!document.getElementById('capsuleLetterPhoto').hidden));
  await tap('#capsuleMain');
  check('and it is kept under “Geçmiş zarflar”',await page.evaluate(()=>!document.getElementById('capsuleDialog').open&&!document.getElementById('capsuleHistory').hidden&&document.getElementById('capsuleArchiveList').textContent.includes('Yarın açınca gülümse.')&&!!document.querySelector('#capsuleArchiveList img')&&!document.getElementById('capsuleList').textContent.includes('Yarın açınca gülümse.')));
  check('new day starts a fresh flow',await page.evaluate(()=>completedTasks().every(done=>!done)));

  // ---- sample history → sky, streak, month map, day picker
  await page.evaluate(()=>scrollTo(0,0));
  await tap('#seedHistory');
  await page.waitForFunction(()=>rows.length>=12);
  log('seed:',await text('testStatus'));
  await tap('#skyTab');
  await overflow('sky');
  log('sky:',await text('skyCount'),'|',await page.evaluate(()=>document.getElementById('monthStats').innerText.replace(/\n/g,' · ')));
  check('sky counts the sample days',/^Son 7 günde [5-7] \/ 7/.test(await text('skyCount')),await text('skyCount'));
  await page.locator('.sky').scrollIntoViewIfNeeded();
  await snap('sky');
  await page.locator('#monthMap').scrollIntoViewIfNeeded();
  await snap('month-map');
  await tap('#responsesTab');
  const days=await page.evaluate(()=>document.getElementById('responseDay').options.length);
  check('older days selectable in Yanıtlarımız',days>=7,'days='+days);
  await page.selectOption('#responseDay',{index:3});
  await page.locator('#responseQuiz').scrollIntoViewIfNeeded();
  await snap('responses-older-day');
  await overflow('responses, older day');

  // ---- wipe everything
  await page.evaluate(()=>scrollTo(0,0));
  await tap('#resetAll');
  check('reset asks twice',(await text('resetAll')).startsWith('Emin misin'));
  await tap('#resetAll');
  await page.waitForFunction(()=>document.getElementById('testStatus').textContent.startsWith('Tüm kayıtlar silindi'));
  const clean=await page.evaluate(()=>({media:media.size,rows:rows.length,shift:dayShift,role,strokes:strokes.length,answer:document.getElementById('answer').value,album:document.getElementById('albumCount').textContent,flow:flowIndex}));
  check('reset leaves an empty journal',clean.media===0&&clean.rows===0&&clean.shift===0&&clean.role==='self'&&clean.strokes===0&&clean.answer===''&&clean.flow===0,JSON.stringify(clean));
  await page.reload();
  await page.waitForFunction(()=>mediaReady);
  check('still empty after reload',await page.evaluate(()=>media.size===0&&rows.length===0));
  await tap('#todayTab');
  await snap('after-reset');

  await page.waitForTimeout(400);
  check('tap targets ≥ 42px',await page.evaluate(()=>[...document.querySelectorAll('nav button,#flowNext,#flowSkip,#flowBack,#switch')].every(b=>b.hidden||b.getBoundingClientRect().height>=41.5)),await page.evaluate(()=>[...document.querySelectorAll('nav button,#flowNext,#flowSkip,#flowBack,#switch')].map(b=>Math.round(b.getBoundingClientRect().height)).join(',')));
  log('errors',JSON.stringify(errors));
  check('no script errors',errors.length===0);
  log(failures?('FAILURES: '+failures):'ALL PASSED');
  await browser.close();
})().catch(e=>{console.error('TEST CRASH',e);process.exit(1)});
