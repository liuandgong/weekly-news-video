// 用无头浏览器打开页面，记录页面实际请求的视频地址（mp4/m3u8/video 类型响应）
// 用法：node sniff_videos.cjs URL [URL...]   → 每行输出 "页面\t视频地址\t类型"
// 浏览器：先用 CHROME_PATH，再找 Playwright 装的 headless shell，最后找系统里的 Chrome / Chromium
const fs = require('fs'), path = require('path'), os = require('os');
let puppeteer;
try { puppeteer = require('puppeteer-core'); }
catch { console.error('缺少 puppeteer-core：在 skill 目录运行 npm install'); process.exit(2); }
function findChrome() {
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH;
  const roots = [process.env.PLAYWRIGHT_BROWSERS_PATH, path.join(os.homedir(), '.cache/ms-playwright'),
    path.join(os.homedir(), 'Library/Caches/ms-playwright'), path.join(os.homedir(), 'AppData/Local/ms-playwright')].filter(r => r && fs.existsSync(r));
  for (const r of roots) {
    const vs = fs.readdirSync(r).filter(d => d.startsWith('chromium_headless_shell-')).sort((a, b) => b.split('-')[1] - a.split('-')[1]);
    for (const v of vs) for (const sub of fs.readdirSync(path.join(r, v)))
      for (const n of ['chrome-headless-shell', 'headless_shell', 'chrome-headless-shell.exe', 'headless_shell.exe']) {
        const p = path.join(r, v, sub, n);
        if (fs.existsSync(p)) return p;
      }
  }
  return ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', 'C:/Program Files/Google/Chrome/Application/chrome.exe'].find(p => fs.existsSync(p));
}
const exe = findChrome();
if (!exe || !fs.existsSync(exe)) { console.error('找不到浏览器：设置 CHROME_PATH，或运行 npx playwright install chromium-headless-shell'); process.exit(2); }
if (process.argv[2] === '--check') { console.log(exe); process.exit(0); }
(async () => {
  const browser = await puppeteer.launch({ executablePath: exe, args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  for (const url of process.argv.slice(2)) {
    const page = await browser.newPage();
    await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36');
    await page.setViewport({ width: 1440, height: 900 });
    const seen = new Set();
    page.on('response', r => {
      const u = r.url(), ct = (r.headers()['content-type'] || '');
      if (/\.(mp4|m3u8|webm)(\?|$)/i.test(u) || /^video\/|mpegurl/i.test(ct)) {
        const k = u.split('?')[0];
        if (!seen.has(k)) { seen.add(k); console.log(`${url}\t${u}\t${ct}`); }
      }
    });
    try {
      await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
      await page.evaluate(async () => { for (let y = 0; y < 6; y++) { window.scrollBy(0, 900); await new Promise(r => setTimeout(r, 700)); } });
      await page.evaluate(() => document.querySelectorAll('video').forEach(v => { v.muted = true; v.play().catch(() => {}); }));
      await new Promise(r => setTimeout(r, 7000));
      const srcs = await page.evaluate(() => [...document.querySelectorAll('video, video source')].map(v => v.currentSrc || v.src).filter(Boolean));
      for (const s of srcs) if (!seen.has(s.split('?')[0]) && !s.startsWith('blob:')) { seen.add(s); console.log(`${url}\t${s}\tdom`); }
    } catch (e) { console.log(`${url}\tERROR ${e.message.slice(0, 80)}`); }
    await page.close();
  }
  await browser.close();
})();
