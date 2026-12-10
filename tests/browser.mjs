import { chromium, webkit } from 'playwright';
import assert from 'node:assert/strict';
for (const engine of [chromium, webkit]) {
 const browser=await engine.launch({headless:true});
 try {
 const page=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const checkedAt=new Date().toISOString();let removeReference=false;
 await page.route('**/offers.json',route=>route.fulfill({json:{version:1,updatedAt:'2026-12-03',offers:[{name:'Test Barrel Hose',price:39,originalPrice:79,size:'44',shop:'Test',url:'https://example.com/test',checkedAt,availability:'Bestätigt verfügbar',imageUrl:'https://example.com/test.png'},{name:'Test Referenzjacke',price:49,size:'44',url:'https://example.com/ref',checkedAt,availability:'Unbestätigt',referenceImageUrl:removeReference?'':'https://example.com/test.png'},{name:'Test Defektes Bild',price:29,size:'42',url:'https://example.com/broken',checkedAt,availability:'Unbestätigt',imageUrl:'https://example.com/broken.png'}]}}));
 await page.route('https://example.com/test.png',route=>route.fulfill({contentType:'image/svg+xml',body:'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><rect width="100" height="100" fill="black"/></svg>'}));
 await page.route('https://example.com/broken.png',route=>route.abort());
 await page.goto('http://127.0.0.1:8765/',{waitUntil:'domcontentloaded'});
 await page.locator('#dailyFinds').getByText('Test Barrel Hose').waitFor();
 await page.waitForFunction(()=>document.querySelector('#dailyFinds img')?.naturalWidth>0);
 await page.locator('#dailyFinds a').filter({hasText:'Test Referenzjacke'}).getByText('Stilbeispiel · ähnliches Produkt').waitFor();
 await page.locator('#dailyFinds a').filter({hasText:'Test Defektes Bild'}).getByText('Stilillustration').waitFor();
 assert.equal(await page.locator('#fashionRadar a').count()>0,true);
 for(const tab of ['find','saved','settings','home']) {
 await page.locator('[data-tab="'+tab+'"]').click();
 assert.equal(await page.locator('#'+tab).isVisible(),true,tab);
 }
 await page.locator('[data-tab="find"]').click();
 assert.equal(await page.locator('#lookUpload').count(),1);
 await page.locator('#quickFind').fill('Barrel Hose');
 await page.locator('#quickFindForm button[type=submit]').click();
 await page.locator('#quickResults').getByText('Test Barrel Hose',{exact:false}).waitFor();
 assert.equal(await page.locator('#quickResults a').count(),6);
 await page.locator('#quickFind').fill('unbekanntes Testprodukt');
 await page.locator('#quickFindForm button[type=submit]').click();
 await page.locator('#quickResults').getByText('Keine aktuell geprüften Treffer',{exact:false}).waitFor();
 await page.locator('[data-tab="saved"]').click();
 assert.equal(await page.locator('#lookGallery').isVisible(),true);
 await page.locator('[data-tab="home"]').click();
 await page.locator('#dailyAll').click();
 await page.locator('#sfFeed').getByRole('button',{name:'♡ Merken',exact:true}).first().click();
 assert.equal(await page.locator('#sfFeed').getByRole('button',{name:'♥ Gemerkt',exact:true}).isDisabled(),true);
 await page.reload({waitUntil:'domcontentloaded'});
 await page.locator('#dailyFinds a').filter({hasText:'Test Referenzjacke'}).getByText('Stilbeispiel · ähnliches Produkt').waitFor();
 removeReference=true;
 await page.getByRole('button',{name:'Neue Angebote laden',exact:true}).evaluate(el=>el.click());
 await page.locator('#dailyFinds a').filter({hasText:'Test Referenzjacke'}).getByText('Stilillustration').waitFor();
 await page.locator('#dailyAll').click();
 await page.locator('#sfFeed').getByRole('button',{name:/Gemerkt|Bereits gemerkt/i}).waitFor();
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true,'Horizontal overflow');
 assert.deepEqual(errors,[]);
 console.log(engine.name()+' mobile smoke test passed');
 } finally {await browser.close()}
}
