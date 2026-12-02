// A realistic journal (two people, two weeks of history) and a full-page picture of every screen, phone size.
const {chromium}=require('playwright');
const fs=require('fs');
const site='http://gunluk.example:8765/cloud.html';
const post=(p,t)=>fetch('http://127.0.0.1:8787'+p,{method:'POST',body:t});
const sql=t=>post('/__sql',t);
const q=async t=>(await (await post('/__q',t)).json()).value;
const out=process.argv[2]||'/home/claude/tour';
const W=Number(process.argv[3]||390),H=Number(process.argv[4]||844);
(async()=>{
  await sql("truncate public.ia_spaces cascade; truncate auth.users cascade; truncate storage.objects; truncate public.ia_push, public.ia_notified, public.ia_bank, public.ia_days, public.ia_inbox");
  await sql("create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select (now() at time zone 'Europe/Istanbul')::date $$");
  await sql('select public.ia_bank_apply($bank$'+fs.readFileSync('/home/claude/build/bank.json','utf8')+'$bank$::jsonb)');
  const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[];
  const ctx=async()=>browser.newContext({viewport:{width:W,height:H},deviceScaleFactor:1,locale:'tr-TR',timezoneId:'Europe/Istanbul',hasTouch:true,isMobile:W<600,colorScheme:process.argv[5]||'light'});
  const open=async(c,name)=>{const p=await c.newPage();p.on('pageerror',e=>errors.push(name+' '+e.message));p.on('console',m=>{if(m.type()==='error'&&!/Failed to load resource/.test(m.text()))errors.push(name+' '+m.text())});await p.goto(site);await p.waitForFunction(()=>typeof mediaReady!=='undefined'&&mediaReady);return p};
  const inApp=p=>p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
  const sign=async(p,email,reg)=>{if(reg!==await p.evaluate(()=>registering))await p.click('#authToggle');await p.fill('#authEmail',email);await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit')};
  const shot=async(p,name)=>{await p.waitForTimeout(450);await p.screenshot({path:out+'/'+name+'.png',fullPage:true})};
  const cA=await ctx(),cB=await ctx();
  const G=await open(await ctx(),'G');
  await shot(G,'00-gate');
  await G.click('#authToggle');await shot(G,'01-register');
  await G.click('#authToggle');await G.click('#authForgot');await shot(G,'02-recover');
  const A=await open(cA,'A');
  await sign(A,'yaso@test.local',true);await A.waitForSelector('#createSpace:visible');await shot(A,'03-choose');
  await A.click('#createSpace');await inApp(A);
  await A.evaluate(async()=>{await rpc('ia_profile_set',{p_name:'Yaso',p_birthday:'1994-12-09'})});
  const code=await A.evaluate(()=>cloudStatus.invite);
  await shot(A,'04-today-alone');
  const B=await open(cB,'B');
  await sign(B,'ceren@test.local',true);await B.waitForSelector('#joinCode:visible');await B.fill('#joinCode',code);await B.click('#joinSubmit');await inApp(B);
  await B.evaluate(async()=>{await rpc('ia_profile_set',{p_name:'Ceren',p_birthday:'1996-04-21'})});
  const space=await q("select id::text from public.ia_spaces limit 1");
  await sql(`update public.ia_spaces set since = (public.ia_today() - 410) where id='${space}'`);
  // two weeks of history
  const moods=['huzurlu','mutlu','dalgın','yorgun','mutlu','üzgün','huzurlu'];
  const answers=['Seninle sahilde yürüdüğümüz o akşam.','Sabah kahvesini birlikte içmek.','Motorla gittiğimiz o köy yolu, hâlâ aklımda.','Yıldızları saydığımız gece.','Yeni bir yer keşfetmek, seninle.'];
  const notes=['İyi ki varsın ♡','Bugün seni çok özledim.','Akşam bana kahve borcun var :)','Yarın erken kalkıp gün doğumuna gidelim mi?','Gülüşün günümü kurtardı.'];
  const songs=['https://youtu.be/dQw4w9WgXcQ','https://open.spotify.com/track/4uLU6hMCjMI75M1A2tKUQC',''];
  let rows=[];
  for(let d=1;d<=14;d++)for(const [k,person] of ['self','partner'].entries()){
    if(d%6===0&&person==='partner')continue;
    rows.push(`('${space}', public.ia_today()-${d}, '${person}', '${moods[(d+k)%7]}', '${answers[(d+k)%5]}', '${notes[(d*2+k)%5]}', '${['0123','1021','2310','0000','3212'][(d+k)%5]}', '${songs[(d+k)%3]}')`);
  }
  await sql('insert into public.ia_entries(space_id, day, person, mood, answer, note, choice, song) values '+rows.join(','));
  // pictures and drawings for the last days, a capsule, stars, a shared drawing
  await A.evaluate(async()=>{
    const pic=async(hue,label)=>{const c=document.createElement('canvas');c.width=900;c.height=900;const g=c.getContext('2d');const gr=g.createLinearGradient(0,0,900,900);gr.addColorStop(0,`hsl(${hue},70%,70%)`);gr.addColorStop(1,`hsl(${(hue+50)%360},60%,45%)`);g.fillStyle=gr;g.fillRect(0,0,900,900);g.fillStyle='#fff8';g.beginPath();g.arc(640,260,120,0,7);g.fill();g.fillStyle='#0003';g.beginPath();g.moveTo(0,700);g.quadraticCurveTo(450,520,900,700);g.lineTo(900,900);g.lineTo(0,900);g.fill();g.fillStyle='#fff';g.font='bold 54px sans-serif';g.fillText(label,60,120);return new Promise(r=>c.toBlob(r,'image/jpeg',.85))};
    const strokes=seed=>{const lines=[];for(let i=0;i<4;i++){const l=[];let x=40+seed*30+i*50,y=60+i*40;for(let j=0;j<24;j++){x+=Math.cos(j/3+i)*14;y+=Math.sin(j/4+seed)*12+3;l.push([Math.round(x),Math.round(y)])}lines.push(l)}return lines};
    const day=n=>new Date(Date.parse(today+'T12:00:00Z')-n*86400000).toISOString().slice(0,10);
    const caps=['Sahilde gün batımı','Kahve molası','Köy yolunda','Yıldızlar','Yeni kafe','Pazar sabahı'];
    for(let n=1;n<=6;n++){
      await cloudPut({id:mediaKey('photo',day(n),'self'),kind:'photo',day:day(n),person:'self',caption:caps[n-1],blob:await pic(n*40,caps[n-1])});
      await cloudPut({id:mediaKey('sketch',day(n),'self'),kind:'sketch',day:day(n),person:'self',strokes:strokes(n)});
    }
    await cloudPut({id:'star/'+day(1)+'/self/photo',kind:'star',day:day(1),person:'self',type:'photo'});
    await cloudPut({id:'star/'+day(3)+'/self/answer',kind:'star',day:day(3),person:'self',type:'answer'});
    await cloudPut({id:'capsule/'+newId(),kind:'capsule',day:today,person:'self',release:day(-30),note:'Bunu bir ay sonra oku ♡',opened:false,blob:null});
    await cloudPut({id:relayKey(today,'self'),kind:'relay',day:today,person:'self',initial:strokes(2),added:null});
  });
  await B.evaluate(async()=>{
    const pic=async(hue,label)=>{const c=document.createElement('canvas');c.width=900;c.height=1200;const g=c.getContext('2d');const gr=g.createLinearGradient(0,0,0,1200);gr.addColorStop(0,`hsl(${hue},65%,72%)`);gr.addColorStop(1,`hsl(${(hue+30)%360},55%,40%)`);g.fillStyle=gr;g.fillRect(0,0,900,1200);g.fillStyle='#fff';g.font='bold 54px sans-serif';g.fillText(label,60,120);return new Promise(r=>c.toBlob(r,'image/jpeg',.85))};
    const day=n=>new Date(Date.parse(today+'T12:00:00Z')-n*86400000).toISOString().slice(0,10);
    for(let n=1;n<=5;n++)await cloudPut({id:mediaKey('photo',day(n),'partner'),kind:'photo',day:day(n),person:'partner',caption:'Benim karem '+n,blob:await pic(200+n*25,'Kare '+n)});
  });
  await sql(`insert into public.ia_inbox(user_id,kind,body,created_at) select id,'capsule','Partnerin senin için bir zaman kapsülü kapattı ✉',now()-interval '3 hours' from auth.users where email='ceren@test.local';
             insert into public.ia_inbox(user_id,kind,body,created_at) select id,'relay','Partnerin bir çizime başladı; tamamlamak sende ✎',now()-interval '2 hours' from auth.users where email='ceren@test.local';
             insert into public.ia_inbox(user_id,kind,body,created_at,read_at) select id,'flow','Partnerin bugünün sayfasını tamamladı. Sıra sende ♡',now()-interval '1 day',now() from auth.users where email='ceren@test.local'`);
  // today: Yaso is half way through, Ceren has not started
  await A.reload();await inApp(A);
  await A.click('[data-mood="mutlu"]');await A.waitForFunction(()=>completedTasks()[0]&&!saving);
  await A.click('#flowNext');await A.fill('#answer','Seninle Bali’de bir sabah, sahilde kahve.');await A.click('#flowNext');
  await A.waitForFunction(()=>flowIndex===2);
  await B.reload();await inApp(B);await B.evaluate(()=>refresh(false,true));await B.waitForTimeout(800);
  for(const [p,who] of [[B,'B'],[A,'A']]){
    for(const tab of ['todayTab','responsesTab','skyTab','togetherTab','profileTab']){
      await p.click('#'+tab);await p.evaluate(()=>scrollTo(0,0));await shot(p,who+'-'+tab);
    }
    await p.click('#todayTab');
  }
  // dialogs and the bell, on Ceren's phone
  await B.evaluate(()=>scrollTo(0,0));
  await B.click('#bell');await B.waitForSelector('.inbox-item');await B.waitForTimeout(400);await B.screenshot({path:out+'/B-bell.png'});
  await B.keyboard.press('Escape');
  fs.writeFileSync(out+'/errors.txt',errors.join('\n'));
  console.log('done', errors.length, 'errors');
  await browser.close();
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
