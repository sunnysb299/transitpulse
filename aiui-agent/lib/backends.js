// Two interchangeable ways to answer one photo. Both return the same shape:
// { status, lines, spoken, confidence, evidence, backend, ms }
import wx from 'wx';
import { API_BASE, TEAM_TOKEN, TIMEOUT_MS } from './config.js';
import { SYSTEM, JSON_FORMAT, userText } from './prompts.js';
import { render, parseModelJson, clean } from './hud.js';

function withTimeout(promise, ms) {
  let timer;
  return Promise.race([
    promise,
    new Promise((_, reject) => { timer = setTimeout(() => reject(new Error('timeout')), ms); }),
  ]).finally(() => clearTimeout(timer));
}

function bytesToDataUrl(buffer, mimeType) {
  const bytes = new Uint8Array(buffer);
  let binary = '';
  for (let i = 0; i < bytes.length; i += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  }
  return `data:${mimeType};base64,${btoa(binary)}`;
}

function errorResult(backend, msg, ms) {
  return { status: 'error', lines: [clean(msg), 'Tap to retry'], spoken: msg, confidence: 'low', evidence: '', backend, ms };
}

// A: Rokid's built-in LanguageModel (docs: 3-api/ai/language-model, 4-tutorials/ai/describe-an-image).
// Which model runs is not documented, and image support depends on it.
export async function askRokid(photo, req) {
  const t0 = Date.now();
  let session;
  try {
    const status = await LanguageModel.availability();
    if (status !== 'available') return errorResult('rokid', `AI ${status}`, Date.now() - t0);
    session = await LanguageModel.create({ initialPrompts: [{ role: 'system', content: SYSTEM }] });
    const url = bytesToDataUrl(photo.data, photo.mimeType || 'image/jpeg');
    const text = await withTimeout(session.prompt([{
      role: 'user',
      content: [
        { type: 'text', text: `${userText(req)}\n\n${JSON_FORMAT}` },
        { type: 'image_url', image_url: { url } },
      ],
    }]), TIMEOUT_MS);
    const r = parseModelJson(text);
    const ms = Date.now() - t0;
    if (!r) {
      // Show what it said anyway, flagged, so we can judge it in the bench.
      return { status: 'unparsed', lines: [clean(text), '(unparsed)'], spoken: '', confidence: 'low', evidence: String(text).slice(0, 200), backend: 'rokid', ms };
    }
    return { status: r.status, lines: render(r), spoken: r.spoken, confidence: r.confidence, evidence: r.evidence, hint: r.hint || '', backend: 'rokid', ms };
  } catch (e) {
    return errorResult('rokid', e && e.message === 'timeout' ? 'AI timed out' : 'AI error', Date.now() - t0);
  } finally {
    if (session) session.destroy();
  }
}

function postPhoto(photo, query) {
  return new Promise((resolve, reject) => {
    wx.request({
      url: `${API_BASE}/analyze?${query}`,
      method: 'POST',
      header: { Authorization: `Bearer ${TEAM_TOKEN}`, 'content-type': photo.mimeType || 'image/jpeg' },
      data: photo.data,
      timeout: TIMEOUT_MS,
      success: (res) => resolve(res),
      fail: reject,
    });
  });
}

// B: our server -> Claude (engine/server.py). One retry on network failure.
export async function askClaude(photo, req) {
  const t0 = Date.now();
  const params = { mode: req.mode, dest: req.destination, line: req.line, question: req.question, time: req.localTime };
  const query = Object.keys(params).filter((k) => params[k])
    .map((k) => `${encodeURIComponent(k)}=${encodeURIComponent(params[k])}`).join('&');
  for (let attempt = 0; attempt < 2; attempt += 1) {
    try {
      const res = await postPhoto(photo, query);
      const body = typeof res.data === 'string' ? JSON.parse(res.data) : res.data;
      if (res.statusCode === 401) return errorResult('claude', 'Server token wrong', Date.now() - t0);
      if (!body || !body.lines) return errorResult('claude', 'Bad server reply', Date.now() - t0);
      return { status: body.status, lines: body.lines, spoken: body.spoken || '', confidence: body.confidence || '', evidence: body.evidence || '', hint: body.hint || '', backend: 'claude', ms: Date.now() - t0 };
    } catch (e) {
      if (attempt === 1) return errorResult('claude', 'No connection', Date.now() - t0);
    }
  }
  return errorResult('claude', 'No connection', Date.now() - t0);
}

export function ask(backend, photo, req) {
  return backend === 'claude' ? askClaude(photo, req) : askRokid(photo, req);
}

export function localTimeString(d = new Date()) {
  const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  let h = d.getHours();
  const ampm = h >= 12 ? 'PM' : 'AM';
  h = h % 12 || 12;
  const mm = d.getMinutes() < 10 ? `0${d.getMinutes()}` : `${d.getMinutes()}`;
  return `${days[d.getDay()]} ${months[d.getMonth()]} ${d.getDate()} ${d.getFullYear()}, ${h}:${mm} ${ampm}`;
}
