"""Round 18: notifications you can hear. A soft two-note chime when something new arrives while
the journal is open (switchable in Profil), and phone notifications that sound even when they
replace an earlier one of the same kind.
usage: sound.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


rep('<div class="account-row"><div><strong>Bildirimler</strong><p class="creative-small" id="pushInfo"></p></div><button type="button" class="quiz-back" id="pushToggle">Bildirimleri aç</button></div>',
    '<div class="account-row"><div><strong>Bildirimler</strong><p class="creative-small" id="pushInfo"></p></div><button type="button" class="quiz-back" id="pushToggle">Bildirimleri aç</button></div>\n'
    '  <div class="account-row"><div><strong>Bildirim sesi</strong><p class="creative-small" id="soundInfo"></p></div><button type="button" class="quiz-back" id="soundToggle" aria-pressed="true"></button></div>')
rep("  if(Number.isInteger(data.unread)){unread=data.unread;renderBell()}",
    "  if(Number.isInteger(data.unread)){if(data.unread>unread&&ready)chime();unread=data.unread;renderBell()}")
rep("if(event.data?.fresh&&ready&&cloudStatus?.member){", "if(event.data?.fresh&&ready&&cloudStatus?.member){chime();")
rep("// the bell: every notice the server sent this person, and the page each one belongs to", r"""// ---- a soft chime for news while the journal is open (made here, no sound file to download)
const soundKey='ikimize-ait-ses';
const soundOn=()=>{try{return localStorage.getItem(soundKey)!=='kapali'}catch{return true}};
let audio=null,lastChime=0;
function unlockAudio(){
 if(audio||!soundOn())return;
 try{audio=new (window.AudioContext||window.webkitAudioContext)();audio.resume?.()}catch{audio=null}
}
addEventListener('pointerdown',unlockAudio,{passive:true});
addEventListener('keydown',unlockAudio);
function chime(force){
 if(!force&&(!soundOn()||document.visibilityState!=='visible'||Date.now()-lastChime<1500))return;
 lastChime=Date.now();
 unlockAudio();
 if(!audio)return;
 try{
  if(audio.state==='suspended')audio.resume();
  const start=audio.currentTime+.02;
  for(const [freq,at] of [[880,0],[1318.5,.13]]){
   const tone=audio.createOscillator(),gain=audio.createGain();
   tone.type='sine';tone.frequency.value=freq;
   gain.gain.setValueAtTime(0,start+at);
   gain.gain.linearRampToValueAtTime(.16,start+at+.02);
   gain.gain.exponentialRampToValueAtTime(.0001,start+at+.55);
   tone.connect(gain).connect(audio.destination);
   tone.start(start+at);tone.stop(start+at+.6);
  }
 }catch{}
}
function renderSound(){
 const on=soundOn();
 $('soundToggle').textContent=on?'Sesi kapat':'Sesi aç';
 $('soundToggle').setAttribute('aria-pressed',String(on));
 $('soundInfo').textContent=on?'Uygulama açıkken yeni bir şey gelince kısa bir çan çalar. Telefon bildirimlerinin sesi telefonunun ayarlarından gelir.':'Uygulama içi ses kapalı.';
}
$('soundToggle').onclick=()=>{
 const on=!soundOn();
 try{localStorage.setItem(soundKey,on?'acik':'kapali')}catch{}
 renderSound();
 if(on)chime(true);
};
renderSound();
// the bell: every notice the server sent this person, and the page each one belongs to""")

# ------------------------------------------------------------------ Birlikte: opened envelopes move to "Geçmiş zarflar"
rep("""<p class="creative-small" id="capsuleStatus" role="status"></p><div id="capsuleList" class="extra-list"></div>""",
    """<p class="creative-small" id="capsuleStatus" role="status"></p><div id="capsuleList" class="extra-list"></div>
   <button type="button" class="capsule-history" id="capsuleHistory" aria-haspopup="dialog" hidden></button>
   <dialog class="star-dialog archive-dialog" id="capsuleArchive" aria-labelledby="archiveTitle"><div class="star-dialog-head"><div><div class="kicker">✉ Zaman kapsülleri</div><h3 id="archiveTitle">Geçmiş zarflar</h3><p class="star-dialog-day">Açılmış bütün zarflarınız, en yenisi üstte.</p></div><button type="button" class="memory-close" id="archiveClose" aria-label="Kapat">×</button></div><div id="capsuleArchiveList" class="archive-list"></div></dialog>""")
rep(" const capsules=recordsOf('capsule').sort((a,b)=>priority(a)-priority(b)||a.release.localeCompare(b.release));",
    " const allCapsules=recordsOf('capsule');\n const capsules=allCapsules.filter(item=>!item.opened).sort((a,b)=>priority(a)-priority(b)||a.release.localeCompare(b.release));\n renderCapsuleHistory(allCapsules.filter(item=>item.opened));")
rep("$('capsuleAlert').onclick=()=>openCapsuleWindow();", r"""$('capsuleAlert').onclick=()=>openCapsuleWindow();
const archiveUrls=[];
function renderCapsuleHistory(list){
 $('capsuleHistory').hidden=!list.length;
 $('capsuleHistory').innerHTML='';
 $('capsuleHistory').append(element('span','🗂','capsule-history-icon'),element('span','Geçmiş zarflar'),element('b',String(list.length)));
 for(const url of archiveUrls.splice(0))URL.revokeObjectURL(url);
 const cards=list.sort((a,b)=>b.release.localeCompare(a.release)||b.day.localeCompare(a.day)).map(item=>{
  const mine=item.person===role,card=element('article','','archive-letter'+(mine?' mine':''));
  card.append(element('p',(mine?'Senin zarfın · partnerin açtı':'Partnerinden')+' · '+displayDay(item.release),'archive-meta'),
   element('p',displayDay(item.day)+' tarihinde yazıldı','archive-written'));
  if(item.note)card.append(element('p',item.note,'archive-note'));
  if(item.blob){const img=element('img');img.alt='Zarftaki fotoğraf';img.loading='lazy';img.src=URL.createObjectURL(item.blob);archiveUrls.push(img.src);card.append(img)}
  return card;
 });
 $('capsuleArchiveList').replaceChildren(...cards);
}
$('capsuleHistory').onclick=()=>{
 $('capsuleArchive').showModal();
 const g=motion();
 if(g)g.fromTo('#capsuleArchiveList > *',{opacity:0,y:16},{opacity:1,y:0,duration:.45,stagger:.07,ease:'power3.out',clearProps:'opacity,transform'});
 $('archiveClose').focus({preventScroll:true});
};
$('archiveClose').onclick=()=>$('capsuleArchive').close();
$('capsuleArchive').addEventListener('click',event=>{if(event.target===$('capsuleArchive'))$('capsuleArchive').close()});""")
rep("$('capsuleLater').onclick=()=>{\n const shown=capsuleShown;\n $('capsuleDialog').close();\n if(shown&&shown.mode!=='ready')goTo('capsule');\n};",
    "$('capsuleLater').onclick=()=>{\n const shown=capsuleShown;\n $('capsuleDialog').close();\n if(shown&&shown.mode!=='ready')goTo('capsule');\n if(shown?.mode==='read')setTimeout(()=>$('capsuleHistory').click(),450);\n};")
rep("'Henüz partnerinden bir zarf yok.'", "'Şu an bekleyen bir zarf yok.'")
rep('</style>', (
    '.capsule-history{display:flex;align-items:center;gap:10px;width:100%;margin-top:16px;padding:12px 16px;min-height:48px;border:1px solid var(--line);border-radius:16px;background:var(--white);color:var(--ink);font:650 15px system-ui,sans-serif;cursor:pointer}'
    '.capsule-history[hidden]{display:none}.capsule-history b{margin-left:auto;min-width:26px;height:26px;padding:0 8px;border-radius:13px;background:#f6e4ee;color:var(--wine);font:700 13px/26px system-ui,sans-serif}'
    '.capsule-history-icon{font-size:19px}.archive-list{display:flex;flex-direction:column;gap:12px;margin-top:12px}'
    '.archive-letter{padding:14px 16px;border-radius:14px;background:#fffaf3;color:#3a2230;box-shadow:0 6px 18px #5a254b14;background-image:repeating-linear-gradient(transparent 0 25px,#f0dfe6 25px 26px)}'
    '.archive-letter.mine{background-color:#f7f4ff}.archive-meta{margin:0;font:700 12.5px system-ui,sans-serif;color:#9a3a6a}.archive-written{margin:0 0 6px;color:#7a6070;font-size:12px}'
    '.archive-note{margin:0;font:italic 17px/26px var(--serif);white-space:pre-wrap;overflow-wrap:anywhere}.archive-letter img{display:block;width:100%;max-height:260px;object-fit:cover;margin-top:10px;border-radius:10px}'
    ':root[data-theme=dark] .capsule-history b{background:#3a2433;color:#f2a7c6}'
    '</style>'))

open(dst, 'w', encoding='utf-8').write(s)
print('sound ok', len(s))
