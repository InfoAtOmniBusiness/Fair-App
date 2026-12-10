const fs=require('fs');
const path=require('path');
const assert=require('assert/strict');
const Module=require('module');
const app=path.join(__dirname,'app');
const local=Module.createRequire(path.join(app,'package.json'));
const React=local('react');
const renderer=local('react-test-renderer');
const ts=local('typescript');
const {act}=renderer;
globalThis.IS_REACT_ACT_ENVIRONMENT=true;
const originalLoad=Module._load;
const originalTs=require.extensions['.ts'];
const originalTsx=require.extensions['.tsx'];
const defer=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return{promise,resolve,reject}};
let storage={saved:null},current,params={upc:'000000000001'},alerts=[],routes=[],behavior={};
const router={push:(x)=>routes.push(x),back:()=>routes.push('back')};
const response=(status,data)=>({status,ok:status>=200&&status<300,json:async()=>data});
const account=(token)=>({id:token==='A'?1:2,email:token==='A'?'a@example.com':'b@example.com',consent_location:false,consent_marketing:false});
const native={StyleSheet:{create:x=>x},Alert:{alert:(...x)=>alerts.push(x)},Linking:{openURL:x=>routes.push(x)}};
for(const key of ['ActivityIndicator','Image','Pressable','Text','TextInput','View'])native[key]=key;
native.FlatList=props=>React.createElement('FlatList',props,props.ListHeaderComponent,...(props.data||[]).map((item,index)=>React.createElement(React.Fragment,{key:index},props.renderItem({item,index}))));
const secure={getItemAsync:async()=>storage.saved,setItemAsync:async(key,t)=>{if(storage.writeGate&&t==='A'){storage.entered.resolve();await storage.writeGate.promise;}storage.saved=t;},deleteItemAsync:async()=>{if(storage.removeError)throw storage.removeError;storage.saved=null;}};
Module._load=function(request,parent,isMain){if(request==='expo-secure-store')return secure;if(request==='react-native')return native;if(request==='expo-router')return{useRouter:()=>router,useLocalSearchParams:()=>params};return originalLoad.call(this,request,parent,isMain)};
for(const extension of ['.ts','.tsx'])require.extensions[extension]=(mod,file)=>{const output=ts.transpileModule(fs.readFileSync(file,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.CommonJS,jsx:ts.JsxEmit.ReactJSX,esModuleInterop:true},fileName:file}).outputText;mod._compile(output,file)};
const auth=require(path.join(app,'lib/auth.tsx'));
const api=require(path.join(app,'lib/api.ts'));
const Screen=require(path.join(app,'app/product/[upc].tsx')).default;
function Probe(){current=auth.useAuth();return null}
function tree(product=false){return React.createElement(React.StrictMode,null,React.createElement(auth.AuthProvider,null,React.createElement(Probe),product&&React.createElement(Screen)))}
function setup(){storage={saved:null};params={upc:'000000000001'};alerts=[];routes=[];behavior={};api.setAuthToken(null);global.fetch=async(url,opts={})=>{
 const u=String(url);
 if(u.endsWith('/auth/login')){if(behavior.login)return behavior.login(url,opts);const user=new URLSearchParams(opts.body).get('username');return response(200,{access_token:user.startsWith('a@')?'A':'B'})}
 if(u.endsWith('/auth/me')){if(behavior.me)return behavior.me(url,opts);return response(200,account(opts.headers.Authorization.slice(7)))}
 if(u.includes('/comparison'))return response(200,{product:{upc:params.upc,name:'Synthetic product'},offers:[],fairness:{verdict:'unknown',confidence:'low',explanation:'Synthetic test'}});
 if(u.endsWith('/watchlist'))return behavior.watch?behavior.watch(url,opts):response(201,{status:'ok'});
 if(u.endsWith('/prices'))return behavior.share?behavior.share(url,opts):response(201,{status:'ok'});
 throw Error('Unmocked outbound request forbidden: '+u);
};}
async function mount(product=false){let instance;await act(async()=>{instance=renderer.create(tree(product))});return instance}
async function unmount(instance){await act(async()=>instance.unmount())}
async function login(name){await act(async()=>current.signIn(name+'@example.com','synthetic-password'))}
function button(instance,label){return instance.root.findAllByType('Pressable').find(p=>p.findAllByType('Text').some(t=>t.children.join('')===label))}
async function press(instance,label){const b=button(instance,label);assert.ok(b,'button '+label);await act(async()=>b.props.onPress())}
async function input(instance,placeholder,value){await act(async()=>instance.root.findByProps({placeholder}).props.onChangeText(value))}
let pass=0,fail=0;const details=[];
async function test(name,fn){setup();try{await fn();pass++;details.push({name,pass:true});console.log('PASS '+name)}catch(e){fail++;details.push({name,pass:false,error:e.stack});console.log('FAIL '+name+' '+e.stack)}}
(async()=>{
for(const phase of ['login','profile'])await test('real StrictMode provider: signout and remount while '+phase+' stalls',async()=>{
 const gate=defer(),entered=defer();let p,instance=await mount();storage.saved='A';
 behavior[phase==='login'?'login':'me']=()=>{entered.resolve();return gate.promise};
 await act(async()=>{p=current.signIn('a@example.com','synthetic-password');await entered.promise});
 await act(async()=>current.signOut());assert.equal(storage.saved,null);assert.equal(current.user,null);
 await unmount(instance);instance=await mount();assert.equal(current.user,null);
 await act(async()=>{gate.resolve(response(200,phase==='login'?{access_token:'A'}:account('A')));await p});
 assert.equal(storage.saved,null);assert.equal(current.user,null);await unmount(instance);
});
await test('real provider replacement: delayed A write cannot delete B credential',async()=>{
 const gate=defer(),entered=defer();let pa,pb,instance=await mount();storage.writeGate=gate;storage.entered=entered;
 await act(async()=>{pa=current.signIn('a@example.com','synthetic-password');await entered.promise});
 await unmount(instance);instance=await mount();
 await act(async()=>{pb=current.signIn('b@example.com','synthetic-password')});
 await act(async()=>{gate.resolve();await Promise.all([pa,pb])});
 assert.equal(storage.saved,'B');assert.equal(current.user.id,2);await unmount(instance);
 instance=await mount();assert.equal(current.user.id,2);assert.equal(storage.saved,'B');await unmount(instance);
});
await test('real rendered product: account switch resets watch/share and draft state',async()=>{
 const instance=await mount(true);await login('a');await press(instance,'♡ Watch');assert.ok(button(instance,'✓ Watching'));
 await input(instance,'Price you see on the shelf, e.g. 6.19','2.50');await press(instance,'Share shelf price');
 await input(instance,'Store name, e.g. Safeway — Downtown','Synthetic store');await press(instance,'Submit');assert.ok(button(instance,'✓ Price shared'));
 await login('b');assert.equal(button(instance,'♡ Watch').props.disabled,false);assert.ok(button(instance,'Share shelf price'));assert.equal(instance.root.findByProps({placeholder:'Price you see on the shelf, e.g. 6.19'}).props.value,'');
 assert.equal(instance.root.findAllByProps({placeholder:'Store name, e.g. Safeway — Downtown'}).length,0);await unmount(instance);
});
await test('real rendered product: delayed A error JSON does not mark B watched or redirect',async()=>{
 const instance=await mount(true);await login('a');const gate=defer(),entered=defer();let pending;
 behavior.watch=()=>({status:409,ok:false,json:()=>{entered.resolve();return gate.promise}});
 await act(async()=>{pending=button(instance,'♡ Watch').props.onPress();await entered.promise});
 await login('b');await act(async()=>{gate.resolve({detail:'Already on watchlist'});await pending});
 assert.equal(button(instance,'♡ Watch').props.disabled,false);assert.equal(alerts.length,0);assert.equal(routes.length,0);await unmount(instance);
});
await test('real rendered product: late watch success after UPC switch does not update new product',async()=>{
 const instance=await mount(true);await login('a');const gate=defer(),entered=defer();let pending;
 behavior.watch=()=>({status:201,ok:true,json:()=>{entered.resolve();return gate.promise}});
 await act(async()=>{pending=button(instance,'♡ Watch').props.onPress();await entered.promise});
 params={upc:'000000000002'};await act(async()=>instance.update(tree(true)));
 await act(async()=>{gate.resolve({status:'ok'});await pending});
 assert.equal(button(instance,'♡ Watch').props.disabled,false);assert.equal(alerts.length,0);assert.equal(routes.length,0);await unmount(instance);
});
fs.writeFileSync(path.join(__dirname,'react-lifecycle-results.json'),JSON.stringify({pass,fail,react:React.version,scope:'Actual React StrictMode/AuthProvider/ProductScreen rendering and effects. Native components, SecureStore, router and network are controlled boundaries. No native or device acceptance.',details},null,2));
console.log(JSON.stringify({pass,fail,react:React.version}));process.exitCode=fail?1:0;
})().catch(e=>{console.error(e);process.exitCode=1});
