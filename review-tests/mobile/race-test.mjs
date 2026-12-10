import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {pathToFileURL} from 'node:url';
import {stripTypeScriptTypes} from 'node:module';
const root=path.resolve(process.argv[2] || 'candidate');
const {createSession}=await import(pathToFileURL(`${root}/mobile-demo/lib/session.ts`));
const api=await import(pathToFileURL(`${root}/mobile-demo/lib/api.ts`));
globalThis.fetch=async()=>{throw Error('unmocked network forbidden');};
const defer=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b;});return {promise,resolve,reject};};
const tick=()=>new Promise(r=>setImmediate(r));
let failures=0, passes=0;
async function test(name,fn){try{await fn();console.log(`PASS ${name}`);passes++;}catch(e){console.log(`FAIL ${name}: ${e.message}`);failures++;}}
function fixture(saved='old'){
 const state={saved};
 const make=(over={})=>{const memory={}; const session=createSession({read:async()=>state.saved,write:async t=>{state.saved=t;},remove:async()=>{state.saved=null;},me:async t=>({id:t}),publish:(t,u)=>Object.assign(memory,{token:t,user:u}),...over});return {session,memory};};
 return {state,make};
}
for(const stage of ['login','profile']) await test(`durable clear during stalled ${stage}, then restart`,async()=>{
 const f=fixture(), gate=defer(),entered=defer();
 const a=f.make(stage==='profile'?{me:()=>{entered.resolve();return gate.promise;}}:{});
 const pending=a.session.adopt(()=>{if(stage==='login'){entered.resolve();return gate.promise;}return Promise.resolve('A');});
 await entered.promise;
 let done=false;const clearing=a.session.clear().then(()=>done=true);
 await tick();const saved=f.state.saved, completedBeforeRelease=done;
 // Restart while auth is still unresolved. No timeout is used as proof.
 const b=f.make();let restarted=false;const restart=b.session.restore().then(()=>restarted=true);
 await tick();const restored=b.memory.token;
 gate.resolve(stage==='login'?'A':{id:'A'});await Promise.all([pending,clearing,restart]);
 assert.equal(completedBeforeRelease,true);assert.equal(saved,null);assert.equal(restarted,true);assert.equal(restored,null);
});
await test('fresh process restart after signout while login remains unresolved',async()=>{
 const dir=fs.mkdtempSync(path.join(path.dirname(root),'evidence/restart-'));
 const file=path.join(dir,'synthetic-credential.json');fs.writeFileSync(file,JSON.stringify('synthetic-A'));
 const gate=defer(),entered=defer();
 const session=createSession({read:async()=>JSON.parse(fs.readFileSync(file,'utf8')),write:async t=>fs.writeFileSync(file,JSON.stringify(t)),remove:async()=>fs.writeFileSync(file,'null'),me:async t=>({id:t}),publish:()=>{}});
 const pending=session.adopt(()=>{entered.resolve();return gate.promise;});await entered.promise;
 const clearing=session.clear();await tick();
 const child=spawnSync(process.execPath,['--input-type=module','-e',`
 import fs from 'node:fs';
 import {createSession} from ${JSON.stringify(pathToFileURL(`${root}/mobile-demo/lib/session.ts`).href)};
 let restored=null;
 const session=createSession({read:async()=>JSON.parse(fs.readFileSync(${JSON.stringify(file)},'utf8')),write:async()=>{},remove:async()=>{},me:async t=>({id:t}),publish:t=>{restored=t;}});
 await session.restore();console.log(JSON.stringify(restored));
 `],{encoding:'utf8'});
 gate.resolve('synthetic-late');await Promise.all([pending,clearing]);fs.rmSync(dir,{recursive:true});
 assert.equal(child.status,0,child.stderr);assert.equal(JSON.parse(child.stdout),null);
});
await test('delayed old write, suspend/remount, new B persistence survives cleanup',async()=>{
 const f=fixture(null),gate=defer(),entered=defer();
 const a=f.make({write:async t=>{entered.resolve();await gate.promise;f.state.saved=t;}});
 const old=a.session.adopt(async()=> 'A');await entered.promise;a.session.suspend();
 const b=f.make();const next=b.session.adopt(async()=> 'B');await tick();
 gate.resolve();await Promise.all([old,next]);assert.equal(b.memory.token,'B');assert.equal(f.state.saved,'B');
 const c=f.make();await c.session.restore();assert.equal(c.memory.token,'B');
});
await test('clear during delayed write waits for storage only and restart stays signed out',async()=>{
 const f=fixture(null),gate=defer(),entered=defer();const a=f.make({write:async t=>{entered.resolve();await gate.promise;f.state.saved=t;}});
 const old=a.session.adopt(async()=> 'A');await entered.promise;const clearing=a.session.clear();
 gate.resolve();await Promise.all([old,clearing]);const b=f.make();await b.session.restore();assert.equal(f.state.saved,null);assert.equal(b.memory.token,null);
});
await test('old suspend after B adoption cannot clear B in-memory token',async()=>{
 const f=fixture(null);let published;const a=f.make({publish:t=>{published=t;}});await a.session.adopt(async()=> 'A');
 const b=f.make({publish:t=>{published=t;}});await b.session.adopt(async()=> 'B');a.session.suspend();assert.equal(published,'B');
});
await test('clear immediately followed by restart preserves durable signout',async()=>{
 const f=fixture('A'),a=f.make();const clearing=a.session.clear();a.session.suspend();const b=f.make();await Promise.all([clearing,b.session.restore()]);assert.equal(f.state.saved,null);assert.equal(b.memory.token,null);
});
await test('obsolete profile rejection cannot delete newer credential',async()=>{
 const f=fixture(null),gate=defer(),entered=defer();const a=f.make({me:()=>{entered.resolve();return gate.promise;}});
 const old=a.session.adopt(async()=> 'A').catch(()=>{});await entered.promise;a.session.suspend();
 const b=f.make();await b.session.adopt(async()=> 'B');gate.reject(Error('old failure'));await old;
 assert.equal(f.state.saved,'B');assert.equal(b.memory.token,'B');
});
for(const mode of ['error','malformed-error','success','malformed-success','transport']) await test(`protected stale ${mode} is AuthRequiredError`,async()=>{
 api.setAuthToken('A');const gate=defer(),entered=defer();
 globalThis.fetch=mode==='transport'?()=>{entered.resolve();return gate.promise;}:async()=>({status:mode.includes('error')?409:200,ok:!mode.includes('error'),json:()=>{entered.resolve();return gate.promise;}});
 const pending=api.addWatch('synthetic-upc');await entered.promise;api.setAuthToken('B');
 if(mode.startsWith('malformed')||mode==='transport')gate.reject(Error('old decode/transport failure'));
 else gate.resolve(mode==='error'?{detail:'Already on watchlist'}:{});
 await assert.rejects(pending,api.AuthRequiredError);
});
await test('current conflict detail preserved',async()=>{
 api.setAuthToken('B');globalThis.fetch=async()=>({status:409,ok:false,json:async()=>({detail:'Already on watchlist'})});
 await assert.rejects(api.addWatch('synthetic-upc'),/Already on watchlist/);
});
// Execute the screen's actual pre-JSX handlers with a tiny hook fixture.
// This is not a React renderer: key reconciliation/effect cleanup are simulated.
const source=fs.readFileSync(`${root}/mobile-demo/app/product/[upc].tsx`,'utf8');
const keyed=source.includes('key={JSON.stringify([user?.id ?? null, upc])}');
const start=source.indexOf(keyed?'function ProductSession(':'export default function ProductScreen(');
let logic=source.slice(start,source.indexOf('  if (state === "loading")',start));
logic=logic.replace('export default ','')+'return {watch,sharePrice,setSeen,setStoreName,setShareOpen,snapshot:{watched,shared,busy,shareOpen,storeName,seen}};\n}';
const js=stripTypeScriptTypes(logic);
function screenFixture(){
 let slots=[],cursor=0,cleanups=[],key,handlers;const alerts=[],routes=[];let watchGate,shareGate;
 const hooks={
 useState:init=>{const i=cursor++;if(!(i in slots))slots[i]=init;const owned=slots;return [slots[i],v=>{owned[i]=v;}];},
 useRef:init=>{const i=cursor++;if(!(i in slots))slots[i]={current:init};return slots[i];},
 useEffect:fn=>{const i=cursor++;if(!(i in slots)){slots[i]=true;const cleanup=fn();if(cleanup)cleanups.push(cleanup);}},
 useCallback:fn=>fn,
 };
 const env={...hooks,useLocalSearchParams:()=>({upc:key?.[1]}),useRouter:()=>({push:x=>routes.push(x)}),Alert:{alert:(...a)=>alerts.push(a)},AuthRequiredError:api.AuthRequiredError,parsePrice:(s,optional)=>s?{ok:true,value:Number(s)}:{ok:optional},addWatch:()=>watchGate?.promise??Promise.resolve(),submitPrice:()=>shareGate?.promise??Promise.resolve(),getComparison:async()=>null};
 const factory=new Function(...Object.keys(env),`${js}; return ${keyed?'ProductSession':'ProductScreen'};`)(...Object.values(env));
 return {alerts,routes,setWatch:g=>watchGate=g,setShare:g=>shareGate=g,render(user,upc){const next=[user,upc];if(keyed&&JSON.stringify(next)!==JSON.stringify(key)){cleanups.forEach(f=>f());cleanups=[];slots=[];}key=next;cursor=0;handlers=factory({upc});return handlers;},values:()=>slots.filter(v=>typeof v!=='object')};
}
await test('retained product resets watch/shared/form state across account and product',async()=>{
 const f=screenFixture();let h=f.render('A','p1');await h.watch();h.setSeen('3');h.setStoreName('Synthetic shop');h=f.render('A','p1');await h.sharePrice();
 h=f.render('A','p1');assert.equal(h.snapshot.watched,true);assert.equal(h.snapshot.shared,true);
 h=f.render('B','p1');assert.deepEqual(h.snapshot,{watched:false,shared:false,busy:'',shareOpen:false,storeName:'',seen:''});
 h=f.render('B','p1');await h.watch();h=f.render('B','p2');assert.equal(h.snapshot.watched,false);
 h=f.render(null,'p2');assert.equal(h.snapshot.shared,false);assert.equal(h.snapshot.watched,false);
});
for(const action of ['watch','share']) await test(`late ${action} failure after account switch has no UI effects`,async()=>{
 const f=screenFixture(),gate=defer();let h=f.render('A','p1');h.setSeen('3');h.setStoreName('Synthetic shop');h=f.render('A','p1');
 action==='watch'?f.setWatch(gate):f.setShare(gate);const pending=action==='watch'?h.watch():h.sharePrice();
 f.render('B','p1');gate.reject(new api.AuthRequiredError());await pending;
 assert.equal(f.routes.length,0);assert.equal(f.alerts.length,0);
});
for(const action of ['watch','share']) await test(`late ${action} success after product switch does not update new product`,async()=>{
 const f=screenFixture(),gate=defer();let h=f.render('A','p1');h.setSeen('3');h.setStoreName('Synthetic shop');h=f.render('A','p1');
 action==='watch'?f.setWatch(gate):f.setShare(gate);const pending=action==='watch'?h.watch():h.sharePrice();
 f.render('A','p2');gate.resolve({});await pending;h=f.render('A','p2');
 assert.equal(h.snapshot.watched,false);assert.equal(h.snapshot.shared,false);assert.equal(h.snapshot.busy,'');
});
console.log(`${passes} passed; ${failures} failed. Synthetic async storage/fetch and extracted screen logic; no device/HTTP/DB.`);
process.exitCode=failures?1:0;
