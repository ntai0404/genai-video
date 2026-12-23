// Preload for the pinned CLI and its Node workers. Only the local preview server is needed.
const fs = require('node:fs');
const path = require('node:path');
const cp = require('node:child_process');
const net = require('node:net');
const audit = process.env.GENAI_HF_AUDIT;
const write = data => fs.appendFileSync(audit, JSON.stringify(data) + '\n');
const local = host => ['127.0.0.1', 'localhost', '::1', '[::1]', '0:0:0:0:0:0:0:1'].includes(host);
const deny = (host, optional = false) => {
  write({ blocked: host, optional });
  throw new Error('HyperFrames offline only');
};

const fetchLocal = globalThis.fetch;
globalThis.fetch = async function (input, ...rest) {
  const url = new URL(input?.url || input);
  if (url.protocol !== 'data:' && !local(url.hostname)) {
    // CLI check may probe its optional face detector. Never download it at render time.
    deny(url.hostname, url.href === 'https://cdn.jsdelivr.net/npm/@techstark/opencv-js@4.10.0-release.1/dist/opencv.js');
  }
  return fetchLocal.call(this, input, ...rest);
};
const connect = net.Socket.prototype.connect;
net.Socket.prototype.connect = function (...args) {
  const opt = Array.isArray(args[0]) ? args[0][0] : args[0];
  const host = typeof opt === 'object' ? opt.host : typeof args[1] === 'string' ? args[1] : null;
  if (host && !local(host)) deny(host);
  return connect.apply(this, args);
};

let count = 0;
const spawn = cp.spawn;
cp.spawn = function (file, args, options) {
  const name = path.basename(file).toLowerCase();
  if (/^(chrome-headless-shell|chrome)(\.exe)?$/.test(name) && args && !args.includes('--version')) {
    if (path.resolve(file).toLowerCase() !== process.env.HYPERFRAMES_BROWSER_PATH.toLowerCase()) {
      deny('unlocked Chrome');
    }
    if (process.env.GENAI_HF_REQUIRE_GPU === '1' &&
        (!args.includes('--use-angle=d3d11') || !args.includes('--use-gl=angle') ||
         args.some(s => s.includes('swiftshader') || s === '--disable-gpu'))) {
      deny('GPU fallback during Chrome launch');
    }
    const flags = [
      '--disable-background-networking', '--disable-component-update', '--disable-sync', '--disable-quic',
      '--force-webrtc-ip-handling-policy=disable_non_proxied_udp',
      '--proxy-server=http://127.0.0.1:9', '--proxy-bypass-list=localhost;127.0.0.1;[::1]',
      '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1',
      '--log-net-log=' + audit + '.' + process.pid + '.' + (++count) + '.json'
    ];
    // Never let a D3D11 process silently switch to a software rasterizer after preflight.
    if (args.includes('--use-angle=d3d11')) flags.push('--disable-software-rasterizer');
    // Prepend so that a trailing positional "about:blank" stays last.
    args = [...flags, ...args];
    write({ browser: name, gpu: args.filter(s => /^--(disable-gpu|disable-software-rasterizer|use-angle|use-gl|enable-gpu)/.test(s)) });
  }
  if (/^ff(mpeg|probe)(\.exe)?$/.test(name) && args) {
    if (args.some(s => /^(?:https?|tcp|udp|rtsp|rtmp|srt|ftp):/i.test(s))) deny('network media');
  }
  return spawn.call(this, file, args, options);
};
require('node:module').syncBuiltinESMExports();
write({ guard: 'loopback' });
