<script type="application/json" def>
{
  "navigationBarTitleText": "TP Bench"
}
</script>

<script setup>
import wx from 'wx';
import { ask, probeRokid, imageInfo, warmUp, healthCheck, API_BASE, TEAM_TOKEN, BUILD } from '../../lib/backends.js';
import { CASES, score } from '../../lib/cases.js';

// Runs every bench case through both backends and prints a scoreboard.
// Full per-case results go to the console so they can be copied out.
export default {
  data: { running: false, rows: ['Tap to run bench'], summary: '', build: BUILD, cfg: '' },

  onLoad() {
    warmUp();
    const base = API_BASE ? API_BASE.replace('https://', '').slice(0, 28) : '(none)';
    this.setData({ cfg: `server: ${base} | token: ${TEAM_TOKEN ? `${TEAM_TOKEN.length} chars` : 'EMPTY'}` });
  },

  onKeyDown(event) {
    const code = event?.code;
    if (code === 'Backspace') { wx.navigateBack({ fail: () => wx.exitMiniProgram() }); return; }
    if (code === 'Enter' && !this.data.running) this.run();
  },

  async run() {
    this.setData({ running: true, rows: ['Running...'], summary: '' });
    const tally = { rokid: { pass: 0, ms: [] }, claude: { pass: 0, ms: [] } };
    const rows = [];
    // B needs our server. Say loudly, on screen, why it is skipped.
    let skipB = '';
    if (!API_BASE || API_BASE.indexOf('YOUR-SERVER') >= 0) skipB = 'B SKIPPED: set API_BASE in lib/config.js';
    else if (API_BASE.indexOf('https://') !== 0) skipB = 'B SKIPPED: API_BASE must start https://';
    else if (!TEAM_TOKEN) skipB = 'B SKIPPED: TEAM_TOKEN empty in lib/config.js';
    const backends = skipB ? ['rokid'] : ['rokid', 'claude'];
    console.log('CONFIG', JSON.stringify({ build: BUILD, apiBase: API_BASE, tokenSet: !!TEAM_TOKEN, tokenLength: TEAM_TOKEN.length, skipB }));
    if (skipB) this.setData({ rows: [skipB] });

    // Step 0: is our server reachable? Waits up to 90 s for a sleeping server to wake.
    if (!skipB) {
      this.setData({ rows: ['Checking server (up to 90s)...'] });
      const health = await healthCheck();
      console.log('HEALTH', JSON.stringify(health));
      rows.push(`server: ${health.ok ? 'ok' : `FAIL ${health.statusCode || health.errMsg || ''}`.slice(0, 30)} ${Math.round(health.ms / 1000)}s`);
    }

    // Step 1: can the built-in model see images at all?
    this.setData({ rows: ['Probing image input...'] });
    const first = CASES[0];
    const firstBuf = await first.photo.arrayBuffer();
    const probe = await probeRokid({ data: firstBuf, mimeType: first.type });
    console.log('PROBE', JSON.stringify(probe));
    rows.push(`probe: ${String(probe.inline_red_blue).slice(0, 34)}`);
    for (const c of CASES) {
      const blobInfo = { type: typeof c.photo, ctor: c.photo && c.photo.constructor && c.photo.constructor.name, blobSize: c.photo && c.photo.size, blobType: c.photo && c.photo.type };
      const buffer = await c.photo.arrayBuffer();
      const photo = { data: buffer, mimeType: c.type || (c.photo && c.photo.type) || '' };
      console.log(JSON.stringify({ case: c.id, asset: blobInfo, image: imageInfo(buffer, photo.mimeType) }));
      const marks = [];
      for (const backend of backends) {
        const r = await ask(backend, photo, c.req);
        const problems = score(c, r);
        if (!problems.length) tally[backend].pass += 1;
        if (r.status !== 'error') tally[backend].ms.push(r.ms);
        marks.push(`${backend === 'rokid' ? 'A' : 'B'}:${problems.length ? 'x' : 'ok'}`);
        console.log(JSON.stringify({ case: c.id, backend, pass: !problems.length, problems, lines: r.lines, status: r.status, ms: r.ms, evidence: r.evidence }));
      }
      rows.push(`${c.id.slice(0, 18)} ${marks.join(' ')}`);
      this.setData({ rows: skipB ? [skipB].concat(rows.slice(-5)) : rows.slice(-6) });
    }
    const med = (a) => (a.length ? Math.round(a.sort((x, y) => x - y)[Math.floor(a.length / 2)] / 100) / 10 : '-');
    const n = CASES.length;
    this.setData({
      running: false,
      summary: `A rokid ${tally.rokid.pass}/${n} ${med(tally.rokid.ms)}s | B claude ${skipB ? 'SKIPPED' : `${tally.claude.pass}/${n} ${med(tally.claude.ms)}s`}`,
    });
    console.log('BENCH SUMMARY', this.data.summary);
  },
};
</script>

<page>
  <view class="page">
    <text class="title">Bench {{build}}: A=Rokid, B=Claude</text>
    <text class="row">{{cfg}}</text>
    <text class="row" ink:for="{{rows}}">{{item}}</text>
    <text class="summary" ink:if="{{summary}}">{{summary}}</text>
  </view>
</page>

<style>
  .page { min-height: 100%; padding: 24px; box-sizing: border-box; background: #000000; color: #40ff5e; display: flex; flex-direction: column; gap: 4px; }
  .title { font-family: monospace; font-size: 18px; font-weight: 700; margin-bottom: 8px; }
  .row { font-family: monospace; font-size: 13px; color: rgba(64,255,94,0.6); }
  .summary { font-family: monospace; font-size: 15px; font-weight: 700; margin-top: 8px; }
</style>
