"""Round 23: keepsake cards. Every photo, drawing, answer, note, song and quiz result can be saved to the
phone's gallery as a designed card (4:5, ready for Photos or a story), through the same save preview.
For photos and drawings the original stays one tap away.
usage: cards.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# the save preview gets a second choice: the card or the original
rep('<button type="button" class="quiz-back" id="saveDownload">Dosya olarak indir</button></div>',
    '<button type="button" class="quiz-back" id="saveDownload">Dosya olarak indir</button>'
    '<button type="button" class="link-button save-alt" id="saveAlt" hidden></button></div>')

rep("function offerImage(blob,name,title){", "let saveAlt=null;\nfunction offerImage(blob,name,title,alt){\n saveAlt=alt||null;\n $('saveAlt').hidden=!saveAlt;\n if(saveAlt)$('saveAlt').textContent=saveAlt.label;")
rep("$('saveClose').onclick=()=>$('saveDialog').close();", r"""$('saveClose').onclick=()=>$('saveDialog').close();
$('saveAlt').onclick=async()=>{
 const alt=saveAlt;if(!alt||!saveFile)return;
 const current={blob:saveFile,name:saveFile.name};
 try{const made=await alt.make();offerImage(made.blob,made.name,$('saveTitle').textContent,{label:alt.back||'Kartı kaydet',back:alt.label,make:async()=>current})}
 catch{$('saveStatus').textContent='Hazırlanamadı. Tekrar dene.'}
};""")

rep("const downloadNote=(result,done)=>", r"""// ---- keepsake cards (1080 × 1350)
const cardNames=()=>({mine:cloudStatus?.name||'Ben',theirs:cloudStatus?.partner?.name||'Sevgilim'});
const cardFont=(size,style='')=>style+' '+size+'px Georgia, "Times New Roman", serif';
const cardSans=(size,weight=500)=>weight+' '+size+'px system-ui, -apple-system, "Segoe UI", sans-serif';
function cardRound(context,x,y,w,h,r){context.beginPath();context.moveTo(x+r,y);context.arcTo(x+w,y,x+w,y+h,r);context.arcTo(x+w,y+h,x,y+h,r);context.arcTo(x,y+h,x,y,r);context.arcTo(x,y,x+w,y,r);context.closePath()}
function cardCanvas(theme,seedText){
 const canvas=element('canvas');canvas.width=1080;canvas.height=1350;
 const context=canvas.getContext('2d'),W=1080,H=1350;
 const themes={
  cream:[['#fbf4ea',0],['#f6e3e6',.6],['#efd9e8',1]],
  rose:[['#ffe3ec',0],['#ffd0dd',.5],['#f7b7cf',1]],
  night:[['#2c1838',0],['#5a2d5c',.55],['#a4507a',1]],
  paper:[['#faf6ed',0],['#f3ece0',1]],
  vinyl:[['#1e1426',0],['#3b2147',.6],['#6b2f63',1]]
 };
 const sky=context.createLinearGradient(0,0,W*.4,H);
 for(const [color,stop] of themes[theme])sky.addColorStop(stop,color);
 context.fillStyle=sky;context.fillRect(0,0,W,H);
 const dark=theme==='night'||theme==='vinyl';
 for(const [x,y,r,c] of [[180,220,380,dark?'rgba(255,160,210,.20)':'rgba(255,255,255,.55)'],[930,1120,460,dark?'rgba(255,200,120,.12)':'rgba(255,190,214,.35)']]){
  const glow=context.createRadialGradient(x,y,0,x,y,r);glow.addColorStop(0,c);glow.addColorStop(1,'rgba(255,255,255,0)');
  context.fillStyle=glow;context.fillRect(0,0,W,H);
 }
 if(theme==='paper'){context.strokeStyle='rgba(160,130,110,.12)';context.lineWidth=2;for(let y=330;y<H-140;y+=58){context.beginPath();context.moveTo(60,y);context.lineTo(W-60,y);context.stroke()}}
 let seed=[...String(seedText||theme)].reduce((a,c)=>a*31+c.charCodeAt(0)>>>0,11);
 const rand=()=>((seed=seed*1103515245+12345>>>0)%1000)/1000;
 context.textAlign='center';context.textBaseline='middle';
 for(let i=0;i<22;i++){
  context.globalAlpha=dark?.25+rand()*.45:.18+rand()*.25;
  context.fillStyle=dark?(i%3?'#ffffff':'#ffd36e'):(i%2?'#e0709a':'#f2a7c6');
  context.font=cardSans(12+rand()*20);
  context.fillText(i%3?'✦':'♥',rand()*W,rand()*H);
 }
 context.globalAlpha=1;
 return {canvas,context,W,H,dark};
}
function cardFooter(c,day,extra){
 const {context,W,H,dark}=c;
 context.textAlign='center';context.textBaseline='alphabetic';
 context.fillStyle=dark?'rgba(255,255,255,.78)':'rgba(90,45,70,.72)';
 context.font=cardSans(28,600);
 context.fillText('İkimize Ait ♡'+(day?'  ·  '+displayDay(day):'')+(extra?'  ·  '+extra:''),W/2,H-62);
}
function cardShadow(context,fn){context.save();context.shadowColor='rgba(40,10,30,.28)';context.shadowBlur=46;context.shadowOffsetY=18;fn();context.restore()}
const cardBlob=c=>new Promise((resolve,reject)=>c.canvas.toBlob(blob=>blob?resolve(blob):reject(Error('Kart oluşturulamadı.')),'image/jpeg',.92));
function cardKicker(c,text,y){const {context,W,dark}=c;context.textAlign='center';context.textBaseline='middle';context.fillStyle=dark?'rgba(255,255,255,.82)':'#9a4b6e';context.font=cardSans(26,700);context.fillText(text.split('').join(' '),W/2,y)}
async function picture(blobOrUrl){
 if(blobOrUrl instanceof Blob)return await createImageBitmap(blobOrUrl);
 const img=new Image();img.src=blobOrUrl;await img.decode();return img;
}
// a photo, as a polaroid with a bit of tape
async function photoCard(item){
 const c=cardCanvas('cream',item.id),{context,W}=c,names=cardNames();
 const img=await picture(item.blob);
 const pw=820,ph=1000,px=(W-pw)/2,py=150,inner=740;
 context.save();context.translate(W/2,py+ph/2);context.rotate(-.025);context.translate(-W/2,-(py+ph/2));
 cardShadow(context,()=>{context.fillStyle='#ffffff';context.fillRect(px,py,pw,ph)});
 context.fillStyle='#ffffff';context.fillRect(px,py,pw,ph);
 const ix=px+(pw-inner)/2,iy=py+40;
 context.save();context.beginPath();context.rect(ix,iy,inner,inner);context.clip();
 const scale=Math.max(inner/img.width,inner/img.height);
 context.drawImage(img,ix+(inner-img.width*scale)/2,iy+(inner-img.height*scale)/2,img.width*scale,img.height*scale);context.restore();
 context.fillStyle='#3a2230';context.textAlign='center';context.textBaseline='middle';
 context.font=cardFont(44,'italic');
 const lines=wrapCanvasText(context,item.caption||'Günün fotoğrafı ♡',pw-120).slice(0,2);
 lines.forEach((line,index)=>context.fillText(line,W/2,iy+inner+(lines.length===1?100:72+index*56)));
 context.restore();
 context.save();context.translate(W/2,py-6);context.rotate(.06);context.fillStyle='rgba(242,167,198,.72)';context.fillRect(-110,-28,220,56);context.restore();
 context.fillStyle='rgba(90,45,70,.78)';context.font=cardSans(30,600);context.textAlign='center';
 context.fillText((item.person===role?names.mine:names.theirs)+' çekti',W/2,1222);
 cardFooter(c,item.day);
 img.close?.();
 return cardBlob(c);
}
// a drawing, framed on paper
async function sketchCard(item,src){
 const c=cardCanvas('paper',item.id),{context,W}=c,names=cardNames();
 const img=await picture(src);
 cardKicker(c,'GÜNÜN ÇİZİMİ',150);
 context.fillStyle='#3a2230';context.font=cardFont(60);context.fillText('Karakalem ✎',W/2,225);
 const fw=880,fh=880,fx=(W-fw)/2,fy=300;
 cardShadow(context,()=>{context.fillStyle='#ffffff';cardRound(context,fx,fy,fw,fh,28);context.fill()});
 context.fillStyle='#ffffff';cardRound(context,fx,fy,fw,fh,28);context.fill();
 const inner=fw-80,scale=Math.min(inner/img.width,inner/img.height);
 context.drawImage(img,fx+(fw-img.width*scale)/2,fy+(fh-img.height*scale)/2,img.width*scale,img.height*scale);
 context.fillStyle='rgba(90,45,70,.78)';context.font=cardFont(36,'italic');context.fillText('— '+(item.person===role?names.mine:names.theirs),W/2,1232);
 cardFooter(c,item.day);
 return cardBlob(c);
}
// the day's question and both answers
async function answerCard(day,mine,theirs){
 const c=cardCanvas('night',day+'answer'),{context,W}=c,names=cardNames();
 context.font=cardFont(56);
 const q=wrapCanvasText(context,'“'+questionFor(day)+'”',880).slice(0,4);
 const bubbles=[[names.mine,mine],[names.theirs,theirs]].filter(([,text])=>text);
 const each=bubbles.length?Math.min(400,(1180-(240+q.length*70+40)-30*(bubbles.length-1))/bubbles.length):0;
 const blocks=bubbles.map(([who,text])=>{
  context.font=cardFont(40,'italic');
  const lines=wrapCanvasText(context,text,780);
  const fit=Math.max(1,Math.floor((each-110)/54)),shown=lines.slice(0,fit);
  if(lines.length>fit)shown[fit-1]=shown[fit-1].replace(/\s*\S*$/,'')+'…';
  return [who,shown];
 });
 const total=90+q.length*70+40+blocks.reduce((sum,[,shown])=>sum+110+shown.length*54+30,0)-30;
 const top=Math.max(150,Math.round((1350-total)/2)-30);
 cardKicker(c,'GÜNÜN SORUSU',top);
 context.fillStyle='#ffffff';context.font=cardFont(56);context.textAlign='center';
 q.forEach((line,index)=>context.fillText(line,W/2,top+90+index*70));
 let y=top+90+q.length*70+40;
 blocks.forEach(([who,shown],index)=>{
  const h=110+shown.length*54;
  cardShadow(context,()=>{context.fillStyle='rgba(255,250,243,.96)';cardRound(context,90,y,900,h,34);context.fill()});
  context.fillStyle='rgba(255,250,243,.96)';cardRound(context,90,y,900,h,34);context.fill();
  context.textAlign='left';context.fillStyle='#9a4b6e';context.font=cardSans(26,700);context.fillText(who.toLocaleUpperCase('tr-TR'),140,y+48);
  context.fillStyle='#3a2230';context.font=cardFont(40,'italic');
  shown.forEach((line,i)=>context.fillText(line,140,y+104+i*54));
  y+=h+30;
  if(index===0&&blocks.length>1){context.textAlign='center';context.fillStyle='#ff8fb8';context.font=cardSans(40);context.fillText('♥',W/2,y-15)}
 });
 cardFooter(c,day);
 return cardBlob(c);
}
// a note (or both of the day's notes), as letters
async function noteCard(day,notes){
 const c=cardCanvas('rose',day+'note'),{context,W}=c,names=cardNames();
 const box=(1160-200-50*(notes.length-1))/notes.length;
 context.font=cardFont(46,'italic');
 const blocks=notes.map(([person,text])=>{const lines=wrapCanvasText(context,text,760),fit=Math.max(1,Math.floor((box-150)/62));return [person,lines.slice(0,fit)]});
 const total=blocks.reduce((sum,[,shown])=>sum+Math.min(box,150+shown.length*62)+50,0)-50;
 let y=Math.max(210,Math.round((1350-total)/2));
 cardKicker(c,'GÜNÜN NOTU',y-70);
 blocks.forEach(([person,shown])=>{
  const h=Math.min(box,150+shown.length*62);
  cardShadow(context,()=>{context.fillStyle='#fffaf3';cardRound(context,110,y,860,h,30);context.fill()});
  context.fillStyle='#fffaf3';cardRound(context,110,y,860,h,30);context.fill();
  context.fillStyle='#c8324d';context.beginPath();context.arc(W/2,y,34,0,Math.PI*2);context.fill();
  context.fillStyle='#ffe3ea';context.font=cardSans(30);context.textAlign='center';context.textBaseline='middle';context.fillText('♥',W/2,y+2);
  context.textBaseline='alphabetic';context.fillStyle='#9a4b6e';context.font=cardSans(26,700);
  context.fillText((person===role?names.mine:names.theirs).toLocaleUpperCase('tr-TR'),W/2,y+76);
  context.fillStyle='#3a2230';context.font=cardFont(46,'italic');
  shown.forEach((line,i)=>context.fillText(line,W/2,y+136+i*62));
  y+=h+50;
 });
 cardFooter(c,day);
 return cardBlob(c);
}
// the day's songs, on a record
async function songCard(day,songs){
 const c=cardCanvas('vinyl',day+'song'),{context,W}=c,names=cardNames();
 cardKicker(c,'GÜNÜN ŞARKISI',150);
 const cx=W/2,cy=520,r=270;
 cardShadow(context,()=>{context.fillStyle='#111';context.beginPath();context.arc(cx,cy,r,0,Math.PI*2);context.fill()});
 context.fillStyle='#141014';context.beginPath();context.arc(cx,cy,r,0,Math.PI*2);context.fill();
 context.strokeStyle='rgba(255,255,255,.07)';context.lineWidth=2;
 for(let k=r-14;k>110;k-=12){context.beginPath();context.arc(cx,cy,k,0,Math.PI*2);context.stroke()}
 const label=context.createRadialGradient(cx,cy,10,cx,cy,105);label.addColorStop(0,'#ffb3c7');label.addColorStop(1,'#d8285a');
 context.fillStyle=label;context.beginPath();context.arc(cx,cy,105,0,Math.PI*2);context.fill();
 context.fillStyle='#fff';context.font=cardSans(54);context.textAlign='center';context.textBaseline='middle';context.fillText('♪',cx,cy+4);
 let y=880;
 for(const [person,info] of songs){
  context.fillStyle='rgba(255,255,255,.12)';cardRound(context,140,y,800,130,30);context.fill();
  context.fillStyle='#ffd0de';context.font=cardSans(26,700);context.fillText((person===role?names.mine:names.theirs).toLocaleUpperCase('tr-TR')+' SEÇTİ',W/2,y+42);
  context.fillStyle='#ffffff';context.font=cardFont(40,'italic');context.fillText(info.service+' · '+info.url.replace(/^https:\/\/(www\.)?/,'').slice(0,34)+(info.url.length>44?'…':''),W/2,y+92);
  y+=150;
 }
 cardFooter(c,day);
 return cardBlob(c);
}
// the quiz score
async function quizCard(steps){
 const c=cardCanvas('night',today+'quiz'),{context,W}=c;
 const total=steps.filter(step=>step.guess===undefined),same=total.filter(step=>step.same).length;
 cardKicker(c,'BUGÜNÜN QUİZİ',150);
 context.fillStyle='#fff';context.font=cardFont(68);context.fillText(same===total.length?'Tam uyum! 💞':same?'Kalplerimiz yakın ♡':'Farklı ama tatlı ♡',W/2,240);
 context.font=cardSans(150,800);context.fillText(same+' / '+total.length,W/2,400);
 context.font=cardSans(30,600);context.fillStyle='rgba(255,255,255,.8)';context.fillText('aynı cevap',W/2,490);
 let y=560;
 for(const step of steps){
  context.fillStyle='rgba(255,250,243,.95)';cardRound(context,90,y,900,124,26);context.fill();
  context.textAlign='left';context.fillStyle='#3a2230';context.font=cardSans(28,700);
  const q=wrapCanvasText(context,step.question,700)[0];context.fillText(q.length<step.question.length?q+'…':q,130,y+44);
  context.font=cardFont(30,'italic');context.fillStyle='#6e4a5c';
  const a=(step.mine+' · '+step.theirs);context.fillText(a.length>52?a.slice(0,51)+'…':a,130,y+92);
  context.textAlign='right';context.font=cardSans(48);context.fillText(step.same?'💞':'💔',955,y+66);
  context.textAlign='center';y+=140;
 }
 cardFooter(c,today);
 return cardBlob(c);
}
async function offerCard(make,name,title,status,alt){
 try{offerImage(await make(),name,title,alt)}
 catch{if(status)status.textContent='Kart hazırlanamadı. Tekrar dene.'}
}
const downloadNote=(result,done)=>""")

# photos and drawings: the card first, the original one tap away
rep(" try{\n  if(item?.kind==='photo'&&item.blob){offerImage(item.blob,'ikimize-ait-'+day+(/png/.test(item.blob.type)?'.png':'.jpg'),'Fotoğrafı kaydet');return}\n  const blob=await (await fetch($('largePhoto').src)).blob();\n  offerImage(blob,'ikimize-ait-cizim-'+day+'.png','Çizimi kaydet');\n }",
    " try{\n"
    "  if(item?.kind==='photo'&&item.blob){\n"
    "   const original=item.blob,oname='ikimize-ait-'+day+(/png/.test(original.type)?'.png':'.jpg');\n"
    "   offerImage(await photoCard(item),'ikimize-ait-kart-'+day+'.jpg','Fotoğraf kartı',{label:'Sadece fotoğrafı kaydet',back:'Kartı kaydet',make:async()=>({blob:original,name:oname})});return}\n"
    "  const blob=await (await fetch($('largePhoto').src)).blob();\n"
    "  offerImage(await sketchCard(item||{id:activePhotoId,day,person:role},$('largePhoto').src),'ikimize-ait-cizim-kart-'+day+'.jpg','Çizim kartı',{label:'Sadece çizimi kaydet',back:'Kartı kaydet',make:async()=>({blob,name:'ikimize-ait-cizim-'+day+'.png'})});\n"
    " }")
rep('<button type="button" class="quiz-back photo-save" id="savePhoto">Telefona kaydet ⤓</button>',
    '<button type="button" class="quiz-back photo-save" id="savePhoto">Kart olarak kaydet ⤓</button>')

# Yanıtlar: a card for the answers, the notes and the songs
rep(" $('responseSharingCard').hidden=!$('responseSharing').children.length;",
    r""" $('responseSharingCard').hidden=!$('responseSharing').children.length;
 {
  let button=$('saveAnswerCard');
  if(!button){button=element('button','Kartı kaydet ⤓','quiz-back card-save');button.type='button';button.id='saveAnswerCard';$('responseCards').after(button)}
  button.hidden=!mine?.answer;
  button.onclick=()=>offerCard(()=>answerCard(day,mine?.answer,other?.answer||''),'gunun-sorusu-'+day+'.jpg','Soru kartı',$('responseAnswerStatus'));
  for(const section of $('responseSharing').querySelectorAll('.response-topic')){
   const type=section.id.replace('responseTopic-','');
   if(type==='note'){
    const notes=[[role,mine?.note],[otherRole(),other?.note]].filter(([,text])=>text);
    if(!notes.length)continue;
    const save=element('button','Kartı kaydet ⤓','quiz-back card-save');save.type='button';
    save.onclick=()=>offerCard(()=>noteCard(day,notes),'gunun-notu-'+day+'.jpg','Not kartı',null);
    section.append(save);
   }else if(type==='song'){
    const songs=[[role,songInfo(mine?.song||'')],[otherRole(),songInfo(other?.song||'')]].filter(([,info])=>info);
    if(!songs.length)continue;
    const save=element('button','Kartı kaydet ⤓','quiz-back card-save');save.type='button';
    save.onclick=()=>offerCard(()=>songCard(day,songs),'gunun-sarkisi-'+day+'.jpg','Şarkı kartı',null);
    section.append(save);
   }
  }
 }""")

# the quiz score, as a card
rep('<button class="quiz-back" id="qrLater" type="button">Sonra bakarım</button>',
    '<button class="quiz-back" id="qrLater" type="button">Sonra bakarım</button><button class="quiz-back" id="qrSave" type="button" hidden>Sonucu kaydet ⤓</button>')
rep("  quizShow.done=true;\n", "  quizShow.done=true;\n  $('qrSave').hidden=false;$('qrLater').hidden=true;\n")
rep("$('qrLater').onclick=()=>$('quizResult').close();",
    "$('qrLater').onclick=()=>$('quizResult').close();\n"
    "$('qrSave').onclick=()=>{const steps=quizShow?.steps;if(steps)offerCard(()=>quizCard(steps),'quiz-'+today+'.jpg','Quiz kartı',$('qrVerdict'))};")
rep(" quizShow={steps:quizSteps(pair),index:-1,pair};", " quizShow={steps:quizSteps(pair),index:-1,pair};\n $('qrSave').hidden=true;$('qrLater').hidden=false;")

css = (
    '.card-save{display:block;width:100%;margin:10px 0 0;min-height:42px}.card-save[hidden]{display:none}'
    '.save-alt{display:block;margin:2px auto 0;padding:8px;background:none;border:0;color:var(--wine);font:600 14px system-ui,sans-serif;text-decoration:underline;cursor:pointer}.save-alt[hidden]{display:none}'
    ':root[data-theme=dark] .save-alt{color:#f6c6dc}'
)
i = s.rindex('</style>')
s = s[:i] + css + s[i:]

open(dst, 'w', encoding='utf-8').write(s)
print('ok')
