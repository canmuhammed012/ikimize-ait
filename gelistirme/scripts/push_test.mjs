// Tests the notification sender exactly as deployed: its encryption against the
// RFC 8291 worked example, then the whole request path against the local database,
// with a stand-in push service that decrypts what it receives like a phone would.
import fs from 'node:fs';
import http from 'node:http';
process.env.SUPABASE_URL='http://127.0.0.1:8787';
process.env.SUPABASE_SERVICE_ROLE_KEY='service-role-test';
globalThis.Deno={env:{get:k=>process.env[k]},serve(){}};
fs.writeFileSync('/tmp/ia-notify.mjs',fs.readFileSync('/home/claude/backend/ia-notify/index.ts','utf8')+'\nexport { encrypt, handler, vapidHeader };\n');
const {encrypt,handler}=await import('/tmp/ia-notify.mjs');
let fails=0;
const check=(name,ok,extra='')=>{if(!ok)fails++;console.log((ok?'PASS ':'FAIL ')+name+(extra&&!ok?' — '+extra:''))};
const b64=bytes=>Buffer.from(bytes).toString('base64url');
const un=text=>new Uint8Array(Buffer.from(text,'base64url'));
const enc=new TextEncoder();
const concat=(...p)=>new Uint8Array(Buffer.concat(p.map(x=>Buffer.from(x))));
async function hkdf(salt,ikm,info,len){const k=await crypto.subtle.importKey('raw',ikm,'HKDF',false,['deriveBits']);return new Uint8Array(await crypto.subtle.deriveBits({name:'HKDF',hash:'SHA-256',salt,info},k,len*8))}
// independent receiver side of RFC 8291
async function decrypt(body,privateJwk,publicRaw,auth){
  const salt=body.slice(0,16),idlen=body[20],senderPublic=body.slice(21,21+idlen),sealed=body.slice(21+idlen);
  const priv=await crypto.subtle.importKey('jwk',privateJwk,{name:'ECDH',namedCurve:'P-256'},false,['deriveBits']);
  const pub=await crypto.subtle.importKey('raw',senderPublic,{name:'ECDH',namedCurve:'P-256'},false,[]);
  const shared=new Uint8Array(await crypto.subtle.deriveBits({name:'ECDH',public:pub},priv,256));
  const ikm=await hkdf(auth,shared,concat(enc.encode('WebPush: info\0'),publicRaw,senderPublic),32);
  const cek=await hkdf(salt,ikm,enc.encode('Content-Encoding: aes128gcm\0'),16);
  const nonce=await hkdf(salt,ikm,enc.encode('Content-Encoding: nonce\0'),12);
  const aes=await crypto.subtle.importKey('raw',cek,'AES-GCM',false,['decrypt']);
  const plain=new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:nonce},aes,sealed));
  return {text:new TextDecoder().decode(plain.slice(0,plain.lastIndexOf(2))),recordSize:new DataView(body.buffer,body.byteOffset+16,4).getUint32(0)};
}

// ---- RFC 8291, section 5 / appendix A
const v={plain:'When I grow up, I want to be a watermelon',asPriv:'yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw',asPub:'BP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A8',uaPriv:'q1dXpw3UpT5VOmu_cf_v6ih07Aems3njxI-JWgLcM94',uaPub:'BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4',auth:'BTBZMqHH6r4Tts7J_aSIgg',salt:'DGv6ra1nlYgDCS1FRnbzlw',
  out:'DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN'};
const jwk=(priv,pub)=>{const raw=un(pub);return {kty:'EC',crv:'P-256',d:priv,x:b64(raw.slice(1,33)),y:b64(raw.slice(33,65))}};
const fixedKeys={privateKey:await crypto.subtle.importKey('jwk',jwk(v.asPriv,v.asPub),{name:'ECDH',namedCurve:'P-256'},true,['deriveBits']),publicKey:await crypto.subtle.importKey('raw',un(v.asPub),{name:'ECDH',namedCurve:'P-256'},true,[])};
const produced=await encrypt(enc.encode(v.plain),v.uaPub,v.auth,{salt:un(v.salt),keys:fixedKeys});
check('encryption reproduces the RFC 8291 example byte for byte',b64(produced)===v.out,b64(produced));
const back=await decrypt(produced,jwk(v.uaPriv,v.uaPub),un(v.uaPub),un(v.auth));
check('a receiver can read it back',back.text===v.plain&&back.recordSize===4096,JSON.stringify(back));

// ---- whole path
const post=async(path,body,token)=>{const r=await fetch('http://127.0.0.1:8787'+path,{method:'POST',headers:{'Content-Type':'application/json',apikey:'k',...(token?{Authorization:'Bearer '+token}:{})},body:typeof body==='string'?body:JSON.stringify(body)});const t=await r.text();return [r.status,t?JSON.parse(t):null]};
const sql=text=>post('/__sql',text);
await sql('truncate public.ia_spaces cascade; truncate auth.users cascade; truncate public.ia_push, public.ia_config, public.ia_notified');
const signup=async email=>(await post('/auth/v1/signup',{email,password:'deneme-parola-1'}))[1].access_token;
const [A,B,C]=[await signup('a@p.local'),await signup('b@p.local'),await signup('c@p.local')];
const code=(await post('/rest/v1/rpc/ia_create',{},A))[1].invite;
await post('/rest/v1/rpc/ia_join',{p_code:code},B);

// B's phone: a real key pair, and a stand-in push service that behaves like Apple's
const phone=await crypto.subtle.generateKey({name:'ECDH',namedCurve:'P-256'},true,['deriveBits']);
const phonePublic=new Uint8Array(await crypto.subtle.exportKey('raw',phone.publicKey));
const phonePrivate=await crypto.subtle.exportKey('jwk',phone.privateKey);
const phoneAuth=crypto.getRandomValues(new Uint8Array(16));
const received=[];
const service=http.createServer((req,res)=>{const chunks=[];req.on('data',c=>chunks.push(c));req.on('end',async()=>{
  if(req.url==='/gone'){res.writeHead(410);return res.end()}
  try{
    const m=/^vapid t=([^,]+), k=(.+)$/.exec(req.headers.authorization||'');
    const [h,c,sig]=m[1].split('.');
    const key=await crypto.subtle.importKey('raw',un(m[2]),{name:'ECDSA',namedCurve:'P-256'},false,['verify']);
    const signed=await crypto.subtle.verify({name:'ECDSA',hash:'SHA-256'},key,un(sig),enc.encode(h+'.'+c));
    const claims=JSON.parse(Buffer.from(c,'base64url'));
    const message=await decrypt(new Uint8Array(Buffer.concat(chunks)),phonePrivate,phonePublic,phoneAuth);
    received.push({signed,claims,key:m[2],headers:req.headers,message:JSON.parse(message.text)});
    res.writeHead(201);res.end();
  }catch(e){received.push({error:String(e)});res.writeHead(400);res.end()}
})});
await new Promise(r=>service.listen(8799,'127.0.0.1',r));

let [s,j]=await post('/rest/v1/rpc/ia_push_save',{p_endpoint:'https://web.push.apple.com/ornek-abone-kimligi',p_p256dh:b64(phonePublic),p_auth:b64(phoneAuth)},B);
check('a device can register for notifications',s===200&&j===true,JSON.stringify(j));
[s,j]=await post('/rest/v1/rpc/ia_push_save',{p_endpoint:'javascript:alert(1)',p_p256dh:b64(phonePublic),p_auth:b64(phoneAuth)},B);
check('a bogus endpoint is refused',s===400,JSON.stringify(j));
[s,j]=await post('/rest/v1/rpc/ia_push_save',{p_endpoint:'https://x.example/abcdefghij',p_p256dh:b64(phonePublic),p_auth:b64(phoneAuth)});
check('signed-out registration refused',s===401,JSON.stringify(j));
[s,j]=await post('/rest/v1/rpc/ia_push_plan',{p_user:'00000000-0000-0000-0000-000000000000',p_kind:'flow'},A);
check('a signed-in person cannot call the server-only planner',s===401,JSON.stringify(j));
[s,j]=await post('/rest/v1/rpc/ia_vapid',{},A);
check('a signed-in person cannot read the signing key',s===401,JSON.stringify(j));
[s,j]=await post('/rest/v1/rpc/ia_push_remove',{p_endpoint:'https://web.push.apple.com/ornek-abone-kimligi'},A);
check('one person cannot remove the other\'s device',j===false,JSON.stringify(j));
// point B's subscription at the stand-in service (the page can only register https endpoints)
await sql("update public.ia_push set endpoint='http://127.0.0.1:8799/push/b'");
await sql("insert into public.ia_push(endpoint,user_id,p256dh,auth) select 'http://127.0.0.1:8799/gone', user_id, p256dh, auth from public.ia_push");

const ask=async(body,token)=>{const r=await handler(new Request('http://fn/',{method:'POST',headers:token?{Authorization:'Bearer '+token}:{},body:JSON.stringify(body)}));return [r.status,await r.json()]};
[s,j]=await ask({action:'key'},null); check('no token → 401',s===401);
[s,j]=await ask({action:'key'},'acc-uydurma'); check('forged token → 401',s===401);
[s,j]=await ask({action:'key'},A); const publicKey=j.publicKey;
check('first call makes a public key',s===200&&un(publicKey).length===65&&un(publicKey)[0]===4,JSON.stringify(j));
[s,j]=await ask({action:'key'},B); check('the key is stable afterwards',j.publicKey===publicKey);
const pre=await handler(new Request('http://fn/',{method:'OPTIONS'}));
check('browser pre-flight allowed',pre.status===204&&pre.headers.get('Access-Control-Allow-Origin')==='*');
[s,j]=await ask({action:'notify',kind:'hack'},A); check('unknown kind sends nothing',s===200&&j.sent===0&&j.why==='unknown-kind',JSON.stringify(j));
[s,j]=await ask({action:'notify',kind:'flow'},C); check('someone without a journal sends nothing',j.sent===0&&j.why==='no-journal',JSON.stringify(j));
[s,j]=await ask({action:'notify',kind:'flow'},A);
check('Tilki finishing notifies Tavşan\'s device',s===200&&j.sent===1&&j.devices===2,JSON.stringify(j));
const got=received[0]||{};
check('the phone can decrypt it and reads the right words',got.message?.body==='Sevgilin bugünün sayfasını tamamladı. Sıra sende ♡'&&got.message?.title==='Sayfası tamam ✨'&&got.message?.tag==='flow',JSON.stringify(got));
check('the sender proves itself with the published key',got.signed===true&&got.key===publicKey&&got.claims?.aud==='http://127.0.0.1:8799'&&got.claims?.sub.startsWith('mailto:')&&got.claims.exp-Date.now()/1000<24*3600&&got.claims.exp>Date.now()/1000,JSON.stringify(got.claims));
check('standard push headers present',got.headers?.['content-encoding']==='aes128gcm'&&got.headers?.ttl==='86400');
const left=await fetch('http://127.0.0.1:8787/__sql',{method:'POST',body:"do $$ begin if (select count(*) from public.ia_push)<>1 then raise exception 'expected 1'; end if; end $$"});
check('a device that reports "gone" is forgotten',(await left.json()).ok===true);
[s,j]=await ask({action:'notify',kind:'flow'},A); check('same kind again today sends nothing',j.sent===0&&j.why==='already-today',JSON.stringify(j));
[s,j]=await ask({action:'notify',kind:'note'},A); check('a different kind still goes out',j.sent===1&&received[1]?.message.body==='Sevgilin sana küçük bir not bıraktı ♡',JSON.stringify(j));
[s,j]=await ask({action:'notify',kind:'flow'},B); check('Tavşan finishing with no Tilki device: nothing to send',j.sent===0&&j.why==='no-device',JSON.stringify(j));
// ---- evening reminder
await sql("insert into public.ia_config(key,value) values ('cron','{\"secret\":\"deneme-zamanlayici-sirri\"}') on conflict (key) do update set value=excluded.value");
const round=async secret=>{const r=await handler(new Request('http://fn/',{method:'POST',body:JSON.stringify({action:'remind',secret})}));return [r.status,await r.json()]};
[s,j]=await round('yanlis'); check('evening round refuses a wrong secret',s===401,JSON.stringify(j));
[s,j]=await round(); check('evening round refuses a missing secret',s===401,JSON.stringify(j));
received.length=0;
[s,j]=await round('deneme-zamanlayici-sirri');
check('evening round reminds the one person with a device and an open page',s===200&&j.sent===1&&j.people===1&&received[0]?.message.body==='Bugünün sayfası seni bekliyor ♡'&&received[0].message.tag==='remind',JSON.stringify([j,received[0]?.message]));
[s,j]=await round('deneme-zamanlayici-sirri'); check('nobody is reminded twice in one day',j.sent===0&&j.people===0,JSON.stringify(j));
await sql("delete from public.ia_notified where kind='remind'");
await post('/rest/v1/rpc/ia_set_remind',{p_on:false},B);
[s,j]=await round('deneme-zamanlayici-sirri'); check('a person who switched reminders off is left alone',j.people===0,JSON.stringify(j));
await post('/rest/v1/rpc/ia_set_remind',{p_on:true},B);
// Tilki finishes the six required steps; Tavşan's reminder then says so
const day=(await post('/rest/v1/rpc/ia_journal',{},A))[1].today;
const finish=async token=>{const who=(await post('/rest/v1/rpc/ia_status',{},token))[1].person;
  for(const [f,v] of [['mood','mutlu'],['answer','cevap'],['note','not'],['choice','0123']])await post('/rest/v1/rpc/ia_save',{p_day:day,p_field:f,p_value:v},token);
  await post('/rest/v1/rpc/ia_put',{p_record:{id:day+'/'+who+'/photo',kind:'photo',day,person:who,caption:''},p_blob:'data:image/jpeg;base64,QUJD'},token);
  await post('/rest/v1/rpc/ia_put',{p_record:{id:day+'/'+who+'/sketch',kind:'sketch',day,person:who,strokes:[[[1,1],[2,2]]]}},token)};
await finish(A);
received.length=0;
[s,j]=await round('deneme-zamanlayici-sirri');
check('the reminder mentions that the partner has finished',j.sent===1&&received[0]?.message.body==='Sevgilin bugünün sayfasını tamamladı; seninki seni bekliyor ♡',JSON.stringify([j,received[0]?.message]));
await sql("delete from public.ia_notified where kind='remind'");
await finish(B);
[s,j]=await round('deneme-zamanlayici-sirri'); check('a finished page gets no reminder (the song is optional)',j.people===0,JSON.stringify(j));
// ---- morning round: anniversaries
await sql("delete from public.ia_notified; update public.ia_spaces set since = (public.ia_today() - interval '2 years')::date");
received.length=0;
const act=async(action,secret)=>{const r=await handler(new Request('http://fn/',{method:'POST',body:JSON.stringify({action,secret})}));return [r.status,await r.json()]};
[s,j]=await act('special','yanlis'); check('morning round refuses a wrong secret',s===401,JSON.stringify(j));
[s,j]=await act('special','deneme-zamanlayici-sirri');
check('morning round delivers the anniversary to the device',s===200&&j.sent===1&&received[0]?.message.body==='Bugün 2. yıl dönümünüz. İyi ki ♡'&&received[0].message.tag==='special',JSON.stringify([j,received[0]?.message]));
[s,j]=await act('special','deneme-zamanlayici-sirri'); check('and only once',j.sent===0&&j.people===0,JSON.stringify(j));
// ---- file storage through the function's own key
[s,j]=await act('selftest','yanlis'); check('storage self-test refuses a wrong secret',s===401,JSON.stringify(j));
[s,j]=await act('selftest','deneme-zamanlayici-sirri');
check('storage self-test: written, read back the same, removed, gone',s===200&&j.put===200&&j.get===200&&j.same===true&&j.removed===200&&j.after===400,JSON.stringify(j));
await sql("insert into storage.objects(bucket_id,name,metadata,created_at,data) values ('ia-media','00000000-0000-0000-0000-000000000000/11111111-1111-1111-1111-111111111111.jpg','{\"size\":3}',now() - interval '1 day','abc'), ('ia-media','00000000-0000-0000-0000-000000000000/22222222-2222-2222-2222-222222222222.jpg','{\"size\":3}',now(),'abc')");
[s,j]=await act('sweep','yanlis'); check('sweep refuses a wrong secret',s===401,JSON.stringify(j));
[s,j]=await act('sweep','deneme-zamanlayici-sirri'); check('sweep removes the old unattached file',s===200&&j.removed===1,JSON.stringify(j));
[s,j]=await act('sweep','deneme-zamanlayici-sirri'); check('and leaves the fresh one alone',j.removed===0,JSON.stringify(j));
await sql('truncate storage.objects');
service.close();
await sql('truncate public.ia_spaces cascade; truncate auth.users cascade; truncate public.ia_push, public.ia_config, public.ia_notified');
console.log(fails?'FAILURES: '+fails:'ALL PASSED');
process.exit(fails?1:0);
