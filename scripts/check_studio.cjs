// Optional Playwright smoke test for a synthetic CineScope session.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');

async function main() {
  const url = new URL(process.argv[2]);
  assert.equal(url.hostname, '127.0.0.1');
  assert.equal(url.protocol, 'http:');
  const browser = await chromium.launch({channel:'chrome',headless:true,
    args:['--disable-background-networking','--disable-component-update','--disable-sync',
          '--no-first-run','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:900}});
    const errors = [];
    page.on('pageerror', e=>errors.push(e.message));
    await page.route('**/*', route => new URL(route.request().url()).origin === url.origin
      ? route.continue() : route.abort());
    page.setDefaultTimeout(8000);
    await page.goto(url.href);
    await page.waitForSelector('#busy',{state:'hidden'});
    assert.equal(await page.textContent('#model'),'Demonstração','Use the generated demo only');
    const click = id=>page.click('#'+id);
    const pixels = id=>page.locator('#'+id).evaluate(el=>el.toDataURL());
    const source = await pixels('view'), w = await pixels('wave'), rgb = await pixels('parade');
    await click('fc');
    const mask = await pixels('view');
    assert(mask!==source,'The mask should change the image');
    await page.locator('[value=rwg]').check();
    const lut = 'LUT_3D_SIZE 2\n'+Array(8).fill('0.2 0.3 0.1').join('\n');
    await page.setInputFiles('#import',{name:'solid.cube',mimeType:'text/plain',buffer:Buffer.from(lut)});
    await page.waitForFunction(()=>document.querySelector('#lut').value==='custom');
    assert.equal((await pixels('view'))===mask,true,'LUT changed the mask');
    await click('fc');
    assert.equal(await page.locator('#view').evaluate(c=>c.getContext('2d').getImageData(10,10,1,1).data[0]),51);
    assert.equal(w===await pixels('wave'),true,'Waveform moved');
    assert.equal(rgb===await pixels('parade'),true,'Parade moved');
    await click('in');
    await click('next');
    await page.waitForFunction(()=>document.querySelector('#seek').value==='1');
    await click('out');
    await click('zebra');
    await click('save');
    await page.waitForSelector('#result .path',{timeout:30000});
    assert.match(await page.textContent('#result'),/2 quadros/);
    await click('play');
    await page.waitForFunction(()=>Number(document.querySelector('#seek').value)>5);
    await click('play');
    assert.notEqual(w===await pixels('wave'),true,'Waveform failed to follow motion');
    await page.setViewportSize({width:390,height:844});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(errors,[]);
    console.log('PASS. Playback, mask, LUT, source scopes, 2-frame export and mobile layout.');
  } finally {
    await browser.close();
  }
}

main().catch(e=>{console.error(e);process.exitCode=1;});
