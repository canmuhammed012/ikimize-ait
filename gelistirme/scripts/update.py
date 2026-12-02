"""Round 25: "Yeni güncelleme mevcut". The page knows its own version (written in at build time) and quietly
checks version.json; when a newer one is out it shows a small bar with a "Yenile" button. The server checks
the same file every ten minutes and, when it changes, sends both of you a notification.
usage: update.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


rep('<body>', '<body>\n<div class="update-bar" id="updateBar" role="status" hidden><span class="update-words"><b>✨ Yeni güncelleme hazır</b><small id="updateNotes"></small></span>'
    '<button type="button" class="update-go" id="updateNow">Yenile</button><button type="button" class="update-x" id="updateLater" aria-label="Sonra">✕</button></div>')
rep("function notifyPartner(kind){", r"""// ---- a newer version is out: a small bar, one tap to load it
const appVersion='__APP_VERSION__';
const updateLaterKey='ikimize-ait-guncelleme-sonra';
let updateChecked=0;
async function checkUpdate(){
 if(!navigator.onLine||location.protocol==='file:'||Date.now()-updateChecked<60000)return;
 updateChecked=Date.now();
 try{
  const response=await fetch('version.json?t='+Date.now(),{cache:'no-store'});
  if(!response.ok)return;
  const data=await response.json(),v=String(data.v||'');
  let later='';try{later=sessionStorage.getItem(updateLaterKey)||''}catch{}
  if(!v||v<=appVersion||later===v)return;
  $('updateNotes').textContent=String(data.not||'').slice(0,120);
  $('updateBar').dataset.v=v;
  if($('updateBar').hidden){$('updateBar').hidden=false;const g=motion();if(g)g.fromTo('#updateBar',{y:-60,opacity:0},{y:0,opacity:1,duration:.5,ease:'back.out(1.6)'})}
 }catch{}
}
$('updateNow').onclick=async()=>{
 $('updateNow').disabled=true;$('updateNow').textContent='Yükleniyor…';
 try{const registration=await navigator.serviceWorker?.getRegistration();await registration?.update()}catch{}
 location.reload();
};
$('updateLater').onclick=()=>{try{sessionStorage.setItem(updateLaterKey,$('updateBar').dataset.v||'')}catch{}$('updateBar').hidden=true};
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')checkUpdate()});
setTimeout(checkUpdate,4000);
function notifyPartner(kind){""")
rep("const inboxRoutes={quiz:", "const inboxRoutes={update:['todayTab'],quiz:")

css = (
    '.update-bar{position:fixed;left:50%;top:calc(env(safe-area-inset-top) + 10px);z-index:60;transform:translateX(-50%);width:min(440px,calc(100vw - 20px));'
    'display:flex;align-items:center;gap:10px;padding:10px 10px 10px 14px;border-radius:18px;background:linear-gradient(135deg,#5a2d5c,#b5537c);color:#fff;box-shadow:0 14px 34px #3a12305c}'
    '.update-bar[hidden]{display:none}.update-words{flex:1;min-width:0;display:flex;flex-direction:column}.update-words b{font:700 14.5px system-ui,sans-serif}'
    '.update-words small{font:500 12.5px/1.3 system-ui,sans-serif;opacity:.88;overflow:hidden;text-overflow:ellipsis;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}.update-words small:empty{display:none}'
    '.update-go{flex:none;min-height:40px;padding:8px 14px;border:0;border-radius:999px;background:#fff;color:#7a2d55;font:700 14px system-ui,sans-serif;cursor:pointer}'
    '.update-x{flex:none;width:36px;height:36px;border:0;border-radius:50%;background:#ffffff22;color:#fff;font-size:15px;cursor:pointer}'
)
i = s.rindex('</style>')
s = s[:i] + css + s[i:]
open(dst, 'w', encoding='utf-8').write(s)
print('ok')
