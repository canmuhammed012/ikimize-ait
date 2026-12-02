"""Round 22: quiz results, one question at a time. When the other one plays the quiz you are told; once you
have both played, a window shows each question with both answers: the same answer and a heart beats and
sparkles, a different one and the heart breaks in two. At the end, the score.
usage: quiz.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


HEART = ('<svg viewBox="0 0 100 92" aria-hidden="true"><defs>'
         '<linearGradient id="qrFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff7aa2"/><stop offset="1" stop-color="#d8285a"/></linearGradient>'
         '<clipPath id="qrLeft"><polygon points="0,0 52,0 45,22 55,40 44,58 51,92 0,92"/></clipPath>'
         '<clipPath id="qrRight"><polygon points="52,0 100,0 100,92 51,92 44,58 55,40 45,22"/></clipPath></defs>'
         '<g class="qr-half left" clip-path="url(#qrLeft)"><path d="M50 88C20 66 4 50 4 29C4 14 15 4 28 4C38 4 46 10 50 19C54 10 62 4 72 4C85 4 96 14 96 29C96 50 80 66 50 88Z" fill="url(#qrFill)"/></g>'
         '<g class="qr-half right" clip-path="url(#qrRight)"><path d="M50 88C20 66 4 50 4 29C4 14 15 4 28 4C38 4 46 10 50 19C54 10 62 4 72 4C85 4 96 14 96 29C96 50 80 66 50 88Z" fill="url(#qrFill)"/></g>'
         '<path class="qr-shine" d="M24 16C18 18 13 24 13 31" stroke="#fff" stroke-opacity=".55" stroke-width="5" stroke-linecap="round" fill="none"/></svg>')

rep('<dialog class="quiz-dialog photo-viewer" id="photoViewer"', (
    '<dialog class="quiz-dialog quiz-result" id="quizResult" aria-labelledby="qrTitle">'
    '<p class="qr-kicker" id="qrStep"></p><h3 id="qrTitle">Quiz sonuçlarınız</h3>'
    '<div class="qr-card"><p class="qr-question" id="qrQuestion"></p>'
    '<div class="qr-pair"><div class="qr-side"><b>Sen</b><span id="qrMine"></span></div><div class="qr-side"><b>Sevgilin</b><span id="qrTheirs"></span></div></div></div>'
    '<div class="qr-stage"><div class="qr-heart" id="qrHeart">' + HEART + '</div></div>'
    '<p class="qr-verdict" id="qrVerdict" role="status" aria-live="polite"></p>'
    '<div class="welcome-actions"><button class="action" id="qrNext" type="button">Sonraki ›</button>'
    '<button class="quiz-back" id="qrLater" type="button">Sonra bakarım</button></div></dialog>\n'
    '<dialog class="quiz-dialog photo-viewer" id="photoViewer"'))

rep("function notifyPartner(kind){", r"""// ---- quiz results: question by question, a heart that beats or breaks
const quizSeenKey='ikimize-ait-quiz-gordu';
const quizSeen=()=>{try{return localStorage.getItem(quizSeenKey)===today}catch{return false}};
let quizShow=null;
function quizPairToday(){
 const mine=rows.find(row=>row.day===today&&row.mine),other=rows.find(row=>row.day===today&&!row.mine);
 return comparableQuizzes(mine?.choice,other?.choice)?{mine:mine.choice,other:other.choice}:null;
}
function quizSteps(pair){
 const questions=quizFor(today,pair.mine.length===3);
 const option=(index,digit)=>questions[index][1+Number(digit)]||'';
 const steps=questions.map(([question],index)=>({question,mine:option(index,pair.mine[index]),theirs:option(index,pair.other[index]),
  same:pair.mine[index]===pair.other[index]}));
 if(pair.mine.length===4){
  const mineRight=pair.mine[3]===pair.other[2],theirsRight=pair.other[3]===pair.mine[2];
  steps.push({question:'Tahmin: “'+questions[2][0]+'”',mine:'Tahminin: '+option(2,pair.mine[3])+(mineRight?' ✓':' ✗'),
   theirs:'Tahmini: '+option(2,pair.other[3])+(theirsRight?' ✓':' ✗'),same:mineRight||theirsRight,guess:mineRight+theirsRight});
 }
 return steps;
}
function openQuizResult(){
 const pair=quizPairToday();
 if(!pair)return false;
 quizShow={steps:quizSteps(pair),index:-1,pair};
 if(!$('quizResult').open)$('quizResult').showModal();
 const g=motion();
 if(g)g.fromTo('#quizResult',{opacity:0,y:30,scale:.96},{opacity:1,y:0,scale:1,duration:.5,ease:'power3.out',clearProps:'opacity,transform'});
 nextQuizStep();
 return true;
}
function maybeQuizResult(){
 if(!cloudMode||!ready||pulling||navigator.webdriver||quizSeen()||journeyOn||!$('gate').hidden||document.querySelector('dialog[open]'))return false;
 return openQuizResult();
}
function heartBeat(){
 const g=motion(),heart=$('qrHeart');
 heart.classList.remove('broken');
 if(!g)return;
 g.killTweensOf(heart.querySelectorAll('*'));g.killTweensOf(heart);
 g.set(heart.querySelectorAll('.qr-half'),{x:0,y:0,rotation:0,opacity:1});
 g.fromTo(heart,{scale:0,rotation:-12},{scale:1,rotation:0,duration:.55,ease:'back.out(2.2)'});
 g.to(heart,{keyframes:{scale:[1,1.22,1,1.16,1]},duration:1.1,delay:.55,repeat:2,ease:'power1.inOut'});
 g.fromTo(heart,{filter:'drop-shadow(0 0 0px #ff7aa2)'},{filter:'drop-shadow(0 0 26px #ff7aa2)',duration:.55,delay:.55,yoyo:true,repeat:5});
 setTimeout(()=>{const box=heart.getBoundingClientRect();confetti(46,{x:box.left+box.width/2,y:box.top+box.height/2})},650);
}
function heartBreak(){
 const g=motion(),heart=$('qrHeart');
 heart.classList.add('broken');
 if(!g)return;
 g.killTweensOf(heart.querySelectorAll('*'));g.killTweensOf(heart);
 const [left,right]=heart.querySelectorAll('.qr-half');
 g.set([left,right],{x:0,y:0,rotation:0,opacity:1,transformOrigin:'50% 100%'});
 g.timeline()
  .fromTo(heart,{scale:0},{scale:1,duration:.45,ease:'back.out(2)'})
  .to(heart,{keyframes:{x:[0,-7,7,-5,4,0]},duration:.45,ease:'power1.inOut'},'+=.15')
  .to(left,{x:-22,y:30,rotation:-24,duration:.8,ease:'power2.in'},'crack')
  .to(right,{x:22,y:34,rotation:26,duration:.8,ease:'power2.in'},'crack')
  .to([left,right],{opacity:.18,duration:.5},'crack+=.45');
}
function nextQuizStep(){
 if(!quizShow)return;
 const g=motion(),steps=quizShow.steps;
 quizShow.index++;
 const i=quizShow.index;
 if(i<steps.length){
  const step=steps[i];
  $('qrStep').textContent=(i+1)+' / '+steps.length;
  $('qrTitle').textContent='Quiz sonuçlarınız';
  $('qrQuestion').textContent=step.question;
  $('qrMine').textContent=step.mine;$('qrTheirs').textContent=step.theirs;
  $('qrVerdict').textContent=step.guess===undefined?(step.same?'Aynı cevap! 💞':'Farklı cevap 💔'):
   step.guess===2?'İkiniz de birbirinizi bildiniz! 💞':step.guess===1?'Biriniz bildi ✨':'Bu sefer tutmadı 💔';
  $('qrNext').textContent=i===steps.length-1?'Sonucu gör ›':'Sonraki ›';
  if(g)g.fromTo('#quizResult .qr-card, #qrVerdict',{opacity:0,y:14},{opacity:1,y:0,duration:.4,stagger:.12,ease:'power2.out',clearProps:'opacity,transform'});
  (step.same?heartBeat:heartBreak)();
 }else{
  const same=steps.filter(step=>step.guess===undefined&&step.same).length,total=steps.filter(step=>step.guess===undefined).length;
  const guess=steps.find(step=>step.guess!==undefined);
  $('qrStep').textContent='Sonuç';
  $('qrTitle').textContent=same===total?'Tam uyum! 💞':same?'Kalpleriniz yakın ♡':'Farklı ama tatlı ♡';
  $('qrQuestion').textContent=total+' sorudan '+same+' tanesinde aynı cevabı verdiniz.';
  $('qrMine').textContent=same+' / '+total+' aynı';$('qrTheirs').textContent=guess?guess.guess+' / 2 tahmin tuttu':'—';
  $('qrVerdict').textContent=same===total?'Bugün aynı frekanstasınız ✨':'Farklılıklar da sizi siz yapıyor ♡';
  $('qrNext').textContent='Kapat ♡';
  (same?heartBeat:heartBreak)();
  if(same===total)setTimeout(()=>confetti(90,{x:innerWidth/2,y:innerHeight*.3}),400);
  try{localStorage.setItem(quizSeenKey,today)}catch{}
  quizShow.done=true;
 }
 $('qrNext').focus({preventScroll:true});
}
$('qrNext').onclick=()=>{if(quizShow?.done){$('quizResult').close();return}nextQuizStep()};
$('qrLater').onclick=()=>$('quizResult').close();
$('quizResult').addEventListener('close',()=>{quizShow=null;setTimeout(()=>{if(ready)renderWaiting()},300)});
function notifyPartner(kind){""")

# after you play: tell the other one, and if they have played too, show the results at once
rep("  await save('choice',draft.answers.join(''));\n",
    "  await save('choice',draft.answers.join(''));\n"
    "  if(isQuiz(ownEntry().choice)){notifyPartner('quiz');if(quizPairToday()&&!quizSeen()&&!navigator.webdriver)setTimeout(openQuizResult,350)}\n")
# on opening the app (or a notification): after the envelopes, the results
rep(" if(!maybeCapsule()){maybeWelcome();checkBadges()}", " if(!maybeCapsule()&&!maybeQuizResult()){maybeWelcome();checkBadges()}")
# a line in "Seni bekleyenler" until they are seen
rep(" const theyAnswered=!!(other.answer||other.hasAnswer),iAnswered=!!mine.answer;\n",
    " const theyAnswered=!!(other.answer||other.hasAnswer),iAnswered=!!mine.answer;\n"
    " if(quizPairToday()&&!quizSeen()){sign.push('quiz');items.push(waitingItem('🎯','Quiz sonuçlarınız hazır','Cevaplarınız yan yana: aynıysa kalp atar, farklıysa kırılır.',waitingButton('Gör',()=>openQuizResult())))}\n"
    " else if(!quizPairToday()&&(other.hasQuiz||isQuiz(other.choice))&&!isQuiz(mine.choice)){sign.push('quizWait');items.push(waitingItem('🎯','Sevgilin bugünün quizini çözdü','Sen de çöz, cevaplarınızı birlikte görün.',waitingButton('Çöz',()=>goToTask(2))))}\n")
rep("const inboxRoutes={love:", "const inboxRoutes={quiz:['todayTab','waiting'],love:")

css = (
    '.quiz-result{width:min(420px,calc(100vw - 24px));text-align:center;overflow:hidden;background:linear-gradient(160deg,#4a2450,#7a3566 60%,#b5537c);color:#fff;border:0}'
    '.quiz-result h3{color:#fff;margin:4px 0 12px}.qr-kicker{margin:0;font:700 12px system-ui,sans-serif;letter-spacing:.12em;text-transform:uppercase;opacity:.8}'
    '.qr-card{background:#fffaf3;color:#3a2230;border-radius:18px;padding:14px;text-align:left;box-shadow:0 12px 30px #0000003a}'
    '.qr-question{margin:0 0 10px;font:600 16px/1.35 var(--serif)}'
    '.qr-pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}.qr-side{background:#f7ecf1;border-radius:12px;padding:9px 10px;min-width:0}'
    '.qr-side b{display:block;font:700 11px system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase;color:#9a4b6e;margin-bottom:3px}'
    '.qr-side span{display:block;font:500 14.5px/1.3 system-ui,sans-serif;overflow-wrap:anywhere}'
    '.qr-stage{height:128px;display:grid;place-items:center}.qr-heart{width:112px;height:104px}.qr-heart svg{width:100%;height:100%;overflow:visible}'
    '.qr-heart .qr-half{transform-box:fill-box}.qr-heart.broken .qr-shine{opacity:0;transition:opacity .3s}'
    '.qr-verdict{margin:0 0 14px;font:700 18px system-ui,sans-serif;min-height:1.3em}'
    '.quiz-result .action{background:#fff;color:#7a2d55}.quiz-result .quiz-back{color:#fff;border-color:#ffffff66;background:#ffffff14}'
)
i = s.rindex('</style>')
s = s[:i] + css + s[i:]

open(dst, 'w', encoding='utf-8').write(s)
print('ok')
