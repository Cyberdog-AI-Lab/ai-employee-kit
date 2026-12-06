// Run against the live local dashboard with Playwright and Chromium.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');
const meta = require('../sample/plumbing-billing/sample.json');

test('水道設備の比較表から全原票と実行した成果へ移動できる', async () => {
  const base = process.env.DASHBOARD_URL || 'http://127.0.0.1:' + (process.env.DASHBOARD_PORT || 8765);
  const browser = await chromium.launch({executablePath: process.env.CHROME_PATH});
  const files = {...meta.input_sha256,...meta.latest_run.output_sha256};
  const fits = page => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
  try {
    for (const width of [1280,390]) {
      const page = await browser.newPage({viewport:{width,height:850}});
      const compare = async () => {
        await page.goto(base + '/#compare');
        await page.locator('.matrix:visible').waitFor();
        assert.equal(await fits(page), true);
      };
      await compare();
      const routes = await page.locator('td.water a').evaluateAll(links => links.map(a=>a.getAttribute('href')));
      assert.equal(routes.length, 10);
      for (const route of routes) {
        await compare();
        const link = page.locator('td.water a[href="'+route+'"]');
        if (route.startsWith('#')) {
          await link.click();
          const file = new URLSearchParams(route.split('?')[1]).get('file');
          const section = route.includes('/interview') ? '#interview' : '#definition';
          await page.waitForFunction(([selector,filename]) => {
            const host = document.querySelector(selector);
            return host.querySelector('details[open] select')?.value === filename &&
                host.querySelector('.markdown-body:not([hidden])')?.innerText.includes('請求');
          }, [section,file]);
          continue;
        }
        const url = new URL(route, base).href;
        const response = page.waitForResponse(r => r.url() === url && r.status() === 200);
        await link.click();
        await response;
        const name = route.split('/').slice(2).join('/');
        const downloadUrl = url.replace('/preview/', '/download/');
        const bytes = await (await page.request.get(downloadUrl)).body();
        assert.equal(createHash('sha256').update(bytes).digest('hex'), files[name]);
        if (name.endsWith('.xlsx') || name.endsWith('.txt')) {
          await page.locator('main h1').waitFor();
          assert.equal(await fits(page), true);
          const content = await page.locator('main').innerText();
          if (name.endsWith('transfer.xlsx')) {
            assert.match(content,/今回税別小計\s+18,000/);
            assert.match(content,/SK-02/);
            assert.match(content,/職長確認/);
            if (process.env.BILLING_SCREENSHOT_DIR)
              await page.screenshot({path:path.join(process.env.BILLING_SCREENSHOT_DIR,'transfer-'+width+'.png')});
          } else if (name.endsWith('draft.xlsx')) {
            assert.match(content,/6,800/); assert.match(content,/排水トラップ/);
          } else {
            assert.match(content,/止水栓交換 2個/); assert.match(content,/合意した書類番号と行/);
          }
          const event = page.waitForEvent('download');
          await page.getByRole('link',{name:'原本をダウンロード'}).click();
          const artifact = await event;
          assert.equal(artifact.suggestedFilename(), path.basename(name));
          const actual = await fs.readFile(await artifact.path());
          assert.equal(createHash('sha256').update(actual).digest('hex'), files[name]);
        } else {
          const raw = await (await page.request.get(url)).body();
          assert.equal(createHash('sha256').update(raw).digest('hex'), files[name]);
        }
      }
      await page.close();
    }
  } finally {
    await browser.close();
  }
});
