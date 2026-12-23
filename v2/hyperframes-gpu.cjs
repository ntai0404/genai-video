// Probe the locked shell in the same offline environment and Windows ANGLE mode as the CLI.
const {createRequire} = require('node:module');
const {launch} = createRequire(process.execPath)('puppeteer-core');

async function probe() {
  const browser = await launch({
    executablePath: process.env.HYPERFRAMES_BROWSER_PATH, headless: 'shell', pipe: true,
    timeout: 7500, protocolTimeout: 5000,
    args: ['--enable-webgl', '--ignore-gpu-blocklist', '--use-gl=angle',
           '--use-angle=d3d11', '--enable-gpu-rasterization']
  });
  try {
    const page = await browser.newPage();
    const result = await page.evaluate(() => {
      const gl = document.createElement('canvas').getContext('webgl2');
      if (!gl) return {webgl2: false};
      const ext = gl.getExtension('WEBGL_debug_renderer_info');
      gl.clearColor(0, 1, 0, 1);
      gl.clear(gl.COLOR_BUFFER_BIT);
      const pixel = new Uint8Array(4);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
      return {
        webgl2: !gl.isContextLost() && gl.getError() === gl.NO_ERROR && pixel.join() === '0,255,0,255',
        renderer: ext && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL),
        vendor: ext && gl.getParameter(ext.UNMASKED_VENDOR_WEBGL)
      };
    });
    const session = await browser.target().createCDPSession();
    const {gpu} = await session.send('SystemInfo.getInfo');
    process.stdout.write(JSON.stringify({...result, chrome: await browser.version(),
      systemRenderer: gpu.auxAttributes?.glRenderer, status: gpu.featureStatus?.webgl2 ?? gpu.featureStatus?.webgl}));
  } finally {
    await browser.close();
  }
}

probe().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
