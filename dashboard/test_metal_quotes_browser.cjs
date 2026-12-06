// Run against the local showcase with Playwright and an installed Chromium.
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const test = require('node:test');
const { chromium } = require('playwright');
const meta = require('../sample/metal-quotes/sample.json');

test('町工場の比較表から原票・定義・成果を開く', async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
  const base = process.env.DASHBOARD_URL || 'http://127.0.0.1:' + (process.env.DASHBOARD_PORT || 8765);
  try {
    for (const width of [1280, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 850 } });
      const compare = async () => {
        await page.goto(base + '/#compare');
        await page.locator('.matrix:visible').waitFor();
      };
      await compare();
      assert.equal(await page.locator('.matrix tbody tr').count(), 4);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      assert.equal(await page.locator('.matrix td.water a[href^="#proposal"]').count(), 0);
      const routes = await page.locator('.matrix td.metal a').evaluateAll(
        links => links.map(link => link.getAttribute('href')));
      assert.equal(routes.length, 10);
      for (const route of routes) {
        await compare();
        const link = page.locator('.matrix td.metal a[href="' + route + '"]');
        if (route.startsWith('download/')) {
          const download = page.waitForEvent('download');
          await link.click();
          const file = await download;
          assert.equal(file.suggestedFilename(), 'quotation.xlsx');
          const bytes = await fs.readFile(await file.path());
          assert.equal(createHash('sha256').update(bytes).digest('hex'), meta.input_sha256['inputs/quotation.xlsx']);
        } else if (route.startsWith('#')) {
          await link.click();
          const file = new URLSearchParams(route.split('?')[1]).get('file');
          const section = route.includes('/interview') ? '#interview' : '#definition';
          await page.waitForFunction(([selector, filename]) => {
            const section = document.querySelector(selector);
            return section.querySelector('details[open] select')?.value === filename &&
                   section.querySelector('.markdown-body:not([hidden])')?.textContent.length > 50;
          }, [section, file]);
        } else {
          const response = page.waitForResponse(r => r.url() === new URL(route, base).href && r.status() === 200);
          await link.click();
          const received = await response;
          const name = route.split('/').slice(2).join('/');
          const hash = (meta.input_sha256[name] || meta.latest_run.output_sha256[name]);
          assert.equal(createHash('sha256').update(await (await page.request.get(received.url())).body()).digest('hex'), hash);
          if (route.endsWith('report.html')) {
            assert.match(await page.locator('main').innerText(), /仕上げ/);
            assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
            if (process.env.QUOTE_SCREENSHOT_DIR) {
              await page.screenshot({path:path.join(process.env.QUOTE_SCREENSHOT_DIR, 'report-' + width + '.png')});
            }
          }
        }
      }
      await compare();
      // The catalog, bookmarks and menus expose only current samples.
      assert.equal(await page.locator('a[href="#sales"], a[href="#minutes"], a[href="#reconciliation"]').count(), 0);
      await page.locator('.compare-note a[href^="#proposal"]').click();
      await page.locator('#proposal .plan-hit').waitFor();
      for (const id of ['sales', 'minutes', 'reconciliation']) {
        await page.goto(base + '/#' + id + '/outputs');
        await page.locator('.matrix:visible').waitFor();
        assert.equal(await page.locator('#report iframe:visible').count(), 0);
      }
      for (const id of ['bento-orders', 'metal-quotes', 'plumbing-billing']) {
        await page.goto(base + '/#' + id + '/outputs');
        await page.locator('#report iframe').waitFor();
        assert.match(await page.locator('#report iframe').getAttribute('src'), new RegExp('/' + id + '/outputs/'));
        assert.deepEqual(await page.locator('#employees input').evaluateAll(inputs => inputs.map(input => input.value)), ['bento-orders', 'metal-quotes', 'plumbing-billing']);
      }
      await page.close();
    }
  } finally {
    await browser.close();
  }
});
