// Optional regression check. Launches an isolated Chrome context offline.
const {chromium}=require('playwright');
const path=require('node:path');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');

async function main(){
  const browser=await chromium.launch({channel:'chrome',headless:true,
    args:['--disable-background-networking','--disable-component-update','--disable-sync',
          '--no-first-run','--host-resolver-rules=MAP * ~NOTFOUND']});
  try{
    const page=await browser.newPage({offline:true,viewport:{width:1440,height:900},hasTouch:true});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',m=>{if(m.type()==='error') errors.push(m.text())});
    page.on('request',r=>{if(!r.url().startsWith('file:')) errors.push('request outside local files')});
    page.setDefaultTimeout(5000);
    await page.goto(pathToFileURL(path.resolve(__dirname,'../simulator/index.html')).href);
    assert.deepEqual(errors,[]);
    const click=id=>page.locator('#'+id).click();
    const pixels=()=>page.locator('#image').evaluate(el=>el.toDataURL());
    await page.waitForSelector('#notice',{state:'hidden'});
    const a=await pixels();
    await click('fn1');
    const b=await pixels();
    assert(b!==a);
    await click('fn2');
    assert.equal(await pixels(),b);
    await click('disp');
    assert(await page.isVisible('#wave'));
    await click('info');
    await page.keyboard.press('ArrowDown');
    await page.keyboard.press('Enter');
    await page.keyboard.press('ArrowDown');
    await page.keyboard.press('Enter');
    await page.keyboard.press('Escape');
    assert((await page.innerText('#row-profile')).includes('N-Log'));
    assert.equal(await pixels(),b);
    await click('fn1');
    await page.selectOption('#scene','0');
    await click('play');
    await page.waitForFunction(()=>Number(document.querySelector('#seek').value)>2);
    await click('play');
    await click('savePreset');
    await page.reload();
    assert.equal(await page.inputValue('#scene'),'0');
    await page.setViewportSize({width:390,height:844});
    await page.locator('#row-falseColor').tap();
    assert(await page.isVisible('#scale'));
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(errors,[]);
    console.log('OK. LCD, False Color, LUT, waveform, teclado, reprodução, memória local e toque.');
  }finally{await browser.close()}
}
main().catch(error=>{console.error(error);process.exitCode=1});
