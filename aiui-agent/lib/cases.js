// Bench cases: the same ones as engine/samples/cases.json (synthetic images for now).
// To add a real photo: put it in assets/bench/, add an import line, add a case.
import boardClear, { mimeType as boardClearType } from '../assets/bench/board_clear.jpg';
import boardTilted, { mimeType as boardTiltedType } from '../assets/bench/board_tilted.jpg';
import boardBlurry, { mimeType as boardBlurryType } from '../assets/bench/board_blurry.jpg';
import parkingStack, { mimeType as parkingStackType } from '../assets/bench/parking_stack.jpg';
import tokyoExit, { mimeType as tokyoExitType } from '../assets/bench/tokyo_exit_a3.jpg';

const FRI_EVE = 'Fri Dec 4 2026, 6:31 PM';

export const CASES = [
  { id: 'board_trenton_next', photo: boardClear, type: boardClearType, req: { mode: 'board', destination: 'Trenton', localTime: FRI_EVE }, expect: 'answer', include: ['9', '6:42'], exclude: ['TBA'] },
  { id: 'board_trenton_tilted', photo: boardTilted, type: boardTiltedType, req: { mode: 'board', destination: 'Trenton', localTime: FRI_EVE }, expect: 'answer', include: ['9', '6:42'] },
  { id: 'board_track_not_posted', photo: boardClear, type: boardClearType, req: { mode: 'board', destination: 'Long Branch', localTime: FRI_EVE }, expect: 'answer', include: ['TBA', '6:52'] },
  { id: 'board_destination_missing', photo: boardClear, type: boardClearType, req: { mode: 'board', destination: 'Albany', localTime: FRI_EVE }, expect: 'not_found', include: [] },
  { id: 'board_blurry', photo: boardBlurry, type: boardBlurryType, req: { mode: 'board', destination: 'Trenton', localTime: FRI_EVE }, expect: 'retake', include: [] },
  { id: 'parking_friday_afternoon', photo: parkingStack, type: parkingStackType, req: { mode: 'sign', question: 'Can I park here now?', localTime: 'Fri Dec 4 2026, 2:15 PM' }, expect: 'answer', include: ['4'] },
  { id: 'parking_sunday', photo: parkingStack, type: parkingStackType, req: { mode: 'sign', question: 'Can I park here now?', localTime: 'Sun Dec 6 2026, 9:00 AM' }, expect: 'answer', include: [] },
  { id: 'tokyo_exit', photo: tokyoExit, type: tokyoExitType, req: { mode: 'sign', question: 'What does this sign say?', localTime: 'Sat Dec 5 2026, 11:00 AM' }, expect: 'answer', include: ['A3'], hintInclude: ['->'] },
];

export function score(c, r) {
  const problems = [];
  if (r.status !== c.expect) problems.push(`status ${r.status}`);
  const shown = r.lines.join(' ').toLowerCase();
  (c.include || []).forEach((s) => { if (!shown.includes(s.toLowerCase())) problems.push(`missing ${s}`); });
  (c.exclude || []).forEach((s) => { if (shown.includes(s.toLowerCase())) problems.push(`shows ${s}`); });
  (c.hintInclude || []).forEach((s) => { if (!String(r.hint || '').includes(s)) problems.push(`hint missing ${s}`); });
  return problems;
}
