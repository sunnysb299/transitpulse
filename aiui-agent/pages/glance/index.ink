<script type="application/json" def>
{
  "navigationBarTitleText": "TransitPulse"
}
</script>

<script setup>
import wx from 'wx';
import { analyze, localTimeString } from '../../lib/api.js';

const MODES = ['board', 'sign', 'guide'];
const MODE_LABEL = { board: 'BOARD', sign: 'SIGN', guide: 'GUIDE' };
const DEST_KEY = 'tp.destination';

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
    mode: 'board',
    header: 'BOARD',
    destination: '',
    lines: ['Tap to glance'],
    busy: false,
  },

  onShow() {
    this.cameraCtx = wx.media.createCameraContext();
    const saved = localStorage.getItem(DEST_KEY) || '';
    this.setData({ destination: saved, header: this.headerFor('board', saved), lines: [saved ? `To ${saved}` : 'Tap: say destination'] });
  },

  onHide() {
    this.cameraCtx = null;
  },

  onKeyDown(event) {
    const code = event?.code;
    if (code === 'Backspace') {
      wx.exitMiniProgram();
      return;
    }
    if (this.data.busy) return;
    if (code === 'ArrowUp') this.nextMode();
    if (code === 'ArrowDown') this.askDestination();
    if (code === 'Enter') this.glance();
  },

  headerFor(mode, dest) {
    return mode === 'board' && dest ? `${MODE_LABEL[mode]} - ${dest}` : MODE_LABEL[mode];
  },

  nextMode() {
    const mode = MODES[(MODES.indexOf(this.data.mode) + 1) % MODES.length];
    this.setData({ mode, header: this.headerFor(mode, this.data.destination), lines: [`${MODE_LABEL[mode]} mode`, 'Tap to glance'] });
  },

  async askDestination() {
    this.setData({ busy: true, lines: ['Where to?'] });
    try {
      const dest = await listen();
      if (dest) {
        localStorage.setItem(DEST_KEY, dest);
        this.setData({ destination: dest, header: this.headerFor(this.data.mode, dest), lines: [`To ${dest}`, 'Tap to glance'] });
      }
    } catch (e) {
      this.setData({ lines: ["Didn't catch that", 'Swipe to retry'] });
    } finally {
      this.setData({ busy: false });
    }
  },

  async glance() {
    if (this.data.mode === 'board' && !this.data.destination) {
      await this.askDestination();
      return;
    }
    this.setData({ busy: true, lines: ['Looking...'] });
    try {
      if (!this.cameraCtx) this.cameraCtx = wx.media.createCameraContext();
      if (!this.cameraCtx) throw new Error('Camera unavailable');
      // telephoto = 2016x1512, the docs' mode for reading agents; small enough to upload fast.
      const photo = await this.cameraCtx.takePhoto({ quality: 'normal', mode: 'telephoto', enableSystemPreview: false });
      const res = await analyze(photo, {
        mode: this.data.mode,
        dest: this.data.mode === 'board' ? this.data.destination : '',
        time: localTimeString(),
      });
      const lines = (res && res.lines && res.lines.length) ? res.lines : ['No answer', 'Tap to retry'];
      this.setData({ lines });
      if (res && res.spoken) wx.speech.playTTS(res.spoken);
    } catch (e) {
      this.setData({ lines: ['Network or camera error', 'Tap to retry'] });
      console.error(e);
    } finally {
      this.setData({ busy: false });
    }
  },
};
</script>

<page>
  <view class="page">
    <text class="mode">{{header}}</text>
    <view class="answer">
      <text class="line" ink:for="{{lines}}">{{item}}</text>
    </view>
  </view>
</page>

<style>
  .page {
    min-height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: center;
    padding: 24px;
    box-sizing: border-box;
    background: #000000;
    color: #ffffff;
  }

  .mode {
    font-size: 16px;
    color: #9a9a9a;
    margin-bottom: 12px;
  }

  .answer {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .line {
    font-size: 30px;
    line-height: 38px;
    font-weight: 600;
  }
</style>
