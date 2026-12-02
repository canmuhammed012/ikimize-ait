"""Round 19: little love notes at a tap. Ready messages ("Seni çok seviyorum ❤️", "Seni çok özlüyorum 🥺" …)
go to the other phone as a notification at once, one every half hour. The nudge may be sent once an hour.
usage: love.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ------------------------------------------------------------------ markup: right under the nudge on "Bugün"
rep('<section class="card week-card" id="weekToday"', (
    '<section class="love-card" id="loveCard" aria-labelledby="loveTitle" hidden>'
    '<div class="love-head"><strong id="loveTitle">Sevgiline anlık mesaj 💌</strong><span class="love-wait" id="loveWait"></span></div>'
    '<div class="love-chips" id="loveChips"></div>'
    '<form class="love-own" id="loveOwn">'
    '<input type="text" id="loveText" aria-label="Kendi mesajın" maxlength="120" placeholder="Ya da kendi mesajını yaz…" autocomplete="off" enterkeyhint="send">'
    '<button type="submit" class="action" id="loveSend">Gönder ♡</button></form>'
    '<p class="love-status" id="loveStatus" role="status" aria-live="polite"></p></section>\n'
    '<section class="card week-card" id="weekToday"'))

# ------------------------------------------------------------------ the nudge: once an hour instead of once a day
rep("const nudgedToday=()=>{try{return localStorage.getItem(nudgeKey)===today}catch{return false}};",
    "const nudgeStamp=()=>today+' '+new Date().getHours();\n"
    "const nudgedToday=()=>{try{return localStorage.getItem(nudgeKey)===nudgeStamp()}catch{return false}};\n"
    "let nudgeTimer=0;")
rep(" $('nudgeText').textContent=sent?'Dürttün ♡ Bildirimi gitti, bugünlük bu kadar yeter.':'Ona küçük bir “Seni bekliyorum ♡” gönder.';",
    " $('nudgeText').textContent=sent?'Dürttün ♡ Bir saat sonra yeniden dürtebilirsin.':'Ona küçük bir “Seni bekliyorum ♡” gönder.';\n"
    " clearTimeout(nudgeTimer);\n"
    " if(sent){const next=new Date();next.setHours(next.getHours()+1,0,2,0);nudgeTimer=setTimeout(renderNudge,next-Date.now())}")
rep("  try{localStorage.setItem(nudgeKey,today)}catch{}\n  renderNudge();$('doneNudge').hidden=true;",
    "  try{localStorage.setItem(nudgeKey,nudgeStamp())}catch{}\n  renderNudge();$('doneNudge').hidden=true;")
rep("  cheer('Dürttün! Partnerine “Seni bekliyorum ♡” gitti.');", "  cheer('Dürttün! Sevgiline “Seni bekliyorum ♡” gitti.');")
# the love card is drawn wherever the nudge is
rep("function renderNudge(){\n const card=$('nudgeCard')", "function renderNudge(){\n renderLove();\n const card=$('nudgeCard')")

rep("$('nudgeBtn').onclick=()=>sendNudge($('nudgeBtn'));", r"""$('nudgeBtn').onclick=()=>sendNudge($('nudgeBtn'));
// ---- ready love notes: a tap sends one to the other phone; one every half hour
// (the words live on the server too, in the same order: love:1 … love:10)
const loveLines=['Seni çok seviyorum ❤️','Seni çok özlüyorum 🥺','Aklımdasın ♡','Sana sarılmak istiyorum 🤗','Sana bir öpücük gönderdim 😘',
 'Seni düşünüyorum 💭','Seninle gurur duyuyorum ✨','Günaydın sevgilim ☀️','İyi geceler sevgilim 🌙','Her şey yolunda mı? Buradayım 🫶'];
const loveKey='ikimize-ait-ask',loveGap=30*60*1000;
let loveTimer=0,loveSending=false;
const loveLast=()=>{try{return Number(localStorage.getItem(loveKey))||0}catch{return 0}};
const loveLeft=()=>Math.max(0,loveLast()+loveGap-Date.now());
function renderLove(){
 const card=$('loveCard');
 card.hidden=!(cloudMode&&cloudStatus?.together&&ready);
 if(card.hidden)return;
 const chips=$('loveChips');
 if(!chips.children.length)chips.append(...loveLines.map((line,index)=>{
  const chip=element('button',line,'love-chip');chip.type='button';chip.onclick=()=>sendLove('love:'+(index+1),loveLines[index],chip);return chip}));
 const left=loveLeft();
 for(const chip of chips.children)chip.disabled=loveSending||left>0;
 $('loveSend').disabled=loveSending||left>0||!$('loveText').value.trim();
 $('loveText').disabled=loveSending;
 $('loveWait').textContent=left?Math.ceil(left/60000)+' dk sonra yeniden':'Dokun, hemen gitsin';
 clearTimeout(loveTimer);
 if(left)loveTimer=setTimeout(renderLove,Math.min(left+500,60000));
}
async function sendLove(kind,words,chip){
 if(loveSending||loveLeft())return;
 loveSending=true;renderLove();
 $('loveStatus').textContent='Gönderiliyor…';
 try{
  if(kind==='love:own')await rpc('ia_love_set',{p_text:words});
  const data=await callNotifier({action:'notify',kind});
  if(kind==='love:own'&&data.why!=='already-today')$('loveText').value='';
  try{localStorage.setItem(loveKey,String(Date.now()))}catch{}
  $('loveStatus').textContent=data.why==='already-today'?'Az önce bir mesaj gitti; yarım saatte bir gönderebilirsin.'
   :data.why==='no-device'?'Gönderildi ♡ Sevgilin bildirimleri açmamış; uygulamayı açınca zilde görecek.'
   :'Gönderildi ♡ “'+words+'” sevgilinin telefonunda.';
  if(data.why!=='already-today'){
   const box=chip.getBoundingClientRect();
   confetti(24,{x:box.left+box.width/2,y:box.top+box.height/2});
   const g=motion();
   if(g)g.fromTo(chip,{scale:1},{keyframes:{scale:[1,1.12,.96,1]},duration:.5,ease:'power1.inOut'});
  }
 }catch(e){$('loveStatus').textContent='Gönderilemedi. İnternetini kontrol edip tekrar dene.'}
 loveSending=false;renderLove();
}
$('loveText').oninput=()=>renderLove();
$('loveOwn').onsubmit=event=>{
 event.preventDefault();
 const words=$('loveText').value.replace(/\s+/g,' ').trim();
 if(words)sendLove('love:own',words,$('loveSend'));
};""")

# a love note in the bell (or a tap on its notification) leads to the card, so an answer is one tap away
rep("const inboxRoutes={capsuleDue:", "const inboxRoutes={love:['todayTab','loveCard'],capsuleDue:")
rep("'Henüz bildirim yok. Partnerin bir şey paylaşınca burada görünür.'", "'Henüz bildirim yok. Sevgilin bir şey paylaşınca burada görünür.'")

# "Seni bekleyenler" speaks like the notifications: "Sevgilin …"
import re
n = 0
def _sevgili(m):
    global n
    t = m.group(0).replace("'Partnerinin ", "'Sevgilinin ").replace("'Partnerin ", "'Sevgilin ")
    n += t != m.group(0)
    return t
s = re.sub(r"waitingItem\([^;]*", _sevgili, s)
assert n >= 5, n

# ------------------------------------------------------------------ style
css = (
    '.love-card{margin:0 0 18px;padding:14px;border-radius:18px;background:linear-gradient(135deg,#fff0f6,#fff8ee);border:1px solid #f3c6da}.love-card[hidden]{display:none}'
    '.love-head{display:flex;align-items:baseline;justify-content:space-between;gap:10px;margin-bottom:10px}.love-head strong{font-size:15px}'
    '.love-wait{color:var(--sub);font-size:12.5px;white-space:nowrap}'
    '.love-chips{display:flex;flex-wrap:wrap;gap:8px}'
    '.love-chip{min-height:44px;padding:9px 13px;border-radius:999px;border:1px solid #efb8d0;background:#fff;color:#7a2d55;font:600 14px system-ui,sans-serif;cursor:pointer;touch-action:manipulation}'
    '.love-chip:active{transform:scale(.97)}.love-chip:disabled{opacity:.5;cursor:default}'
    '.love-own{display:flex;gap:8px;margin-top:10px}.love-own input{flex:1;min-width:0;min-height:44px;padding:10px 12px;border-radius:14px;border:1px solid #efb8d0;background:#fff;font:16px system-ui,sans-serif;color:var(--ink)}'
    '.love-own button{flex:none;min-height:44px;padding:9px 14px}.love-own button:disabled{opacity:.55}'
    ':root[data-theme=dark] .love-own input{background:#1d1620;color:#f6e6ee;border-color:#6b4058}'
    '.love-status{margin:10px 0 0;color:var(--sub);font-size:13px;min-height:1em}.love-status:empty{display:none}'
    ':root[data-theme=dark] .love-card{background:linear-gradient(135deg,#2a1b26,#241d1f);border-color:#5a3a4c}'
    ':root[data-theme=dark] .love-chip{background:#1d1620;color:#f6c6dc;border-color:#6b4058}'
    )
i = s.rindex('</style>')
s = s[:i] + css + s[i:]

open(dst, 'w', encoding='utf-8').write(s)
print('ok')
