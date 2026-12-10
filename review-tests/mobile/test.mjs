import assert from 'node:assert/strict';
import fs from 'node:fs';
import {parsePrice} from '../../mobile-demo/lib/price.ts';
let checks=0;
const valid=[['2',2],['2.25',2.25],[' .50 ',0.5],['000.25',0.25]];
for(const [s,n] of valid){for(const optional of [false,true]){assert.deepEqual(parsePrice(s,optional),{ok:true,value:n});checks++;}}
for(const s of ['2.25abc','1,000','Infinity','0','-1','NaN','1e3','0x10','1.2.3','12 dollars','+','9'.repeat(400),'+2','2.','0.00']){for(const optional of [false,true]){assert.deepEqual(parsePrice(s,optional),{ok:false});checks++;}}
for(const s of ['', '  ']){assert.deepEqual(parsePrice(s,true),{ok:true,value:undefined});assert.deepEqual(parsePrice(s,false),{ok:false});checks+=2;}
const code=fs.readFileSync(new URL('../../mobile-demo/app/product/[upc].tsx',import.meta.url),'utf8');
assert.equal((code.match(/parsePrice\(seen/g)||[]).length,3);checks++;
assert.ok(!code.includes('parseFloat(seen)'));checks++;
assert.ok(code.includes('addWatch(String(upc), parsed.value)'));checks++;
assert.ok(code.includes('submitPrice(String(upc), storeName.trim(), parsed.value)'));checks++;
assert.ok(code.includes('void load(parsed.value)'));checks++;
console.log(checks+' checks passed (parser behavior and three static call-site wiring checks; not Expo runtime or typecheck)');
