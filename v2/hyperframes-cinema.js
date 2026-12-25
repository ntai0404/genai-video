/*
 * HyperFrames Cinema & Optical Post-FX Helper (offline UMD, pure MIT)
 *
 * Selectively adapted from MIT-licensed code in lemomo-ai/lemo-opuscar
 *   Upstream commit: 439b98af08b04400f8fd8a8dd19cd773c0c96532 (439b98a)
 *   MIT code sources: core/lib.js (monotone, track), core/three/post.js (light DOF/bloom/vignette profile)
 *
 * MIT License
 *
 * Copyright (c) 2026 SecondFirst Pty Ltd, trading as LemoLab
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all
 * copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 * SOFTWARE.
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else if (typeof define === 'function' && define.amd) define([], () => api);
  if (root) root.HyperFramesCinema = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const finite = Number.isFinite;

  // Monotone cubic interpolation (Fritsch-Carlson): deterministic, zero overshoot.
  function monotone(keys) {
    if (!Array.isArray(keys) || keys.length === 0) {
      throw new RangeError('monotone requires a non-empty array of [t, value] pairs');
    }
    const n = keys.length;
    const xs = new Array(n);
    const ys = new Array(n);
    for (let i = 0; i < n; i++) {
      const k = keys[i];
      if (!Array.isArray(k) || k.length < 2 || !finite(k[0]) || !finite(k[1])) {
        throw new RangeError('Each keyframe must be [finiteTime, finiteValue]');
      }
      if (i > 0 && !(k[0] > xs[i - 1])) {
        throw new RangeError('Keyframe times must be strictly increasing');
      }
      xs[i] = k[0];
      ys[i] = k[1];
    }
    if (n === 1) return () => ys[0];
    const d = new Array(n - 1);
    const m = new Array(n).fill(0);
    for (let i = 0; i < n - 1; i++) d[i] = (ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]);
    m[0] = d[0];
    m[n - 1] = d[n - 2];
    for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) * 0.5;
    for (let i = 0; i < n - 1; i++) {
      if (d[i] === 0) {
        m[i] = m[i + 1] = 0;
        continue;
      }
      const a = m[i] / d[i];
      const b = m[i + 1] / d[i];
      const s = a * a + b * b;
      if (s > 9) {
        const k = 3 / Math.sqrt(s);
        m[i] = k * a * d[i];
        m[i + 1] = k * b * d[i];
      }
    }
    return function sample(t) {
      if (t <= xs[0]) return ys[0];
      if (t >= xs[n - 1]) return ys[n - 1];
      let i = 0;
      while (t > xs[i + 1]) i++;
      const h = xs[i + 1] - xs[i];
      const u = (t - xs[i]) / h;
      const u2 = u * u;
      const u3 = u2 * u;
      return (2 * u3 - 3 * u2 + 1) * ys[i] +
        (u3 - 2 * u2 + u) * h * m[i] +
        (-2 * u3 + 3 * u2) * ys[i + 1] +
        (u3 - u2) * h * m[i + 1];
    };
  }

  // Multi-dimensional deterministic keyframe track: [[t, [x, y, ...]], ...] -> (t) => [...]
  function track(keys) {
    if (!Array.isArray(keys) || keys.length === 0 || !Array.isArray(keys[0][1])) {
      throw new RangeError('track requires [[t, [v0, ...]], ...]');
    }
    const dim = keys[0][1].length;
    const fns = [];
    for (let j = 0; j < dim; j++) {
      fns.push(monotone(keys.map(k => [k[0], k[1][j]])));
    }
    return function sampleTrack(t) {
      return fns.map(fn => fn(t));
    };
  }

  // Defaults tuned for Intel Iris Xe D3D11 + H.264 CRF 16: grain is OFF by default.
  const DEFAULTS = Object.freeze({
    celOptical: Object.freeze({
      halation: true,
      bloom: 0.85,
      streak: 0.065,
      chromaticAberration: 0.0045,
      scanlines: 0.045,
      vignette: 0.34,
      grain: false,
    }),
    impastoRelief: Object.freeze({
      relief: 2.6,
      specular: 0.24,
      weave: 0.08,
      vignette: 0.22,
      grain: false,
    }),
    threeLightPost: Object.freeze({
      dof: true,
      dofSamples: 24,
      maxCoc: 13,
      bloom: true,
      bloomStrength: 0.2,
      bloomRadius: 0.5,
      bloomThreshold: 1.4,
      vignette: true,
      vignetteAmount: 0.32,
      ao: false,
      ssaa: 1,
      grain: false,
      domTextLayer: 'above-canvas',
    }),
  });

  function threeLightPostConfig(overrides = {}) {
    const cfg = Object.assign({}, DEFAULTS.threeLightPost, overrides || {});
    cfg.dofSamples = Math.max(8, Math.min(32, Math.round(cfg.dofSamples)));
    cfg.ssaa = Math.max(1, Math.min(2, cfg.ssaa));
    cfg.grain = Boolean(cfg.grain);
    cfg.ao = Boolean(cfg.ao);
    cfg.domTextLayer = 'above-canvas';
    return cfg;
  }

  // Keep DOM Vietnamese text cleanly above WebGL2 optical shaders so glyphs never blur.
  function ensureTextOverlay(container, selector = '#title') {
    if (!container || typeof container.querySelectorAll !== 'function') return [];
    const nodes = Array.from(container.querySelectorAll(selector));
    for (const el of nodes) {
      if (el && el.style) {
        if (!el.style.position || el.style.position === 'static') el.style.position = 'absolute';
        el.style.zIndex = '2';
        el.style.pointerEvents = 'none';
      }
    }
    return nodes;
  }

  function createQuadPipeline(glCanvas, fsSrc) {
    const gl = glCanvas.getContext('webgl2', { antialias: false, preserveDrawingBuffer: true });
    if (!gl) throw new Error('WebGL2 hardware context required');
    const vsSrc = `#version 300 es
    in vec2 aPos;
    out vec2 vUv;
    void main() {
      vUv = aPos * 0.5 + 0.5;
      vUv.y = 1.0 - vUv.y;
      gl_Position = vec4(aPos, 0.0, 1.0);
    }`;
    const compile = (type, src) => {
      const sh = gl.createShader(type);
      gl.shaderSource(sh, src);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
      return sh;
    };
    const prog = gl.createProgram();
    gl.attachShader(prog, compile(gl.VERTEX_SHADER, vsSrc));
    gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fsSrc));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'aPos');
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    const tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    return { gl, prog, tex };
  }

  // Reusable WebGL2 80s Cel-Anime optical layer (halation + bloom + CA + CRT scanlines; grain off by default).
  function celOptical(glCanvas, opts = {}) {
    const cfg = Object.assign({}, DEFAULTS.celOptical, opts || {});
    const fsSrc = `#version 300 es
    precision highp float;
    in vec2 vUv;
    out vec4 outColor;
    uniform sampler2D uTex;
    uniform vec2 uRes;
    uniform float uBloom, uStreak, uCa, uScan, uVig, uHal;
    vec3 tex(vec2 uv) { return texture(uTex, clamp(uv, 0.001, 0.999)).rgb; }
    float lum(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
    void main() {
      vec2 px = 1.0 / uRes;
      vec2 dc = vUv - 0.5;
      vec2 ca = dc * length(dc) * uCa;
      vec3 base = vec3(tex(vUv + ca).r, tex(vUv).g, tex(vUv - ca).b);
      vec3 glow = vec3(0.0);
      float wsum = 0.0;
      if (uBloom > 0.001) {
        const int N = 24;
        for (int i = 0; i < N; i++) {
          float fi = float(i);
          float ang = fi * 2.399963;
          float rad = mix(2.0, 22.0, sqrt((fi + 0.5) / float(N)));
          vec3 s = tex(vUv + vec2(cos(ang), sin(ang)) * rad * px);
          float hi = smoothstep(0.42, 0.95, lum(s));
          float w = exp(-rad * 0.09);
          vec3 hal = mix(s, s * vec3(1.18, 0.88, 1.08), uHal * 0.35);
          glow += hal * hi * w;
          wsum += w;
        }
        glow /= max(wsum, 0.0001);
      }
      vec3 streak = vec3(0.0);
      if (uStreak > 0.001) {
        for (int k = -6; k <= 6; k++) {
          vec3 s = tex(vUv + vec2(float(k) * 5.0 * px.x, 0.0));
          streak += s * smoothstep(0.68, 1.0, lum(s)) * exp(-abs(float(k)) * 0.32);
        }
      }
      vec3 col = base + glow * uBloom + streak * uStreak;
      if (uScan > 0.001) col *= (1.0 - uScan) + uScan * sin(vUv.y * uRes.y * 3.14159);
      col *= 1.0 - uVig * smoothstep(0.32, 0.86, length(dc * vec2(1.18, 1.0)));
      col = col / (1.0 + col * 0.16);
      outColor = vec4(clamp(col, 0.0, 1.0), 1.0);
    }`;
    const { gl, prog, tex } = createQuadPipeline(glCanvas, fsSrc);
    const u = k => gl.getUniformLocation(prog, k);
    return function renderCel(srcCanvas, _t, overrides) {
      const c = overrides ? Object.assign({}, cfg, overrides) : cfg;
      gl.viewport(0, 0, glCanvas.width, glCanvas.height);
      gl.useProgram(prog);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, srcCanvas);
      gl.uniform2f(u('uRes'), glCanvas.width, glCanvas.height);
      gl.uniform1f(u('uBloom'), c.bloom);
      gl.uniform1f(u('uStreak'), c.streak);
      gl.uniform1f(u('uCa'), c.chromaticAberration);
      gl.uniform1f(u('uScan'), c.scanlines);
      gl.uniform1f(u('uVig'), c.vignette);
      gl.uniform1f(u('uHal'), c.halation ? 1.0 : 0.0);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    };
  }

  // Reusable WebGL2 Impasto oil-paint relief shader (structure-aligned brush heightfield; grain off by default).
  function impastoRelief(glCanvas, opts = {}) {
    const cfg = Object.assign({}, DEFAULTS.impastoRelief, opts || {});
    const fsSrc = `#version 300 es
    precision highp float;
    in vec2 vUv;
    out vec4 outColor;
    uniform sampler2D uTex;
    uniform vec2 uRes;
    uniform float uRelief, uSpec, uWeave, uVig;
    float hash21(vec2 p) {
      p = fract(p * vec2(123.34, 456.21));
      p += dot(p, p + 45.32);
      return fract(p.x * p.y);
    }
    float vnoise(vec2 p) {
      vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f);
      return mix(mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
                 mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x), u.y);
    }
    float lum(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
    float heightAt(vec2 uv, vec2 px) {
      float lx = lum(texture(uTex, uv + vec2(px.x * 2.0, 0.0)).rgb) - lum(texture(uTex, uv - vec2(px.x * 2.0, 0.0)).rgb);
      float ly = lum(texture(uTex, uv + vec2(0.0, px.y * 2.0)).rgb) - lum(texture(uTex, uv - vec2(0.0, px.y * 2.0)).rgb);
      float ang = atan(ly, lx) + 1.5708;
      vec2 p = mat2(cos(ang), -sin(ang), sin(ang), cos(ang)) * (uv * uRes * 0.085);
      float dab = vnoise(p * vec2(0.55, 2.2));
      float bristle = vnoise(p * vec2(1.4, 9.5)) * 0.42;
      float ridge = clamp(length(vec2(lx, ly)) * 5.2, 0.0, 1.0);
      float weave = (sin(uv.x * uRes.x * 1.15) * sin(uv.y * uRes.y * 1.15)) * uWeave;
      return dab * 0.65 + bristle + ridge * 0.55 + weave;
    }
    void main() {
      vec2 px = 1.0 / uRes;
      vec3 c0 = texture(uTex, vUv).rgb;
      vec3 c1 = texture(uTex, vUv + vec2(px.x * 2.5, -px.y)).rgb;
      vec3 c2 = texture(uTex, vUv - vec2(px.x * 2.5, -px.y)).rgb;
      vec3 albedo = c0 * 0.56 + (c1 + c2) * 0.22;
      float hC = heightAt(vUv, px);
      float hR = heightAt(vUv + vec2(px.x * 1.6, 0.0), px);
      float hU = heightAt(vUv + vec2(0.0, px.y * 1.6), px);
      vec3 n = normalize(vec3((hC - hR) * uRelief, (hC - hU) * uRelief, 1.0));
      vec3 lightDir = normalize(vec3(-0.62, -0.55, 0.56));
      vec3 halfVec = normalize(lightDir + vec3(0.0, 0.0, 1.0));
      float diff = 0.78 + 0.34 * max(dot(n, lightDir), 0.0);
      float spec = pow(max(dot(n, halfVec), 0.0), 22.0) * uSpec;
      vec3 col = albedo * diff + vec3(1.0, 0.94, 0.80) * spec;
      vec2 dc = vUv - 0.5;
      col *= 1.0 - uVig * smoothstep(0.38, 0.88, length(dc * vec2(1.12, 1.0)));
      outColor = vec4(clamp(col, 0.0, 1.0), 1.0);
    }`;
    const { gl, prog, tex } = createQuadPipeline(glCanvas, fsSrc);
    const u = k => gl.getUniformLocation(prog, k);
    return function renderImpasto(srcCanvas, _t, overrides) {
      const c = overrides ? Object.assign({}, cfg, overrides) : cfg;
      gl.viewport(0, 0, glCanvas.width, glCanvas.height);
      gl.useProgram(prog);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, srcCanvas);
      gl.uniform2f(u('uRes'), glCanvas.width, glCanvas.height);
      gl.uniform1f(u('uRelief'), c.relief);
      gl.uniform1f(u('uSpec'), c.specular);
      gl.uniform1f(u('uWeave'), c.weave);
      gl.uniform1f(u('uVig'), c.vignette);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    };
  }

  return {
    DEFAULTS,
    monotone,
    track,
    threeLightPostConfig,
    ensureTextOverlay,
    celOptical,
    impastoRelief,
  };
});
