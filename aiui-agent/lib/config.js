// Which AI answers the photo.
//   'rokid'  = Rokid's built-in LanguageModel on the glasses. No server, no key.
//   'claude' = our server (engine/server.py), which calls Claude.
export const BACKEND = 'rokid';

// Only needed for BACKEND = 'claude'. Must be https:// and, before store publishing,
// on the domain allowlist in the Rokid developer console.
export const API_BASE = 'https://YOUR-SERVER.example.com';
// Matches TP_TEAM_TOKEN on the server. Don't commit a real value: set it in AIUI Studio's code tab.
export const TEAM_TOKEN = '';

export const TIMEOUT_MS = 25000;
