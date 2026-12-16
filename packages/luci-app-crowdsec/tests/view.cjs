const fs=require('fs'),{chromium}=require('playwright-core'),assert=require('assert');
(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true});
try {
const p=await browser.newPage(); p.setDefaultTimeout(2500);
p.on('pageerror',e=>console.error(e.message));
await p.setContent('<div class="container" id="maincontent"></div>');
await p.addStyleTag({path:__dirname+'/cascade.css'});
await p.addStyleTag({path:__dirname+"/mobile.css"});
await p.addScriptTag({content:fs.readFileSync(__dirname+'/luci.js','utf8').replace('window.LuCI=LuCI;', 'window.E=DOM.create.bind(DOM);')});
const js=fs.readFileSync('files/www/luci-static/resources/view/crowdsec.js','utf8');
for(const writable of [true,false]){
await p.evaluate(({js,writable})=>{
 window.actions=[]; window._=s=>s; String.prototype.format=function(...a){return this.replace(/%s/g,()=>a.shift())};
 const rpc={declare:({method})=>async(...args)=>{
 if(method==='status')return {engine:true,pull:new Date().toISOString(),crowdsecSeen:50,crowdsecDrop:0};
 if(method==='alerts')return {rows:[]};if(method==='capi')return {connected:true};
 if(method==='blocks')return {rows:[['12','2001:db8:ffff:ffff:ffff:ffff:ffff:ffff','DE','CAPI','<img onerror=alert()>','25h25m12.2s']],found:args[0]?1:52,total:52,community:52};
 actions.push([method,...args]);return {ok:true}
 }};
 const ui={showModal:(name,nodes)=>document.body.append(E('div',{id:'modal'},nodes)),hideModal:()=>document.querySelector('#modal').remove(),addNotification(){}};
 const mod=new Function('view','rpc','ui','poll','L',js)({extend:x=>x},rpc,ui,{add(){}},{hasViewPermission:()=>writable});
 document.querySelector('#maincontent').replaceChildren(mod.render());
},{js,writable});
await p.getByText('Reachable').first().waitFor();
assert.equal(await p.locator('img').count(),0);
assert.equal(await p.getByText('Unban',{exact:true}).count(),Number(writable));
if(!writable)continue;
await p.getByText('Next',{exact:true}).click();
await p.locator('input[type=search]').fill('DE');await p.locator('input[type=search]').press('Enter');
await p.getByText('Unban',{exact:true}).click();await p.locator('#modal button').last().click();
await p.getByText('Ban IP address',{exact:true}).click();await p.locator('#modal input').fill('192.0.2.1');await p.locator('#modal button').last().click();
assert.deepEqual(await p.evaluate(()=>actions),[['unban',12],['ban','192.0.2.1','15m']]);
for(const width of [1250,390]){await p.setViewportSize({width,height:800});assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);}
}
console.log('OK');
}finally{await browser.close()}
})()
