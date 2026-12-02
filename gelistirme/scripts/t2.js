// End-to-end walk through the journal as both roles.
const {chromium}=require('playwright');
const path=require('path');
const fs=require('fs');
const which=process.argv[2]||'fixed';
const file='file://'+path.resolve('/home/claude/test/www/'+which+'.html');
const shots='/home/claude/test/shots/';
const log=(...a)=>console.log(...a);
let failures=0;
const check=(name,ok,extra='')=>{if(!ok)failures++;log((ok?'PASS ':'FAIL ')+name+(extra?' — '+extra:''))};

(async()=>{
  const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome'});
  const ctx=await browser.newContext({viewport:{width:1200,height:900},acceptDownloads:true});
  const page=await ctx.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push('PAGEERROR '+e.message));
  page.on('console',m=>{if(m.type()==='error')errors.push('CONSOLE '+m.text())});
  await page.goto(file);
  await page.waitForFunction(()=>mediaReady);
  const text=id=>page.evaluate(i=>document.getElementById(i).textContent,id);
  const next=()=>page.click('#flowNext');
  const draw=async(sel,pts)=>{
    const box=await page.locator(sel).boundingBox();
    await page.mouse.move(box.x+box.width*pts[0][0],box.y+box.height*pts[0][1]);
    await page.mouse.down();
    for(const [x,y] of pts.slice(1))await page.mouse.move(box.x+box.width*x,box.y+box.height*y,{steps:4});
    await page.mouse.up();
  };

  async function daily(who,answers){
    await page.click('[data-mood="'+answers.mood+'"]');
    await page.waitForFunction(()=>!document.getElementById('flowNext').disabled);
    await next();
    await page.fill('#answer',answers.answer);
    await next();
    for(const option of answers.quiz){
      await page.click('#quizOptions [data-option="'+option+'"]');
      await next();
    }
    await page.waitForSelector('#quizDialog[open]');
    log(who,'quiz dialog:',await text('quizDialogTitle'),'|',await text('quizDialogMessage'),'|',await text('yourPrediction'),'|',await text('theirPrediction'));
    await page.click('#quizDialog button');
    await page.waitForFunction(()=>flowTasks[flowIndex]?.[0]==='note'&&!flowMoving);
    await page.fill('#note',answers.note);
    await next();
    await page.setInputFiles('#photoInput','/home/claude/test/photo.jpg');
    await page.waitForFunction(()=>!document.getElementById('framePhoto').hidden);
    await page.fill('#frameCaption',answers.caption);
    await next();
    await page.waitForSelector('[data-task="sketch"]:not([hidden])');
    await draw('#paper',[[.2,.3],[.5,.7],[.8,.3]]);
    await draw('#paper',[[.3,.8],[.7,.8]]);
    await next();
    await page.waitForSelector('[data-task="song"]:not([hidden])');
    await page.fill('#song',answers.song);
    await next();
    await page.waitForSelector('#flowFinish:not([hidden])');
    log(who,'finish:',await text('finishMessage'),'| progress',await text('progressText'));
  }

  // ---- Self does the whole day
  await daily('self',{mood:'mutlu',answer:'Birlikte kahve içmek.',quiz:[0,1,2,3],note:'İyi ki varsın.',caption:'Sabah ışığı',song:'Bunu dinle: youtu.be/abc123XYZ_- çok güzel'});
  check('self finished 7/7',(await text('progressText'))==='7 / 7 görev');
  const selfStrokes=await page.evaluate(()=>media.get(today+'/self/sketch').strokes.length);
  check('self sketch stored with 2 strokes',selfStrokes===2,String(selfStrokes));
  await page.screenshot({path:shots+which+'-01-finish.png',fullPage:true});

  // ---- Switch to partner: self's saved sketch must survive
  await page.click('#switch');
  await page.waitForFunction(()=>role==='partner');
  const after=await page.evaluate(()=>media.get(today+'/self/sketch').strokes.length);
  check('self sketch intact after role switch',after===2,'strokes='+after);
  check('banner names partner',(await text('demoText')).includes('partnerin (Tavşan)'),await text('demoText'));
  check('partner flow restarts at step 1',await page.evaluate(()=>flowIndex===0));
  check('partner canvas empty',await page.evaluate(()=>strokes.length===0));
  check('locked answer hint',(await page.evaluate(()=>{flowIndex=1;renderFlow();return document.getElementById('partnerAnswer').textContent})).includes('Kendi cevabını kaydedince'),await text('partnerAnswer'));
  await page.evaluate(()=>{flowIndex=0;renderFlow()});

  await daily('partner',{mood:'huzurlu',answer:'Sahilde yürümek.',quiz:[0,1,3,2],note:'Seni özledim.',caption:'Akşam',song:'https://open.spotify.com/track/4uLU6hMCjMI75M1A2tKUQC?si=x'});
  check('quiz result compares both',(await text('gameResult')).includes('/ 3 eşleşme'),await text('gameResult'));

  // ---- Responses tab as partner
  await page.click('#responsesTab');
  await page.waitForSelector('#responsesPane:not([hidden])');
  const cards=await page.evaluate(()=>[...document.querySelectorAll('#responseCards dd')].map(d=>d.textContent));
  log('response cards',JSON.stringify(cards));
  check('both answers visible',cards.includes('Birlikte kahve içmek.')&&cards.includes('Sahilde yürümek.'));
  const thumbs=await page.evaluate(()=>[...document.querySelectorAll('#responseMoments .moment-open img')].map(i=>i.src.slice(0,30)));
  const songs=await page.evaluate(()=>[...document.querySelectorAll('#responseSharing .song-link')].map(a=>a.href+' | '+a.textContent+' | '+a.target+' | '+a.rel));
  log('songs',JSON.stringify(songs));
  check('both songs listed as safe links',songs.length===2&&songs.some(s=>s.startsWith('https://youtu.be/abc123XYZ_- | ♪ YouTube’da aç'))&&songs.some(s=>s.startsWith('https://open.spotify.com/track/'))&&songs.every(s=>s.includes('_blank')&&s.includes('noopener')));
  check('4 moment thumbnails',thumbs.length===4,String(thumbs.length));
  const starLabels=await page.evaluate(()=>[...document.querySelectorAll('#responseStars button')].map(b=>b.textContent));
  log('stars',JSON.stringify(starLabels));
  await page.click('#starPick');
  await page.click('#responseStars button >> nth=0');
  await page.waitForFunction(()=>document.querySelector('#responseStars button').getAttribute('aria-pressed')==='true');
  await page.click('#starDone');
  check('star toggles',true);
  const plans=await page.evaluate(()=>[...document.querySelectorAll('#responsePlans button')].map(b=>b.textContent));
  log('plan suggestions',JSON.stringify(plans));
  await page.evaluate(()=>{document.getElementById('responseQuizDetails').open=true});
  if(plans.length){await page.click('#responsePlans button >> nth=0');await page.waitForFunction(()=>recordsOf('plan').length===1)}
  // open a sketch from responses
  await page.click('#responseMoments .moment-open >> nth=2');
  await page.waitForSelector('#photoViewer[open]');
  check('sketch viewer hides photo edit',await page.evaluate(()=>document.getElementById('photoEdit').hidden));
  await page.click('#closePhotoViewer');
  await page.screenshot({path:shots+which+'-02-responses.png',fullPage:true});

  // ---- Sky tab
  await page.click('#skyTab');
  await page.waitForSelector('#skyPane:not([hidden])');
  log('sky:',await text('skyCount'),'| favorites:',await page.evaluate(()=>document.getElementById('favoriteList').innerText),'| month:',await page.evaluate(()=>document.getElementById('monthStats').innerText.replace(/\n/g,' · ')));
  check('one star lit today',(await text('skyCount')).startsWith('Son 7 günde 1 / 7'));
  let dl=page.waitForEvent('download');
  await page.click('#downloadMonth');
  await page.waitForSelector('#saveDialog[open]');await page.click('#saveDownload');
  let file1=await dl;
  await page.click('#saveClose');
  check('month card downloads',file1.suggestedFilename().startsWith('ayin-ani-haritasi-'),file1.suggestedFilename()+' | '+await text('monthStatus'));
  await file1.saveAs('/home/claude/test/shots/'+which+'-month-card.png');
  await page.screenshot({path:shots+which+'-03-sky.png',fullPage:true});

  // ---- Together tab: capsule, relay, backup
  await page.click('#togetherTab');
  await page.waitForSelector('#togetherPane:not([hidden])');
  await page.evaluate(()=>{document.getElementById('capsuleCompose').open=true});
  await page.fill('#capsuleNote','Yarın açınca gülümse.');
  await page.setInputFiles('#capsulePhoto','/home/claude/test/photo.jpg');
  await page.click('#capsuleForm button.action');
  await page.waitForFunction(()=>recordsOf('capsule').length===1);
  log('capsule:',await text('capsuleStatus'),'|',await page.evaluate(()=>document.getElementById('capsuleList').innerText.replace(/\n/g,' / ')));
  // relay started by partner
  await page.evaluate(()=>{document.getElementById('sharedSketches').hidden=false}); // the card is off Birlikte; its drawing code still finishes a partner's started drawing
  await page.click('#startRelay');
  await page.waitForSelector('#relayDialog[open]');
  await draw('#relayPaper',[[.2,.2],[.4,.6],[.6,.2]]);
  await page.click('#saveRelay');
  await page.waitForFunction(()=>recordsOf('relay').length===1);
  log('relay:',await text('relayStatus'),'|',await page.evaluate(()=>document.getElementById('relayList').innerText.replace(/\n/g,' / ')));
  check('start relay disabled after one',await page.evaluate(()=>document.getElementById('startRelay').disabled));
  if(plans.length){
    log('plans:',await page.evaluate(()=>document.getElementById('planList').innerText.replace(/\n/g,' / ')));
    await page.selectOption('#planList select',{index:1});
    await page.waitForFunction(()=>recordsOf('plan')[0].photoId);
    check('plan photo attached',true);
  }
  await page.screenshot({path:shots+which+'-04-together.png',fullPage:true});

  // switch back to self and finish the relay
  await page.click('#switch');
  await page.waitForFunction(()=>role==='self');
  check('self sketch reloaded on canvas',await page.evaluate(()=>strokes.length===2),'strokes='+await page.evaluate(()=>strokes.length));
  check('partner sketch still stored',await page.evaluate(()=>media.get(today+'/partner/sketch').strokes.length===2));
  await page.click('#relayList button');
  await page.waitForSelector('#relayDialog[open]');
  log('relay hint:',await text('relayHint'));
  await draw('#relayPaper',[[.2,.8],[.8,.8]]);
  await page.click('#saveRelay');
  await page.waitForFunction(()=>recordsOf('relay')[0].added);
  await page.click('#relayList button');
  await page.waitForSelector('#relayDialog[open]');
  await page.click('#albumRelay');
  await page.waitForFunction(()=>recordsOf('photo').length===3);
  dl=page.waitForEvent('download');
  await page.click('#downloadRelay');
  await page.waitForSelector('#saveDialog[open]');await page.click('#saveDownload');
  const relayFile=await dl;
  await page.click('#saveClose');
  check('relay png downloads',relayFile.suggestedFilename().startsWith('ortak-cizim-'),await text('relayDialogStatus'));
  await page.click('#closeRelay');
  log('capsules as self:',await page.evaluate(()=>document.getElementById('capsuleList').innerText.replace(/\n/g,' / ')));

  // backup export
  dl=page.waitForEvent('download');
  await page.click('#exportJournal');
  const backup=await dl;
  const backupPath='/home/claude/test/backup-'+which+'.json';
  await backup.saveAs(backupPath);
  const parsed=JSON.parse(fs.readFileSync(backupPath,'utf8'));
  check('backup holds journal + records',Object.keys(parsed.journal).length===1&&parsed.records.length>=8,'records='+parsed.records.length+' kinds='+[...new Set(parsed.records.map(r=>r.kind))].join(','));

  // album + weekly polaroid (on Anılarımız) + sketch download
  await page.click('#skyTab');
  log('album:',await text('albumCount'));
  await page.evaluate(()=>{document.querySelector('#personalAlbum .polaroid-tools').open=true});
  dl=page.waitForEvent('download');
  await page.click('#weeklyDownload');
  await page.waitForSelector('#saveDialog[open]');await page.click('#saveDownload');
  const weekly=await dl;
  await page.click('#saveClose');
  await weekly.saveAs(shots+which+'-weekly.png');
  check('weekly polaroid downloads',weekly.suggestedFilename().startsWith('haftanin-polaroidi-'),await text('weeklyStatus'));
  // caption edit + delete in viewer
  await page.click('#collage .photo-open >> nth=0');
  await page.waitForSelector('#photoViewer[open]');
  await page.fill('#albumCaption','Yeni not');
  await page.click('#saveAlbumCaption');
  await page.waitForFunction(()=>document.getElementById('photoViewerStatus').textContent==='Not kaydedildi.');
  await page.click('#askPhotoDelete');
  await page.click('#confirmPhotoDelete');
  await page.waitForFunction(()=>!document.getElementById('photoViewer').open);
  log('album after delete:',await text('albumCount'));

  // a finished page is locked: steps that are done cannot be reopened
  await page.click('#todayTab');
  await page.evaluate(()=>goToTask(1));
  const locked=await page.evaluate(()=>({at:flowIndex===flowTasks.length,back:document.getElementById('flowBack').hidden,note:!document.getElementById('flowLocked').hidden,answerHidden:document.querySelector('[data-task="answer"]').hidden}));
  check('a finished page stays as written: no going back to edit',locked.at&&locked.back&&locked.note&&locked.answerHidden,JSON.stringify(locked));
  dl=null;

  // ---- Import the backup into a brand-new browser profile
  const ctx2=await browser.newContext({viewport:{width:390,height:780},acceptDownloads:true,isMobile:true,hasTouch:true,deviceScaleFactor:2});
  const p2=await ctx2.newPage();
  p2.on('pageerror',e=>errors.push('PAGEERROR(2) '+e.message));
  await p2.goto(file);
  await p2.waitForFunction(()=>mediaReady);
  await p2.screenshot({path:shots+which+'-05-mobile-empty.png',fullPage:true});
  await p2.click('#togetherTab');
  await p2.setInputFiles('#journalFile',backupPath);
  await p2.waitForFunction(()=>document.getElementById('backupStatus').textContent!=='',null,{timeout:15000});
  log('import:',await p2.evaluate(()=>document.getElementById('backupStatus').textContent),'| records',await p2.evaluate(()=>media.size),'| rows',await p2.evaluate(()=>rows.length));
  check('import restores records',await p2.evaluate(()=>media.size)===parsed.records.length);
  check('import restores both journal rows',await p2.evaluate(()=>rows.length)===2);
  await p2.screenshot({path:shots+which+'-06-mobile-together.png',fullPage:true});
  await p2.click('#todayTab');
  await p2.screenshot({path:shots+which+'-07-mobile-today.png',fullPage:true});
  await p2.click('#responsesTab');
  await p2.screenshot({path:shots+which+'-08-mobile-responses.png',fullPage:true});
  await p2.click('#skyTab');
  await p2.screenshot({path:shots+which+'-09-mobile-sky.png',fullPage:true});

  log('errors',JSON.stringify(errors));
  check('no script errors',errors.length===0);
  log(failures?('FAILURES: '+failures):'ALL PASSED');
  await browser.close();
})().catch(e=>{console.error('TEST CRASH',e);process.exit(1)});
