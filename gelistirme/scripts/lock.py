"""Round 16: a finished day stays as it was written; the shared drawing card leaves Birlikte
(the daily drawing is the drawing); in the sky, a day you both finished shines.
usage: lock.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ------------------------------------------------------------------ a finished page is locked
rep('<div class="flow-finish-actions"><button class="action" id="reviewToday" type="button">Bugünün yanıtlarını gör</button>',
    '<p class="flow-locked" id="flowLocked" hidden>🔒 Bugünün sayfası kilitlendi; yazdıkların olduğu gibi kalacak.</p>'
    '<div class="flow-finish-actions"><button class="action" id="addSong" type="button" hidden>Günün şarkısını ekle ♪</button>'
    '<button class="action" id="reviewToday" type="button">Bugünün yanıtlarını gör</button>')
rep("function goToTask(index){\n if($('todayPane').hidden)tab(tabs.indexOf($('todayTab')));",
    "const dayLocked=()=>completedTasks().slice(0,requiredTasks).every(Boolean);\n"
    "function goToTask(index){\n // once the page is finished, only what is still missing (the optional song) can be opened\n"
    " if(dayLocked()&&index<flowTasks.length&&completedTasks()[index])index=flowTasks.length;\n"
    " if($('todayPane').hidden)tab(tabs.indexOf($('todayTab')));")
rep(" $('flowBack').disabled=busy||flowIndex===0;",
    " const locked=dayLocked();\n"
    " $('flowBack').disabled=busy||flowIndex===0||locked;\n $('flowBack').hidden=locked;\n"
    " $('flowLocked').hidden=!locked;\n $('addSong').hidden=!locked||completion[6]||!finished;\n"
    " document.querySelector('.flow-nav').classList.toggle('locked',locked);")
rep("$('finishMessage').textContent=count===flowTasks.length?'Yedi adımın hepsi tamam!':completion.slice(0,requiredTasks).every(Boolean)?'Sayfan tamam. İstersen yukarıdan “Şarkı” adımına geçebilirsin.':",
    "$('finishMessage').textContent=count===flowTasks.length?'Yedi adımın hepsi tamam!':completion.slice(0,requiredTasks).every(Boolean)?'Sayfan tamam. İstersen günün şarkısını da ekleyebilirsin.':")
rep("$('reviewToday').onclick=()=>openResponseDay(today);", "$('reviewToday').onclick=()=>openResponseDay(today);\n$('addSong').onclick=()=>goToTask(6);")
# no "edit your answer" on Yanıtlar once it is written
rep("$('responseEdit').hidden=!isToday||!ready;", "$('responseEdit').hidden=!isToday||!ready||!!mine?.answer;")

# ------------------------------------------------------------------ Birlikte without the shared drawing card
rep('<section class="card extras-card" id="sharedSketches">', '<section class="card extras-card" id="sharedSketches" hidden>')
rep("relay:['togetherTab','sharedSketches'],relayDone:['togetherTab','sharedSketches'],", "relay:['todayTab','waiting'],relayDone:['responsesTab'],")
rep('<p class="muted">Ortak çizimler, ileri tarihe zarflar ve birlikte yapılacaklar.</p>', '<p class="muted">Birlikte geçen günler, ileri tarihe zarflar ve birlikte yapılacaklar.</p>')
# the drawing badges now count the days you both drew
rep(" ['badge','cizim-1','🤝','İki el bir çizim','İlk ortak çizim',x=>[x.relays,1]],", " ['badge','cizim-1','🤝','İki el bir gün','İkinizin de çizdiği ilk gün',x=>[x.drew,1]],")
rep(" ['badge','cizim-5','🎨','Ortak atölye','5 ortak çizim',x=>[x.relays,5]],", " ['badge','cizim-5','🎨','Ortak atölye','İkinizin de çizdiği 10 gün',x=>[x.drew,10]],")
rep(" ['charm','fircalar','🖌️','İkiz fırçalar','Bir ortak çizim tamamlandı',x=>[x.relays,1]],", " ['charm','fircalar','🖌️','İkiz fırçalar','Aynı gün ikiniz de çizdiniz',x=>[x.drew,1]],")
rep("  starDay:Math.max(0,...Object.values(perDay)),", "  starDay:Math.max(0,...Object.values(perDay)),drew:days.filter(day=>media.has(mediaKey('sketch',day,'self'))&&media.has(mediaKey('sketch',day,'partner'))).length,")
rep("  wrote:both.length,", "  wrote:both.length,\n  days:[...new Set([...days,...recordsOf('sketch').map(item=>item.day)])].length,")

# ------------------------------------------------------------------ the sky: a finished day shines
rep("   const on=completed.has(days[i]);if(on)lit++;star.setAttribute('class',on?'star lit':'star');",
    "   const on=completed.has(days[i]),full=pageDone(days[i],'self')&&pageDone(days[i],'partner');if(on)lit++;if(full)shine++;\n"
    "   star.setAttribute('class',full?'star lit full':on?'star lit':'star');\n"
    "   if(full)star.setAttribute('d','M0 -16 4 -4 16 0 4 4 0 16 -4 4 -16 0 -4 -4Z');\n"
    "   if(full){const glow=document.createElementNS(ns,'circle');glow.setAttribute('cx',x);glow.setAttribute('cy',y);glow.setAttribute('r','17');glow.setAttribute('class','star-glow');group.append(glow)}")
rep(" let lit=0;\n [[33,90],", " let lit=0,shine=0;\n [[33,90],")
rep(" $('skyCount').textContent='Son 7 günde '+lit+' / 7 yıldız'+(lit===7?' · Bu hafta gökyüzünüz ışıl ışıl!':'');",
    " $('skyCount').textContent='Son 7 günde '+lit+' / 7 yıldız'+(shine?' · '+shine+' parlayan 🌟':'')+(lit===7?' · Bu hafta gökyüzünüz ışıl ışıl!':'');")
rep('<p class="muted">İkinizin de ruh halini paylaştığı her gün bir yıldız yanar.</p>',
    '<p class="muted">İkinizin de ruh halini paylaştığı her gün bir yıldız yanar; ikiniz de sayfayı tamamlarsanız o gün parlar 🌟</p>')
rep(" renderStreak();\n renderOnThisDay();", " renderStreak();\n renderSky(jointDays());\n renderOnThisDay();")

# ------------------------------------------------------------------ styles
rep('</style>', (
    '.flow-locked{margin:4px 0 12px;color:var(--sub);font-size:13px}.flow-locked[hidden]{display:none}'
    '.flow-nav.locked{justify-content:center}.flow-nav.locked .flow-skip{margin:0 auto}'
    '.constellation .star.full{fill:#ffd36e;stroke:#fff8dc;stroke-width:1.6;filter:drop-shadow(0 0 7px #ffd36e)}'
    '.constellation .star-glow{fill:#ffd36e;opacity:.32;filter:blur(5px)}'
    '@media(prefers-reduced-motion:no-preference){.constellation .star.full{animation:shine 2.6s ease-in-out infinite}.constellation .star-glow{animation:glow 2.6s ease-in-out infinite}'
    '@keyframes shine{0%,100%{opacity:1}50%{opacity:.72}}@keyframes glow{0%,100%{opacity:.18}50%{opacity:.6}}}'
    '</style>'))

open(dst, 'w', encoding='utf-8').write(s)
print('lock ok', len(s))
