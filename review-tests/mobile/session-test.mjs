import assert from 'node:assert/strict';
import {createSession} from '../../mobile-demo/lib/session.ts';
let checks=0;
const check=(v)=>{assert.ok(v);checks++;};
function fixture() {
 const state={saved:null,token:null,user:null,failWrite:false,failRemove:false,failMe:false};
 const session=createSession({
  read:async()=>state.saved,
  write:async(t)=>{state.saved=t;if(state.failWrite)throw Error('write failed');},
  remove:async()=>{if(state.failRemove)throw Error('delete failed');state.saved=null;},
  me:async(t)=>{if(state.failMe)throw Error('me failed');return {id:t};},
  publish:(t,u)=>{state.token=t;state.user=u;}
 });return {state,session};
}
{
 const {state,session}=fixture();await session.adopt(async()=> 'A');
 check(state.saved==='A' && state.user.id==='A' && state.token==='A');
 await session.clear();check(state.saved===null && state.user===null && state.token===null);
}
for(const failure of ['failWrite','failMe']) {
 const {state,session}=fixture();state[failure]=true;
 await assert.rejects(session.adopt(async()=> 'A'));checks++;
 check(state.saved===null && state.user===null && state.token===null);
}
{
 const {state,session}=fixture();await session.adopt(async()=> 'A');state.failRemove=true;
 await assert.rejects(session.clear(), /saved credentials could not be removed/);checks++;
 check(state.token===null && state.user===null && state.saved==='A');
 state.failRemove=false;await session.clear();check(state.saved===null);
}
{
 const {state,session}=fixture();let release;
 const deferred=new Promise(r=>release=r);
 const pending=session.adopt(()=>deferred);await Promise.resolve();
 const clearing=session.clear();release('A');await pending;await clearing;
 check(state.token===null && state.saved===null && state.user===null);
}
{
 const {state,session}=fixture();let release;
 const pending=session.adopt(()=>new Promise(r=>release=r));await Promise.resolve();
 const next=session.adopt(async()=> 'B');release('A');await pending;await next;
 check(state.user.id==='B' && state.saved==='B');
}
{
 const {state,session}=fixture();state.saved='A';session.suspend();await session.restore();
 check(state.user.id==='A');
}
console.log(`${checks} synthetic session checks passed; no SecureStore/React/device runtime`);
