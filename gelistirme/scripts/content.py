"""Round 6: a year of daily content. Quotes, questions and quiz come from a content
set; each day is dealt at random and nothing comes up twice until the set runs out.
usage: content.py <in.html> <out.html> <bank.json>"""
import sys, json
src, dst, bank_path = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
bank = open(bank_path, encoding='utf-8').read().strip()
assert '</script' not in bank.lower() and ' ' not in bank and ' ' not in bank

def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)

rep("""const questionFor=day=>byDay(questions,day);
const quizFor=(day,legacy=false)=>{
 if(!legacy)return quizPools.map(pool=>byDay(pool,day));
""", """const bankSeed=""" + bank + """;
const bankKinds=['quote','question','quizA','quizB','quizK'];
const bankKey='ikimize-ait-icerik',planKey='ikimize-ait-gunler';
let bank={rev:0,byId:new Map(),kinds:{}},activityBodies=new WeakSet();
function useBank(data){
 const byId=new Map(),kinds=Object.fromEntries(bankKinds.map(kind=>[kind,[]])),activity=new WeakSet();
 for(const item of data.items){
  if(!Array.isArray(item)||!Number.isInteger(item[0])||!kinds[item[1]])continue;
  const [id,kind,body]=item;
  const fine=kind.startsWith('quiz')?Array.isArray(body)&&body.length===5&&body.every(text=>typeof text==='string'&&text):typeof body==='string'&&!!body;
  if(!fine)continue;
  byId.set(id,{kind,body});
  if(kind==='quizA')activity.add(body);
  if(item[3]!==false)kinds[kind].push(id);
 }
 bank={rev:data.rev,byId,kinds};
 activityBodies=activity;
}
useBank(bankSeed);
try{const saved=JSON.parse(localStorage.getItem(bankKey)||'null');if(saved&&Number.isInteger(saved.rev)&&saved.rev>bank.rev&&Array.isArray(saved.items))useBank(saved)}catch{}
// what each day was dealt: [quote, question, quiz A, quiz B, quiz K]
let plans={},plansLoaded=false;
const validPlan=plan=>Array.isArray(plan)&&plan.length===5&&plan.every(id=>id===null||Number.isInteger(id));
const planOf=day=>validPlan(plans[day])?plans[day]:null;
const bankText=(id,kind)=>{const item=bank.byId.get(id);return item&&item.kind===kind?item.body:null};
function loadPlans(){
 if(plansLoaded)return;
 plansLoaded=true;
 try{
  const data=JSON.parse(localStorage.getItem(planKey)||'{}');
  if(data&&typeof data==='object'&&!Array.isArray(data))plans=Object.fromEntries(Object.entries(data).filter(([day,plan])=>dayIsValid(day)&&validPlan(plan)));
 }catch{}
}
function storePlans(){try{localStorage.setItem(planKey,JSON.stringify(plans))}catch{}}
// Local mode deals its own days: something not seen yet, at random; once the set
// has run out, whatever was seen longest ago.
function drawPlan(day){
 if(planOf(day))return;
 const dealt=Object.entries(plans).filter(([,plan])=>validPlan(plan)).sort(([a],[b])=>a.localeCompare(b));
 plans[day]=bankKinds.map((kind,slot)=>{
  const last=new Map(dealt.map(([when,plan])=>[plan[slot],when]));
  const ids=bank.kinds[kind];
  const fresh=ids.filter(id=>!last.has(id));
  if(fresh.length)return fresh[Math.floor(Math.random()*fresh.length)];
  return ids.slice().sort((a,b)=>last.get(a).localeCompare(last.get(b)))[0]??null;
 });
 storePlans();
}
let bankBusy=false;
async function refreshBank(){
 if(bankBusy)return;
 bankBusy=true;
 try{
  const data=await rpc('ia_bank_get');
  if(data&&Number.isInteger(data.rev)&&Array.isArray(data.items)&&data.rev>bank.rev){
   useBank(data);
   try{localStorage.setItem(bankKey,JSON.stringify(data))}catch{}
   refresh(false,true);
  }
 }catch{}
 finally{bankBusy=false}
}
const quoteFor=day=>bankText(planOf(day)?.[0],'quote')??byDay(quotes,day);
const questionFor=day=>bankText(planOf(day)?.[1],'question')??byDay(questions,day);
const quizFor=(day,legacy=false)=>{
 if(!legacy){
  const plan=planOf(day);
  const dealt=plan&&[bankText(plan[2],'quizA'),bankText(plan[3],'quizB'),bankText(plan[4],'quizK')];
  return dealt&&dealt.every(Boolean)?dealt:quizPools.map(pool=>byDay(pool,day));
 }
""")
rep("$('quote').textContent='“'+byDay(quotes,today)+'”';", "$('quote').textContent='“'+quoteFor(today)+'”';")
rep("if(!activityQuestions.has(question)||mine.choice[index]!==other.choice[index])return;",
    "if(!(activityQuestions.has(question)||activityBodies.has(question))||mine.choice[index]!==other.choice[index])return;")
rep("if(demo){today=localDay();rows=demoRows()}",
    "if(demo){today=localDay();rows=demoRows();loadPlans();if(!rows.some(row=>row.day===today))drawPlan(today)}")
rep("const view=JSON.stringify([today,role,rows]);", "const view=JSON.stringify([today,role,rows,plans[today]||0,bank.rev]);")
rep("  if(isPerson(data.person))role=data.person;\n  return data;",
    "  if(isPerson(data.person))role=data.person;\n"
    "  if(data.days&&typeof data.days==='object'&&!Array.isArray(data.days)){plans=data.days;plansLoaded=true}\n"
    "  if(Number.isInteger(data.bank)&&data.bank>bank.rev)refreshBank();\n"
    "  return data;")
rep("  media.clear();\n  storeJournal({});\n  dayShift=0;", "  media.clear();\n  storeJournal({});\n  plans={};\n  storePlans();\n  dayShift=0;")
rep("const data={type:backupType,version:1,journal:", "const data={type:backupType,version:1,days:plans,journal:")
rep(" storeJournal(merged);\n creativeContext='';",
    " storeJournal(merged);\n"
    " if(demo&&backup.days&&typeof backup.days==='object'&&!Array.isArray(backup.days)){\n"
    "  loadPlans();\n"
    "  for(const [day,plan] of Object.entries(backup.days))if(dayIsValid(day)&&validPlan(plan)&&!planOf(day))plans[day]=plan;\n"
    "  storePlans();\n"
    " }\n"
    " creativeContext='';")
open(dst, 'w', encoding='utf-8').write(s)
print('content ok', len(s))
