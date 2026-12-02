"""Round 13, on top of Codex's edits: every tab tells one story, top to bottom.
Bugün: the day (hero → word of the day → what waits for you → a memory → the seven steps).
Yanıtlar: the question and both answers first, the rest of the day in one card.
Anılar (was Gökyüzü): streak, starred memories, the album, the month.
Birlikte: what needs you first (the drawing to finish), then letters and plans.
No jump links anywhere; each page is short enough to read.
usage: flow.py <in.html> <out.html>"""
import re
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


def cut(start, end_marker):
    """Remove and return s[start-marker … end_marker inclusive]."""
    global s
    i = s.index(start)
    j = s.index(end_marker, i) + len(end_marker)
    piece = s[i:j]
    s = s[:i] + s[j:]
    return piece


# ------------------------------------------------------------------ no jump links
n = len(re.findall(r'\n ?<div class="section-links">.*?</div>', s))
assert n == 4, n
s = re.sub(r'\n ?<div class="section-links">.*?</div>', '', s)

# ------------------------------------------------------------------ Bugün: hero → word of the day → waiting → memory → flow
quote = cut('<div class="quote"><span class="quote-icon" aria-hidden="true">✧</span>', '</div></div>\n')
rep('</svg></div>\n<section class="waiting" id="waiting"', '</svg></div>\n' + quote + '<section class="waiting" id="waiting"')
album = cut('<section class="personal-album" id="personalAlbum"', '\n</section>\n')

# ------------------------------------------------------------------ Anılar: a heading, the album after the starred memories
rep('<span data-short="Gökyüzü">Gökyüzümüz</span>', '<span data-short="Anılar">Anılarımız</span>')
rep('<section id="skyPane" role="tabpanel" aria-labelledby="skyTab" hidden>\n',
    '<section id="skyPane" role="tabpanel" aria-labelledby="skyTab" hidden>\n'
    '<div class="responses-head"><div class="kicker">✧ Biriktirdiklerimiz</div><h2>Anılarımız</h2>'
    '<p class="muted">Seriniz, yıldızladığınız anlar, ortak albümünüz ve ay ay geçmişiniz.</p></div>\n')
rep('<section class="card extras-card" id="monthOverview">', album.lstrip('\n') + '<section class="card extras-card" id="monthOverview">')
rep('Yıldızladıklarınız Gökyüzü’ndeki anılarınıza eklenir.', 'Yıldızladıklarınız Anılarımız sekmesinde saklanır.')
# from the end of today's page, the album is one tap away on its own tab
rep("""$('seeAlbum').onclick=()=>{
 $('personalAlbum').scrollIntoView({block:'start'});
 $('albumTitle').focus({preventScroll:true});
};""", """$('seeAlbum').onclick=()=>{
 tab(tabs.indexOf($('skyTab')));
 focusSection($('personalAlbum'));
};""")
rep("extraButton('Bugünün fotoğrafını ekle',()=>goToTask(4))", "extraButton('Bugünün fotoğrafını ekle',()=>{tab(tabs.indexOf($('todayTab')));goToTask(4)})")

# ------------------------------------------------------------------ Birlikte: what needs you first
sketches = cut('  <section class="card extras-card" id="sharedSketches">', '</section>\n')
rep(' <div class="extras-grid">\n  <section class="card extras-card" id="capsuleSection">',
    ' <div class="extras-grid">\n' + sketches + '  <section class="card extras-card" id="capsuleSection">')
rep('<div class="responses-head"><div class="kicker">♡ İki kişilik küçük planlar</div><h2>Birlikte</h2></div>',
    '<div class="responses-head"><div class="kicker">♡ İki kişilik küçük planlar</div><h2>Birlikte</h2>'
    '<p class="muted">Ortak çizimler, ileri tarihe zarflar ve birlikte yapılacaklar.</p></div>')

# ------------------------------------------------------------------ Yanıtlar: the rest of the day in one card, not three
rep(' <div class="response-sharing" id="responseSharing"></div>\n',
    ' <section class="card response-sharing-card" id="responseSharingCard" aria-labelledby="responseSharingTitle" hidden>'
    '<h3 id="responseSharingTitle">Günün diğer paylaşımları</h3><div class="response-sharing" id="responseSharing"></div></section>\n')
rep("""  const section=element('section','','card');
  if(type)section.id='responseTopic-'+type;""", """  const section=element('section','','response-topic');
  if(type)section.id='responseTopic-'+type;""")
rep("""  section.append(element('h3',title),values);
  return section;
 }));""", """  section.append(element('h4',title),values);
  return section;
 }));
 $('responseSharingCard').hidden=!$('responseSharing').children.length;""")
rep("['Birbirinize bıraktığınız notlar','note',mine?.note,other?.note]", "['Notlar','note',mine?.note,other?.note]")
rep("['Günün şarkıları','song',songLink(mine?.song),songLink(other?.song)]", "['Şarkılar','song',songLink(mine?.song),songLink(other?.song)]")

# "Gör" on a reaction lands on the very thing it was left on
rep("waitingButton('Gör',()=>{markReactionsSeen(fresh);openResponseDay(fresh[0].day)})",
    "waitingButton('Gör',()=>{markReactionsSeen(fresh);openResponseDay(fresh[0].day);const spot={answer:'responseCards',note:'responseTopic-note',song:'responseTopic-song'}[fresh[0].type]||'responseMoments';"
    "const target=$(spot)?.closest('section')||$(spot);if(target&&!target.hidden)setTimeout(()=>target.scrollIntoView({block:'center',behavior:calm.matches?'auto':'smooth'}),80)})")

# the quiz result window always ends with the same button: on to the next step
rep("   shownQuizResults.add(resultId);\n   if(!$('quizDialog').open)$('quizDialog').showModal();",
    "   shownQuizResults.add(resultId);\n   if(!$('quizDialog').open){$('quizDialogDone').value='continue';$('quizDialogDone').textContent='Sonraki adıma geç';$('quizDialog').returnValue='';$('quizDialog').showModal()}")

# going to a step of today's page from anywhere opens Bugün first
rep("function goToTask(index){\n flowIndex=index;", "function goToTask(index){\n if($('todayPane').hidden)tab(tabs.indexOf($('todayTab')));\n flowIndex=index;")

# the step buttons are read the way they look ("2 Soru · tamamlandı")
rep("  button.setAttribute('aria-label',label+(completion[index]?', tamamlandı':''));",
    "  button.removeAttribute('aria-label');\n  let said=button.querySelector('.sr');if(!said){said=element('span','','sr');button.append(said)}\n  said.textContent=completion[index]?' · tamamlandı':'';")

# ------------------------------------------------------------------ styles
rep('</style>', (
    # the seven steps fit on one row again, each still a button
    '.task-track{grid-template-columns:repeat(7,minmax(0,1fr))!important;gap:4px}'
    '.task-track button{font-size:11.5px;line-height:1.15;padding:5px 2px;min-height:48px}.task-track button b{font-size:12.5px}'
    '@media(max-width:420px){.task-track button{font-size:10px;letter-spacing:-.01em}}'
    # the word of the day sits right under the hero, quietly
    '#todayPane>.quote{margin:-8px 0 18px}'
    # one card for moods, notes and songs
    '.response-sharing-card{margin:16px 0}.response-sharing-card[hidden]{display:none}.response-sharing-card>h3{margin:0 0 6px}'
    '.response-sharing{display:grid;gap:0;margin:0}.response-topic{padding:12px 0;border-top:1px solid var(--line)}.response-topic:first-child{border-top:0;padding-top:4px}'
    '.response-topic h4{margin:0 0 8px;color:var(--sub);font:700 12px system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase}'
    # a plan with its photo picker no longer pushes the page wider than the phone
    '.response-quiz-details,.response-plan-list,.response-plan-list .extra-item,.extra-item label{min-width:0;max-width:100%;box-sizing:border-box}.extra-item select{max-width:100%;min-width:0}'
    '#skyPane>.responses-head{margin-bottom:6px}#skyPane .personal-album{margin:13px 0}'
    '</style>'))

open(dst, 'w', encoding='utf-8').write(s)
print('flow ok', len(s))
