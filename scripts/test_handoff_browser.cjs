// Optional browser regression against a running local sample dashboard.
const assert = require('node:assert/strict');
const test = require('node:test');
const { chromium } = require('playwright');
const sample = require('../sample/minutes/sample.json');

async function fitReport(page, frame, width) {
  for (let i = 0; i < 12; i++) {
    const inner = await frame.evaluate(() => window.innerWidth);
    if (inner === width) return;
    const viewport = page.viewportSize();
    await page.setViewportSize({ ...viewport, width: viewport.width + width - inner });
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  }
  assert.fail('Could not size dashboard report to ' + width + 'px');
}

test('the dashboard’s default handoff switches recipient and preserves evidence', async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
  try {
    for (const width of [785, 390]) {
      const page = await browser.newPage({ viewport: { width: width + 60, height: 1038 } });
      await page.goto('http://127.0.0.1:' + (process.env.DASHBOARD_PORT || '8876') + '/#minutes/outputs');
      const iframe = await page.locator('#report iframe').elementHandle();
      const frame = await iframe.contentFrame();
      const choices = frame.getByRole('tab');
      await choices.first().waitFor();
      assert.equal(new URL(frame.url()).pathname, '/preview/minutes/' + sample.definition_review.presentation);
      await fitReport(page, frame, width);

      const panel = frame.getByRole('tabpanel');
      const current = () => panel.locator('h3').innerText();
      assert.equal(await current(), '企画担当');
      assert.equal(await panel.locator('.ready li').count(), 2);
      const ready = await panel.locator('.ready').boundingBox();
      const review = await panel.locator('.review').boundingBox();
      if (width === 785) {
        assert.equal(ready.y, review.y);
        assert(ready.x + ready.width <= review.x);
      } else {
        assert.equal(ready.x, review.x);
        assert(ready.y + ready.height <= review.y);
      }
      const source = panel.locator('#A07 .source');
      await source.locator('summary').press('Enter');
      assert.match(await source.innerText(), /M02-004[\s\S]*M08-027/);
      await choices.first().press('ArrowRight');
      assert.equal(await current(), '広報担当');
      assert(!(await panel.innerText()).includes('展示台レイアウトの確定'));
      await panel.locator('a[href="#A09"]').press('Enter');
      assert.equal(await current(), '担当を確認する仕事');
      const names = await choices.allTextContents();
      assert.equal(names.length, 7);
      for (const name of names) {
        const tab = frame.getByRole('tab', { name, exact: true });
        await tab.scrollIntoViewIfNeeded();
        await tab.click();
        assert.equal(await current(), name);
        assert.equal(await panel.count(), 1);
      }
      await page.emulateMedia({ media: 'print' });
      assert.equal(await frame.locator('.person:visible').count(), names.length);
      await page.close();
    }
  } finally {
    await browser.close();
  }
});
