"""Round 9: dark theme (switch beside the bell), opening without internet,
photo upload progress, and swiping between the steps of the daily flow.
usage: night.py <in.html> <out.html>"""
import sys, re, colorsys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ================================================================== dark theme: colours
# Every colour in the stylesheet gets a night counterpart, chosen by what it paints:
# surfaces get dark, text gets light, borders get quiet. Parts that are already dark
# (the hero, the night sky) and the drawing paper keep their own colours.
def parse_hex(h):
    h = h[1:]
    if len(h) in (3, 4):
        h = ''.join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    a = h[6:8] if len(h) == 8 else ''
    return r, g, b, a


def to_hex(r, g, b, a=''):
    return '#%02x%02x%02x%s' % (round(r * 255), round(g * 255), round(b * 255), a)


def remap(color, role):
    r, g, b, a = parse_hex(color)
    h, l, sat = colorsys.rgb_to_hls(r, g, b)
    if role == 'bg':
        if l < 0.42:
            return color
        l, sat = 0.08 + (1 - l) * 0.38, sat * 0.55
    elif role == 'fg':
        if l > 0.6:
            return color
        l, sat = 0.95 - l * 0.55, sat * 0.7
    elif role == 'border':
        if l < 0.4:
            return color
        l, sat = 0.2 + (1 - l) * 0.25, sat * 0.5
    elif role == 'shadow':
        if l < 0.75:
            return color
        l, sat = 0.08 + (1 - l) * 0.38, sat * 0.55
    return to_hex(*colorsys.hls_to_rgb(h, l, sat), a)


def role_of(prop):
    if prop in ('color', 'fill', 'stroke', 'caret-color', 'text-decoration-color', 'accent-color', '-webkit-text-fill-color'):
        return 'fg'
    if prop.startswith('border') or prop.startswith('outline'):
        return 'border'
    if prop in ('box-shadow', 'text-shadow'):
        return 'shadow'
    if prop.startswith('background'):
        return 'bg'
    return None


HEX = re.compile(r'#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3,4}\b')
SKIP = re.compile(r'\.hero|sky|\.paper|#paper|relayPaper|\.art\b|:root|\.nav-pill|\.top nav|\.send-bar|polaroid(?!-tools)|photo-open|moment-open')


def night_decls(body):
    out = []
    for decl in body.split(';'):
        if ':' not in decl:
            continue
        prop, value = decl.split(':', 1)
        prop = prop.strip().lower()
        role = role_of(prop)
        if not role:
            continue
        new = HEX.sub(lambda m: remap(m.group(0), role), value)
        new = re.sub(r'(?<![-\w])white(?![-\w])', lambda m: remap('#ffffff', role), new)
        if role == 'fg':
            new = new.replace('var(--wine)', 'var(--wine-fg)')
        if new != value:
            out.append(prop + ':' + new.strip())
    return ';'.join(out)


def scope(selectors):
    parts = []
    for sel in selectors.split(','):
        sel = sel.strip()
        if sel in ('html', 'body'):
            parts.append(':root[data-theme=dark] ' + sel if sel == 'body' else ':root[data-theme=dark]')
        else:
            parts.append(':root[data-theme=dark] ' + sel)
    return ','.join(parts)


def night_css(css):
    rules, i, n = [], 0, len(css)

    def block(text):
        res, j = [], 0
        while j < len(text):
            k = text.find('{', j)
            if k < 0:
                break
            head = text[j:k].strip()
            if head.startswith('@'):
                depth, m = 1, k + 1
                while depth:
                    depth += {'{': 1, '}': -1}.get(text[m], 0)
                    m += 1
                inner = text[k + 1:m - 1]
                if head.startswith('@media') or head.startswith('@supports'):
                    sub = block(inner)
                    if sub:
                        res.append(head + '{' + ''.join(sub) + '}')
                j = m
                continue
            end = text.find('}', k)
            body = text[k + 1:end]
            j = end + 1
            if SKIP.search(head):
                continue
            decls = night_decls(body)
            if decls:
                res.append(scope(head) + '{' + decls + '}')
        return res
    return ''.join(block(css))


a, b = s.index('<style>') + 7, s.index('</style>')
generated = night_css(s[a:b])
rep('</style>', generated + (
    ':root{--wine-fg:var(--wine)}'
    ':root[data-theme=dark]{color-scheme:dark;--paper:#151017;--ink:#f1e6ee;--sub:#c3adbb;--line:#3a2b37;--wine:#a8476f;--wine-fg:#f2a7c6;--rose:#3a2433;--white:#1f1822;--sage:#232b25}'
    ':root[data-theme=dark] .top{background:#151017f2}'
    ':root[data-theme=dark] .nav-pill{background:#f2d7e6}'
    ':root[data-theme=dark] .top nav button[aria-selected=true]{color:#5d2348}'
    ':root[data-theme=dark] img{filter:brightness(.94)}'
    ':root[data-theme=dark] li[aria-current=step],:root[data-theme=dark] li[aria-current=step] *{color:#fff}'
    ':root[data-theme=dark] .polaroid-caption,:root[data-theme=dark] .polaroid-date,:root[data-theme=dark] .polaroid time{color:#4a3340}'
    ':root[data-theme=dark] .gate-link,:root[data-theme=dark] .gate .gate-link{background:none;border:0;box-shadow:none;color:var(--wine-fg)}'
    '.theme-fade,.theme-fade *{transition:background-color .35s ease,color .35s ease,border-color .35s ease,fill .35s ease!important}'
    '</style>'))

# ------------------------------------------------------------------ the switch, beside the bell
MOON = ('<svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>')
SUN = ('<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" '
       'aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/></svg>')
rep('<button type="button" id="bell" class="bell"',
    '<div class="top-actions"><button type="button" id="themeToggle" class="bell theme-toggle" aria-label="Koyu tema" aria-pressed="false">' + MOON + SUN + '</button>'
    '<button type="button" id="bell" class="bell"')
rep('<span id="bellCount" hidden></span></button>', '<span id="bellCount" hidden></span></button></div>')
# the theme is set before anything is painted, so a dark evening never flashes white
rep('<meta charset="utf-8">' if '<meta charset="utf-8">' in s else '<meta charset="UTF-8">',
    ('<meta charset="utf-8">' if '<meta charset="utf-8">' in s else '<meta charset="UTF-8">') +
    "<script>try{var t=localStorage.getItem('ikimize-ait-tema');if(t==='dark'||(!t&&matchMedia('(prefers-color-scheme: dark)').matches))document.documentElement.dataset.theme='dark'}catch(e){}</script>")
rep('</style>', (
    '.top-actions{position:absolute;top:5px;right:0;display:flex;align-items:center;gap:2px}.top-actions .bell{position:relative;top:auto;right:auto}'
    '@media(min-width:561px){.top-actions{position:static;order:3;flex:none}}'
    '.theme-toggle .sun,:root[data-theme=dark] .theme-toggle .moon{display:none}:root[data-theme=dark] .theme-toggle .sun{display:block}'
    '.gated .top-actions .theme-toggle{display:grid!important}'
    '</style>'))

# ================================================================== opening without internet
OFFLINE = "Sunucuya ulaşılamadı. İnternetini kontrol edip tekrar dene."
rep("catch{throw Error('" + OFFLINE + "')}", "catch{throw Object.assign(Error('" + OFFLINE + "'),{offline:true})}")
rep("  throw Object.assign(Error(e.message),{api:true});\n }\n return session.access_token;",
    "  throw Object.assign(Error(e.message),{api:true,offline:!!e.offline});\n }\n return session.access_token;")
n = s.count("{throw Object.assign(Error('" + OFFLINE + "'),{api:true})}")
assert n >= 1, n
s = s.replace("{throw Object.assign(Error('" + OFFLINE + "'),{api:true})}", "{throw Object.assign(Error('" + OFFLINE + "'),{api:true,offline:true})}")
rep("  const data=await rpc(body?'ia_save':'ia_journal',body?{p_day:body.day,p_field:body.field,p_value:body.value}:{});",
    "  let data;\n"
    "  try{data=await rpc(body?'ia_save':'ia_journal',body?{p_day:body.day,p_field:body.field,p_value:body.value}:{});setOffline(false);keepCopy('son',data)}\n"
    "  catch(e){\n"
    "   if(!e.offline)throw e;\n"
    "   setOffline(true);\n"
    "   if(body)throw Object.assign(Error('İnternet yok. Bağlantı gelince tekrar dene; yazdığın sayfada duruyor.'),{api:true});\n"
    "   const kept=keptCopy('son');\n"
    "   if(!kept)throw e;\n"
    "   data=kept.data;\n"
    "  }")
rep("  let status=await rpc('ia_status');",
    "  let status;\n"
    "  try{status=await rpc('ia_status');setOffline(false);keepCopy('durum',status)}\n"
    "  catch(e){const kept=e.offline&&keptCopy('durum');if(!kept)throw e;status=kept.data;setOffline(true)}")
rep(" try{localStorage.removeItem('ikimize-ait-rev-'+cloudTag)}catch{}",
    " try{localStorage.removeItem('ikimize-ait-rev-'+cloudTag);localStorage.removeItem(copyKey('son'));localStorage.removeItem(copyKey('durum'))}catch{}")
rep("function error(message){$('error').textContent=message;$('error').hidden=!message}",
    "function error(message){if(offlineNow&&message.startsWith('Sunucuya ulaşılamadı'))message='';$('error').textContent=message;$('error').hidden=!message}")
rep('<div class="banner" id="cloudBanner" hidden>',
    '<div class="offline-bar" id="offlineBar" role="status" hidden><span aria-hidden="true">☁︎</span> <span id="offlineText"></span></div>\n'
    '<div class="banner" id="cloudBanner" hidden>')

# ================================================================== upload progress
rep("""  const response=await fetch(storeBase()+'ia-media/'+path,{method:'POST',headers:{apikey:cloud.key,Authorization:'Bearer '+await freshToken(),'Content-Type':blob.type,'x-upsert':'false','cache-control':'max-age=31536000'},body:blob});
  return response.ok?'store:'+path:null;""",
    """  const headers={apikey:cloud.key,Authorization:'Bearer '+await freshToken(),'Content-Type':blob.type,'x-upsert':'false','cache-control':'max-age=31536000'};
  if(!quiet)sendBar.show('Fotoğraf gönderiliyor…',0);
  const ok=await storeUpload(storeBase()+'ia-media/'+path,headers,blob,quiet?null:ratio=>sendBar.show('Fotoğraf gönderiliyor · %'+Math.round(ratio*100),ratio));
  return ok?'store:'+path:null;""")
rep("async function storePut(blob){", "async function storePut(blob,quiet=false){")
rep("   const stored=await storePut(blob);\n   if(!stored)break;", "   const stored=await storePut(blob,true);\n   if(!stored)break;")
rep(""" let result;
 if(stored)try{result=await rpc('ia_put',{p_record:data,p_blob:stored,p_keep:keep})}catch{}
 // file storage did not take it: the picture travels inside the record, as before
 if(!result)result=await rpc('ia_put',{p_record:data,p_blob:send?(await recordToBackup({blob})).blob:null,p_keep:keep});""",
    """ let result;
 if(stored)try{result=await rpc('ia_put',{p_record:data,p_blob:stored,p_keep:keep})}catch{}
 // file storage did not take it: the picture travels inside the record, as before
 try{
  if(!result){
   if(send)sendBar.show('Fotoğraf gönderiliyor…',null);
   result=await rpc('ia_put',{p_record:data,p_blob:send?(await recordToBackup({blob})).blob:null,p_keep:keep});
  }
  if(send)sendBar.done('Fotoğraf gönderildi ✓',true);
 }catch(e){
  if(send)sendBar.done(e.offline?'İnternet yok; fotoğraf gönderilemedi.':'Fotoğraf gönderilemedi. Tekrar dene.',false);
  throw e;
 }""")
rep('<div class="offline-bar" id="offlineBar"',
    '<div class="send-bar" id="sendBar" role="status" aria-live="polite" hidden><span id="sendText"></span><span class="send-track" aria-hidden="true"><span id="sendFill"></span></span></div>\n'
    '<div class="offline-bar" id="offlineBar"')

# ================================================================== swiping between steps
rep('<div class="success" id="status" role="status"></div>\n</section>',
    '<p class="swipe-hint" id="swipeHint" hidden>İpucu: parmağınla sola kaydırarak ilerleyebilir, sağa kaydırarak geri dönebilirsin.</p>\n'
    '<div class="success" id="status" role="status"></div>\n</section>')

# ================================================================== behaviour (before the tabs, with the other helpers)
rep("const tabs=[$('todayTab')", r"""// ---- dark theme
const themeKey='ikimize-ait-tema';
const darkSystem=matchMedia('(prefers-color-scheme: dark)');
function applyTheme(theme){
 document.documentElement.dataset.theme=theme;
 $('themeToggle').setAttribute('aria-pressed',String(theme==='dark'));
 const meta=document.querySelector('meta[name=theme-color]');
 if(meta)meta.content=theme==='dark'?'#151017':'#fff6fa';
}
applyTheme(document.documentElement.dataset.theme==='dark'?'dark':'light');
$('themeToggle').onclick=()=>{
 const next=document.documentElement.dataset.theme==='dark'?'light':'dark';
 try{localStorage.setItem(themeKey,next)}catch{}
 const g=motion();
 if(g){
  document.documentElement.classList.add('theme-fade');
  setTimeout(()=>document.documentElement.classList.remove('theme-fade'),400);
  g.fromTo('#themeToggle svg',{rotation:-90,scale:.4},{rotation:0,scale:1,duration:.5,ease:'back.out(2)'});
 }
 applyTheme(next);
};
darkSystem.addEventListener?.('change',event=>{let saved=null;try{saved=localStorage.getItem(themeKey)}catch{}if(!saved)applyTheme(event.matches?'dark':'light')});
// ---- without internet: the last journal this phone saw, until the connection is back
let offlineNow=false;
const copyKey=name=>'ikimize-ait-'+name+'-'+cloudTag;
function keepCopy(name,data){if(!cloudMode)return;try{localStorage.setItem(copyKey(name),JSON.stringify({at:Date.now(),data}))}catch{}}
function keptCopy(name){try{const kept=JSON.parse(localStorage.getItem(copyKey(name))||'null');return kept&&kept.data?kept:null}catch{return null}}
function setOffline(flag){
 offlineNow=flag;
 const kept=keptCopy('son');
 $('offlineText').textContent='İnternet yok. '+(kept?'Telefonundaki son hâli görüyorsun ('+new Date(kept.at).toLocaleString('tr-TR',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})+'). ':'')+'Yeni bir şey kaydetmek için bağlantı gerekli.';
 $('offlineBar').hidden=!flag;
 if(!flag&&$('error').textContent.startsWith('Sunucuya ulaşılamadı'))error('');
}
addEventListener('online',()=>{if(cloudMode){setOffline(false);cloudStatus?.member?refresh(true):enterCloud()}});
addEventListener('offline',()=>{if(cloudMode&&ready)setOffline(true)});
// ---- photo upload progress
function storeUpload(url,headers,blob,progress){
 return new Promise(resolve=>{
  const request=new XMLHttpRequest();
  request.open('POST',url);
  for(const [name,value] of Object.entries(headers))request.setRequestHeader(name,value);
  request.upload.onprogress=event=>{if(event.lengthComputable&&progress)progress(event.loaded/event.total)};
  request.onload=()=>resolve(request.status>=200&&request.status<300);
  request.onerror=request.ontimeout=request.onabort=()=>resolve(false);
  request.timeout=180000;
  request.send(blob);
 });
}
const sendBar={
 timer:0,
 show(text,ratio){
  clearTimeout(this.timer);
  const bar=$('sendBar');
  bar.classList.remove('failed','done');
  bar.classList.toggle('busy',ratio==null);
  $('sendText').textContent=text;
  $('sendFill').style.width=ratio==null?'':Math.max(4,Math.round(ratio*100))+'%';
  if(bar.hidden){bar.hidden=false;const g=motion();if(g)g.fromTo(bar,{y:16,opacity:0},{y:0,opacity:1,duration:.25,ease:'power2.out',clearProps:'transform,opacity'})}
 },
 done(text,ok){
  this.show(text,1);
  $('sendBar').classList.add(ok?'done':'failed');
  this.timer=setTimeout(()=>{$('sendBar').hidden=true},ok?1800:5000);
 }
};
// ---- swiping between the steps of the daily flow
const swipeKey='ikimize-ait-kaydirma';
const touchFirst=matchMedia('(pointer: coarse)');
function swipeLearned(){try{localStorage.setItem(swipeKey,'1')}catch{}$('swipeHint').hidden=true}
try{$('swipeHint').hidden=!touchFirst.matches||localStorage.getItem(swipeKey)==='1'}catch{}
(()=>{
 let start=null;
 const blocked=target=>target.closest('canvas,input,textarea,select,[contenteditable],dialog,.no-swipe');
 const box=$('dailyFlow');
 box.addEventListener('touchstart',event=>{
  if(event.touches.length!==1||blocked(event.target)){start=null;return}
  const touch=event.touches[0];
  start={x:touch.clientX,y:touch.clientY,at:Date.now(),dx:0,dir:'',step:flowSteps().find(step=>!step.hidden)};
 },{passive:true});
 box.addEventListener('touchmove',event=>{
  if(!start)return;
  const touch=event.touches[0],dx=touch.clientX-start.x,dy=touch.clientY-start.y;
  if(!start.dir){if(Math.abs(dx)<10&&Math.abs(dy)<10)return;start.dir=Math.abs(dx)>Math.abs(dy)*1.4?'x':'y'}
  if(start.dir!=='x')return;
  start.dx=dx;
  if(start.step&&!calm.matches)start.step.style.transform='translateX('+Math.max(-56,Math.min(56,dx*.35))+'px)';
 },{passive:true});
 const finish=()=>{
  if(!start)return;
  const swipe=start;start=null;
  const settle=()=>{if(!swipe.step)return;const g=motion();if(g&&swipe.step.style.transform)g.to(swipe.step,{x:0,duration:.25,ease:'power2.out',clearProps:'transform'});else swipe.step.style.transform=''};
  if(swipe.dir!=='x'||Math.abs(swipe.dx)<60||Date.now()-swipe.at>900)return settle();
  const button=swipe.dx<0?$('flowNext'):$('flowBack');
  if(button.hidden||button.disabled)return settle();
  if(swipe.step)swipe.step.style.transform='';
  button.click();
  swipeLearned();
 };
 box.addEventListener('touchend',finish,{passive:true});
 box.addEventListener('touchcancel',()=>{if(start?.step)start.step.style.transform='';start=null},{passive:true});
})();
// the service worker keeps the page itself on the phone (and shows notifications)
if('serviceWorker' in navigator&&/^https?:$/.test(location.protocol)&&!hosted)addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{}));
const tabs=[$('todayTab')""")

rep('</style>', (
    '.offline-bar{display:flex;gap:8px;align-items:flex-start;margin:12px 0 0;padding:10px 14px;border-radius:12px;background:#fff3d6;border:1px solid #ecd59a;color:#5a4416;font-size:13.5px;line-height:1.4}.offline-bar[hidden]{display:none}'
    ':root[data-theme=dark] .offline-bar{background:#3a2f16;border-color:#6b5524;color:#f6e3b4}'
    '.send-bar{position:fixed;left:50%;bottom:calc(24px + env(safe-area-inset-bottom));z-index:60;transform:translateX(-50%);width:min(340px,calc(100vw - 32px));padding:11px 16px 12px;border-radius:16px;background:#3f1d37;color:#fff;font-size:13.5px;font-weight:600;box-shadow:0 12px 30px #2a0e2459}'
    '.send-bar[hidden]{display:none}.send-track{display:block;height:4px;margin-top:8px;border-radius:4px;background:#ffffff2e;overflow:hidden}'
    '#sendFill{display:block;height:100%;width:0;border-radius:4px;background:#f6b3d2;transition:width .2s linear}'
    '.send-bar.busy #sendFill{width:35%!important;animation:send-busy 1.1s ease-in-out infinite}@keyframes send-busy{0%{transform:translateX(-100%)}100%{transform:translateX(290%)}}'
    '.send-bar.done #sendFill{background:#9fe0b8}.send-bar.failed{background:#7a1f2e}.send-bar.failed #sendFill{background:#ffb3b3}'
    '@media(max-width:560px){.send-bar{bottom:calc(92px + env(safe-area-inset-bottom))}}'
    '.swipe-hint{margin:8px 0 0;text-align:center;color:var(--sub);font-size:12.5px}.swipe-hint[hidden]{display:none}'
    '@media (prefers-reduced-motion:reduce){.send-bar.busy #sendFill{animation:none;width:100%!important;opacity:.6}}'
    '</style>'))

open(dst, 'w', encoding='utf-8').write(s)
print('night ok', len(s), 'dark rules', generated.count('{'))
