const {chromium}=require('playwright');
(async()=>{
  const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const url='http://gunluk.example:8765/live.html';
  for(const mode of ['saved','declined','null']){
    const ctx=await browser.newContext({viewport:{width:1100,height:800}});
    const page=await ctx.newPage();
    const requests=[];
    page.on('request',r=>{if(r.url().includes('/api/'))requests.push(r.url())});
    await page.addInitScript(mode=>{
      window.__saved=[];
      window.claude={use:async name=>name!=='downloads'||mode==='null'?null:{save:async({filename,data})=>{if(mode==='declined')throw {code:'declined',message:'no'};window.__saved.push(filename+':'+(data instanceof Blob?data.size:typeof data));return {status:'saved'}}}};
    },mode);
    await page.goto(url);
    await page.waitForFunction(()=>mediaReady);
    await page.click('#skyTab');
    await page.click('#downloadMonth');
    await page.waitForFunction(()=>document.getElementById('monthStatus').textContent!=='');
    console.log(mode,JSON.stringify({apiCalls:requests.length,banner:await page.evaluate(()=>!document.getElementById('demoBanner').hidden),status:await page.evaluate(()=>document.getElementById('monthStatus').textContent),saved:await page.evaluate(()=>window.__saved)}));
    await ctx.close();
  }
  // browser that refuses localStorage
  const ctx=await browser.newContext({viewport:{width:1100,height:800}});
  const page=await ctx.newPage();
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.addInitScript(()=>{Object.defineProperty(window,'localStorage',{get(){throw new DOMException('denied','SecurityError')}})});
  await page.goto('file:///home/claude/test/www/live.html');
  await page.waitForFunction(()=>mediaReady);
  await page.click('[data-mood="mutlu"]');
  await page.waitForFunction(()=>rows.length===1);
  await page.click('#flowNext');await page.fill('#answer','test');await page.click('#flowNext');
  await page.waitForFunction(()=>flowIndex===2);
  console.log('no-localStorage',JSON.stringify({rows:await page.evaluate(()=>rows.map(r=>[r.mood,r.answer])),banner:await page.evaluate(()=>document.getElementById('demoText').textContent),errors}));
  await page.click('#skyTab');
  await page.locator('.album').scrollIntoViewIfNeeded();
  await page.locator('.album').screenshot({path:'/home/claude/test/shots/live-corner-1.png'});
  await page.click('#photoNext');await page.click('#photoNext');
  await page.locator('.album').screenshot({path:'/home/claude/test/shots/live-corner-3.png'});
  await browser.close();
})();
