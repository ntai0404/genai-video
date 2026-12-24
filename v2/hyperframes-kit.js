/*
 * HyperFrames Deterministic Motion & Camera Kit (offline helper)
 *
 * Adapted selectively from doorlessai/explainer-video
 *   Upstream commit: 2bb84a407dbe7786ad60a839d05f4fae7e08519c (2bb84a4)
 *   Sources: core/runtime/motion.js, core/runtime/stage.js (useCamera)
 *
 * MIT License
 *
 * Copyright (c) 2026 Crazy Mei (@CrazyKaomei / github.com/kaomei)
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
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.HyperFramesKit = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const TAU = Math.PI * 2;

  function clamp(v, min = 0, max = 1) {
    return v < min ? min : v > max ? max : v;
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function invLerp(a, b, v) {
    if (Math.abs(b - a) < 1e-9) return 0;
    return clamp((v - a) / (b - a), 0, 1);
  }

  function remap(v, inMin, inMax, outMin, outMax, easeFn = null) {
    let t = invLerp(inMin, inMax, v);
    if (easeFn) t = easeFn(t);
    return lerp(outMin, outMax, t);
  }

  function smoothstep(edge0, edge1, x) {
    const t = invLerp(edge0, edge1, x);
    return t * t * (3 - 2 * t);
  }

  function smootherstep(edge0, edge1, x) {
    const t = invLerp(edge0, edge1, x);
    return t * t * t * (t * (t * 6 - 15) + 10);
  }

  const Easing = {
    linear: (t) => clamp(t),
    easeOutQuad: (t) => {
      const x = clamp(t);
      return 1 - (1 - x) * (1 - x);
    },
    easeOutCubic: (t) => {
      const x = clamp(t);
      return 1 - Math.pow(1 - x, 3);
    },
    easeOutQuart: (t) => {
      const x = clamp(t);
      return 1 - Math.pow(1 - x, 4);
    },
    easeOutQuint: (t) => {
      const x = clamp(t);
      return 1 - Math.pow(1 - x, 5);
    },
    easeOutExpo: (t) => {
      const x = clamp(t);
      return x >= 1 ? 1 : 1 - Math.pow(2, -10 * x);
    },
    easeInCubic: (t) => Math.pow(clamp(t), 3),
    easeInExpo: (t) => {
      const x = clamp(t);
      return x <= 0 ? 0 : Math.pow(2, 10 * x - 10);
    },
    easeInOutCubic: (t) => {
      const x = clamp(t);
      return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
    },
    easeInOutQuart: (t) => {
      const x = clamp(t);
      return x < 0.5 ? 8 * x * x * x * x : 1 - Math.pow(-2 * x + 2, 4) / 2;
    },
    easeInOutQuint: (t) => {
      const x = clamp(t);
      return x < 0.5 ? 16 * x * x * x * x * x : 1 - Math.pow(-2 * x + 2, 5) / 2;
    },
    easeOutBack: (t, overshoot = 1.45) => {
      const x = clamp(t);
      const c3 = overshoot + 1;
      return 1 + c3 * Math.pow(x - 1, 3) + overshoot * Math.pow(x - 1, 2);
    },
  };

  function spring(dt, { stiffness = 190, damping = 20, mass = 1, velocity = 0 } = {}) {
    if (dt <= 0) return 0;
    const w0 = Math.sqrt(stiffness / mass);
    const zeta = damping / (2 * Math.sqrt(stiffness * mass));
    if (zeta < 1) {
      const wd = w0 * Math.sqrt(1 - zeta * zeta);
      const env = Math.exp(-zeta * w0 * dt);
      const cos = Math.cos(wd * dt);
      const sin = Math.sin(wd * dt);
      const b = (zeta * w0 - velocity) / wd;
      return 1 - env * (cos + b * sin);
    }
    const env = Math.exp(-w0 * dt);
    return 1 - env * (1 + (w0 - velocity) * dt);
  }

  function stagger(t, index, start, step = 0.08, duration = 0.55, easeFn = Easing.easeOutCubic) {
    const local = (t - (start + index * step)) / Math.max(0.001, duration);
    return easeFn(clamp(local, 0, 1));
  }

  function springStagger(t, index, start, step = 0.09, springCfg = {}) {
    const dt = t - (start + index * step);
    if (dt <= 0) return 0;
    return spring(dt, springCfg);
  }

  function sceneWindow(t, start, end, fadeIn = 0.35, fadeOut = 0.35) {
    const active = t >= start && t < end;
    const localT = Math.max(0, t - start);
    const duration = Math.max(0.001, end - start);
    const p = clamp((t - start) / duration, 0, 1);
    const enter = fadeIn > 0 ? Easing.easeOutCubic(clamp((t - start) / fadeIn, 0, 1)) : 1;
    const exit = fadeOut > 0 ? Easing.easeInCubic(clamp((end - t) / fadeOut, 0, 1)) : 1;
    const alpha = active ? Math.min(enter, exit) : 0;
    return { active, localT, duration, p, enter, exit, alpha };
  }

  function hashSeed(seed) {
    if (typeof seed === 'number') return seed >>> 0;
    const s = String(seed);
    let h = 2166136261 >>> 0;
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }

  function createRng(seed = 42) {
    let a = hashSeed(seed) || 1;
    return function next() {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function noise2D(x, y, seed = 1337) {
    const s = hashSeed(seed);
    const xi = Math.floor(x);
    const yi = Math.floor(y);
    const xf = x - xi;
    const yf = y - yi;

    const hash2 = (ix, iy) => {
      let h = (Math.imul(ix, 374761393) + Math.imul(iy, 668265263) + s) | 0;
      h = Math.imul(h ^ (h >>> 13), 1274126177);
      return ((h ^ (h >>> 16)) >>> 0) / 2147483648 - 1;
    };

    const u = xf * xf * (3 - 2 * xf);
    const v = yf * yf * (3 - 2 * yf);
    const n00 = hash2(xi, yi);
    const n10 = hash2(xi + 1, yi);
    const n01 = hash2(xi, yi + 1);
    const n11 = hash2(xi + 1, yi + 1);
    return lerp(lerp(n00, n10, u), lerp(n01, n11, u), v);
  }

  function withAlpha(hex, alpha = 1) {
    const a = clamp(alpha, 0, 1);
    if (hex.startsWith('rgba(')) {
      return hex.replace(/,[^,]+\)$/, `, ${a})`);
    }
    if (hex.startsWith('rgb(')) {
      return hex.replace('rgb(', 'rgba(').replace(')', `, ${a})`);
    }
    let c = hex.replace('#', '');
    if (c.length === 3) {
      c = c[0] + c[0] + c[1] + c[1] + c[2] + c[2];
    }
    const num = parseInt(c.slice(0, 6), 16);
    const r = (num >> 16) & 255;
    const g = (num >> 8) & 255;
    const b = num & 255;
    return `rgba(${r}, ${g}, ${b}, ${a})`;
  }

  function lerpColor(hexA, hexB, t) {
    const parse = (h) => {
      let c = h.replace('#', '');
      if (c.length === 3) c = c[0] + c[0] + c[1] + c[1] + c[2] + c[2];
      const n = parseInt(c.slice(0, 6), 16);
      return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
    };
    const [r1, g1, b1] = parse(hexA);
    const [r2, g2, b2] = parse(hexB);
    const k = clamp(t, 0, 1);
    const r = Math.round(lerp(r1, r2, k));
    const g = Math.round(lerp(g1, g2, k));
    const b = Math.round(lerp(b1, b2, k));
    return `rgb(${r}, ${g}, ${b})`;
  }

  function useCamera(ctx, width, height, cam = {}, drawFn) {
    const { x = 0, y = 0, zoom = 1, rotate = 0, shake = 0, t = 0, seed = 77 } = cam;
    ctx.save();
    const sx = shake > 0 ? noise2D(t * 19.3, 1.7, seed) * shake : 0;
    const sy = shake > 0 ? noise2D(3.1, t * 21.7, seed + 5) * shake : 0;
    const sr = shake > 0 ? noise2D(t * 14.1, 8.2, seed + 11) * (shake * 0.0006) : 0;
    ctx.translate(width * 0.5 + sx, height * 0.5 + sy);
    ctx.scale(zoom, zoom);
    if (rotate || sr) ctx.rotate(rotate + sr);
    ctx.translate(-width * 0.5 - x, -height * 0.5 - y);
    drawFn(ctx);
    ctx.restore();
  }

  function bindTimeline(gsap, duration, drawAt, id = 'film') {
    const clock = { t: 0 };
    const tl = gsap.timeline({ paused: true });
    tl.to(clock, {
      t: duration,
      duration,
      ease: 'none',
      onUpdate: () => drawAt(clock.t),
    });
    drawAt(0);
    if (typeof window !== 'undefined') {
      window.__timelines = window.__timelines || {};
      window.__timelines[id] = tl;
    }
    return tl;
  }

  return {
    TAU,
    clamp,
    lerp,
    invLerp,
    remap,
    smoothstep,
    smootherstep,
    Easing,
    spring,
    stagger,
    springStagger,
    sceneWindow,
    hashSeed,
    createRng,
    noise2D,
    withAlpha,
    lerpColor,
    useCamera,
    bindTimeline,
  };
});
