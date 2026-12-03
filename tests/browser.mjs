import { chromium, webkit } from 'playwright';
import assert from 'node:assert/strict';
for (const engine of [chromium, webkit]) {
 const browser=await engine.launch({headless:true});
 try {
 const page=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/offers.json',route=>route.fulfill({json:{version:1,updatedAt:'2026-12-03',offers:[{name:'Test Barrel Hose',price:39,originalPrice:79,size:'44',shop:'Test',url:'https://example.com/test',checkedAt:'2026-12-03',availability:'Test'}]}}));
 await page.goto('http://127.0.0.1:8765/',{waitUntil:'domcontentloaded'});
 await page.locator('#dailyFinds').getByText('Test Barrel Hose').waitFor();
 for(const tab of ['discover','hacks','closet','shop','home']) {
 await page.locator('[data-tab="'+tab+'"]').click();
 assert.equal(await page.locator('#'+tab).isVisible(),true,tab);
 }
 assert.equal(await page.locator('#home details').count(),0,'Home must remain editorial');
 await page.locator('[data-tab="discover"]').click();
 await page.locator('#discover .widget-entry button').click();
 assert.equal(await page.locator('#weekly').isVisible(),true);
 await page.locator('#weekly .widget-back').click();
 assert.equal(await page.locator('#discover').isVisible(),true);
 await page.locator('[data-tab="hacks"]').click();
 await page.locator('#hacks .editorial-widget').first().click();
 assert.equal(await page.locator('#hackTools').isVisible(),true);
 await page.locator('#hackTools .widget-back').click();
 await page.locator('[data-tab="closet"]').click();
 await page.locator('#closet .wardrobe-utility button').last().click();
 assert.equal(await page.locator('#settings').isVisible(),true);
 await page.locator('#settings button').first().click();
 assert.equal(await page.locator('#closet').isVisible(),true);
 await page.locator('[data-tab="shop"]').click();
 await page.locator('#sfFeed').getByRole('button',{name:'♡ Merken',exact:true}).click();
 assert.equal(await page.locator('#sfFeed').getByRole('button',{name:'♥ Gemerkt',exact:true}).isDisabled(),true);
 await page.reload({waitUntil:'domcontentloaded'});
 await page.locator('[data-tab="shop"]').click();
 await page.locator('#sfFeed').getByRole('button',{name:'Bereits gemerkt',exact:true}).waitFor();
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true,'Horizontal overflow');
 assert.deepEqual(errors,[]);
 console.log(engine.name()+' mobile smoke test passed');
 } finally {await browser.close()}
}
