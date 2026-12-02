"""Round 7: the day they count from, pictures in file storage, forgotten password.
usage: extras.py <in.html> <out.html>"""
import sys
src, dst = sys.argv[1:3]
s = open(src, encoding='utf-8').read()
def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)

# ------------------------------------------------------------------ the day they count from
rep('<section class="daily-flow" id="dailyFlow" aria-labelledby="flowTitle">',
    '<div class="together" id="together" hidden><span class="quote-icon" aria-hidden="true">♡</span>'
    '<div class="together-text"><div class="step">Birlikte</div><p id="togetherCount"></p><p class="creative-small" id="togetherNext"></p></div>'
    '<button type="button" class="quiz-back" id="togetherEdit">Düzenle</button></div>\n'
    '<form id="togetherForm" class="together-form" hidden><label for="togetherDay">Birlikte olduğunuz ilk gün</label>'
    '<input id="togetherDay" type="date" min="1950-01-01" required>'
    '<div class="extra-actions"><button class="action" id="togetherSave">Kaydet</button><button type="button" class="quiz-back" id="togetherCancel">Vazgeç</button>'
    '<button type="button" class="quiz-back" id="togetherClear" hidden>Sayacı kaldır</button></div>'
    '<p class="creative-small" id="togetherStatus" role="status"></p></form>\n'
    '<section class="daily-flow" id="dailyFlow" aria-labelledby="flowTitle">')
rep('.quote-icon{flex:none;font-size:25px;color:var(--wine)}',
    '.quote-icon{flex:none;font-size:25px;color:var(--wine)}'
    '.together{margin:-12px 0 27px;display:flex;align-items:center;gap:15px;background:#fff7fb;border:1px solid #ebcddd;padding:14px 20px;border-radius:17px;animation:ia-rise .5s both}'
    '.together[hidden],.together-form[hidden]{display:none}.together-text{flex:1;min-width:0}.together p{margin:2px 0 0}'
    '#togetherCount{font:600 19px/1.3 var(--serif);color:#64294c}.together.party{background:linear-gradient(115deg,#fde6f0,#f3e7fa)}'
    '.together button{flex:none}@media(max-width:420px){.together{flex-wrap:wrap}.together button{margin-left:40px}}'
    '.together-form{margin:-12px 0 27px;background:#fff7fb;border:1px solid #ebcddd;padding:16px 20px;border-radius:17px}'
    '.together-form label{display:block;color:#684459;font-size:13px}.together-form input{display:block;width:100%;max-width:260px;margin:6px 0 12px;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--white);color:var(--ink);font:inherit}')
rep("$('quote').textContent='“'+quoteFor(today)+'”';", "$('quote').textContent='“'+quoteFor(today)+'”';\n renderTogether();")
rep("const quoteFor=day=>", """// the day they count from: 'YYYY-MM-DD' or ''
const sinceKey='ikimize-ait-ilk-gun';
let since='',sinceLoaded=false;
const dayNumber=day=>{const [y,m,d]=day.split('-').map(Number);return Math.round(Date.UTC(y,m-1,d)/86400000)};
// the anniversary inside a given year; 29 February is kept on 28 February in short years
const anniversary=(year,start)=>{const [,m,d]=start.split('-').map(Number);return Math.round(Date.UTC(year,m-1,Math.min(d,new Date(Date.UTC(year,m,0)).getUTCDate()))/86400000)};
function togetherInfo(start,now){
 const days=dayNumber(now)-dayNumber(start),startYear=Number(start.slice(0,4));
 let year=Number(now.slice(0,4));
 if(anniversary(year,start)<dayNumber(now))year++;
 if(year===startYear)year++;
 const hundred=(Math.floor(days/100)+1)*100;
 return {days,years:year-startYear,yearIn:anniversary(year,start)-dayNumber(now),hundred,hundredIn:hundred-days,hundredToday:days>0&&days%100===0};
}
const longDay=day=>new Date(day+'T12:00:00').toLocaleDateString('tr-TR',{day:'numeric',month:'long',year:'numeric'});
function renderTogether(){
 if(!$('togetherForm').hidden)return;
 if(demo&&!sinceLoaded){sinceLoaded=true;try{const saved=localStorage.getItem(sinceKey)||'';if(dayIsValid(saved))since=saved}catch{}}
 const known=dayIsValid(since)&&since<=today;
 $('together').hidden=false;
 $('togetherEdit').textContent=known?'Düzenle':'Tarihi ekle';
 if(!known){
  $('together').classList.remove('party');
  $('togetherCount').textContent='Kaç gündür birliktesiniz?';
  $('togetherNext').textContent='İlk gününüzü ekleyin; günleri, yıl dönümünü ve yuvarlak günleri birlikte sayalım.';
  return;
 }
 const info=togetherInfo(since,today);
 const party=info.yearIn===0||info.hundredToday;
 $('together').classList.toggle('party',party);
 $('togetherCount').textContent=info.days===0?'Bugün ilk gününüz ♡':info.days+' gündür birliktesiniz ♡';
 $('togetherNext').textContent=info.yearIn===0?'Bugün '+info.years+'. yıl dönümünüz. İyi ki ♡':info.hundredToday?'Bugün birlikte '+info.days+'. gününüz. '+info.years+'. yıl dönümüne '+info.yearIn+' gün.':'Başlangıç: '+longDay(since)+' · '+info.years+'. yıl dönümüne '+info.yearIn+' gün · '+info.hundred+'. güne '+info.hundredIn+' gün';
}
function closeTogetherForm(){$('togetherForm').hidden=true;$('togetherStatus').textContent='';renderTogether()}
async function saveSince(value){
 if(cloudMode){const status=await rpc('ia_set_since',{p_day:value});since=status.since||'';if(cloudStatus)cloudStatus.since=status.since}
 else{since=value;try{if(value)localStorage.setItem(sinceKey,value);else localStorage.removeItem(sinceKey)}catch{}}
}
const quoteFor=day=>""")
rep("  if(Number.isInteger(data.bank)&&data.bank>bank.rev)refreshBank();\n",
    "  if(Number.isInteger(data.bank)&&data.bank>bank.rev)refreshBank();\n  if('since' in data)since=dayIsValid(data.since)?data.since:'';\n")
rep("  storeJournal({});\n  plans={};\n  storePlans();\n", "  storeJournal({});\n  plans={};\n  storePlans();\n  since='';\n  try{localStorage.removeItem(sinceKey)}catch{}\n")
rep("const data={type:backupType,version:1,days:plans,journal:", "const data={type:backupType,version:1,days:plans,since,journal:")
rep("  storePlans();\n }\n creativeContext='';", "  storePlans();\n }\n if(demo&&!since&&dayIsValid(backup.since)){since=backup.since;try{localStorage.setItem(sinceKey,since)}catch{}}\n creativeContext='';")
rep("$('authToggle').onclick=", """$('togetherEdit').onclick=()=>{
 $('togetherDay').max=today;
 $('togetherDay').value=dayIsValid(since)?since:'';
 $('togetherClear').hidden=!since;
 $('togetherStatus').textContent='';
 $('together').hidden=true;
 $('togetherForm').hidden=false;
 $('togetherDay').focus();
};
$('togetherCancel').onclick=closeTogetherForm;
$('togetherClear').onclick=async()=>{
 try{await saveSince('');closeTogetherForm()}catch(e){$('togetherStatus').textContent=e.message}
};
$('togetherForm').onsubmit=async event=>{
 event.preventDefault();
 const value=$('togetherDay').value;
 if(!dayIsValid(value)||value>today){$('togetherStatus').textContent='Bugünden ileri olmayan bir gün seç.';return}
 $('togetherSave').disabled=true;
 try{await saveSince(value);closeTogetherForm()}
 catch(e){$('togetherStatus').textContent=e.message}
 finally{$('togetherSave').disabled=false}
};
$('authToggle').onclick=""")

# ------------------------------------------------------------------ pictures in file storage
rep("""async function fromCloud(remote,known){
 const record={...remote.data};
 if(remote.hasBlob){
  const cached=media.get(remote.id);
  record.blob=known||(cached?.blob&&cached.blobRev===remote.blobRev?cached.blob:decodeBackupPhoto(await rpc('ia_blob',{p_id:remote.id})));""",
"""// Pictures live in file storage (bucket ia-media, one folder per journal). The record
// only says where; older records that still carry the picture inside are moved over.
const blobExt={'image/jpeg':'jpg','image/png':'png','image/webp':'webp'};
const storeBase=()=>cloud.url+'/storage/v1/object/';
async function storePut(blob){
 const ext=blobExt[blob?.type],space=cloudStatus?.space;
 if(!ext||!/^[0-9a-f-]{36}$/.test(space||''))return null;
 const path=space+'/'+newId()+'.'+ext;
 try{
  const response=await fetch(storeBase()+'ia-media/'+path,{method:'POST',headers:{apikey:cloud.key,Authorization:'Bearer '+await freshToken(),'Content-Type':blob.type,'x-upsert':'false','cache-control':'max-age=31536000'},body:blob});
  return response.ok?'store:'+path:null;
 }catch{return null}
}
async function storeGet(path){
 let response;
 try{response=await fetch(storeBase()+'authenticated/ia-media/'+path,{headers:{apikey:cloud.key,Authorization:'Bearer '+await freshToken()}})}
 catch{throw Object.assign(Error('Sunucuya ulaşılamadı. İnternetini kontrol edip tekrar dene.'),{api:true})}
 if(!response.ok)throw Object.assign(Error('Fotoğraf alınamadı. Tekrar dene.'),{api:true});
 const kind=Object.keys(blobExt).find(type=>path.endsWith('.'+blobExt[type]));
 const blob=await response.blob();
 return blob.type===kind?blob:new Blob([blob],{type:kind});
}
async function cloudBlob(id){
 const value=await rpc('ia_blob',{p_id:id});
 return typeof value==='string'&&value.startsWith('store:')?storeGet(value.slice(6)):decodeBackupPhoto(value);
}
let movedOld=false;
async function moveOldPictures(){
 if(movedOld||!cloudStatus?.space)return;
 movedOld=true;
 try{
  for(const id of await rpc('ia_blobs_inrow')){
   const blob=media.get(id)?.blob||decodeBackupPhoto(await rpc('ia_blob',{p_id:id}));
   const stored=await storePut(blob);
   if(!stored)break;
   await rpc('ia_blob_move',{p_id:id,p_path:stored.slice(6)});
  }
 }catch{}
}
async function fromCloud(remote,known){
 const record={...remote.data};
 if(remote.hasBlob){
  const cached=media.get(remote.id);
  record.blob=known||(cached?.blob&&cached.blobRev===remote.blobRev?cached.blob:await cloudBlob(remote.id));""")
rep("""const result=await rpc('ia_put',{p_record:data,p_blob:send?(await recordToBackup({blob})).blob:null,p_keep:keep});""",
"""const stored=send?await storePut(blob):null;
 let result;
 if(stored)try{result=await rpc('ia_put',{p_record:data,p_blob:stored,p_keep:keep})}catch{}
 // file storage did not take it: the picture travels inside the record, as before
 if(!result)result=await rpc('ia_put',{p_record:data,p_blob:send?(await recordToBackup({blob})).blob:null,p_keep:keep});""")
rep("  await refresh(true);\n  cloudPull();\n  keepPushFresh();", "  await refresh(true);\n  Promise.resolve(cloudPull()).then(moveOldPictures,()=>{});\n  keepPushFresh();")

# ------------------------------------------------------------------ forgotten password, e-mail
rep('<button type="button" class="quiz-back" id="authToggle">Hesabın yok mu? Kayıt ol</button>\n </form>',
    '<button type="button" class="quiz-back" id="authToggle">Hesabın yok mu? Kayıt ol</button>\n'
    '  <button type="button" class="quiz-back" id="authForgot">Şifremi unuttum</button>\n </form>\n'
    ' <form id="recoverForm" hidden>\n'
    '  <label>E-posta<input id="recoverEmail" type="email" autocomplete="email" inputmode="email" autocapitalize="none" spellcheck="false" required></label>\n'
    '  <button class="action" id="recoverSubmit">Sıfırlama bağlantısı gönder</button>\n'
    '  <button type="button" class="quiz-back" id="recoverBack">Girişe dön</button>\n </form>\n'
    ' <form id="resetForm" hidden>\n'
    '  <label>Yeni şifre<input id="resetPassword" type="password" autocomplete="new-password" minlength="8" maxlength="72" required></label>\n'
    '  <button class="action" id="resetSubmit">Şifreyi kaydet ve devam et</button>\n </form>')
rep('<details class="polaroid-tools"><summary>Şifreyi değiştir</summary>',
    '<details class="polaroid-tools"><summary>E-postayı değiştir</summary><form id="emailForm"><label>Yeni e-posta<input id="newEmail" type="email" autocomplete="email" inputmode="email" autocapitalize="none" spellcheck="false" required></label><button class="action">E-postayı güncelle</button></form></details>\n'
    '  <details class="polaroid-tools"><summary>Şifreyi değiştir</summary>')
rep("over_email_send_rate_limit:'Çok fazla deneme yapıldı. Biraz bekleyip tekrar dene.',",
    "over_email_send_rate_limit:'Kısa sürede çok fazla posta istendi. Bir saat kadar sonra tekrar dene.',email_address_not_authorized:'Sıfırlama postası şu an bu adrese gönderilemiyor. Günlüğü kuran kişiye haber ver.',otp_expired:'Bağlantının süresi dolmuş. Yeniden iste.',")
rep("let session=hosted?null:readSession();",
    """// Coming back from the link in a password mail: the address carries a short-lived sign-in.
const resetKey='ikimize-ait-yeni-sifre';
let arriving=false;
if(!hosted&&/(^|[#&])(type=recovery|error_code=)/.test(location.hash)){
 const link=new URLSearchParams(location.hash.slice(1));
 try{history.replaceState(null,'',location.pathname+location.search)}catch{}
 if(link.get('type')==='recovery'&&link.get('access_token')&&link.get('refresh_token')){
  arriving=true;
  (async()=>{
   try{
    const user=await authCall('user',undefined,link.get('access_token'),'GET');
    const next=normalSession({access_token:link.get('access_token'),refresh_token:link.get('refresh_token'),expires_in:link.get('expires_in'),user});
    if(!next)throw Error();
    writeSession(next);
    stash.set(resetKey,'1');
    stash.set(demoChoiceKey,'');
   }catch{stash.set(noticeKey,'Sıfırlama bağlantısı geçersiz ya da süresi dolmuş. “Şifremi unuttum” ile yenisini iste.')}
   location.reload();
  })();
 }else if(link.get('error_code'))stash.set(noticeKey,'Sıfırlama bağlantısı geçersiz ya da süresi dolmuş. “Şifremi unuttum” ile yenisini iste.');
}
let session=hosted||arriving?null:readSession();""")
rep(""" $('authForm').hidden=mode!=='auth';
 $('joinBox').hidden=mode!=='join';
 $('tryDemo').hidden=mode!=='auth';
 if(mode==='auth'){""",
""" $('authForm').hidden=mode!=='auth';
 $('joinBox').hidden=mode!=='join';
 $('recoverForm').hidden=mode!=='recover';
 $('resetForm').hidden=mode!=='reset';
 $('tryDemo').hidden=mode!=='auth';
 $('authForgot').hidden=registering;
 if(mode==='recover'){
  $('gateTitle').textContent='Şifreni sıfırla';
  $('gateHint').textContent='Kayıt olduğun e-postayı yaz; sana yeni şifre belirleyeceğin bir bağlantı gönderelim.';
 }else if(mode==='reset'){
  $('gateTitle').textContent='Yeni şifreni belirle';
  $('gateHint').textContent='Bağlantı doğrulandı'+(session?.user.email?' ('+session.user.email+')':'')+'. En az 8 karakterli yeni bir şifre seç.';
 }else if(mode==='auth'){""")
rep("registering?'E-postan yalnızca giriş için kullanılır; doğrulama postası gönderilmez. Şifreni unutursan e-postayla sıfırlanamaz, iyi sakla.':",
    "registering?'E-postanı doğru yazdığından emin ol: doğrulama postası gönderilmez, ama şifreni unutursan sıfırlama bağlantısı bu adrese gelir.':")
rep("""async function enterCloud(){
 if(entering)return;
 entering=true;
 try{
""","""async function enterCloud(){
 if(entering)return;
 if(stash.get(resetKey)){if($('resetForm').hidden){showGate('reset');$('resetPassword').focus()}return}
 entering=true;
 try{
""")
rep("$('gateSignOut').onclick=$('signOut').onclick=()=>signOut();",
"""$('gateSignOut').onclick=$('signOut').onclick=()=>signOut();
$('authForgot').onclick=()=>{$('recoverEmail').value=$('authEmail').value.trim();showGate('recover');$('recoverEmail').focus()};
$('recoverBack').onclick=()=>showGate('auth');
$('recoverForm').onsubmit=async event=>{
 event.preventDefault();
 if(gateBusy)return;
 setGateBusy(true);
 $('gateStatus').textContent='';
 try{
  await authCall('recover?redirect_to='+encodeURIComponent(location.origin+location.pathname),{email:$('recoverEmail').value.trim()});
  $('authEmail').value=$('recoverEmail').value.trim();
  showGate('auth','Bu adresle bir hesap varsa sıfırlama bağlantısı yola çıktı. Gelen kutuna (ve spam klasörüne) bak; bağlantıyı bu cihazda aç.');
 }catch(e){$('gateStatus').textContent=e.message}
 finally{setGateBusy(false)}
};
$('resetForm').onsubmit=async event=>{
 event.preventDefault();
 if(gateBusy)return;
 setGateBusy(true);
 $('gateStatus').textContent='';
 try{
  await authCall('user',{password:$('resetPassword').value},await freshToken(),'PUT');
  $('resetPassword').value='';
  stash.set(resetKey,'');
  setGateBusy(false);
  await enterCloud();
 }catch(e){$('gateStatus').textContent=e.code==='same_password'?'Bu zaten şimdiki şifren. Başka bir şifre seç.':e.message;setGateBusy(false)}
};
$('emailForm').onsubmit=async event=>{
 event.preventDefault();
 const button=$('emailForm').querySelector('button'),email=$('newEmail').value.trim();
 button.disabled=true;
 $('accountStatus').textContent='';
 try{
  const data=await authCall('user',{email},await freshToken(),'PUT');
  if(String(data?.email||'').toLowerCase()===email.toLowerCase()){
   const stored=readSession();
   if(stored&&stored.user.id===session.user.id){stored.user.email=data.email;writeSession(stored)}
   session.user.email=data.email;
   $('newEmail').value='';
   renderAccount();
   $('accountStatus').textContent='E-postan güncellendi. Bundan sonra bu adresle giriş yap.';
  }else $('accountStatus').textContent='Yeni adrese bir onay postası gönderildi. Postadaki bağlantıyı açınca e-postan değişir.';
 }catch(e){$('accountStatus').textContent=e.message}
 finally{button.disabled=false}
};""")
# ------------------------------------------------------------------ the public site is sign-in only
# On the real web address there is no "try it alone" mode, so none of its notices
# ("Deneme modu", "Kayıtlar bu tarayıcıda kalır", test tools) can appear there.
rep("const resetKey='ikimize-ait-yeni-sifre';", "const resetKey='ikimize-ait-yeni-sifre';\nconst liveSite=!hosted&&/^https?:$/.test(location.protocol)&&!['localhost','127.0.0.1'].includes(location.hostname);")
rep(" $('tryDemo').hidden=mode!=='auth';", " $('tryDemo').hidden=mode!=='auth'||liveSite;")
rep("if(pendingInvite||notice||(onTheWeb&&!stash.get(demoChoiceKey))){", "if(pendingInvite||notice||liveSite||(onTheWeb&&!stash.get(demoChoiceKey))){")
# ------------------------------------------------------------------ profile
rep('<div class="step">♡ Hesap ve bildirimler</div><h3>Bu cihaz</h3>\n  <p class="muted" id="accountInfo"></p>',
    '<div class="step">♡ Profilim</div><h3 id="profileTitle" tabindex="-1">Profil ve bildirimler</h3>\n  <p class="muted" id="accountInfo"></p>\n'
    '  <form id="profileForm" class="profile-form"><label>Adın<input id="profileName" type="text" maxlength="40" autocomplete="given-name" placeholder="Partnerinin seni gördüğü ad"></label>'
    '<label>Doğum tarihin<input id="profileBirthday" type="date" min="1900-01-01"></label><button class="action" id="profileSave">Profili kaydet</button><p class="creative-small" id="profileStatus" role="status"></p></form>\n'
    '  <p class="creative-small" id="partnerInfo"></p>')
rep('  <p class="creative-small" id="accountStatus" role="status"></p>',
    '  <p class="creative-small" id="accountStatus" role="status"></p>\n  <div class="account-row"><div><strong>Oturum</strong><p class="creative-small">Bu cihazdaki oturumu kapatır; günlüğünüz hesabında durur.</p></div><button type="button" class="quiz-back" id="profileSignOut">Çıkış yap</button></div>')
rep('<span id="cloudText"></span><button id="signOut" type="button">Çıkış yap</button>', '<span id="cloudText"></span><button id="profileOpen" type="button">Profilim</button><button id="signOut" type="button">Çıkış yap</button>')
rep(".account-row{display:flex;", ".profile-form{display:grid;grid-template-columns:1fr 1fr;gap:10px 14px;margin:10px 0 6px}.profile-form label{display:block;color:#684459;font-size:13px}.profile-form input{display:block;width:100%;margin-top:4px;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--white);color:var(--ink);font:inherit}.profile-form button{grid-column:1/-1;justify-self:start}.profile-form #profileStatus{grid-column:1/-1;margin:0;min-height:1.2em;font-weight:600;color:var(--wine)}@media(max-width:480px){.profile-form{grid-template-columns:1fr}}.account-row{display:flex;")
rep("$('cloudText').replaceChildren(element('b','Ortak günlük.'),' '+roleName(role)+' olarak bağlısın'+(session.user.email?' ('+session.user.email+')':'')+'. Yazdıkların partnerinle paylaşılır.');",
    "$('cloudText').replaceChildren(element('b',cloudStatus?.name||roleName(role)),session.user.email?' · '+session.user.email:'');")
rep(" $('accountInfo').textContent=(session.user.email||'Hesabın')+' · '+roleName(role)+' olarak bağlısın.';",
    """ $('accountInfo').textContent='E-posta: '+(session.user.email||'—')+' · Günlükteki yerin: '+roleName(role);
 if(document.activeElement!==$('profileName')&&document.activeElement!==$('profileBirthday')&&!profileBusy){
  $('profileName').value=cloudStatus?.name||'';
  $('profileBirthday').value=cloudStatus?.birthday||'';
  $('profileBirthday').max=today||'';
 }
 const other=cloudStatus?.partner;
 $('partnerInfo').textContent=!other?'':'Partnerin: '+(other.name||'adını henüz yazmadı')+(dayIsValid(other.birthday)&&today?' · doğum günü '+new Date(other.birthday+'T12:00:00').toLocaleDateString('tr-TR',{day:'numeric',month:'long'})+(birthdayIn(other.birthday,today)===0?' (bugün 🎂)':' ('+birthdayIn(other.birthday,today)+' gün kaldı)'):' · doğum gününü henüz yazmadı')+'. Doğum günü yaklaşınca ikinize de haber veririz.';""")
rep("function closeTogetherForm(){", """let profileBusy=false;
const birthdayIn=(day,now)=>{let year=Number(now.slice(0,4));if(anniversary(year,day)<dayNumber(now))year++;return anniversary(year,day)-dayNumber(now)};
function closeTogetherForm(){""")
rep("$('gateSignOut').onclick=$('signOut').onclick=()=>signOut();", """$('gateSignOut').onclick=$('signOut').onclick=$('profileSignOut').onclick=()=>signOut();
$('profileOpen').onclick=()=>{$('togetherTab').click();$('accountCard').scrollIntoView({block:'start'});$('profileTitle').focus({preventScroll:true})};
$('profileForm').onsubmit=async event=>{
 event.preventDefault();
 const birthday=$('profileBirthday').value;
 if(birthday&&(!dayIsValid(birthday)||birthday>today)){$('profileStatus').textContent='Doğum tarihi bugünden ileri olamaz.';return}
 profileBusy=true;
 $('profileSave').disabled=true;
 $('profileSave').textContent='Kaydediliyor…';
 $('profileStatus').textContent='';
 try{
  const status=await rpc('ia_profile_set',{p_name:$('profileName').value,p_birthday:birthday});
  cloudStatus={...cloudStatus,...status};
  $('profileStatus').textContent='✓ Profilin kaydedildi.';
 }catch(e){$('profileStatus').textContent=e.message}
 finally{profileBusy=false;$('profileSave').disabled=false;$('profileSave').textContent='Profili kaydet';renderBanner()}
};""")
# ------------------------------------------------------------------ profile is a page of its own; invites by code only
rep('<button id="togetherTab" role="tab" aria-controls="togetherPane" aria-selected="false" tabindex="-1">Birlikte</button></nav>',
    '<button id="togetherTab" role="tab" aria-controls="togetherPane" aria-selected="false" tabindex="-1">Birlikte</button>'
    '<button id="profileTab" role="tab" aria-controls="profilePane" aria-selected="false" tabindex="-1" hidden>Profilim</button></nav>')
rep('id="backupStatus" role="status"></p></section>\n</section>\n<dialog id="relayDialog"',
    'id="backupStatus" role="status"></p></section>\n</section>\n'
    '<section id="profilePane" role="tabpanel" aria-labelledby="profileTab" hidden>\n'
    ' <div class="responses-head"><div class="kicker">♡ Hesabın</div><h2>Profilim</h2></div>\n</section>\n<dialog id="relayDialog"')
rep("const tabs=[$('todayTab'),$('responsesTab'),$('skyTab'),$('togetherTab')];",
    "$('profilePane').append($('accountCard'));\n$('profileTab').hidden=!cloudMode;\nconst tabs=[$('todayTab'),$('responsesTab'),$('skyTab'),$('togetherTab'),...(cloudMode?[$('profileTab')]:[])];")
rep('<div class="step">♡ Profilim</div><h3 id="profileTitle" tabindex="-1">Profil ve bildirimler</h3>', '<div class="step">♡ Sen</div><h3 id="profileTitle" tabindex="-1">Bilgilerin ve bildirimler</h3>')
rep("  $('cloudBanner').hidden=!ready;\n", "  $('cloudBanner').hidden=true;\n")
rep("$('profileOpen').onclick=()=>{$('togetherTab').click();$('accountCard').scrollIntoView({block:'start'});$('profileTitle').focus({preventScroll:true})};", "$('profileOpen').onclick=()=>$('profileTab').click();")
rep(".top nav button{padding:6px 4px;white-space:nowrap}", ".top nav button{padding:6px 4px;white-space:nowrap}.top nav button[hidden]{display:none}@media(max-width:400px){.top nav{gap:2px}.top nav button{font-size:12px;padding:6px 3px}}")
rep('<b>Partnerin henüz katılmadı.</b> Ona bu kodu ya da bağlantıyı gönder; kayıt olunca doğrudan bu günlüğe katılır.<br>Davet kodu: <code id="inviteCode"></code><input id="inviteLink" type="text" readonly aria-label="Davet bağlantısı"><div class="extra-actions"><button type="button" class="quiz-back" id="copyInvite">Bağlantıyı kopyala</button><button type="button" class="quiz-back" id="copyCode">Kodu kopyala</button></div>',
    '<b>Partnerin henüz katılmadı.</b> Ona bu kodu gönder; kayıt olduktan sonra kodu yazarak günlüğe katılır.<br>Davet kodu: <code id="inviteCode"></code><div class="extra-actions"><button type="button" class="quiz-back" id="copyCode">Kodu kopyala</button></div>')
rep("   $('inviteLink').value=inviteUrl(code);\n", "")
rep("catch{$('inviteLink').select();$('inviteStatus').textContent='Kopyalanamadı; bağlantıyı seçip elle kopyala.'}", "catch{$('inviteStatus').textContent='Kopyalanamadı; kodu elle yaz.'}")
rep("$('copyInvite').onclick=()=>copyText($('inviteLink').value,'Bağlantı kopyalandı.');\n", "")
# opening the profile page fetches both profiles afresh, so what the partner just saved shows up
rep("$('profileOpen').onclick=()=>$('profileTab').click();", "$('profileOpen').onclick=()=>$('profileTab').click();\n$('profileTab').addEventListener('click',async()=>{try{const status=await rpc('ia_status');if(status.member){cloudStatus={...cloudStatus,...status};renderBanner()}}catch{}});")
# ------------------------------------------------------------------ header: drawn logo, underlined tabs
rep('<div class="brand"><span aria-hidden="true">♡</span> İkimize Ait</div>',
    '<div class="brand"><span aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20.3C5.4 15.6 3 12.4 3 9.1 3 6.5 5 4.6 7.4 4.6c1.8 0 3.5 1 4.6 2.8 1.1-1.8 2.8-2.8 4.6-2.8C19 4.6 21 6.5 21 9.1c0 3.3-2.4 6.5-9 11.2z"/></svg></span>İkimize Ait</div>')
rep('</style>',
    '.brand{gap:10px;letter-spacing:-.01em}.brand span{flex:none;line-height:0;font-size:0;background:linear-gradient(140deg,#f7cfe2,#ecc0dc)}.brand span svg{width:56%;height:56%;display:block}'
    '.top nav{display:flex;align-items:stretch;gap:2px}'
    '.top nav button{position:relative;background:none;border-radius:10px;padding:10px 12px;min-height:44px;color:var(--sub);font-size:14px;font-weight:500;white-space:nowrap;transition:color .2s}'
    '.top nav button::after{content:"";position:absolute;left:12px;right:12px;bottom:3px;height:3px;border-radius:3px;background:var(--wine);transform:scaleX(0);transition:transform .25s ease}'
    '.top nav button[aria-selected=true]{background:none;color:var(--wine);font-weight:700}.top nav button[aria-selected=true]::after{transform:scaleX(1)}'
    '.top nav button:focus-visible{outline:2px solid var(--wine);outline-offset:-2px}@media(hover:hover){.top nav button:hover{color:var(--ink)}}'
    '@media(max-width:560px){.top{padding:10px 0 0;gap:4px}.top nav{width:100%;justify-content:space-between;gap:0;margin:0 -6px;width:calc(100% + 12px)}.top nav button{flex:1 1 auto;padding:9px 6px;font-size:13.5px}.top nav button::after{left:6px;right:6px;bottom:0}}'
    '@media(max-width:400px){.top nav button{font-size:12.5px;padding:9px 3px}.top nav button::after{left:3px;right:3px}}@media(max-width:340px){.top nav button{font-size:11.5px}}'
    '</style>')
# ------------------------------------------------------------------ the bell: what was sent, and where it leads
rep('</svg></span>İkimize Ait</div>',
    '</svg></span>İkimize Ait</div>'
    '<button type="button" id="bell" class="bell" aria-label="Bildirimler" aria-expanded="false" aria-controls="inbox" hidden>'
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9.5a6 6 0 0 1 12 0c0 5 2 6.2 2 6.2H4s2-1.2 2-6.2z"/><path d="M10 19a2.2 2.2 0 0 0 4 0"/></svg>'
    '<span id="bellCount" hidden></span></button>'
    '<div id="inbox" class="inbox" role="dialog" aria-label="Bildirimler" hidden><div class="inbox-head">Bildirimler</div><div id="inboxList"></div></div>')
rep('</style>',
    '.bell{position:absolute;top:8px;right:0;width:44px;height:44px;display:grid;place-items:center;border:0;border-radius:50%;background:none;color:var(--wine);cursor:pointer}.bell[hidden],.inbox[hidden]{display:none}.bell svg{width:24px;height:24px}'
    '.bell[aria-expanded=true]{background:var(--rose)}@media(hover:hover){.bell:hover{background:var(--rose)}}@media(min-width:561px){.bell{position:static;order:3;flex:none}}'
    '#bellCount{position:absolute;top:5px;right:4px;min-width:18px;height:18px;padding:0 5px;border-radius:9px;background:#d6456f;color:#fff;font:700 11px/18px system-ui,sans-serif;text-align:center;box-shadow:0 0 0 2px #fff6fa}'
    '.inbox{position:absolute;top:calc(100% - 4px);right:0;z-index:30;width:min(340px,calc(100vw - 28px));max-height:min(70vh,460px);overflow:auto;background:#fff;border:1px solid var(--line);border-radius:16px;box-shadow:0 18px 44px #5a254b2e;animation:ia-rise .22s both}'
    '.inbox-head{position:sticky;top:0;background:#fff;padding:13px 16px 9px;font:700 15px var(--serif);color:var(--ink);border-bottom:1px solid var(--line)}'
    '.inbox-item{display:flex;gap:11px;align-items:flex-start;width:100%;padding:12px 16px;border:0;border-bottom:1px solid #f4e6ee;background:none;text-align:left;color:var(--ink);font:inherit;font-size:14px;line-height:1.35;cursor:pointer}.inbox-item:last-child{border-bottom:0}'
    '.inbox-item .dot{flex:none;width:8px;height:8px;margin-top:6px;border-radius:50%;background:transparent}.inbox-item.new .dot{background:#d6456f}.inbox-item.new{background:#fff5fa}.inbox-item small{display:block;margin-top:3px;color:var(--sub);font-size:12px}'
    '@media(hover:hover){.inbox-item:hover{background:#fbeaf3}}.inbox-empty{padding:22px 16px;color:var(--sub);font-size:14px;text-align:center}.gated .bell,.gated .inbox{display:none!important}'
    '</style>')
rep("  if('since' in data)since=dayIsValid(data.since)?data.since:'';\n", "  if('since' in data)since=dayIsValid(data.since)?data.since:'';\n  if(Number.isInteger(data.unread)){unread=data.unread;renderBell()}\n")
rep("let profileBusy=false;", """let profileBusy=false;
// the bell: every notice the server sent this person, and the page each one belongs to
let unread=0;
const inboxRoutes={flow:['responsesTab'],note:['responsesTab'],song:['responsesTab'],remind:['todayTab','dailyFlow'],special:['todayTab','together'],capsule:['togetherTab','capsuleSection'],relay:['togetherTab','relayList'],relayDone:['togetherTab','relayList'],birthday:['profileTab']};
function goTo(kind){
 const [tabId,target]=inboxRoutes[kind]||['todayTab'];
 closeInbox();
 $(tabId).click();
 if(target&&$(target))$(target).scrollIntoView({block:'center'});else scrollTo(0,0);
}
function renderBell(){
 $('bell').hidden=!cloudMode||!ready;
 $('bellCount').hidden=!unread;
 $('bellCount').textContent=unread>9?'9+':String(unread);
 $('bell').setAttribute('aria-label',unread?'Bildirimler, '+unread+' yeni':'Bildirimler');
}
function ago(stamp){
 const minutes=Math.max(0,Math.round((Date.now()-Date.parse(stamp))/60000));
 if(minutes<1)return 'az önce';
 if(minutes<60)return minutes+' dk önce';
 if(minutes<1440)return Math.floor(minutes/60)+' sa önce';
 if(minutes<2880)return 'dün';
 return new Date(stamp).toLocaleDateString('tr-TR',{day:'numeric',month:'long'});
}
function closeInbox(){$('inbox').hidden=true;$('bell').setAttribute('aria-expanded','false')}
async function openInbox(){
 $('inbox').hidden=false;
 $('bell').setAttribute('aria-expanded','true');
 $('inboxList').replaceChildren(element('p','Yükleniyor…','inbox-empty'));
 try{
  const data=await rpc('ia_inbox');
  $('inboxList').replaceChildren(...(data.items.length?data.items.map(item=>{
   const row=document.createElement('button');
   row.type='button';
   row.className='inbox-item'+(item.read?'':' new');
   const words=document.createElement('span');
   words.append(item.body,element('small',ago(item.at)));
   row.append(element('span','','dot'),words);
   row.onclick=()=>goTo(item.kind);
   return row;
  }):[element('p','Henüz bildirim yok. Partnerin bir şey paylaşınca burada görünür.','inbox-empty')]));
  if(data.unread){await rpc('ia_inbox_read');unread=0;renderBell()}
 }catch(e){$('inboxList').replaceChildren(element('p',e.message,'inbox-empty'))}
}""")
rep("$('profileOpen').onclick=()=>$('profileTab').click();", """$('profileOpen').onclick=()=>$('profileTab').click();
$('bell').onclick=()=>$('inbox').hidden?openInbox():closeInbox();
document.addEventListener('click',event=>{if(!$('inbox').hidden&&!$('inbox').contains(event.target)&&!$('bell').contains(event.target))closeInbox()});
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!$('inbox').hidden){closeInbox();$('bell').focus()}});
// a tapped notification brings the page to the place it is about
try{navigator.serviceWorker?.addEventListener('message',event=>{if(event.data?.go&&ready&&cloudStatus?.member)goTo(String(event.data.go))})}catch{}""")
rep("let session=hosted||arriving?null:readSession();", "const tappedNotice=hosted?'':/^#bildirim=([A-Za-z]{1,20})$/.exec(location.hash)?.[1]||'';\nif(tappedNotice)try{history.replaceState(null,'',location.pathname+location.search)}catch{}\nlet tappedPending=tappedNotice;\nlet session=hosted||arriving?null:readSession();")
rep("  await refresh(true);\n  Promise.resolve(cloudPull()).then(moveOldPictures,()=>{});", "  await refresh(true);\n  renderBell();\n  if(tappedPending){const kind=tappedPending;tappedPending='';goTo(kind)}\n  Promise.resolve(cloudPull()).then(moveOldPictures,()=>{});")
# backup and restore live on the profile page for signed-in people
rep("$('profilePane').append($('accountCard'));", "$('profilePane').append($('accountCard'));\nif(cloudMode)$('profilePane').append($('exportJournal').closest('section'));")
# ------------------------------------------------------------------ phones: the menu is a floating bar at the bottom
ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>'
SHORT = {'Yanıtlarımız': 'Yanıtlar', 'Gökyüzümüz': 'Gökyüzü', 'Profilim': 'Profil'}
for tab_id, label, shape in (
    ('todayTab', 'Bugün', '<rect x="3.5" y="5" width="17" height="15" rx="3.5"/><path d="M8 3v4M16 3v4M3.5 10h17"/><path d="M12 17.2c-2.3-1.6-3.1-2.6-3.1-3.6 0-.9.7-1.5 1.5-1.5.6 0 1.2.3 1.6.9.4-.6 1-.9 1.6-.9.8 0 1.5.6 1.5 1.5 0 1-.8 2-3.1 3.6z"/>'),
    ('responsesTab', 'Yanıtlarımız', '<path d="M4 6.5A2.5 2.5 0 0 1 6.5 4h8A2.5 2.5 0 0 1 17 6.5v4A2.5 2.5 0 0 1 14.500 13H9l-3.500 3v-3.100A2.500 2.500 0 0 1 4 10.500z"/><path d="M17 9h.5A2.500 2.500 0 0 1 20 11.500v3.400a2.500 2.500 0 0 1-1.500 2.300V20l-3-2.500H12"/>'),
    ('skyTab', 'Gökyüzümüz', '<path d="M12 3.500l2.300 5 5.400.600-4 3.700 1.100 5.400L12 15.500l-4.800 2.700 1.100-5.400-4-3.700 5.400-.600z"/>'),
    ('togetherTab', 'Birlikte', '<path d="M12 20c-5.800-4.200-8-7-8-10a4 4 0 0 1 8-1.500A4 4 0 0 1 20 10c0 3-2.200 5.800-8 10z"/>'),
    ('profileTab', 'Profilim', '<circle cx="12" cy="8.500" r="3.700"/><path d="M4.800 20c.700-3.600 3.600-5.500 7.200-5.500s6.500 1.900 7.200 5.500"/>'),
):
    rep('<button id="%s" role="tab"' % tab_id, '<button id="%s" role="tab"' % tab_id)   # must exist exactly once
    old = s[s.index('<button id="%s" role="tab"' % tab_id):]
    old = old[:old.index('</button>') + 9]
    assert old.endswith('>' + label + '</button>'), old
    rep(old, old[:-len(label + '</button>')] + (ICON % shape) + '<span data-short="' + SHORT.get(label, label) + '">' + label + '</span></button>')
rep('</style>',
    '.top nav button svg{display:none}'
    '@media(max-width:560px){'
    '.top{-webkit-backdrop-filter:none;backdrop-filter:none;background:#fff6fa;min-height:0;padding:9px 0 9px;border-bottom:1px solid var(--line)}.bell{top:5px}'
    '.top nav{position:fixed;left:max(12px,env(safe-area-inset-left));right:max(12px,env(safe-area-inset-right));bottom:calc(10px + env(safe-area-inset-bottom));z-index:40;width:auto;margin:0;padding:6px;gap:2px;justify-content:space-between;background:#3f1d37f2;border-radius:26px;box-shadow:0 12px 30px #3a14304d,0 0 0 1px #ffffff14 inset;-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px)}'
    '.top nav button{flex:1 1 0;min-width:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;min-height:50px;padding:6px 2px;border-radius:20px;color:#e3c6d8;font-size:10.5px;font-weight:500;letter-spacing:0;transition:background .2s,color .2s}'
    '.top nav button svg{display:block;width:22px;height:22px}.top nav button span{font-size:0}.top nav button span::after{content:attr(data-short);font-size:10.5px}.top nav button::after{display:none}'
    '.top nav button[aria-selected=true]{background:#fff;color:var(--wine);font-weight:700}.top nav button:focus-visible{outline:2px solid #fff;outline-offset:-3px}'
    'body{padding-bottom:calc(92px + env(safe-area-inset-bottom))}.gated~*{}'
    '}@media(max-width:560px) and (hover:hover){.top nav button:hover{color:#fff}.top nav button[aria-selected=true]:hover{color:var(--wine)}}'
    ''
    '</style>')
open(dst, 'w', encoding='utf-8').write(s)
print('extras ok', len(s))
