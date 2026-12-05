import wx from 'wx';
import { API_BASE, TEAM_TOKEN } from './config.js';

function pad(n) {
  return n < 10 ? `0${n}` : `${n}`;
}

// "Fri Dec 5 2026, 6:31 PM" style, built by hand so it doesn't depend on locale support.
export function localTimeString(d = new Date()) {
  const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  let h = d.getHours();
  const ampm = h >= 12 ? 'PM' : 'AM';
  h = h % 12 || 12;
  return `${days[d.getDay()]} ${months[d.getMonth()]} ${d.getDate()} ${d.getFullYear()}, ${h}:${pad(d.getMinutes())} ${ampm}`;
}

// Sends the photo bytes to our server, which runs the engine and holds the Claude key.
export function analyze(photo, params) {
  const q = Object.keys(params)
    .filter((k) => params[k])
    .map((k) => `${encodeURIComponent(k)}=${encodeURIComponent(params[k])}`)
    .join('&');
  return new Promise((resolve, reject) => {
    wx.request({
      url: `${API_BASE}/analyze?${q}`,
      method: 'POST',
      header: {
        Authorization: `Bearer ${TEAM_TOKEN}`,
        'content-type': photo.mimeType || 'image/jpeg',
      },
      data: photo.data,
      timeout: 25000,
      success: (res) => resolve(res.data),
      fail: reject,
    });
  });
}
