<script type="application/json" def>
{
  "navigationBarTitleText": "TP Bench"
}
</script>

<script setup>
import wx from 'wx';
import { ask } from '../../lib/backends.js';
import { CASES, score } from '../../lib/cases.js';

// Runs every bench case through both backends and prints a scoreboard.
// Full per-case results go to the console so they can be copied out.
export default {
  data: { running: false, rows: ['Tap to run bench'], summary: '' },

  onKeyDown(event) {
    const code = event?.code;
    if (code === 'Backspace') { wx.navigateBack({ fail: () => wx.exitMiniProgram() }); return; }
    if (code === 'Enter' && !this.data.running) this.run();
  },

  async run() {
    this.setData({ running: true, rows: ['Running...'], summary: '' });
    const tally = { rokid: { pass: 0, ms: [] }, claude: { pass: 0, ms: [] } };
    const rows = [];
    for (const c of CASES) {
      const buffer = await c.photo.arrayBuffer();
      const photo = { data: buffer, mimeType: c.type || 'image/jpeg' };
      const marks = [];
      for (const backend of ['rokid', 'claude']) {
        const r = await ask(backend, photo, c.req);
        const problems = score(c, r);
        if (!problems.length) tally[backend].pass += 1;
        if (r.status !== 'error') tally[backend].ms.push(r.ms);
        marks.push(`${backend === 'rokid' ? 'A' : 'B'}:${problems.length ? 'x' : 'ok'}`);
        console.log(JSON.stringify({ case: c.id, backend, pass: !problems.length, problems, lines: r.lines, status: r.status, ms: r.ms, evidence: r.evidence }));
      }
      rows.push(`${c.id.slice(0, 18)} ${marks.join(' ')}`);
      this.setData({ rows: rows.slice(-6) });
    }
    const med = (a) => (a.length ? Math.round(a.sort((x, y) => x - y)[Math.floor(a.length / 2)] / 100) / 10 : '-');
    const n = CASES.length;
    this.setData({
      running: false,
      summary: `A rokid ${tally.rokid.pass}/${n} ${med(tally.rokid.ms)}s | B claude ${tally.claude.pass}/${n} ${med(tally.claude.ms)}s`,
    });
    console.log('BENCH SUMMARY', this.data.summary);
  },
};
</script>

<page>
  <view class="page">
    <text class="title">Bench: A=Rokid AI, B=Claude</text>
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
