"""Round 21: every day is a surprise. From 3 December 2026 nothing the other one shared that day — mood,
answer, quiz, note, photo, drawing, song — shows until you have finished your own page for the day; then
it all opens at once. (The server keeps the words back; the pictures are held back here.)
Also: the save preview always offers the share sheet where the phone has one.
usage: surprise.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ------------------------------------------------------------------ the rule
rep("function jointDays(){", r"""// ---- the surprise: the other one's day opens once your own page is finished
const surpriseSince='2026-12-03';
const surpriseLocked=day=>!!day&&day>=surpriseSince&&!pageDone(day,role);
const surpriseHidden=item=>!!item&&item.person!==role&&surpriseLocked(item.day);
const surpriseLock='🔒 Sürpriz · sen de günü bitirince açılır';
function jointDays(){""")

# what has been shared still counts (steps, stars, streaks) even while its words are kept back
rep("rows.filter(r=>!r.mine&&r.mood).map(r=>r.day)", "rows.filter(r=>!r.mine&&(r.mood||r.hasMood)).map(r=>r.day)")
rep(" return [other.mood,other.answer||other.hasAnswer,other.hasQuiz||isQuiz(other.choice),other.note,media.has(mediaKey('photo',today,who)),media.has(mediaKey('sketch',today,who)),other.song].filter(Boolean).length;",
    " return [other.mood||other.hasMood,other.answer||other.hasAnswer,other.hasQuiz||isQuiz(other.choice),other.note||other.hasNote,media.has(mediaKey('photo',today,who)),media.has(mediaKey('sketch',today,who)),other.song||other.hasSong].filter(Boolean).length;")
rep(" return [row.mood,row.answer||row.hasAnswer,row.hasQuiz||isQuiz(row.choice),row.note,media.has(mediaKey('photo',day,person)),media.has(mediaKey('sketch',day,person)),row.song].filter(Boolean).length;",
    " return [row.mood||row.hasMood,row.answer||row.hasAnswer,row.hasQuiz||isQuiz(row.choice),row.note||row.hasNote,media.has(mediaKey('photo',day,person)),media.has(mediaKey('sketch',day,person)),row.song||row.hasSong].filter(Boolean).length;")
rep("  notes:list.filter(row=>row.note).length,songs:list.filter(row=>row.song).length,",
    "  notes:list.filter(row=>row.note||row.hasNote).length,songs:list.filter(row=>row.song||row.hasSong).length,")
rep(" const notes=new Set(both.filter(day=>pair(day).every(row=>row.note)));", " const notes=new Set(both.filter(day=>pair(day).every(row=>row.note||row.hasNote)));")
rep("songs:both.some(day=>pair(day).every(row=>row.song))", "songs:both.some(day=>pair(day).every(row=>row.song||row.hasSong))")
rep(" return !!(row&&row.mood&&(row.answer||row.hasAnswer)&&(row.hasQuiz||isQuiz(row.choice))&&row.note",
    " return !!(row&&(row.mood||row.hasMood)&&(row.answer||row.hasAnswer)&&(row.hasQuiz||isQuiz(row.choice))&&(row.note||row.hasNote)")

# ------------------------------------------------------------------ today's page
rep(" $('partnerMood').textContent=other.mood?'Partnerin bugün: '+moodName(other.mood):'♡ Partnerin henüz ruh halini paylaşmadı.';",
    " $('partnerMood').textContent=other.mood?'Sevgilin bugün: '+moodName(other.mood):other.hasMood?'🔒 Sevgilin ruh halini paylaştı · günü bitirince açılır.':'♡ Sevgilin henüz ruh halini paylaşmadı.';")
rep(" $('partnerAnswer').textContent=other.answer?'Partnerinin cevabı: '+other.answer:other.hasAnswer?'🔒 Partnerin cevapladı. Kendi cevabını kaydedince açılacak.':mine.answer?'Cevabın kaydedildi. Sıra partnerinde.':'🔒 Kendi cevabını yazınca partnerinin cevabını görebilirsin.';",
    " $('partnerAnswer').textContent=other.answer?'Sevgilinin cevabı: '+other.answer:other.hasAnswer?'🔒 Sevgilin cevapladı. Sen de bugünün adımlarını bitirince hepsi birden açılır.':mine.answer?'Cevabın kaydedildi. Sıra sevgilinde.':'🔒 Sevgilinin cevabı sürpriz: günü bitirince açılır.';")
rep(" $('partnerNote').textContent=other.note?'♡ Partnerinden: '+other.note:'';", " $('partnerNote').textContent=other.note?'♡ Sevgilinden: '+other.note:other.hasNote?'🔒 Sevgilin sana bir not bıraktı · günü bitirince açılır.':'';")

# ------------------------------------------------------------------ Yanıtlar
rep(" const partnerAnswer=other?.answer||(other?.hasAnswer?(day===today?'Kendi cevabını kaydettiğinde açılacak.':'Bu cevap kapalı. O gün kendi cevabını paylaşmadın.'):'Partnerin henüz cevap vermedi.');",
    " const locked=surpriseLocked(day);\n"
    " const partnerAnswer=other?.answer||(other?.hasAnswer?(locked?(day===today?surpriseLock:'🔒 Bu gün kapalı kaldı; o gün sayfanı bitirmemiştin.'):day===today?'Kendi cevabını kaydettiğinde açılacak.':'Bu cevap kapalı. O gün kendi cevabını paylaşmadın.'):'Sevgilin henüz cevap vermedi.');\n"
    " const shut=(value,has)=>value||(has?(day===today?surpriseLock:'🔒 Bu gün kapalı kaldı.'):'');")
rep("  ['Ruh halleri','',moodName(mine?.mood),moodName(other?.mood)],\n  ['Notlar','note',mine?.note,other?.note],\n  ['Şarkılar','song',songLink(mine?.song),songLink(other?.song)]",
    "  ['Ruh halleri','',moodName(mine?.mood),shut(moodName(other?.mood),other?.hasMood)],\n  ['Notlar','note',mine?.note,shut(other?.note,other?.hasNote)],\n  ['Şarkılar','song',songLink(mine?.song),shut(songLink(other?.song),other?.hasSong)]")
rep("  values.append(...pair(type,left,right));", "  values.append(...pair(type,left,right,[!!left,!!right&&!(typeof right==='string'&&right.startsWith('🔒'))]));")
rep(" const labels=[{label:'Sen',owner:role},{label:'Partnerin',owner:otherRole()}];", " const labels=[{label:'Sen',owner:role},{label:'Sevgilin',owner:otherRole()}];")
# photos and drawings of a day that is still a surprise
rep("  items.forEach((item,index)=>{\n", "  items.forEach((item,index)=>{\n   const kept=index===1&&surpriseHidden(item);if(kept)item=null;\n")
rep("    placeholder.textContent=mediaError?'Kayıtlar açılamadı.':mediaReady?empty:'Yükleniyor…';",
    "    placeholder.textContent=kept?(day===today?surpriseLock:'🔒 Bu gün kapalı kaldı.'):mediaError?'Kayıtlar açılamadı.':mediaReady?empty:'Yükleniyor…';")
rep("   const label=index===0?'Sen':'Partnerin';", "   const label=index===0?'Sen':'Sevgilin';")
rep(" if(next.every((value,index)=>value===visibleMoments[index]))return;", " next.push(surpriseLocked(day));\n if(next.every((value,index)=>value===visibleMoments[index]))return;")

rep(" else status.textContent='O gün quizi yalnızca sen tamamladın. Kendi cevapların aşağıda.';",
    " else if(other?.hasQuiz&&surpriseLocked(day))status.textContent=(day===today?surpriseLock:'🔒 Bu gün kapalı kaldı.')+' Kendi cevapların aşağıda.';\n"
    " else status.textContent='O gün quizi yalnızca sen tamamladın. Kendi cevapların aşağıda.';")
rep("  status.textContent='Partnerin quizi bitirdi. O gün sen de tamamlamadığın için cevapları kapalı.';", "  status.textContent=day===today?'Sevgilin quizi bitirdi. '+surpriseLock:'Sevgilin quizi bitirdi. O gün sen de tamamlamadığın için cevapları kapalı.';")

# ------------------------------------------------------------------ the album, the week, the memories
rep(" const saved=[...media.values()].filter(item=>item.kind==='photo').sort(", " const saved=[...media.values()].filter(item=>item.kind==='photo'&&!surpriseHidden(item)).sort(")
rep(" const photo=starred||recordsOf('photo').filter(item=>inWeek(item.day)).sort(", " const photo=starred||recordsOf('photo').filter(item=>inWeek(item.day)&&!surpriseHidden(item)).sort(")
rep("  const record=media.get(mediaKey(type,day,person));\n  if(!record)continue;", "  const record=media.get(mediaKey(type,day,person));\n  if(!record||surpriseHidden(record))continue;")

# ------------------------------------------------------------------ "Seni bekleyenler": one parcel instead of the contents
rep(" const theyAnswered=!!(other.answer||other.hasAnswer),iAnswered=!!mine.answer;\n if(theyAnswered&&!iAnswered){",
    r""" const theyAnswered=!!(other.answer||other.hasAnswer),iAnswered=!!mine.answer;
 if(surpriseLocked(today)&&partnerSteps()){
  const n=partnerSteps(),next=Math.max(0,completedTasks().findIndex(done=>!done));
  sign.push('surprise'+n);
  items.push(waitingItem('🎁','Sevgilin bugün '+n+' şey paylaştı','Hepsi sürpriz: sen de bugünün adımlarını bitirince hepsi birden açılır.',waitingButton('Devam et',()=>goToTask(next))));
 }else if(theyAnswered&&!iAnswered){""")
rep(" }else if(theyAnswered&&iAnswered&&!answersRead()){", " }else if(other.answer&&iAnswered&&!answersRead()){")

# ------------------------------------------------------------------ the moment your page is done, the day opens
rep("function partnerSteps(){", r"""let surpriseOpened='';
function surpriseCheck(){
 if(!cloudMode||!ready||surpriseOpened===today||surpriseLocked(today))return;
 const other=rows.find(row=>row.day===today&&!row.mine);
 const waiting=other&&((other.hasMood&&!other.mood)||(other.hasNote&&!other.note)||(other.hasAnswer&&!other.answer)||(other.hasSong&&!other.song)||(other.hasQuiz&&!isQuiz(other.choice)));
 const pictures=['photo','sketch'].some(kind=>media.has(mediaKey(kind,today,otherRole())));
 if(!waiting&&!pictures)return;
 surpriseOpened=today;
 if(waiting)refresh(false,true).then(()=>{cheer('Sürpriz açıldı! 🎁 Sevgilinin bugünü Yanıtlar’da.')}).catch(()=>{surpriseOpened=''});
 else cheer('Sürpriz açıldı! 🎁 Sevgilinin bugünü Yanıtlar’da.');
}
function partnerSteps(){""")
rep("function renderNudge(){\n renderLove();", "function renderNudge(){\n renderLove();\n surpriseCheck();")

# ------------------------------------------------------------------ the save preview: the share sheet wherever there is one
rep(" const canShare=(()=>{try{return !!navigator.canShare?.({files:[saveFile]})}catch{return false}})();",
    " const canShare=typeof navigator.share==='function';")
rep(" try{await navigator.share({files:[saveFile]});$('saveStatus').textContent='Tamam ♡'}\n catch(e){if(e?.name!=='AbortError')$('saveStatus').textContent='Paylaşım açılamadı; “Dosya olarak indir”i dene.'}",
    " try{await navigator.share({files:[saveFile]});$('saveStatus').textContent='Tamam ♡'}\n"
    " catch(e){if(e?.name!=='AbortError')$('saveStatus').textContent='Bu telefon görseli paylaşamadı. Görsele basılı tutup “Fotoğraflara Ekle”yi seç ya da “Dosya olarak indir”e dokun.'}")
rep("$('saveShare')\">Fotoğraflara kaydet ⤓", "$('saveShare')\">Fotoğraflara kaydet ⤓", 0)

open(dst, 'w', encoding='utf-8').write(s)
print('ok')
