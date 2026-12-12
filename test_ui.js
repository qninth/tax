// UI 层验证：真实浏览器渲染 + DOM 断言 + 交互 + 截图
const puppeteer = require('puppeteer-core');
const path = require('path');
const URL = 'file:///' + path.resolve('index.html').split(path.sep).join('/');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';

(async () => {
  const browser = await puppeteer.launch({ headless: 'new', executablePath: CHROME, args: ['--no-sandbox', '--disable-gpu'] });
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push('CONSOLE: ' + m.text()); });

  await page.setViewport({ width: 414, height: 900, deviceScaleFactor: 2 });
  await page.goto(URL, { waitUntil: 'load' });
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: 'load' });
  await new Promise(r => setTimeout(r, 300));

  const first = await page.evaluate(() => ({
    hero: document.getElementById('heroAmt').textContent,
    plan: document.getElementById('heroPlan').textContent,
    sub: document.getElementById('heroSub').textContent,
    taxable: document.getElementById('kpiTaxable').textContent,
    rate: document.getElementById('kpiRate').textContent,
    net: document.getElementById('kpiNet').textContent,
    sep: document.getElementById('cSepTotal').textContent,
    mer: document.getElementById('cMergeTotal').textContent,
    dedRows: document.querySelectorAll('#dedBody tr').length,
    overflowX: document.documentElement.scrollWidth - window.innerWidth,
    badText: (document.body.innerText.match(/NaN|undefined|Infinity/g) || []).length,
  }));
  console.log('初始状态:', JSON.stringify(first, null, 1));

  // 与核心函数独立校验（页面里的 compute 是全局的）
  const coreCheck = await page.evaluate(() => {
    const p = readParams();
    const r = compute(p, state.excluded);
    return { dom: document.getElementById('heroAmt').textContent, calc: money(r.bestTotal),
             sep: money(r.totalSeparate), mer: money(r.totalMerged) };
  });
  console.log('DOM vs 核心:', JSON.stringify(coreCheck));

  // 交互 1：示例数据
  await page.click('#btnDemo');
  await new Promise(r => setTimeout(r, 200));
  const demo = await page.evaluate(() => ({
    hero: document.getElementById('heroAmt').textContent,
    plan: document.getElementById('heroPlan').textContent,
    sub: document.getElementById('heroSub').textContent,
    tip: document.getElementById('bonusTip').innerText.slice(0, 120),
    rows: document.querySelectorAll('#dedBody tr').length,
    overflowX: document.documentElement.scrollWidth - window.innerWidth,
    badText: (document.body.innerText.match(/NaN|undefined/g) || []).length,
  }));
  console.log('示例数据:', JSON.stringify(demo, null, 1));

  // 交互 2：取消一项扣除 → 税额应上升
  const before = await page.evaluate(() => document.getElementById('heroAmt').textContent);
  await page.evaluate(() => { const cb = document.querySelector('#dedBody input[data-k]'); cb.click(); });
  await new Promise(r => setTimeout(r, 200));
  const after = await page.evaluate(() => ({
    hero: document.getElementById('heroAmt').textContent,
    saved: document.querySelector('#dedBody tr td:last-child').textContent,
    stillRows: document.querySelectorAll('#dedBody tr').length,
  }));
  console.log('取消一项扣除前:', before, '→ 后:', JSON.stringify(after));

  // 交互 3：填陷阱区奖金，检查提示
  await page.evaluate(() => { const b = document.getElementById('bonus'); b.value = 38000; b.dispatchEvent(new Event('input', { bubbles: true })); });
  await new Promise(r => setTimeout(r, 250));
  const trap = await page.evaluate(() => ({
    tip: document.getElementById('bonusTip').innerText.replace(/\n/g, ' | ').slice(0, 200),
    sep: document.getElementById('cSepTotal').textContent,
    mer: document.getElementById('cMergeTotal').textContent,
    pick: document.getElementById('rowSep').className + '/' + document.getElementById('rowMerge').className,
  }));
  console.log('陷阱区(38000):', JSON.stringify(trap, null, 1));

  // 交互 4：打开曲线图，验证 canvas 真的画了东西
  await page.evaluate(() => { document.getElementById('chartBox').open = true; document.getElementById('chartBox').dispatchEvent(new Event('toggle')); });
  await new Promise(r => setTimeout(r, 400));
  const canvasInfo = await page.evaluate(() => {
    const c = document.getElementById('curve');
    const g = c.getContext('2d');
    const d = g.getImageData(0, 0, c.width, c.height).data;
    let painted = 0;
    for (let i = 3; i < d.length; i += 4 * 37) if (d[i] > 10) painted++;
    return { w: c.width, h: c.height, paintedSamples: painted };
  });
  console.log('曲线图:', JSON.stringify(canvasInfo));

  // 截图（手机 + 桌面宽度）
  await page.evaluate(() => { document.getElementById('btnDemo').click(); });
  await new Promise(r => setTimeout(r, 300));
  await page.setViewport({ width: 414, height: 900, deviceScaleFactor: 2 });
  await page.screenshot({ path: 'shot-ui-mobile.png', fullPage: true });
  await page.setViewport({ width: 768, height: 1000, deviceScaleFactor: 1 });
  await new Promise(r => setTimeout(r, 200));
  const wideOverflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  await page.screenshot({ path: 'shot-ui-wide.png', fullPage: true });
  console.log('桌面宽度横向溢出:', wideOverflow);

  // 刷新后数据是否还在（localStorage 持久化）
  await page.reload({ waitUntil: 'load' });
  await new Promise(r => setTimeout(r, 300));
  const persisted = await page.evaluate(() => ({ wage: document.getElementById('wage').value, hero: document.getElementById('heroAmt').textContent }));
  console.log('刷新后:', JSON.stringify(persisted));

  console.log('JS 错误:', errors.length ? errors.join(' || ') : 'none');
  await browser.close();
})();
