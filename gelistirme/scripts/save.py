"""Round 20: keeping things on the phone. Every picture the journal makes (cards, drawings, album photos and
now a whole time capsule — letter and photo as one image) opens in a preview first; from there it goes to
the phone's share sheet ("Resmi Kaydet" puts it in Photos), or is downloaded as a file.
usage: save.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ------------------------------------------------------------------ markup
rep('<dialog class="quiz-dialog photo-viewer" id="photoViewer"', (
    '<dialog class="quiz-dialog save-dialog" id="saveDialog" aria-labelledby="saveTitle">'
    '<header><h3 id="saveTitle">Kaydetmeye hazır</h3><button type="button" class="quiz-back" id="saveClose" aria-label="Kapat">✕</button></header>'
    '<img id="savePreview" alt="Kaydedilecek görselin önizlemesi">'
    '<p class="creative-small save-hint" id="saveHint"></p>'
    '<div class="save-actions"><button type="button" class="action" id="saveShare">Fotoğraflara kaydet ⤓</button>'
    '<button type="button" class="quiz-back" id="saveDownload">Dosya olarak indir</button></div>'
    '<p class="creative-small" id="saveStatus" role="status"></p></dialog>\n'
    '<dialog class="quiz-dialog photo-viewer" id="photoViewer"'))
rep('<img id="largePhoto" alt="Albüm fotoğrafı">',
    '<img id="largePhoto" alt="Albüm fotoğrafı"><button type="button" class="quiz-back photo-save" id="savePhoto">Telefona kaydet ⤓</button>')
rep('<p class="capsule-status" id="capsuleDialogStatus" role="status">',
    '<button type="button" class="quiz-back capsule-save" id="capsuleSave" hidden>Görsel olarak kaydet ⤓</button>'
    '<p class="capsule-status" id="capsuleDialogStatus" role="status">')

# ------------------------------------------------------------------ every picture goes through the preview
rep(" const url=URL.createObjectURL(blob);\n const anchor=element('a');\n anchor.href=url;\n anchor.download=name;",
    " if(/^image\\//.test(blob.type||''))return offerImage(blob,name);\n"
    " const url=URL.createObjectURL(blob);\n const anchor=element('a');\n anchor.href=url;\n anchor.download=name;")

rep("const downloadNote=(result,done)=>", r"""// ---- the save preview: see it first, then to Photos (share sheet) or as a file
let saveFile=null,saveUrl='';
function offerImage(blob,name,title){
 if(saveUrl)URL.revokeObjectURL(saveUrl);
 saveUrl=URL.createObjectURL(blob);
 saveFile=new File([blob],name,{type:blob.type||'image/png'});
 const canShare=(()=>{try{return !!navigator.canShare?.({files:[saveFile]})}catch{return false}})();
 $('saveTitle').textContent=title||'Kaydetmeye hazır';
 $('savePreview').src=saveUrl;
 $('saveShare').hidden=!canShare;
 $('saveDownload').className=canShare?'quiz-back':'action';
 $('saveHint').textContent=canShare?'“Fotoğraflara kaydet”e dokun, açılan menüden “Resmi Kaydet”i seç. Görsele basılı tutarak da kaydedebilirsin.'
  :'“Dosya olarak indir”e dokun ya da görsele basılı tutup kaydet.';
 $('saveStatus').textContent='';
 if(!$('saveDialog').open)$('saveDialog').showModal();
 const g=motion();
 if(g)g.fromTo('#savePreview',{opacity:0,scale:.94},{opacity:1,scale:1,duration:.45,ease:'power3.out',clearProps:'opacity,transform'});
 (canShare?$('saveShare'):$('saveDownload')).focus({preventScroll:true});
 return 'saved';
}
$('saveShare').onclick=async()=>{
 if(!saveFile)return;
 try{await navigator.share({files:[saveFile]});$('saveStatus').textContent='Tamam ♡'}
 catch(e){if(e?.name!=='AbortError')$('saveStatus').textContent='Paylaşım açılamadı; “Dosya olarak indir”i dene.'}
};
$('saveDownload').onclick=()=>{
 if(!saveFile)return;
 const anchor=element('a');anchor.href=saveUrl;anchor.download=saveFile.name;anchor.click();
 $('saveStatus').textContent='İndirildi ♡';
};
$('saveClose').onclick=()=>$('saveDialog').close();
$('saveDialog').addEventListener('click',event=>{if(event.target===$('saveDialog'))$('saveDialog').close()});
// ---- an album photo or drawing, as it is
$('savePhoto').onclick=async()=>{
 const item=media.get(activePhotoId),day=item?.day||today;
 try{
  if(item?.kind==='photo'&&item.blob){offerImage(item.blob,'ikimize-ait-'+day+(/png/.test(item.blob.type)?'.png':'.jpg'),'Fotoğrafı kaydet');return}
  const blob=await (await fetch($('largePhoto').src)).blob();
  offerImage(blob,'ikimize-ait-cizim-'+day+'.png','Çizimi kaydet');
 }catch{$('photoViewerStatus').textContent='Görsel hazırlanamadı. Tekrar dene.'}
};
// ---- a time capsule, letter and photo, as one picture
function letterLines(context,note,width){
 return String(note||'').split(/\n/).flatMap(part=>part.trim()?wrapCanvasText(context,part,width):['']);
}
async function capsuleImage(item){
 const W=1080,pad=70,inner=W-2*pad-2*64,mine=item.person===role;
 const canvas=element('canvas'),context=canvas.getContext('2d');
 context.font='italic 44px Georgia, "Times New Roman", serif';
 const lines=letterLines(context,item.note,inner);
 let picture=null;
 if(item.blob)try{picture=await createImageBitmap(item.blob)}catch{}
 const ph=picture?Math.min(1100,Math.round(inner*picture.height/picture.width)):0;
 const textH=lines.length*64,paperTop=330,paperH=96+textH+(picture?(lines.length?44:0)+ph:0)+70;
 canvas.width=W;canvas.height=paperTop+paperH+170;
 // the night sky behind
 const sky=context.createLinearGradient(0,0,W,canvas.height);
 sky.addColorStop(0,'#3b1f4a');sky.addColorStop(.55,'#653962');sky.addColorStop(1,'#a4507a');
 context.fillStyle=sky;context.fillRect(0,0,W,canvas.height);
 const glow=context.createRadialGradient(W/2,170,10,W/2,170,520);
 glow.addColorStop(0,'rgba(255,214,236,.45)');glow.addColorStop(1,'rgba(255,214,236,0)');
 context.fillStyle=glow;context.fillRect(0,0,W,canvas.height);
 // a few stars and hearts
 let seed=[...String(item.id)].reduce((a,c)=>a*31+c.charCodeAt(0)>>>0,7);
 const rand=()=>((seed=seed*1103515245+12345>>>0)%1000)/1000;
 context.textAlign='center';context.textBaseline='middle';
 for(let i=0;i<26;i++){
  context.globalAlpha=.25+rand()*.5;context.fillStyle=i%3?'#ffffff':'#ffd36e';
  context.font=(14+rand()*18)+'px system-ui, sans-serif';
  const y=rand()*canvas.height;if(y>paperTop-30&&y<paperTop+paperH+20&&rand()<.85)continue;
  context.fillText(i%4?'✦':'♥',rand()*W,y);
 }
 context.globalAlpha=1;
 // heading
 context.fillStyle='rgba(255,255,255,.82)';context.font='700 28px system-ui, sans-serif';
 context.fillText('Z A M A N   K A P S Ü L Ü',W/2,110);
 context.fillStyle='#ffffff';context.font='64px Georgia, "Times New Roman", serif';
 context.fillText(mine?'Sevgilime yazdığım zarf':'Sevgilinden sana ♡',W/2,185);
 context.fillStyle='rgba(255,255,255,.8)';context.font='30px system-ui, sans-serif';
 context.fillText(displayDay(item.day)+' yazıldı · '+displayDay(item.release)+' açıldı',W/2,250);
 // the letter
 const round=(x,y,w,h,r)=>{context.beginPath();context.moveTo(x+r,y);context.arcTo(x+w,y,x+w,y+h,r);context.arcTo(x+w,y+h,x,y+h,r);context.arcTo(x,y+h,x,y,r);context.arcTo(x,y,x+w,y,r);context.closePath()};
 context.save();context.shadowColor='rgba(0,0,0,.28)';context.shadowBlur=40;context.shadowOffsetY=16;
 round(pad,paperTop,W-2*pad,paperH,36);context.fillStyle='#fffaf3';context.fill();context.restore();
 context.strokeStyle='rgba(217,185,200,.55)';context.lineWidth=2;
 for(let i=0;i<lines.length;i++){const y=paperTop+96+44+i*64+16;context.beginPath();context.moveTo(pad+48,y);context.lineTo(W-pad-48,y);context.stroke()}
 // the wax seal, broken open
 context.fillStyle='#c8324d';context.beginPath();context.arc(W/2,paperTop,46,0,Math.PI*2);context.fill();
 context.fillStyle='#ffe3ea';context.font='40px system-ui, sans-serif';context.fillText('♥',W/2,paperTop+2);
 context.textAlign='left';context.textBaseline='alphabetic';
 context.fillStyle='#3a2230';context.font='italic 44px Georgia, "Times New Roman", serif';
 let y=paperTop+96+44;
 for(const line of lines){context.fillText(line,pad+64,y);y+=64}
 if(picture){
  const top=paperTop+96+textH+(lines.length?44:0)-(lines.length?0:20);
  context.save();round(pad+64,top,inner,ph,24);context.clip();
  const scale=Math.max(inner/picture.width,ph/picture.height),dw=picture.width*scale,dh=picture.height*scale;
  context.drawImage(picture,pad+64+(inner-dw)/2,top+(ph-dh)/2,dw,dh);context.restore();
  picture.close?.();
 }
 context.textAlign='center';context.fillStyle='rgba(255,255,255,.78)';context.font='600 30px system-ui, sans-serif';
 context.fillText('İkimize Ait ♡',W/2,canvas.height-70);
 return await new Promise((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(Error('Görsel oluşturulamadı.')),'image/jpeg',.92));
}
async function saveCapsule(item,status){
 try{offerImage(await capsuleImage(item),'zaman-kapsulu-'+item.release+'.jpg','Zarfı kaydet')}
 catch{if(status)status.textContent='Görsel hazırlanamadı. Tekrar dene.'}
}
$('capsuleSave').onclick=()=>{
 const id=capsuleShown?.item?.id;
 const item=recordsOf('capsule').find(each=>each.id===id)||capsuleShown?.item;
 if(item)saveCapsule(item,$('capsuleDialogStatus'));
};
const downloadNote=(result,done)=>""")

# the capsule window: the save button appears once the letter is open
rep(" capsuleShown={item,mode:'read'};\n letterFloat?.kill();letterFloat=null;",
    " capsuleShown={item,mode:'read'};\n $('capsuleSave').hidden=false;\n letterFloat?.kill();letterFloat=null;")
rep(" letterFloat?.kill();letterFloat=null;\n $('capsuleLetter').hidden=true;",
    " letterFloat?.kill();letterFloat=null;\n $('capsuleSave').hidden=true;\n $('capsuleLetter').hidden=true;")
# … and in "Geçmiş zarflar" every letter has its own
rep("  return card;\n });\n $('capsuleArchiveList').replaceChildren(...cards);",
    "  const save=element('button','Görsel olarak kaydet ⤓','quiz-back archive-save');save.type='button';\n"
    "  save.onclick=()=>{const fresh=recordsOf('capsule').find(each=>each.id===item.id)||item;saveCapsule(fresh,null)};\n"
    "  card.append(save);\n"
    "  return card;\n });\n $('capsuleArchiveList').replaceChildren(...cards);")
# the buttons used to say PNG; what matters is that it lands on the phone
rep('id="weeklyDownload">Kartı PNG indir', 'id="weeklyDownload">Kartı kaydet ⤓')
rep('id="downloadMonth" type="button">Ay kartını PNG indir', 'id="downloadMonth" type="button">Ay kartını kaydet ⤓')

# ------------------------------------------------------------------ style
css = (
    '.save-dialog{width:min(440px,calc(100vw - 24px));max-height:calc(100dvh - 24px);overflow:auto}'
    '.save-dialog header{display:flex;align-items:center;justify-content:space-between;gap:10px}'
    '#savePreview{display:block;width:100%;max-height:58dvh;object-fit:contain;border-radius:14px;background:#0000000d;margin:6px 0 10px;-webkit-touch-callout:default;user-select:auto}'
    '.save-hint{margin:0 0 12px}.save-actions{display:grid;gap:8px}.save-actions button{min-height:46px}.save-actions [hidden]{display:none}'
    '.photo-save{display:block;width:100%;margin:10px 0 4px;min-height:44px}'
    '.capsule-save{display:block;width:100%;margin:0 0 12px;min-height:44px;border-color:#ffffff66;color:#fff;background:#ffffff14}.capsule-save[hidden]{display:none}'
    '.archive-save{display:block;width:100%;margin-top:10px;min-height:42px}'
)
i = s.rindex('</style>')
s = s[:i] + css + s[i:]

open(dst, 'w', encoding='utf-8').write(s)
print('ok')
