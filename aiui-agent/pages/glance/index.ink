<script type="application/json" def>
{
  "navigationBarTitleText": "TransitPulse"
}
</script>

<script setup>
import wx from 'wx';
import { BACKEND } from '../../lib/config.js';
import { ask, localTimeString, warmUp } from '../../lib/backends.js';

// Swipe up cycles through these. The last two are tools for testing, not features.
const ITEMS = ['board', 'sign', 'guide', 'switch_ai', 'bench'];
const LABEL = { board: 'BOARD', sign: 'SIGN', guide: 'GUIDE', switch_ai: 'SWITCH AI', bench: 'RUN BENCH' };
const AI_LABEL = { rokid: 'A:Rokid', claude: 'B:Claude' };
const DEST_KEY = 'tp.destination';
const AI_KEY = 'tp.backend';

function listen() {
  return new Promise((resolve, reject) => {
    wx.speech.startRecognition({
      success: ({ transcript }) => resolve(String(transcript || '').trim()),
      fail: ({ errMsg }) => reject(new Error(errMsg || 'Voice input failed')),
    });
  });
}

export default {
  data: {
    item: 'board',
    backend: BACKEND,
    destination: '',
    header: 'BOARD',
    lines: ['Tap to glance'],
    busy: false,
  },

  onShow() {
    warmUp();
    this.cameraCtx = wx.media.createCameraContext();
    const destination = localStorage.getItem(DEST_KEY) || '';
    const backend = localStorage.getItem(AI_KEY) || BACKEND;
    this.setData({ destination, backend });
    this.refreshHeader();
    this.setData({ lines: [destination ? `To ${destination}` : 'Tap: say destination'] });
  },

  onHide() {
    this.cameraCtx = null;
  },

  refreshHeader() {
    const { item, destination, backend } = this.data;
    const dest = item === 'board' && destination ? ` - ${destination}` : '';
    this.setData({ header: `${LABEL[item]}${dest}  [${AI_LABEL[backend]}]` });
  },

  onKeyDown(event) {
    const code = event?.code;
    if (code === 'Backspace') {
      wx.exitMiniProgram();
      return;
    }
    if (this.data.busy) return;
    if (code === 'ArrowUp') this.nextItem();
    if (code === 'ArrowDown') this.askDestination();
    if (code === 'Enter') this.activate();
  },

  nextItem() {
    const item = ITEMS[(ITEMS.indexOf(this.data.item) + 1) % ITEMS.length];
    this.setData({ item, lines: ['Tap to ' + (item === 'switch_ai' ? 'switch' : item === 'bench' ? 'open bench' : 'glance')] });
    this.refreshHeader();
  },

  activate() {
    const { item } = this.data;
    if (item === 'switch_ai') {
      const backend = this.data.backend === 'rokid' ? 'claude' : 'rokid';
      localStorage.setItem(AI_KEY, backend);
      this.setData({ backend, lines: [`Now using ${AI_LABEL[backend]}`] });
      this.refreshHeader();
      return;
    }
    if (item === 'bench') {
      wx.navigateTo({ url: '/pages/bench/index' });
      return;
    }
    this.glance();
  },

  async askDestination() {
    this.setData({ busy: true, lines: ['Where to?'] });
    try {
      const dest = await listen();
      if (dest) {
        localStorage.setItem(DEST_KEY, dest);
        this.setData({ destination: dest, lines: [`To ${dest}`, 'Tap to glance'] });
        this.refreshHeader();
      }
    } catch (e) {
      this.setData({ lines: ["Didn't catch that", 'Swipe down to retry'] });
    } finally {
      this.setData({ busy: false });
    }
  },

  async glance() {
    const mode = this.data.item;
    if (mode === 'board' && !this.data.destination) {
      await this.askDestination();
      return;
    }
    // Show a loading state at once: the whole round trip takes seconds.
    this.setData({ busy: true, lines: ['Looking...'] });
    try {
      if (!this.cameraCtx) this.cameraCtx = wx.media.createCameraContext();
      if (!this.cameraCtx) throw new Error('Camera unavailable');
      // telephoto = 2016x1512, the docs' mode for reading agents. Smaller than default, so faster to send.
      const photo = await this.cameraCtx.takePhoto({ quality: 'normal', mode: 'telephoto', enableSystemPreview: false });
      this.setData({ lines: ['Reading...'] });
      const r = await ask(this.data.backend, photo, {
        mode,
        destination: mode === 'board' ? this.data.destination : '',
        localTime: localTimeString(),
      });
      this.setData({ lines: r.lines && r.lines.length ? r.lines : ['No answer', 'Tap to retry'] });
      if (r.spoken) wx.speech.playTTS(r.spoken);
      console.log(JSON.stringify({ backend: r.backend, ms: r.ms, status: r.status, lines: r.lines, evidence: r.evidence }));
    } catch (e) {
      this.setData({ lines: ['Camera error', 'Tap to retry'] });
      console.error(e);
    } finally {
      this.setData({ busy: false });
    }
  },
};
</script>

<page>
  <view class="page">
    <text class="header">{{header}}</text>
    <view class="answer">
      <text class="line" ink:for="{{lines}}">{{item}}</text>
    </view>
  </view>
</page>

<style>
  /* Rokid monochrome spec: 480 x 352 max, single green #40ff5e on black (black is see-through). */
  .page {
    min-height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: center;
    padding: 24px;
    box-sizing: border-box;
    background: #000000;
    color: #40ff5e;
  }
  .header {
    font-family: sans-serif;
    font-size: 13px;
    color: rgba(64, 255, 94, 0.6);
    margin-bottom: 12px;
  }
  .answer {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .line {
    font-family: monospace;
    font-size: 24px;
    line-height: 30px;
    font-weight: 700;
  }
</style>
