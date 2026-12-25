/*
 * HyperFrames 2D rig. Selectively adapted with reach limits and absolute time.
 *
 * doorlessai/stickman-video-director (formerly kaomei/stickman-video-director)
 * Commit cfe229e4ef6dd36febd540c9af40808a14124ed4
 * skills/directing-stickman-videos/scripts/b6-scene.mjs and b-code-motion-kit.mjs
 *
 * MIT License
 *
 * Copyright (c) 2026 Stickman Video Director contributors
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
 *
 * JDhruv14/line-art-animation
 * Commit f9be468823ce9efa763be038dca1a90077d2404e
 * lib/gait.ts
 *
 * MIT License
 *
 * Copyright (c) 2026 JDhruv14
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
  root.HyperFramesRig = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const finite = Number.isFinite;
  const point = p => Array.isArray(p) && p.length === 2 && finite(p[0]) && finite(p[1]);
  const side = n => n === 1 || n === -1;

  // Points are [x,y] in the same space. Always draw to end, even when clamped.
  function twoBoneIK(root, target, upper, lower, bend = 1) {
    if (!point(root) || !point(target) || !side(bend) ||
        !finite(upper) || !finite(lower) || upper <= 0 || lower <= 0) {
      throw new RangeError('Expected two points, positive lengths and bend +1 or -1');
    }
    const dx = target[0] - root[0], dy = target[1] - root[1];
    const requested = Math.hypot(dx, dy);
    const sum = upper + lower, diff = upper - lower;
    const eps = Math.min(1e-6, Math.min(upper, lower) * 0.001);
    const minReach = Math.abs(diff) + eps, maxReach = sum - eps;
    if (!finite(requested) || !(0 < minReach && minReach < maxReach && maxReach < sum)) {
      throw new RangeError('Unrepresentable limb or target');
    }
    const reach = Math.max(minReach, Math.min(requested, maxReach));
    const clamped = reach !== requested;
    // At the root there is no direction. Pick +x, never the previous frame.
    const ux = requested ? dx / requested : 1, uy = requested ? dy / requested : 0;
    const along = (reach + (diff / reach) * sum) / 2;
    const height = bend * Math.sqrt(Math.max(0, (upper - along) * (upper + along)));
    const joint = [root[0] + along * ux - height * uy, root[1] + along * uy + height * ux];
    const end = clamped ? [root[0] + reach * ux, root[1] + reach * uy] : target.slice();
    return { joint, end, clamped };
  }

  // Offset in the last bone's local axes. Rotation and output angle are in radians.
  function attachProp({ joint, end }, offset = [0, 0], rotation = 0) {
    if (!point(joint) || !point(end) || !point(offset) || !finite(rotation)) {
      throw new RangeError('Invalid prop attachment');
    }
    const angle = Math.atan2(end[1] - joint[1], end[0] - joint[0]);
    const c = Math.cos(angle), s = Math.sin(angle);
    return {
      x: end[0] + offset[0] * c - offset[1] * s,
      y: end[1] + offset[0] * s + offset[1] * c,
      angle: angle + rotation,
    };
  }

  // One period covers both steps. Ground and landing points are world coordinates.
  function gait(seconds, { x = 0, ground = 0, period = 1, stride = 40, direction = 1,
                           duty = 0.62, lift = 5, thigh = 24, shin = 24 } = {}) {
    if (![seconds, x, ground, period, stride, duty, lift, thigh, shin].every(finite) ||
        period <= 0 || stride <= 0 || !side(direction) || duty <= 0 || duty >= 1 ||
        lift < 0 || thigh <= 0 || shin <= 0) throw new RangeError('Invalid gait');
    const phase = seconds / period, travel = direction * stride;
    const hipX = x + phase * travel, reach = 0.98 * (thigh + shin);
    const feet = [0, 0.5].map(offset => {
      const cycle = Math.floor(phase + offset), u = phase + offset - cycle;
      const swing = Math.max(0, (u - duty) / (1 - duty));
      // A fixed landing during stance, with zero velocity at both ends of swing.
      const advance = swing ** 3 * (10 + swing * (6 * swing - 15));
      const ankle = [x + travel * (cycle - offset + duty / 2 + advance),
                     ground - lift * Math.sin(Math.PI * swing) ** 2];
      return { ankle, stance: u < duty };
    });
    // Smoothly transfer support between legs without popping at double contact.
    const [a, b] = feet.map(({ ankle }) => {
      const dx = ankle[0] - hipX;
      if (Math.abs(dx) >= reach) throw new RangeError('Shorten the stride');
      return ankle[1] - Math.sqrt(reach * reach - dx * dx);
    });
    const hip = [hipX, (a + b + Math.hypot(a - b, 0.04 * reach)) / 2];
    for (const foot of feet) {
      const leg = twoBoneIK(hip, foot.ankle, thigh, shin, -direction);
      if (leg.clamped) throw new RangeError('Adjust stride, foot lift or leg proportions');
      foot.knee = leg.joint;
    }
    return { hip, feet };
  }

  // Compile one actor's verified takes once. Line bounds are absolute 48 kHz
  // samples, Rhubarb intervals are seconds relative to the start of each take.
  function rhubarb(lines) {
    const rate = 48000, spans = [];
    let lastEnd = 0;
    for (const { start, end, mouthCues, rate: hz = rate } of lines) {
      if (hz !== rate || !Number.isSafeInteger(start) || !Number.isSafeInteger(end) ||
          start < lastEnd || start >= end || !Array.isArray(mouthCues) || !mouthCues.length) {
        throw new RangeError('Invalid or overlapping mouth tracks');
      }
      let previous = 0;
      for (const cue of mouthCues) {
        const a = Math.round(cue.start * rate), b = Math.round(cue.end * rate);
        if (!finite(cue.start) || cue.start < 0 || !finite(cue.end) || a !== previous || b <= a ||
            a >= end - start || b > end - start + rate / 100 ||
            typeof cue.value !== 'string' || !/^[A-HX]$/.test(cue.value)) {
          throw new RangeError('Invalid Rhubarb cue');
        }
        spans.push({ start: start + a, end: Math.min(end, start + b), value: cue.value });
        previous = b;
      }
      if (Math.abs(previous - (end - start)) > rate / 100) throw new RangeError('Incomplete alignment');
      lastEnd = end;
    }
    if (!spans.length) throw new RangeError('Missing Rhubarb cues');
    return function mouthAt(seconds) {
      if (!finite(seconds)) throw new RangeError('Expected absolute seconds');
      // Match sound.rhubarb: round half to even at query time, then [start,end).
      const raw = seconds * rate, nearest = Math.round(raw);
      const sample = nearest % 2 && nearest - raw === 0.5 ? nearest - 1 : nearest;
      let lo = 0, hi = spans.length;
      while (lo < hi) {
        const mid = Math.floor((lo + hi) / 2);
        if (spans[mid].start <= sample) lo = mid + 1;
        else hi = mid;
      }
      const hit = spans[lo - 1];
      return hit && sample < hit.end ? hit.value : 'X';
    };
  }

  return { twoBoneIK, gait, attachProp, rhubarb };
});
