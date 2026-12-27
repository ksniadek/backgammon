ObjC.import('Foundation');
function readFile(p) {
  const s = $.NSString.stringWithContentsOfFileEncodingError($(p), $.NSUTF8StringEncoding, null);
  if (s.isNil()) throw "cannot read " + p;
  return ObjC.unwrap(s);
}
const html = readFile("/Users/krzysztofsniadek/.lmstudio/apps/bionic/projects/d49037d8-47f4-5808-9028-c707de117f8f/workspace/backgammon_gui.html");
const m = html.match(/\/\* ==== ENGINE-START ==== \*\/([\s\S]*?)\/\* ==== ENGINE-END ==== \*\//);
const api = eval(m[1] + "\n;({WHITE, BLACK, BAR, OFF, initialPosition, legalMoves, applyMove, canBearOff, evaluate, bestSequence, computerCubeDecision, randDie})");
const { WHITE, BLACK, BAR, OFF } = api;

function makeBoard(cells) {
  const b = new Array(24).fill(0);
  for (const k in cells) b[Number(k)] = cells[k];
  return { board: b, bar: [0, 0], off: [0, 0] };
}
function total(pos, player) {
  let onBoard = 0;
  for (const c of pos.board) onBoard += (player === WHITE) ? Math.max(c, 0) : Math.max(-c, 0);
  return onBoard + pos.bar[player] + pos.off[player];
}

// white bear-off overshoot (official: overshoot die bears off the HIGHEST
// occupied point; a lower point is blocked while a higher one is occupied)
let pos = makeBoard({ 0: 1, 2: 1 });
if (api.canBearOff(pos.board, WHITE, 2, 6) !== true) throw "FAIL: overshoot must bear off highest point";
if (api.canBearOff(pos.board, WHITE, 0, 6) !== false) throw "FAIL: lower point blocked while higher occupied";
pos = makeBoard({ 2: 1 });
if (api.canBearOff(pos.board, WHITE, 2, 6) !== true) throw "FAIL: white overshoot free";
pos = makeBoard({ 0: 1, 5: 1 });
if (api.canBearOff(pos.board, WHITE, 5, 6) !== true) throw "FAIL: exact white bear-off";
if (api.canBearOff(pos.board, WHITE, 5, 3) !== false) throw "FAIL: small die on board";

// black bear-off overshoot (mirror)
pos = makeBoard({ 23: -1, 21: -1 });
if (api.canBearOff(pos.board, BLACK, 23, 1) !== true) throw "FAIL: exact black bear-off";
if (api.canBearOff(pos.board, BLACK, 21, 4) !== true) throw "FAIL: black overshoot die must bear off farthest-from-off point";
if (api.canBearOff(pos.board, BLACK, 23, 4) !== false) throw "FAIL: black nearer point blocked while farther occupied";
pos = makeBoard({ 21: -1 });
if (api.canBearOff(pos.board, BLACK, 21, 4) !== true) throw "FAIL: black overshoot free";
pos = makeBoard({ 18: -1, 20: -1 });
if (api.canBearOff(pos.board, BLACK, 20, 5) !== false) throw "FAIL: black overshoot blocked while 19 occupied";
if (api.canBearOff(pos.board, BLACK, 18, 6) !== true) throw "FAIL: black exact bear-off";
if (api.canBearOff(pos.board, BLACK, 20, 2) !== false) throw "FAIL: black on-board move not bear-off";

// premature bear-off gate: all checkers must be home first
{
  const b = new Array(24).fill(0); b[2] = 1; b[10] = 1;   // white 3 and 11
  const p = { board: b, bar: [0, 0], off: [0, 0] };
  const mv = api.legalMoves(p, WHITE, [5]);
  if (mv.some(e => e[1] === OFF)) throw "FAIL: premature white bear-off allowed";
  if (!mv.some(e => e[0] === 10 && e[1] === 5)) throw "FAIL: outer checker move missing";
}
{
  const b = new Array(24).fill(0); b[2] = 1; b[4] = 1;     // white all home
  const p = { board: b, bar: [0, 0], off: [0, 0] };
  const mv = api.legalMoves(p, WHITE, [5]);
  if (!mv.some(e => e[0] === 4 && e[1] === OFF)) throw "FAIL: exact bear-off once all home";
  if (mv.some(e => e[0] === 2 && e[1] === OFF)) throw "FAIL: overshoot must stay on highest occupied point";
}
{
  const b = new Array(24).fill(0); b[0] = 1; b[2] = 1;     // white 1 and 3
  const p = { board: b, bar: [0, 0], off: [0, 0] };
  const mv = api.legalMoves(p, WHITE, [6]);
  if (!mv.some(e => e[0] === 2 && e[1] === OFF)) throw "FAIL: overshoot bears off highest point";
  if (mv.some(e => e[0] === 0 && e[1] === OFF)) throw "FAIL: lower point blocked while higher occupied";
}
{
  const b = new Array(24).fill(0); b[21] = -1; b[13] = -1; // black 22 and 14
  const p = { board: b, bar: [0, 0], off: [0, 0] };
  const mv = api.legalMoves(p, BLACK, [5]);
  if (mv.some(e => e[1] === OFF)) throw "FAIL: premature black bear-off allowed";
}
{
  const b = new Array(24).fill(0); b[19] = -1; b[21] = -1; // black all home
  const p = { board: b, bar: [0, 0], off: [0, 0] };
  const mv = api.legalMoves(p, BLACK, [5]);
  if (!mv.some(e => e[0] === 19 && e[1] === OFF)) throw "FAIL: black exact bear-off once all home";
  if (mv.some(e => e[0] === 21 && e[1] === OFF)) throw "FAIL: black overshoot must stay on highest point";
}
{
  const b = new Array(24).fill(0); b[18] = -1; b[20] = -1; // black 19 and 21
  const p = { board: b, bar: [0, 0], off: [0, 0] };
  const mv = api.legalMoves(p, BLACK, [6]);
  if (!mv.some(e => e[0] === 18 && e[1] === OFF)) throw "FAIL: black overshoot bears off highest point";
  if (mv.some(e => e[0] === 20 && e[1] === OFF)) throw "FAIL: black lower point blocked while higher occupied";
}

// forced bar entry
pos = { board: new Array(24).fill(0), bar: [2, 0], off: [0, 0] };
let mv = api.legalMoves(pos, WHITE, [3, 5]);
if (!mv.length || mv.some(e => e[0] !== BAR || e[1] !== 24 - e[2])) throw "FAIL: white bar entry";
pos = { board: new Array(24).fill(0), bar: [0, 2], off: [0, 0] };
mv = api.legalMoves(pos, BLACK, [3, 5]);
if (!mv.length || mv.some(e => e[0] !== BAR || e[1] !== e[2] - 1)) throw "FAIL: black bar entry";

// hitting + blocking
{
  const b = new Array(24).fill(0); b[13] = 1; b[10] = -1;
  const p = { board: b, bar: [0, 0], off: [0, 0] };
  if (!api.legalMoves(p, WHITE, [3]).some(e => e[0] === 13 && e[1] === 10)) throw "FAIL: hit";
  const nw = api.applyMove(p, WHITE, 13, 10);
  if (nw.board[10] !== 1 || nw.bar[1] !== 1) throw "FAIL: hit to bar";
  b[10] = -2;
  const p2 = { board: b, bar: [0, 0], off: [0, 0] };
  if (api.legalMoves(p2, WHITE, [3]).some(e => e[0] === 13 && e[1] === 10)) throw "FAIL: blocked";
}

// 400 games: legality, conservation, termination, MAX-DICE-USAGE rule
const wins = [0, 0];
let maxTurns = 0;
for (let g = 0; g < 400; g++) {
  let pos = api.initialPosition();
  let player = WHITE;
  let turns = 0;
  while (true) {
    turns++;
    if (turns > 400) throw "FAIL: no termination";
    const d1 = 1 + Math.floor(Math.random() * 6);
    const d2 = 1 + Math.floor(Math.random() * 6);
    const diceRem = (d1 === d2) ? [d1, d1, d1, d1] : [d1, d2];
    const seq = api.bestSequence(pos, player, diceRem);
    let cur = pos;
    let rem = diceRem.slice();
    for (const e of seq) {
      const legal = api.legalMoves(cur, player, rem);
      if (!legal.some(l => l[0] === e[0] && l[1] === e[1])) throw "FAIL: illegal move";
      if (rem.indexOf(e[2]) < 0) throw "FAIL: die unavailable";
      cur = api.applyMove(cur, player, e[0], e[1]);
      if (total(cur, WHITE) !== 15 || total(cur, BLACK) !== 15) throw "FAIL: leak";
      rem.splice(rem.indexOf(e[2]), 1);
    }
    // RULE: a player must use as many dice as legally possible
    if (api.legalMoves(cur, player, rem).length !== 0)
      throw "FAIL: max-dice rule violated (game " + g + ")";
    pos = cur;
    player = (player === WHITE) ? BLACK : WHITE;
    if (pos.off[WHITE] >= 15) { wins[WHITE]++; break; }
    if (pos.off[BLACK] >= 15) { wins[BLACK]++; break; }
  }
  if (turns > maxTurns) maxTurns = turns;
}
// --- dice uniformity: chi-square sanity check on randDie ---
const counts = [0, 0, 0, 0, 0, 0];
const NROLLS = 60000;
for (let i = 0; i < NROLLS; i++) counts[api.randDie() - 1]++;
const exp = NROLLS / 6;
for (let i = 0; i < 6; i++) {
  if (Math.abs(counts[i] - exp) > 450) throw "FAIL: dice distribution skewed: " + counts.join(",");
}
"JS RULE AUDIT PASSED — 400 games, longest " + maxTurns + " turns, W/B " + wins[0] + "/" + wins[1] + "; dice uniform (" + counts.join("/") + ")";