"""v20 · Günün oyunu: her gün 10 soru (5 genel kültür, 3 eğlenceli, 2 sevgilim), süreli, puanlı, kazananlı.
usage: r20game.py <in html> <out html> <oyun.json>"""
import sys, json
src, out, bank_path = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
bank = json.load(open(bank_path, encoding='utf-8'))

def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:120])
    s = s.replace(old, new)

# the card on Bugün, right under today's quests
rep('<p class="quest-foot" id="questFoot"></p></section>',
    '<p class="quest-foot" id="questFoot"></p></section>'
    '<section class="game-card" id="gameCard" aria-labelledby="gameCardTitle" hidden>'
    '<div class="game-badge" aria-hidden="true"><span>?</span></div>'
    '<div class="game-words"><h2 id="gameCardTitle">Günün oyunu</h2><p id="gameLine">10 soru, ikiniz aynı anda. Bakalım kim daha iyi bilecek?</p>'
    '<div class="game-mini" id="gameMini" hidden></div></div>'
    '<button type="button" class="game-go" id="gamePlay">Oyna</button></section>')
# the game itself
rep('<p class="xp-toast" id="xpToast"',
    '<dialog id="gameDialog" class="game-sheet" aria-labelledby="gameHead">'
    '<header class="game-top"><span class="game-step" id="gameStep"></span><span class="game-kind" id="gameKind"></span>'
    '<button type="button" class="game-x" id="gameClose" aria-label="Oyunu kapat">✕</button></header>'
    '<div class="game-time" id="gameTime" aria-hidden="true"><i id="gameTimeFill"></i></div>'
    '<div class="game-body" id="gameBody"></div></dialog>'
    '<p class="xp-toast" id="xpToast"')

JS = r"""
// ==== günün oyunu ====
const gameBank=__BANK__;
const gameKinds=['g','e','g','e','s','g','e','g','e','g'];
const gameKindName={g:'Genel kültür',e:'Eğlenceli',s:'Sevgilim'};
const gameKey='ikimize-ait-oyun';
let game={state:null,day:'',busy:false,run:null,timer:0};
// questions are never asked twice: the next game takes the first ones you two have not seen yet
const gameOrders={};
function gameOrderOf(k){
 if(!gameOrders[k]){const n=gameBank[k].length,o=[...Array(n).keys()];let seed=gameSeed('ikimize-ait/'+k);
  for(let i=n-1;i>0;i--){seed=Math.imul(seed^(seed>>>15),2246822507)>>>0;const j=seed%(i+1);[o[i],o[j]]=[o[j],o[i]]}
  gameOrders[k]=o}
 return gameOrders[k];
}
function gameSetFor(seen){
 const used=new Set(Array.isArray(seen)?seen:[]),out=[];
 for(const k of gameKinds){
  const o=gameOrderOf(k);
  let i=o.find(x=>!used.has(k+x)&&!out.includes(k+x));
  if(i===undefined)i=o.find(x=>!out.includes(k+x));
  out.push(k+i);
 }
 return out.join(',');
}
function gameSeed(text){let h=2166136261;for(const c of text){h^=c.codePointAt(0);h=Math.imul(h,16777619)}return h>>>0}
function gameQ(id,day){
 const k=id[0],row=gameBank[k]?.[Number(id.slice(1))];
 if(!row)return null;
 let seed=gameSeed(day+'/'+id);const order=[0,1,2,3];
 for(let i=3;i>0;i--){seed=Math.imul(seed^(seed>>>15),2246822507)>>>0;const j=seed%(i+1);[order[i],order[j]]=[order[j],order[i]]}
 return {id,kind:k,text:row[0],options:row.slice(1),order,right:k==='s'?-1:0};
}
function gameHarmony(qset,a,b){
 if(!a||!b)return 0;
 return qset.split(',').reduce((sum,id,i)=>sum+(id[0]==='s'&&a[i]!=='-'&&a[i]===b[i]?10:0),0);
}
function gameSummary(st){
 const qset=st?.qset||'',mine=st?.mine,theirs=st?.theirs,h=gameHarmony(qset,mine?.picks,theirs?.picks);
 const ids=qset.split(','),right=p=>p?ids.reduce((n,id,i)=>n+(id[0]!=='s'&&p.picks[i]==='0'?1:0),0):0;
 return {mine:mine?mine.score+h:null,theirs:theirs?theirs.score+h:null,harmony:h,rightMine:right(mine),rightTheirs:right(theirs),knowledge:ids.filter(id=>id[0]!=='s').length};
}
async function loadGame(){
 if(!cloudMode||!cloudStatus?.together||!ready){renderGameCard();return}
 try{game.state=await rpc('ia_game_state',{p_day:today});game.day=today}catch{}
 renderGameCard();
}
function renderGameCard(){
 const card=$('gameCard'),on=cloudMode&&cloudStatus?.together&&ready;
 card.hidden=!on;if(!on)return;
 const st=game.day===today?game.state:null,sum=gameSummary(st),mini=$('gameMini');
 const lv=live,name=lv?.other_name||'Sevgilin';
 const waiting=lv?.status==='waiting',started=lv?.status==='started';
 card.classList.toggle('played',!!(st?.mine&&st?.theirs));
 card.classList.toggle('invite',waiting&&lv.host!==role);
 mini.hidden=true;
 if(st?.mine&&st?.theirs){
  $('gamePlay').textContent='Sonuçlar';
  $('gameLine').textContent=sum.mine>sum.theirs?'Bugün sen kazandın 🏆':sum.mine<sum.theirs?'Bugün '+name+' kazandı 💐':'Bugün berabere kaldınız 🤝';
  mini.hidden=false;mini.replaceChildren(element('span','Sen '+sum.mine,'gm'),element('span',name+' '+sum.theirs,'gm'));
 }else if(waiting&&lv.host!==role){$('gamePlay').textContent='Katıl';$('gameLine').textContent=name+' seni yarışmaya çağırıyor 🎮'}
 else if(waiting){$('gamePlay').textContent='Aç';$('gameLine').textContent=name+' bekleniyor… Hazır olunca yarışma başlayacak.'}
 else if(started){$('gamePlay').textContent='Dön';$('gameLine').textContent='Yarışma sürüyor!'}
 else{$('gamePlay').textContent='Oyna';$('gameLine').textContent='10 soru, ikiniz aynı anda. Bakalım kim daha iyi bilecek?'}
}
function gameBodyOf(...nodes){$('gameBody').replaceChildren(...nodes);$('gameBody').scrollTop=0}
function gameButton(text,cls,fn){const b=element('button',text,cls);b.type='button';b.onclick=fn;return b}
// ---- played together: one opens, the other says ready, both phones run on the server's clock
const gameAns=10000,gameRev=4000;
// when each question opens and when its answers show: ten seconds, or as soon as you both answered
function gameLine(run){
 const at=live?.attempt===run.attempt?live?.picks?.at:null,out=[];let t=run.start;
 for(let i=0;i<10;i++){const mk=Number(at?.[i])||0,rev=mk>0?Math.min(t+gameAns,mk):t+gameAns;out.push({open:t,rev,next:rev+gameRev});t=rev+gameRev}
 return out;
}
let live=null,liveOff=0,liveBusy2=false,gameScreen='',gameRunAt=null,gameInviteShown=0;
const sNow=()=>Date.now()+liveOff;
const otherName=()=>live?.other_name||'Sevgilin';
async function loadLive(){
 if(!cloudMode||!cloudStatus?.together)return null;
 try{const t0=Date.now(),r=await rpc('ia_game_live_state'),t1=Date.now();if(r&&Number.isFinite(r.now))liveOff=r.now-(t0+t1)/2;live=r}catch{}
 return live;
}
function gameTop(step,kind){$('gameStep').textContent=step;$('gameKind').textContent=kind||'';$('gameTime').hidden=true}
function scoreOf(qset,p,secs){
 const ids=qset.split(',');let n=0;
 ids.forEach((id,i)=>{if(id[0]!=='s'&&p?.[i]==='0')n+=10+Math.min(5,Math.ceil(Math.max(0,10-(Number.isFinite(Number(secs?.[i]))?Number(secs[i]):10))/2))});
 return n;
}
async function openGame(){
 if(!cloudMode||!cloudStatus?.together)return;
 closeInbox();
 if(!$('gameDialog').open)$('gameDialog').showModal();
 gameTop('Günün oyunu');gameBodyOf(element('p','Yükleniyor…','game-wait'));
 await Promise.all([loadLive(),loadGame()]);
 routeGame(true);
}
function routeGame(fromOpen){
 if(!$('gameDialog').open)return;
 const st=live?.status||'none';
 if(st==='started'&&sNow()<live.start+10*(gameAns+gameRev)+3000){if(gameScreen!=='run')gameRun();return}
 if(st==='waiting'){if(live.host===role){if(gameScreen!=='host')gameHost()}else if(gameScreen!=='guest')gameGuest();return}
 if(game.state?.mine||live?.played?.mine||live?.played?.theirs){if(gameScreen!=='end')gameResults(false);return}
 if(st==='cancelled'&&!fromOpen&&live.cancelled_by&&live.cancelled_by!==role){gameCancelled();return}
 if(fromOpen)gameStart();
}
async function gameStart(){
 gameScreen='opening';gameTop('Günün oyunu');gameBodyOf(element('p','Oyun hazırlanıyor…','game-wait'));
  try{
  const t0=Date.now(),r=await rpc('ia_game_open',{p_qset:gameSetFor(live?.seen)}),t1=Date.now();
  liveOff=r.now-(t0+t1)/2;live=r;
  if(r.status==='waiting'&&r.host===role){notifyPartner('gameInvite');gameHost()}else routeGame(false);
 }catch(e){gameScreen='err';gameBodyOf(element('p',e.api?e.message:'Oyun başlatılamadı. İnternetini kontrol edip tekrar dene.','game-wait'),gameButton('Kapat','game-primary',()=>$('gameDialog').close()))}
 renderGameCard();
}
function gameRules(){
 const rules=element('ul','','game-rules');
 for(const t of ['10 soru: genel kültür, eğlenceli sorular ve bir “sevgilim” sorusu','Her soru için 10 saniye; ikiniz de cevaplayınca beklemeden açılır','Doğru cevap 10 puan; hızlı olana +5’e kadar bonus','Sorular hiç tekrar etmez; her oyunda yenileri gelir'])rules.append(element('li',t));
 return rules;
}
function gameHost(){
 gameScreen='host';gameTop('Oyun daveti');
 const box=element('div','','game-intro');
 const wait=element('div','','game-waiting');wait.append(element('span','','game-pulse'),element('span',otherName()+' bekleniyor…'));
 box.append(element('div','🎮','game-hero'),element('h2','Davet gönderildi','game-h'),wait,element('p',otherName()+' hazır olunca yarışma ikiniz için aynı anda başlayacak.','game-sub'),gameRules());
 const again=gameButton('Bir daha hatırlat','game-ghost',()=>{notifyPartner('gameInvite');again.disabled=true;again.textContent='Hatırlattık ✓'});
 gameBodyOf(box,again,element('p','Vazgeçersen sağ üstteki ✕ ile kapat; oyun ikiniz için de iptal olur.','game-foot'));
}
function gameGuest(){
 gameScreen='guest';gameTop('Oyun daveti');
 const box=element('div','','game-intro');
 box.append(element('div','🎮','game-hero'),element('h2',otherName()+' seni yarışmaya çağırıyor!','game-h'),element('p','Hazır olduğunda başla; 3 saniyelik geri sayımdan sonra ikinizde aynı anda başlayacak.','game-sub'),gameRules());
 const go=gameButton('Hazırım, başlayalım!','game-primary',async()=>{
  go.disabled=true;go.textContent='Başlıyor…';
  try{const t0=Date.now(),r=await rpc('ia_game_ready'),t1=Date.now();liveOff=r.now-(t0+t1)/2;live=r;routeGame(false)}
  catch(e){go.disabled=false;go.textContent='Hazırım, başlayalım!';await loadLive();if(live?.status!=='waiting')gameCancelled(e.api?e.message:'')}
 });
 gameBodyOf(box,go);
}
function gameCancelled(text){
 gameScreen='cancelled';gameRunAt=null;cancelAnimationFrame(game.timer);gameTop('Günün oyunu');
 const box=element('div','','game-intro');
 box.append(element('div','🙈','game-hero'),element('h2',text||(live?.cancelled_by&&live.cancelled_by!==role?otherName()+' oyunu kapattı':'Oyun iptal edildi'),'game-h'),element('p','İsterseniz yeniden başlatabilirsiniz; yeni sorular gelir.','game-sub'));
 gameBodyOf(box,gameButton('Yeniden başlat','game-primary',gameStart),gameButton('Kapat','game-ghost',()=>$('gameDialog').close()));
}
// the run: everything is worked out from the start time, so both phones show the same question at the same moment
function gameRun(){
 gameScreen='run';
 const run={attempt:live.attempt,qset:live.qset,start:live.start,picks:Array(10).fill(null),secs:Array(10).fill(0),shown:-1,phase:'',fetched:-1,finishing:false};
 gameRunAt=run;
 const step=()=>{
  if(gameRunAt!==run||!$('gameDialog').open)return;
  if(live?.status==='started'&&live.attempt===run.attempt&&live.start&&live.start!==run.start)run.start=live.start;
  const t=sNow()-run.start;
  if(t<0){
   if(run.phase!=='count'){run.phase='count';gameTop('Hazır olun');$('gameTime').hidden=true;gameBodyOf(element('div','','game-count'))}
   const n=Math.ceil(-t/1000),box=document.querySelector('.game-count');
   if(box&&box.dataset.n!==String(n)){box.dataset.n=String(n);box.textContent=n>3?'Hazır…':String(n);box.classList.remove('pop');void box.offsetWidth;box.classList.add('pop')}
  }else{
   const line=gameLine(run),now=sNow();
   const i=line.findIndex(x=>now<x.next);
   if(i<0){gameEndRun(run);return}
   const q=line[i];
   if(run.shown!==i){run.shown=i;run.phase='ask';gameAsk(run,i)}
   if(now<q.rev){
    const rest=q.rev-now;$('gameTimeFill').style.width=(100*Math.min(1,rest/gameAns))+'%';
    $('gameTime').classList.toggle('late',rest<3500&&run.picks[i]===null);
    $('gameStep').textContent='Soru '+(i+1)+'/10 · '+Math.ceil(rest/1000)+' sn';
   }else if(run.phase==='ask'){run.phase='reveal';gameReveal(run,i)}
   else{const nx=Math.max(1,Math.ceil((q.next-now)/1000));const n=document.querySelector('.game-next');if(n)n.textContent=i>=9?'Sonuçlar '+nx+' sn sonra…':'Sonraki soru '+nx+' sn sonra…'}
  }
  game.timer=requestAnimationFrame(step);
 };
 game.timer=requestAnimationFrame(step);
}
function gameAsk(run,i){
 const q=gameQ(run.qset.split(',')[i],today);
 $('gameKind').textContent=q?gameKindName[q.kind]:'';$('gameKind').dataset.kind=q?.kind||'';$('gameTime').hidden=false;
 if(!q){gameBodyOf(element('p','Bu soru yüklenemedi.','game-wait'));return}
 const box=element('div','','game-q');
 box.append(element('h2',q.text,'game-qtext'));
 if(q.kind==='s')box.append(element('p','Doğru cevap yok: ikiniz aynı şıkkı seçerseniz +10 uyum puanı.','game-hint'));
 const opts=element('div','','game-opts');
 for(const orig of q.order){
  const b=gameButton(q.options[orig],'game-opt',()=>{
   if(run.picks[i]!==null)return;
   const slot=gameLine(run)[i],t=sNow()-slot.open;if(sNow()>=slot.rev)return;
   run.picks[i]=String(orig);run.secs[i]=Math.min(10,Math.max(0,Math.round(t/1000)));
   for(const x of opts.children){x.disabled=true;x.classList.toggle('chosen',x===b)}
   document.querySelector('.game-status').textContent='Seçimin kilitlendi. '+otherName()+' de cevaplayınca açılacak.';
   rpc('ia_game_pick',{p_attempt:run.attempt,p_i:i,p_pick:String(orig),p_secs:run.secs[i]}).catch(()=>{});
  });
  b.dataset.orig=String(orig);opts.append(b);
 }
 const note=element('p','','game-status');note.setAttribute('aria-live','polite');
 box.append(opts,note);
 gameBodyOf(box);
}
async function gameReveal(run,i){
 $('gameTime').hidden=true;$('gameStep').textContent='Soru '+(i+1)+'/10';
 const q=gameQ(run.qset.split(',')[i],today);if(!q)return;
 if(run.picks[i]===null){run.picks[i]='-';run.secs[i]=10;rpc('ia_game_pick',{p_attempt:run.attempt,p_i:i,p_pick:'-',p_secs:10}).catch(()=>{})}
 const opts=[...document.querySelectorAll('.game-opt')];
 for(const b of opts)b.disabled=true;
 const note=document.querySelector('.game-status');if(note)note.textContent='Cevaplar açılıyor…';
 await new Promise(r=>setTimeout(r,350));await loadLive();
 if(gameRunAt!==run||run.shown!==i)return;
 const other=live?.picks?.[otherRole()]?.p?.[i],mine=run.picks[i];
 for(const b of opts){
  const orig=b.dataset.orig;
  if(q.right>=0&&orig==='0')b.classList.add('right');
  if(orig===mine&&q.right>=0&&orig!=='0')b.classList.add('wrong');
  const tags=element('span','','game-tags');
  if(orig===mine)tags.append(element('span','Sen','tag me'));
  if(other&&other!=='-'&&orig===other)tags.append(element('span',otherName(),'tag them'));
  if(tags.children.length)b.append(tags);
 }
 const pts=q.right>=0&&mine==='0'?10+Math.min(5,Math.ceil(Math.max(0,10-run.secs[i])/2)):0;
 let line;
 if(q.kind==='s')line=mine==='-'?'Süre doldu ⏰':other==='-'||!other?otherName()+' bu soruda süreyi kaçırdı.':mine===other?'Aynı cevap! İkinize de +10 uyum puanı ✨':'Farklı düşündünüz 🙂';
 else line=mine==='-'?'Süre doldu ⏰ Doğru cevap yeşil olan.':pts?'Doğru! +'+pts+' puan ⭐':'Olmadı. Doğru cevap yeşil olan.';
 if(note){note.textContent=line;note.classList.toggle('good',pts>0||line.startsWith('Aynı'))}
 const theirOk=q.right>=0&&other==='0';
 const bar=element('div','','game-duo');
 bar.append(element('span','Sen: '+scoreOf(run.qset,run.picks.map(x=>x||'-').join(''),run.secs)+' puan','duo me'),element('span',otherName()+': '+scoreOf(run.qset,live?.picks?.[otherRole()]?.p||'',live?.picks?.[otherRole()]?.s||[])+' puan'+(theirOk?' ✓':''),'duo them'));
 $('gameBody').append(bar,element('p','','game-next'));
 if(pts>0){const g=motion();if(g)g.fromTo('.game-opt.right',{scale:1},{keyframes:{scale:[1,1.05,1]},duration:.4})}
}
async function gameEndRun(run){
 if(run.finishing)return;run.finishing=true;cancelAnimationFrame(game.timer);
 gameTop('Günün oyunu');gameBodyOf(element('p','Sonuçlar hesaplanıyor…','game-wait'));
 for(let k=0;k<6;k++){
  try{game.state=await rpc('ia_game_finish',{p_attempt:run.attempt});game.day=today;break}
  catch{await new Promise(r=>setTimeout(r,1000))}
 }
 gameRunAt=null;
 await loadLive();xpSoon();
 gameResults(true);renderGameCard();
}
function gameResults(fresh){
 gameScreen='end';
 const st=game.state,sum=gameSummary(st),both=sum.theirs!==null&&sum.mine!==null;
 gameTop('Günün oyunu');
 const win=both&&sum.mine>sum.theirs,lose=both&&sum.mine<sum.theirs;
 const top=element('div','','game-end'+(win?' win':''));
 top.append(element('div',win?'🏆':lose?'💐':both?'🤝':'🎉','game-trophy'),
  element('h2',!both?'Oyun bitti':win?'Kazandın!':lose?otherName()+' kazandı':'Berabere!','game-h'),
  element('p',!both?'Sonuçlar birazdan görünecek.':win?'Bugünün şampiyonu sensin. Bir dilek hakkın var 😉':lose?'Bugün '+otherName()+' kazandı. Yarın rövanş!':'İkiniz de aynı puanı aldınız. Tam bir uyum!','game-sub'));
 const scores=element('div','','game-scores');
 const card=(who,score,rightN,isWin)=>{const c=element('div','','game-score'+(isWin?' lead':''));c.append(element('span',who,'gs-who'),element('b',score===null?'…':String(score),'gs-num'),element('small',score===null?'':rightN+'/'+sum.knowledge+' doğru'+(sum.harmony?' · +'+sum.harmony+' uyum':''),'gs-sub'));return c};
 scores.append(card('Sen',sum.mine,sum.rightMine,win),card(otherName(),sum.theirs,sum.rightTheirs,lose));
 const review=element('details','','game-review');
 review.append(element('summary','Soruları ve cevapları gör'));
 (st?.qset||'').split(',').forEach((id,i)=>{
  const q=id&&gameQ(id,st.day||today);if(!q)return;
  const row=element('div','','gr-row');
  const m=st.mine?.picks?.[i],t=st.theirs?.picks?.[i],name=p=>p&&p!=='-'?q.options[Number(p)]:'süre doldu';
  row.append(element('strong',(i+1)+'. '+q.text));
  if(q.right>=0)row.append(element('span','Doğru: '+q.options[0],'gr-right'));
  row.append(element('span','Sen: '+name(m)+(q.right>=0&&m==='0'?' ✓':''),'gr-pick'));
  if(st.theirs)row.append(element('span',otherName()+': '+name(t)+(q.right>=0&&t==='0'?' ✓':''),'gr-pick'));
  review.append(row);
 });
 gameBodyOf(top,scores,review,gameButton('Kapat','game-primary',()=>$('gameDialog').close()));
 if(fresh){confetti(win?180:both?100:60);const g=motion();if(g)g.from('.game-trophy',{scale:.3,rotate:-20,duration:.7,ease:'back.out(2)'})}
}
$('gamePlay').onclick=openGame;
$('gameDialog').addEventListener('close',()=>{
 if(['host','guest','run','opening'].includes(gameScreen)&&live&&(live.status==='waiting'||live.status==='started'))rpc('ia_game_cancel').then(r=>{live=r;renderGameCard()}).catch(()=>{});
 gameScreen='';gameRunAt=null;cancelAnimationFrame(game.timer);renderGameCard();
});
$('gameDialog').addEventListener('cancel',e=>{if(gameScreen==='run'&&!confirm('Çıkarsan oyun ikiniz için de iptal olur. Çıkılsın mı?'))e.preventDefault()});
$('gameClose').onclick=()=>{if(gameScreen==='run'&&!confirm('Çıkarsan oyun ikiniz için de iptal olur. Çıkılsın mı?'))return;$('gameDialog').close()};
// a change on the server: follow it on the open screen; an invite opens the game by itself
async function onGameChange(){
 await Promise.all([loadLive(),loadGame()]);
 if($('gameDialog').open){
  if(live?.status==='cancelled'&&['host','guest','run'].includes(gameScreen)&&live.cancelled_by!==role){gameCancelled();return}
  if(gameScreen!=='end'&&gameScreen!=='cancelled'&&gameScreen!=='err')routeGame(false);
 }else if(live?.status==='waiting'&&live.host!==role&&gameInviteShown!==live.attempt&&!document.hidden&&ready){
  gameInviteShown=live.attempt;
  for(const d of document.querySelectorAll('dialog[open]'))if(d!==$('gameDialog')&&d.id!=='chatSheet')return;
  if(chatOpen())$('chatSheet').close();
  openGame();
 }
 renderGameCard();
}
"""
JS = JS.replace('__BANK__', json.dumps({k: bank[k] for k in ('g', 'e', 's')}, ensure_ascii=False, separators=(',', ':')))
anchor = "render();controls();refresh(true);loadMedia();\n"
rep(anchor, JS + anchor)

# the game joins today's quests, the live screen and the bell
rep("  {id:'message',icon:'💌',title:'Birbirinize bir mesaj yazın',sub:'İkiniz de yazınca +20 ⭐',go:()=>openChat()}];",
    "  {id:'message',icon:'💌',title:'Birbirinize bir mesaj yazın',sub:'İkiniz de yazınca +20 ⭐',go:()=>openChat()},\n"
    "  {id:'game',icon:'🎮',title:'Günün oyununu oynayın',sub:'İkiniz de oynayınca +20 ⭐',go:()=>openGame()}];")
rep("if(done===3)", "if(done===rows.length)") if "if(done===3)" in s else None
rep("$('questCard').classList.toggle('all-done',done===3);", "$('questCard').classList.toggle('all-done',done===rows.length);")
rep("$('questFoot').textContent=done===3?", "$('questFoot').textContent=done===rows.length?")
rep(":done?done+'/3 tamam.", ":done?done+'/'+rows.length+' tamam.")
rep("'Her gün üç küçük görev.", "'Her gün dört küçük görev.")
rep(" if(changed('jar'))loadJar(true);\n", " if(changed('jar'))loadJar(true);\n if(changed('gam'))onGameChange();\n")
rep("const inboxRoutes={midnight:", "const inboxRoutes={game:['todayTab','gameCard'],gameDone:['todayTab','gameCard'],gameInvite:['todayTab','gameCard'],midnight:")
rep(" if((kind==='love'||kind==='tipMsg')&&cloudStatus?.together){openChat();return}",
    " if((kind==='love'||kind==='tipMsg')&&cloudStatus?.together){openChat();return}\n if(/^game/.test(kind)&&cloudStatus?.together){openGame();return}")
rep("if(ready&&cloudMode&&cloudStatus?.member){clearInterval(first);pulseLoop();loadXp()}",
    "if(ready&&cloudMode&&cloudStatus?.member){clearInterval(first);pulseLoop();loadXp();onGameChange()}")
rep("document.addEventListener('visibilitychange',()=>{if(!document.hidden){pulseLoop();xpSoon()}});",
    "document.addEventListener('visibilitychange',()=>{if(!document.hidden){pulseLoop();xpSoon();onGameChange()}});")

CSS = r"""
/* ===== günün oyunu ===== */
.game-card{position:relative;display:grid;grid-template-columns:56px 1fr auto;align-items:center;gap:14px;margin:0 0 18px;padding:18px;border-radius:var(--r-lg);background:linear-gradient(135deg,#3b1a4a,#7a2c6b 60%,#c2477f);color:#fff;overflow:hidden;box-shadow:0 18px 40px -24px #5b1f4a}
.game-card[hidden]{display:none}
.game-card::after{content:"";position:absolute;right:-40px;top:-40px;width:150px;height:150px;border-radius:50%;background:#ffffff14}
.game-badge{display:grid;place-items:center;width:56px;height:56px;border-radius:18px;background:#ffd774;color:#5a2d05;font:800 30px/1 var(--serif);transform:rotate(-6deg);box-shadow:0 8px 18px -8px #000}
.game-words h2{margin:0 0 3px;font:700 19px/1.2 system-ui,sans-serif;color:#fff}
.game-words p{margin:0;font-size:13.5px;line-height:1.4;color:#f6dcea}
.game-mini{display:flex;gap:6px;margin-top:8px;flex-wrap:wrap}
.game-mini .gm{padding:4px 10px;border-radius:12px;background:#ffffff26;font:700 12.5px/1.2 system-ui,sans-serif}
.game-go{position:relative;z-index:1;min-height:44px;padding:0 20px;border:0;border-radius:22px;background:#fff;color:#6b2a5d;font:800 15px/1 system-ui,sans-serif;cursor:pointer;box-shadow:0 6px 16px -8px #000}
.game-go:active{transform:scale(.96)}
@media(max-width:380px){.game-card{grid-template-columns:48px 1fr}.game-badge{width:48px;height:48px}.game-go{grid-column:1/-1}}
.game-sheet{position:fixed;inset:0;width:100vw;max-width:100vw;height:100dvh;max-height:none;margin:0;padding:0;border:0;background:radial-gradient(120% 70% at 50% 0%,#7a2c6b 0%,#3b1a4a 55%,#24102e 100%);color:#fff;display:none;flex-direction:column}
.game-sheet[open]{display:flex}
.game-sheet::backdrop{background:#1a0a1f}
@media(min-width:700px){.game-sheet{inset:0;margin:auto;width:min(520px,100vw);height:min(820px,100dvh);border-radius:28px}}
.game-top{display:flex;align-items:center;gap:10px;padding:calc(14px + env(safe-area-inset-top)) 16px 10px}
.game-step{font:800 15px/1 system-ui,sans-serif;font-variant-numeric:tabular-nums}
.game-kind{padding:5px 10px;border-radius:11px;background:#ffffff1f;font:700 12px/1 system-ui,sans-serif}
.game-kind:empty{display:none}
.game-kind[data-kind=s]{background:#ff8fc033}
.game-x{margin-left:auto;width:40px;height:40px;border:0;border-radius:50%;background:#ffffff1a;color:#fff;font-size:17px;cursor:pointer}
.game-time{height:6px;margin:0 16px;border-radius:3px;background:#ffffff1f;overflow:hidden}
.game-time[hidden]{display:none}
.game-time i{display:block;height:100%;width:100%;border-radius:3px;background:linear-gradient(90deg,#ffd774,#ff9ccc)}
.game-time.late i{background:#ff6b8b}
.game-body{flex:1;overflow:auto;display:flex;flex-direction:column;gap:14px;padding:20px 18px calc(22px + env(safe-area-inset-bottom))}
.game-wait{margin:auto;opacity:.8}
.game-intro{display:flex;flex-direction:column;align-items:center;text-align:center;gap:6px;margin-top:4vh}
.game-hero{font-size:64px;line-height:1}
.game-h{margin:6px 0 4px;font:800 27px/1.15 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;letter-spacing:-.02em;color:#fff;text-wrap:balance}
.game-rules{list-style:none;margin:10px 0 0;padding:0;display:flex;flex-direction:column;gap:8px;text-align:left;width:100%}
.game-rules li{padding:12px 14px;border-radius:16px;background:#ffffff14;font-size:14.5px;line-height:1.4}
.game-note{margin:6px 0 0;color:#ffd774;font-weight:700}
.game-primary{margin-top:auto;min-height:54px;border:0;border-radius:27px;background:#fff;color:#5b2350;font:800 17px/1 system-ui,sans-serif;cursor:pointer;box-shadow:0 12px 26px -14px #000}
.game-primary:active{transform:scale(.98)}
.game-q{display:flex;flex-direction:column;gap:14px}
.game-qtext{margin:6px 2px 0;font:700 clamp(21px,5.6vw,26px)/1.3 system-ui,sans-serif;color:#fff;text-wrap:balance}
.game-hint{margin:-4px 2px 0;font-size:13px;color:#f6dcea}
.game-opts{display:flex;flex-direction:column;gap:10px}
.game-opt{position:relative;display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:56px;padding:12px 16px;border:2px solid transparent;border-radius:18px;background:#ffffff;color:#3b1a3a;font:650 16px/1.3 system-ui,sans-serif;text-align:left;cursor:pointer;transition:transform .12s,background .2s,border-color .2s}
.game-opt:active{transform:scale(.98)}
.game-opt:disabled{cursor:default;opacity:1}
.game-opt.chosen{border-color:#ffd774;background:#fff6dc}
.game-opt.right{background:#2f9e6b;color:#fff;border-color:#2f9e6b}
.game-opt.wrong{background:#ffd9e2;color:#7a1f3a;border-color:#ff8fa8}
.game-tags{display:flex;gap:4px;flex:none}
.game-tags .tag{padding:4px 8px;border-radius:10px;font:800 11px/1 system-ui,sans-serif;background:#3b1a4a;color:#fff}
.game-tags .tag.them{background:#c2477f}
.game-opt.right .tag{background:#ffffff33}
.game-status{min-height:22px;margin:0 2px;font:700 15px/1.4 system-ui,sans-serif;color:#f6dcea}
.game-status.good{color:#ffd774}
.game-end{display:flex;flex-direction:column;align-items:center;text-align:center;gap:4px;margin-top:2vh}
.game-trophy{font-size:76px;line-height:1;filter:drop-shadow(0 10px 20px #0006)}
.game-sub{margin:0;color:#f6dcea;font-size:15px;line-height:1.45;max-width:30ch}
.game-scores{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.game-score{display:flex;flex-direction:column;align-items:center;gap:2px;padding:16px 10px;border-radius:20px;background:#ffffff14;border:1.5px solid transparent}
.game-score.lead{border-color:#ffd774;background:#ffd7741f}
.gs-who{font:700 13px/1 system-ui,sans-serif;opacity:.85}
.gs-num{font:800 38px/1.1 system-ui,sans-serif;font-variant-numeric:tabular-nums}
.gs-sub{font-size:12px;opacity:.8}
.game-review{border-radius:18px;background:#ffffff10;padding:4px 14px}
.game-review summary{padding:12px 0;font-weight:700;cursor:pointer}
.gr-row{display:flex;flex-direction:column;gap:3px;padding:10px 0;border-top:1px solid #ffffff1f;font-size:14px}
.gr-row strong{font-weight:650}
.gr-right{color:#8ff0bf}
.gr-pick{opacity:.85}
@media(prefers-reduced-motion:reduce){.game-opt,.game-primary{transition:none}}
.game-ghost{min-height:48px;border:1.5px solid #ffffff4d;border-radius:24px;background:transparent;color:#fff;font:700 15px/1 system-ui,sans-serif;cursor:pointer}
.game-ghost:disabled{opacity:.7}
.game-foot{margin:0;text-align:center;font-size:13px;color:#f6dcea;opacity:.85}
.game-waiting{display:inline-flex;align-items:center;gap:10px;margin:4px 0 2px;padding:10px 16px;border-radius:20px;background:#ffffff1a;font:700 16px/1 system-ui,sans-serif}
.game-pulse{width:10px;height:10px;border-radius:50%;background:#ffd774;box-shadow:0 0 0 0 #ffd774aa;animation:game-ping 1.4s infinite}
@keyframes game-ping{0%{box-shadow:0 0 0 0 #ffd774aa}100%{box-shadow:0 0 0 14px #ffd77400}}
.game-count{margin:auto;font:800 120px/1 system-ui,sans-serif;color:#fff;text-shadow:0 10px 40px #0007}
.game-count.pop{animation:game-pop .9s cubic-bezier(.2,.8,.2,1)}
@keyframes game-pop{0%{transform:scale(1.6);opacity:0}30%{transform:scale(1);opacity:1}100%{transform:scale(.92);opacity:.85}}
.game-duo{display:flex;gap:8px;flex-wrap:wrap}
.game-duo .duo{padding:7px 12px;border-radius:14px;background:#ffffff1a;font:700 13.5px/1.2 system-ui,sans-serif}
.game-duo .duo.them{background:#c2477f55}
.game-next{margin:4px 0 0;text-align:center;font:700 14px/1 system-ui,sans-serif;color:#f6dcea;min-height:16px}
/* the question sits in the middle of the screen, where the thumb reaches easily */
.game-body:has(.game-q){justify-content:center}
.game-body:has(.game-q) .game-q{width:100%;max-width:520px;margin:0 auto}
.game-body:has(.game-q) .game-duo{justify-content:center}
.game-qtext{text-align:center}
.game-hint{text-align:center}
.game-status{text-align:center}
.game-opt{min-height:60px;font-size:17px}
.game-card.invite{animation:game-glow 1.6s ease-in-out infinite alternate}
@keyframes game-glow{from{box-shadow:0 18px 40px -24px #5b1f4a}to{box-shadow:0 0 0 4px #ffd774,0 18px 40px -20px #c2477f}}
@media(prefers-reduced-motion:reduce){.game-pulse,.game-count.pop,.game-card.invite{animation:none}}

"""
rep('</style>', CSS + '</style>', count=s.count('</style>'))
open(out, 'w', encoding='utf-8').write(s)
print('ok', len(s))
