// Ported from engine/transitpulse/hud.py: keep whatever the model says inside the display.
import { HUD_MAX_CHARS } from './prompts.js';

const SWAPS = { '←': '<-', '→': '->', '↑': '^', '↓': 'v', '–': '-', '—': '-', '’': "'", '“': '"', '”': '"' };

export function clean(text, limit = HUD_MAX_CHARS) {
  let t = String(text || '');
  Object.keys(SWAPS).forEach((k) => { t = t.split(k).join(SWAPS[k]); });
  t = t.replace(/[^\x20-\x7E]/g, '').replace(/\s+/g, ' ').trim();
  if (t.length <= limit) return t;
  let cut = t.slice(0, limit - 1);
  const sp = cut.lastIndexOf(' ');
  if (sp >= Math.floor(limit / 2)) cut = cut.slice(0, sp);
  return `${cut.replace(/[ \-,]+$/, '')}~`;
}

export function render(r) {
  const lines = [clean(r.line1), clean(r.line2)];
  if (r.hint && String(r.hint).trim()) lines.push(clean(r.hint));
  return lines.filter(Boolean);
}

// The built-in model has no schema enforcement: pull the first {...} out of its reply.
export function parseModelJson(text) {
  const s = String(text || '');
  const start = s.indexOf('{');
  const end = s.lastIndexOf('}');
  if (start < 0 || end <= start) return null;
  try {
    const o = JSON.parse(s.slice(start, end + 1));
    if (typeof o.line1 !== 'string' || typeof o.status !== 'string') return null;
    return { line2: '', hint: '', spoken: '', confidence: 'low', evidence: '', ...o };
  } catch (e) {
    return null;
  }
}
