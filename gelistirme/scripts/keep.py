"""Round 24: songs look like songs (cover, title, artist — never a bare link), and saving is one tap.
Song details come from YouTube's and Spotify's public oEmbed (the artist of a Spotify track from the iTunes
search), are kept on the phone, and fill the song links, the song step and the song card. A save button
hands the finished picture straight to the phone's share sheet ("Resmi Kaydet"); the preview opens only
when the phone cannot do that directly.
usage: keep.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


def cut_function(head):
    """Remove a whole top-level function that starts with `head` (up to the closing brace at column 0)."""
    global s
    i = s.index(head)
    j = s.index('\n}\n', i) + 3
    s = s[:i] + s[j:]


# ------------------------------------------------------------------ song details
rep("function songLink(value,label){\n const info=songInfo(value);\n if(!info)return null;\n const link=element('a','♪ '+(label||info.service+'’da aç')+' ↗','song-link');\n link.href=info.url;\n link.target='_blank';\n link.rel='noopener noreferrer';\n return link;\n}",
    r"""// ---- what a song link is: the title, the artist and the cover (asked once, then kept on the phone)
const songMetaKey='ikimize-ait-sarki';
const songMetaMemo=new Map();
function songMetaStore(){try{return JSON.parse(localStorage.getItem(songMetaKey)||'{}')}catch{return {}}}
function songMeta(info){
 if(!info||location.protocol==='file:')return Promise.resolve(null);
 if(songMetaMemo.has(info.url))return songMetaMemo.get(info.url);
 const kept=songMetaStore()[info.url];
 if(kept){const done=Promise.resolve(kept);songMetaMemo.set(info.url,done);return done}
 const clean=t=>String(t||'').replace(/\s*[\(\[][^\)\]]*(official|video|audio|lyric|klip|visualizer|hd|4k|remaster)[^\)\]]*[\)\]]/gi,'').replace(/\s{2,}/g,' ').trim();
 const job=(async()=>{
  let meta=null;
  if(info.service==='YouTube'){
   const r=await fetch('https://www.youtube.com/oembed?format=json&url='+encodeURIComponent(info.url));
   if(!r.ok)throw Error('yt');
   const d=await r.json(),title=clean(d.title);
   const parts=title.split(/\s+[-–—]\s+/);
   meta=parts.length>1?{artist:parts[0],title:parts.slice(1).join(' – ')}:{title,artist:String(d.author_name||'').replace(/VEVO$|\s*-\s*Topic$/,'').trim()};
   meta.cover=String(d.thumbnail_url||'').replace('/hqdefault.jpg','/mqdefault.jpg');
  }else{
   const r=await fetch('https://open.spotify.com/oembed?url='+encodeURIComponent(info.url));
   if(!r.ok)throw Error('sp');
   const d=await r.json();
   meta={title:clean(d.title),artist:'',cover:d.thumbnail_url||''};
   if(/\/track\//.test(info.url)&&meta.title)try{
    const it=await (await fetch('https://itunes.apple.com/search?entity=song&limit=10&country=TR&term='+encodeURIComponent(meta.title))).json();
    const same=(it.results||[]).find(x=>String(x.trackName||'').toLocaleLowerCase('tr')===meta.title.toLocaleLowerCase('tr'));
    if(same)meta.artist=same.artistName||'';
   }catch{}
  }
  meta.title=String(meta.title||'').slice(0,90);meta.artist=String(meta.artist||'').slice(0,60);
  if(!/^https:\/\//.test(meta.cover))meta.cover='';
  const all=songMetaStore();all[info.url]=meta;
  const keys=Object.keys(all);if(keys.length>60)delete all[keys[0]];
  try{localStorage.setItem(songMetaKey,JSON.stringify(all))}catch{}
  return meta;
 })().catch(()=>{songMetaMemo.delete(info.url);return null});
 songMetaMemo.set(info.url,job);
 return job;
}
function songLink(value,label){
 const info=songInfo(value);
 if(!info)return null;
 const link=element('a','','song-link song-rich');
 link.href=info.url;link.target='_blank';link.rel='noopener noreferrer';
 const cover=element('img','','song-cover');cover.alt='';cover.hidden=true;cover.referrerPolicy='no-referrer';
 const words=element('span','','song-words'),title=element('b','♪ '+(label||info.service+'’da aç'),'song-title'),artist=element('small','','song-artist');
 words.append(title,artist);link.append(cover,words,element('span',info.service==='Spotify'?'Spotify':'YouTube','song-service'));
 songMeta(info).then(meta=>{
  if(!meta?.title)return;
  title.textContent=meta.title;artist.textContent=meta.artist||'';
  if(meta.cover){cover.src=meta.cover;cover.hidden=false}
 });
 return link;
}""")

# ------------------------------------------------------------------ the song card: cover, title, artist
cut_function("async function songCard(day,songs){")
rep("async function quizCard(steps){", r"""async function coverImage(url){
 if(!url)return null;
 try{const img=new Image();img.crossOrigin='anonymous';img.referrerPolicy='no-referrer';img.src=url;await img.decode();return img}catch{return null}
}
function drawCover(context,img,x,y,size,radius){
 context.save();cardRound(context,x,y,size,size,radius);context.clip();
 if(img){const scale=Math.max(size/img.width,size/img.height);context.drawImage(img,x+(size-img.width*scale)/2,y+(size-img.height*scale)/2,img.width*scale,img.height*scale)}
 else{const g=context.createLinearGradient(x,y,x+size,y+size);g.addColorStop(0,'#ff8fb8');g.addColorStop(1,'#7a2d55');context.fillStyle=g;context.fillRect(x,y,size,size);
  context.fillStyle='#fff';context.font=cardSans(size*.36);context.textAlign='center';context.textBaseline='middle';context.fillText('♪',x+size/2,y+size/2)}
 context.restore();
}
function drawRecord(context,cx,cy,r){
 context.fillStyle='#141014';context.beginPath();context.arc(cx,cy,r,0,Math.PI*2);context.fill();
 context.strokeStyle='rgba(255,255,255,.07)';context.lineWidth=2;
 for(let k=r-12;k>r*.42;k-=11){context.beginPath();context.arc(cx,cy,k,0,Math.PI*2);context.stroke()}
 context.fillStyle='#d8285a';context.beginPath();context.arc(cx,cy,r*.3,0,Math.PI*2);context.fill();
 context.fillStyle='#141014';context.beginPath();context.arc(cx,cy,r*.05,0,Math.PI*2);context.fill();
}
async function songCard(day,songs){
 const c=cardCanvas('vinyl',day+'song'),{context,W}=c,names=cardNames();
 const list=await Promise.all(songs.map(async([person,info])=>{const meta=await songMeta(info)||{};return {person,info,meta,img:await coverImage(meta.cover)}}));
 const who=person=>person===role?names.mine:names.theirs;
 const fitLine=(text,font,width)=>{context.font=font;let t=String(text||'');while(t&&context.measureText(t).width>width)t=t.slice(0,-2);return t===String(text||'')?t:t.trim()+'…'};
 cardKicker(c,list.length>1?'GÜNÜN ŞARKILARI':'GÜNÜN ŞARKISI',140);
 context.textAlign='center';context.textBaseline='alphabetic';
 if(list.length===1){
  const [{person,info,meta,img}]=list;
  drawRecord(context,W/2+170,560,300);
  cardShadow(context,()=>{context.fillStyle='#000';cardRound(context,W/2-330,260,600,600,26);context.fill()});
  drawCover(context,img,W/2-330,260,600,26);
  context.fillStyle='#ffffff';context.fillText(fitLine(meta.title||info.service+' şarkısı',cardFont(64),900),W/2,980);
  context.fillStyle='rgba(255,255,255,.78)';context.fillText(fitLine(meta.artist||info.service,cardSans(38,500),860),W/2,1040);
  context.fillStyle='#ffd0de';context.font=cardSans(26,700);context.fillText((who(person)+' seçti · '+info.service).toLocaleUpperCase('tr-TR'),W/2,1120);
 }else{
  let y=230;
  for(const {person,info,meta,img} of list){
   context.fillStyle='rgba(255,255,255,.10)';cardRound(context,80,y,920,420,34);context.fill();
   drawRecord(context,80+60+300,y+210,165);
   cardShadow(context,()=>{context.fillStyle='#000';cardRound(context,120,y+50,320,320,20);context.fill()});
   drawCover(context,img,120,y+50,320,20);
   context.textAlign='left';
   context.fillStyle='#ffd0de';context.font=cardSans(24,700);context.fillText((who(person)+' seçti').toLocaleUpperCase('tr-TR'),540,y+130);
   context.fillStyle='#ffffff';context.fillText(fitLine(meta.title||info.service+' şarkısı',cardFont(46),420),540,y+200);
   context.fillStyle='rgba(255,255,255,.78)';context.fillText(fitLine(meta.artist||'',cardSans(32,500),420),540,y+250);
   context.fillStyle='rgba(255,255,255,.6)';context.font=cardSans(24,600);context.fillText(info.service,540,y+300);
   context.textAlign='center';y+=460;
  }
 }
 cardFooter(c,day);
 return cardBlob(c);
}
async function quizCard(steps){""")

# the song step and "Seni bekleyenler": the title instead of the service name
rep("  items.push(waitingItem('♪','Sevgilin bugünün şarkısını seçti',song.service,[reactControl(today,otherRole(),'song','Şarkı'),link]));",
    "  const songItem=waitingItem('♪','Sevgilin bugünün şarkısını seçti',song.service,[reactControl(today,otherRole(),'song','Şarkı'),link]);\n"
    "  songMeta(song).then(meta=>{const line=songItem.querySelector('p, small, .waiting-detail');if(meta?.title&&line)line.textContent=meta.title+(meta.artist?' · '+meta.artist:'')});\n"
    "  items.push(songItem);")

# a love note in the bell says who it is from (the notification's title says it on the phone)
rep("   words.append(item.body,element('small',ago(item.at)));", "   words.append(item.kind==='love'?'💌 Sevgilinden: '+item.body:item.body,element('small',ago(item.at)));")

# ------------------------------------------------------------------ one tap: straight to the share sheet
rep("async function offerCard(make,name,title,status,alt){\n try{offerImage(await make(),name,title,alt)}\n catch{if(status)status.textContent='Kart hazırlanamadı. Tekrar dene.'}\n}",
    r"""// a save button: make the picture, then hand it to the phone (share sheet → "Resmi Kaydet");
// on a computer it downloads; only if the phone cannot do it right away does the preview open
async function saveNow(make,name,title,status,alt){
 let blob;
 try{blob=await make()}catch{if(status)status.textContent='Görsel hazırlanamadı. Tekrar dene.';return 'failed'}
 const file=new File([blob],name,{type:blob.type||'image/jpeg'});
 const touch=matchMedia('(pointer: coarse)').matches;
 const shareable=typeof navigator.share==='function'&&(()=>{try{return !navigator.canShare||navigator.canShare({files:[file]})}catch{return false}})();
 if(touch&&shareable){
  try{await navigator.share({files:[file]});return 'saved'}
  catch(e){if(e?.name==='AbortError')return 'declined'}
  offerImage(blob,name,title,alt);return 'saved';
 }
 if(!touch){
  const url=URL.createObjectURL(blob),anchor=element('a');
  anchor.href=url;anchor.download=name;anchor.click();setTimeout(()=>URL.revokeObjectURL(url),10000);
  cheer('İndirildi ♡');return 'saved';
 }
 offerImage(blob,name,title,alt);return 'saved';
}
async function offerCard(make,name,title,status,alt){
 return saveNow(make,name,title,status,alt);
}""")
rep(" if(/^image\\//.test(blob.type||''))return offerImage(blob,name);", " if(/^image\\//.test(blob.type||''))return saveNow(async()=>blob,name,'',null);")
rep(" try{offerImage(await capsuleImage(item),'zaman-kapsulu-'+item.release+'.jpg','Zarfı kaydet')}\n catch{if(status)status.textContent='Görsel hazırlanamadı. Tekrar dene.'}",
    " await saveNow(()=>capsuleImage(item),'zaman-kapsulu-'+item.release+'.jpg','Zarfı kaydet',status);")
# photos and drawings: two plain buttons — the card, or the picture itself
rep('<button type="button" class="quiz-back photo-save" id="savePhoto">Kart olarak kaydet ⤓</button>',
    '<div class="photo-saves"><button type="button" class="action photo-save" id="savePhoto">Kart olarak kaydet ⤓</button>'
    '<button type="button" class="quiz-back photo-save" id="savePhotoOriginal">Fotoğrafı kaydet ⤓</button></div>')
rep("   offerImage(await photoCard(item),'ikimize-ait-kart-'+day+'.jpg','Fotoğraf kartı',{label:'Sadece fotoğrafı kaydet',back:'Kartı kaydet',make:async()=>({blob:original,name:oname})});return}",
    "   await saveNow(()=>photoCard(item),'ikimize-ait-kart-'+day+'.jpg','Fotoğraf kartı',$('photoViewerStatus'),{label:'Sadece fotoğrafı kaydet',back:'Kartı kaydet',make:async()=>({blob:original,name:oname})});return}")
rep("  offerImage(await sketchCard(item||{id:activePhotoId,day,person:role},$('largePhoto').src),'ikimize-ait-cizim-kart-'+day+'.jpg','Çizim kartı',{label:'Sadece çizimi kaydet',back:'Kartı kaydet',make:async()=>({blob,name:'ikimize-ait-cizim-'+day+'.png'})});",
    "  await saveNow(()=>sketchCard(item||{id:activePhotoId,day,person:role},$('largePhoto').src),'ikimize-ait-cizim-kart-'+day+'.jpg','Çizim kartı',$('photoViewerStatus'),{label:'Sadece çizimi kaydet',back:'Kartı kaydet',make:async()=>({blob,name:'ikimize-ait-cizim-'+day+'.png'})});")
rep("// ---- a time capsule, letter and photo, as one picture", r"""$('savePhotoOriginal').onclick=async()=>{
 const item=media.get(activePhotoId),day=item?.day||today;
 if(item?.kind==='photo'&&item.blob)return saveNow(async()=>item.blob,'ikimize-ait-'+day+(/png/.test(item.blob.type)?'.png':'.jpg'),'Fotoğrafı kaydet',$('photoViewerStatus'));
 saveNow(async()=>(await fetch($('largePhoto').src)).blob(),'ikimize-ait-cizim-'+day+'.png','Çizimi kaydet',$('photoViewerStatus'));
};
// ---- a time capsule, letter and photo, as one picture""")
rep(" $('photoEdit').hidden=!photo;\n $('photoViewer').showModal();", " $('photoEdit').hidden=!photo;\n $('savePhotoOriginal').textContent=photo?'Fotoğrafı kaydet ⤓':'Çizimi kaydet ⤓';\n $('photoViewer').showModal();")

css = (
    '.song-rich{display:flex;align-items:center;gap:10px;max-width:100%;padding:8px 12px 8px 8px;border-radius:16px;background:#fff4f8;border:1px solid #f3c6da;color:#4a2238;text-decoration:none}'
    '.song-cover{width:46px;height:46px;flex:none;border-radius:10px;object-fit:cover;box-shadow:0 4px 12px #0000002a}.song-cover[hidden]{display:none}'
    '.song-words{display:flex;flex-direction:column;min-width:0;flex:1}.song-title{font:650 14.5px/1.25 system-ui,sans-serif;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'
    '.song-artist{font:500 12.5px/1.3 system-ui,sans-serif;color:var(--sub);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.song-artist:empty{display:none}'
    '.song-service{flex:none;font:700 10.5px system-ui,sans-serif;letter-spacing:.04em;padding:3px 7px;border-radius:999px;background:#ffffffaa;color:#9a4b6e}'
    ':root[data-theme=dark] .song-rich{background:#2a1b26;border-color:#5a3a4c;color:#f6e6ee}:root[data-theme=dark] .song-service{background:#ffffff1a;color:#f6c6dc}'
    '.capsule-letter,.archive-letter{background-image:none!important}'
    '.capsule-letter p{background-image:repeating-linear-gradient(transparent 0 27px,#ecd3de 27px 28px)}'
    '.archive-note{background-image:repeating-linear-gradient(transparent 0 25px,#ecd3de 25px 26px)}'
    '.letter-crease{opacity:0}.capsule-letter.folded .letter-crease{opacity:1}'
    '.photo-saves{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:10px 0 4px}.photo-saves .photo-save{margin:0;width:100%;min-height:44px}'
)
i = s.rindex('</style>')
s = s[:i] + css + s[i:]

open(dst, 'w', encoding='utf-8').write(s)
print('ok')
