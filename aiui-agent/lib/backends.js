// Two interchangeable ways to answer one photo. Both return the same shape:
// { status, lines, spoken, confidence, evidence, backend, ms }
import wx from 'wx';
import { API_BASE as RAW_BASE, TEAM_TOKEN as RAW_TOKEN, TIMEOUT_MS } from './config.js';

// Forgive common paste mistakes: spaces, quotes, trailing slash, a pasted /health or /analyze.
export const API_BASE = String(RAW_BASE || '').trim().replace(/^['"]|['"]$/g, '').replace(/\/(health|analyze)\/?$/, '').replace(/\/+$/, '');
export const TEAM_TOKEN = String(RAW_TOKEN || '').trim().replace(/^['"]|['"]$/g, '');
export const BUILD = '2026-12-05f';
import { SYSTEM, JSON_FORMAT, userText } from './prompts.js';
import { render, parseModelJson, clean } from './hud.js';
import { PROBE_DATA_URL } from './probe.js';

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

// Trust the file's first bytes over any declared type.
export function sniffMime(buffer, fallback) {
  const b = new Uint8Array(buffer, 0, Math.min(12, buffer.byteLength));
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return 'image/jpeg';
  if (b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47) return 'image/png';
  if (b[0] === 0x52 && b[1] === 0x49 && b[2] === 0x46 && b[3] === 0x46 && b[8] === 0x57 && b[9] === 0x45) return 'image/webp';
  return fallback || 'image/jpeg';
}

// What we actually send, for the logs: size, first bytes, data URL prefix and length.
export function imageInfo(buffer, declaredMime) {
  const head = Array.from(new Uint8Array(buffer, 0, Math.min(4, buffer.byteLength)))
    .map((x) => x.toString(16).padStart(2, '0')).join(' ');
  const mime = sniffMime(buffer, declaredMime);
  return { bytes: buffer.byteLength, head, declaredMime: declaredMime || null, mime };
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
    // Like the official describe-an-image tutorial: plain create(), text + image in one user message.
    session = await LanguageModel.create();
    const mime = sniffMime(photo.data, photo.mimeType);
    const url = bytesToDataUrl(photo.data, mime);
    console.log(JSON.stringify({ sent: { ...imageInfo(photo.data, photo.mimeType), urlPrefix: url.slice(0, 40), urlLength: url.length } }));
    const text = await withTimeout(session.prompt([{
      role: 'user',
      content: [
        { type: 'text', text: `${SYSTEM}\n${userText(req)}\n\n${JSON_FORMAT}` },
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
  if (!API_BASE || API_BASE.indexOf('YOUR-SERVER') >= 0) return errorResult('claude', 'Set API_BASE in config', 0);
  if (API_BASE.indexOf('https://') !== 0) return errorResult('claude', 'API_BASE needs https://', 0);
  const params = { mode: req.mode, dest: req.destination, line: req.line, question: req.question, time: req.localTime };
  const query = Object.keys(params).filter((k) => params[k])
    .map((k) => `${encodeURIComponent(k)}=${encodeURIComponent(params[k])}`).join('&');
  for (let attempt = 0; attempt < 2; attempt += 1) {
    try {
      const res = await postPhoto(photo, query);
      const body = typeof res.data === 'string' ? JSON.parse(res.data) : res.data;
      console.log(JSON.stringify({ claudeResponse: { url: `${API_BASE}/analyze`, statusCode: res.statusCode, body: JSON.stringify(body).slice(0, 300) } }));
      if (res.statusCode === 401) return errorResult('claude', 'Server token wrong', Date.now() - t0);
      if (!body || !body.lines) return errorResult('claude', 'Bad server reply', Date.now() - t0);
      return { status: body.status, lines: body.lines, spoken: body.spoken || '', confidence: body.confidence || '', evidence: body.evidence || '', hint: body.hint || '', backend: 'claude', ms: Date.now() - t0 };
    } catch (e) {
      // Log exactly what failed so we can tell DNS, CORS, timeout and wrong URL apart.
      console.log(JSON.stringify({ claudeRequestFailed: { url: `${API_BASE}/analyze`, attempt, errMsg: e && (e.errMsg || e.message), raw: String(e) } }));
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

// Does the built-in model see images at all? Asks about a tiny inline image (left red, right blue)
// and, if given, one bundled photo. Results go to the console.
export async function probeRokid(asset) {
  const out = {};
  const run = async (name, url, question) => {
    let session;
    try {
      session = await LanguageModel.create();
      out[name] = await withTimeout(session.prompt([{ role: 'user', content: [
        { type: 'text', text: question },
        { type: 'image_url', image_url: { url } },
      ] }]), TIMEOUT_MS);
    } catch (e) {
      out[name] = `ERROR ${e && e.message}`;
    } finally {
      if (session) session.destroy();
    }
  };
  await run('inline_red_blue', PROBE_DATA_URL, 'What two colors are in this image, and which is on the left? Answer in under 10 words.');
  if (asset) {
    const url = bytesToDataUrl(asset.data, sniffMime(asset.data, asset.mimeType));
    await run('bundled_photo', url, 'Describe this image in under 15 words. If you cannot see an image, say NO IMAGE.');
  }
  return out;
}

// Free hosting sleeps when idle and takes about a minute to wake. Call this when the app opens
// so the server is awake by the time the wearer presses. Fire and forget.
export function warmUp() {
  if (!TEAM_TOKEN || API_BASE.indexOf('YOUR-SERVER') >= 0) return;
  wx.request({
    url: `${API_BASE}/health`, method: 'GET', timeout: 90000,
    success: (res) => console.log(JSON.stringify({ warmUp: { url: `${API_BASE}/health`, statusCode: res.statusCode } })),
    fail: (e) => console.log(JSON.stringify({ warmUpFailed: { url: `${API_BASE}/health`, errMsg: e && e.errMsg } })),
  });
}

// Bench step: wait for the server (up to 90 s, enough for a free Render instance to wake) and report.
export function healthCheck() {
  return new Promise((resolve) => {
    const t0 = Date.now();
    wx.request({
      url: `${API_BASE}/health`, method: 'GET', timeout: 90000,
      success: (res) => resolve({ ok: res.statusCode === 200, statusCode: res.statusCode, ms: Date.now() - t0, url: `${API_BASE}/health` }),
      fail: (e) => resolve({ ok: false, errMsg: e && e.errMsg, ms: Date.now() - t0, url: `${API_BASE}/health` }),
    });
  });
}
