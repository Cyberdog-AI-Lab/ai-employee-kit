const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { test } = require('node:test');
const { chromium } = require('playwright');
const meta = require('../sample/bento-orders/sample.json');

test('弁当の比較列から14枚の原票と変更前後の票を開く', async () => {
  const base = process.env.DASHBOARD_URL || 'http://127.0.0.1:' + (process.env.DASHBOARD_PORT || 8765);
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
  try {
    for (const width of [1280, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 850 } });
      const compare = async () => {
        await page.goto(base + '/#compare');
        await page.locator('.matrix:visible').waitFor();
      };
      await compare();
      const routes = await page.locator('td.bento a').evaluateAll(links => links.map(a => a.getAttribute('href')));
      const papers = routes.filter(route => route.startsWith('preview/bento-orders/inputs/'));
      assert.deepEqual(papers.map(route => route.split('/').slice(2).join('/')).sort(), Object.keys(meta.input_sha256).sort());
      assert.equal(routes.length, 20);
      for (const route of routes) {
        await compare();
        const link = page.locator('td.bento a[href="' + route + '"]');
        if (route.startsWith('#')) {
          await link.click();
          const file = new URLSearchParams(route.split('?')[1]).get('file');
          const section = route.includes('/interview') ? '#interview' : '#definition';
          await page.waitForFunction(([selector, name]) => {
            const area = document.querySelector(selector);
            return area.querySelector('details[open] select')?.value === name &&
                   area.querySelector('.markdown-body:not([hidden])')?.textContent.length > 50;
          }, [section, file]);
          const original = await page.request.get(base + '/download/bento-orders/' + file);
          assert.equal(original.status(), 200, file);
          assert.equal(createHash('sha256').update(await original.body()).digest('hex'), meta.current_definition_sha256[file]);
          continue;
        }
        const picker = link.locator('xpath=ancestor::details[1]');
        if (await picker.count() && await picker.getAttribute('open') === null) {
          await picker.locator('summary').click();
        }
        const url = new URL(route, base);
        const response = page.waitForResponse(r => r.url() === base + url.pathname && r.status() === 200);
        await link.click();
        await response;
        const name = url.pathname.slice('/preview/bento-orders/'.length);
        const hash = meta.input_sha256[name] || meta.latest_run.output_sha256[name];
        const original = await page.request.get(base + '/download/bento-orders/' + name);
        assert.equal(original.status(), 200, name);
        assert.equal(createHash('sha256').update(await original.body()).digest('hex'), hash);
        if (name.endsWith('.html')) {
          const slip = await page.locator('body').innerText();
          assert.match(slip, name.endsWith('fax-only.html') ? /138/ : /140/);
          assert.match(slip, /厨房票/);
          assert.match(slip, /積込票/);
        }
      }
      await page.close();
    }
  } finally {
    await browser.close();
  }
});
