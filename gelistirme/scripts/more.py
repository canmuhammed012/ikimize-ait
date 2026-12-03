"""Round 26: room to write and more ways to react. Longer answers, notes, letters and captions; twenty
reactions (the fox, the bunny and the cat among them) plus "+" for any emoji from the phone's keyboard;
song cards that fit their column in Yanıtlar.
usage: more.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ------------------------------------------------------------------ longer texts
for field, old, new in [('answer', 600, 1200), ('responseAnswer', 600, 1200), ('note', 240, 600), ('capsuleNote', 600, 1500),
                        ('frameCaption', 80, 160), ('albumCaption', 80, 160), ('loveText', 120, 240)]:
    a = 'id="%s"' % field
    i = s.index(a)
    j = s.index('>', i)
    tag = s[i:j]
    assert 'maxlength="%d"' % old in tag, field
    s = s[:i] + tag.replace('maxlength="%d"' % old, 'maxlength="%d"' % new) + s[j:]
rep("isText(record.caption,80))return {...base,person,caption", "isText(record.caption,160))return {...base,person,caption")
rep("relayAlbumKey(record.sourceRelay)&&isText(record.caption,80)", "relayAlbumKey(record.sourceRelay)&&isText(record.caption,160)")
rep("record.release>day&&isText(record.note,600)", "record.release>day&&isText(record.note,1500)")
rep("if(isText(entry.answer,600)&&entry.answer)", "if(isText(entry.answer,1200)&&entry.answer)")
rep("if(isText(entry.note,240)&&entry.note)", "if(isText(entry.note,600)&&entry.note)")

# ------------------------------------------------------------------ reactions: twenty, and any emoji
rep("const reactEmojis=['❤️','😂','🥹','😍','🔥','👏','😮','🤗'];",
    "const reactEmojis=['❤️','😂','🥹','😍','🥰','😘','🔥','👏','😮','😭','🤗','🙈','✨','💯','🐰','🦊','🐱','🐶','🌸','🌙'];\n"
    "const oneEmoji=text=>{const t=String(text||'').trim();if(!t)return '';\n"
    " const first=typeof Intl!=='undefined'&&Intl.Segmenter?[...new Intl.Segmenter('tr',{granularity:'grapheme'}).segment(t)][0]?.segment:[...t][0];\n"
    " return first&&/\\p{Extended_Pictographic}|\\p{Regional_Indicator}/u.test(first)&&!/[\\x00-\\x7F]/.test(first.replace(/[\\u200d\\ufe0f]/g,''))&&first.length<=16?first:''};")
rep(""" picker.replaceChildren(...reactEmojis.map(emoji=>{""", """ const choices=[...reactEmojis];
 if(current&&!choices.includes(current))choices.unshift(current);
 const more=element('button','+','react-choice react-more');more.type='button';more.setAttribute('aria-label','Başka bir emoji seç');
 more.onclick=event=>{event.stopPropagation();openEmojiField()};
 picker.replaceChildren(...choices.map(emoji=>{""")
rep("""  choice.onclick=event=>{event.stopPropagation();chooseReaction(emoji)};
  return choice;
 }));""", """  choice.onclick=event=>{event.stopPropagation();chooseReaction(emoji)};
  return choice;
 }),more);""")
rep("function closeReactPicker(focusBack){", r"""// "+": any emoji from the phone's own keyboard
function openEmojiField(){
 const picker=$('reactPicker');
 const form=element('form','','react-own'),field=element('input','','react-field'),send=element('button','Gönder','react-send');
 field.type='text';field.placeholder='Emoji seç 😊';field.setAttribute('aria-label','Emoji');field.autocomplete='off';field.enterKeyHint='send';
 send.type='submit';send.disabled=true;
 const hint=element('small','Klavyede 🌐 ya da ☺ tuşuyla emojilere geç.','react-hint');
 field.oninput=()=>{send.disabled=!oneEmoji(field.value)};
 form.onsubmit=event=>{event.preventDefault();const emoji=oneEmoji(field.value);if(emoji)chooseReaction(emoji)};
 form.append(field,send);
 picker.replaceChildren(form,hint);picker.classList.add('typing');
 const box=reactAnchor?.getBoundingClientRect();
 if(box){const width=picker.offsetWidth;picker.style.left=Math.round(Math.min(Math.max(8,box.left+box.width/2-width/2),innerWidth-width-8))+'px'}
 field.focus();
}
function closeReactPicker(focusBack){""")
rep(" picker.hidden=true;\n reactAnchor?.setAttribute('aria-expanded','false');", " picker.hidden=true;picker.classList.remove('typing');\n reactAnchor?.setAttribute('aria-expanded','false');")
# scrolling the page while typing on a phone should not close the field
rep("addEventListener('scroll',()=>{if(Math.abs(scrollY-reactOpenedAt)>60)closeReactPicker(false)},{passive:true});",
    "addEventListener('scroll',()=>{if(Math.abs(scrollY-reactOpenedAt)>60&&!$('reactPicker').classList.contains('typing'))closeReactPicker(false)},{passive:true});")

css = (
    '.react-picker{flex-wrap:wrap;justify-content:center;max-width:min(330px,calc(100vw - 16px));border-radius:22px}'
    '.react-more{font:600 24px system-ui,sans-serif;color:#9a4b6e;background:#f7e6ee}:root[data-theme=dark] .react-more{background:#ffffff14;color:#f6c6dc}'
    '.react-picker.typing{flex-direction:column;align-items:stretch;gap:6px;padding:10px;width:min(300px,calc(100vw - 16px))}'
    '.react-own{display:flex;gap:6px}.react-field{flex:1;min-width:0;min-height:42px;padding:8px 12px;border-radius:14px;border:1px solid #ecd3e1;font:22px system-ui,sans-serif;text-align:center}'
    '.react-send{min-height:42px;padding:8px 12px;border:0;border-radius:14px;background:#7a2d55;color:#fff;font:700 14px system-ui,sans-serif}.react-send:disabled{opacity:.45}'
    '.react-hint{color:var(--sub);font-size:12px;text-align:center}'
    # songs fit their column
    '.song-rich{box-sizing:border-box;width:100%;min-width:0}'
    '.response-pair .song-rich,.response-topic .song-rich,.waiting-item .song-rich{padding:7px 9px 7px 7px;gap:8px}'
    '.response-pair .song-rich,.response-topic .song-rich{display:flex!important;width:100%!important;align-self:stretch;flex-direction:column;align-items:flex-start;text-align:left}'
    '.response-pair .song-cover,.response-topic .song-cover{width:100%;height:auto;aspect-ratio:1;max-width:120px}'
    '.response-pair .song-service,.response-topic .song-service{display:none}'
    '.response-pair .song-title,.response-topic .song-title{white-space:normal;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;font-size:13.5px}'
    '.response-pair dd,.response-topic dd{min-width:0;overflow-wrap:anywhere}'
)
i = s.rindex('</style>')
s = s[:i] + css + s[i:]
open(dst, 'w', encoding='utf-8').write(s)
print('ok')
