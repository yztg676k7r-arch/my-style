import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const html=fs.readFileSync('index.html','utf8');
const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
assert.equal(new Set(ids).size,ids.length,'Duplicate HTML IDs');
for(const id of ['smartFinds','sfFeed','sfSort','sfLimit','myDesigners','mdList','styleMatch','closetMatch','finishingTouch','searchShelf']) assert.ok(ids.includes(id),'Missing '+id);
let count=0;
for(const m of html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/g)){
 if(/\bsrc=/.test(m[1])) continue;
 new vm.Script(m[2],{filename:'inline-'+(++count)+'.js'});
}
new vm.Script(fs.readFileSync('account.js','utf8'),{filename:'account.js'});
new vm.Script(fs.readFileSync('shop.js','utf8'),{filename:'shop.js'});
for(const file of ['inspiration.js','shop-profile.js']) new vm.Script(fs.readFileSync(file,'utf8'),{filename:file});
assert.ok(fs.statSync('styles.css').size>0,'Missing stylesheet');
JSON.parse(fs.readFileSync('manifest.webmanifest','utf8'));
console.log('PASS: '+count+' inline scripts, account.js, manifest and required IDs');
