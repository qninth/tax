const puppeteer = require('puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--no-sandbox'] });
  const p = await b.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.setViewport({ width: 414, height: 900, deviceScaleFactor: 2 });
  await p.goto('https://qninth.github.io/tax/', { waitUntil: 'networkidle2', timeout: 45000 });
  await p.evaluate(() => localStorage.clear());
  await p.reload({ waitUntil: 'networkidle2' });
  await p.click('#btnDemo');
  await new Promise(r => setTimeout(r, 400));
  const out = await p.evaluate(() => ({
    hero: document.getElementById('heroAmt').textContent,
    plan: document.getElementById('heroPlan').textContent,
    sub: document.getElementById('heroSub').textContent,
    taxable: document.getElementById('kpiTaxable').textContent,
    sep: document.getElementById('cSepTotal').textContent,
    mer: document.getElementById('cMergeTotal').textContent,
    settle: document.getElementById('settleBox').innerText.replace(/\n/g, ' '),
    dedRows: document.querySelectorAll('#dedBody tr').length,
    overflowX: document.documentElement.scrollWidth - window.innerWidth,
    bad: (document.body.innerText.match(/NaN|undefined/g) || []).length,
  }));
  console.log(JSON.stringify(out, null, 1));
  console.log('errors:', errs.length ? errs.join(' | ') : 'none');
  await p.screenshot({ path: 'shot-live.png' });
  await b.close();
})();
