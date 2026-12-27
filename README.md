# Backgammon — play against the computer

**Permanent web version (install this on the iPad):**
https://ksniadek.github.io/backgammon/
Opened from that HTTPS address, the home-screen app is a true offline PWA:
it keeps working with the Mac off, through iPad reboots, anywhere.

Two versions of the same game (identical rules and computer opponent):

| File | What it is | Where to run it |
|---|---|---|
| `backgammon_gui.html` | **Graphical board, mouse/touch play** — recommended | Double-click on Mac; Safari on iPad (via `Share_with_iPad.command`) |
| `backgammon.py` (+ `Backgammon.command`) | Terminal version, typed commands | Terminal |

## Play on Mac (graphical)

Double-click **backgammon_gui.html** — it opens in your default browser.
White travels the standard circuit (bottom-right home, points 1–6); tap a
point to select your checkers, then tap a glowing destination to move.
Buttons: **Double** (offer the cube), **Hint** (lists legal moves as
clickable chips), **Undo** (take back your last move), **⛶** (fullscreen
fit: the game fills the whole available screen and nothing scrolls or
jumps), **New Game** (asks whether to play vs Computer or human vs human
pass & play), **🔊** (sound).
Tap **Roll** at the start of every turn — in vs-human mode both White and
Black tap it.

## Play on iPad (standalone app)

The game is packaged as a **PWA (progressive web app)** — on the iPad it
installs as a real standalone app: own home-screen icon, full-screen launch,
no browser chrome, and it keeps working offline via a service-worker cache.

1. On your Mac, double-click **Share_with_iPad.command** (both devices on
   the same Wi-Fi). It serves the `BackgammonApp/` folder and prints an
   address like `http://192.168.x.x:8080/backgammon_gui.html`.
2. On the iPad, open that address in Safari.
3. Safari **Share → Add to Home Screen** → tap the new **Backgammon** icon.
   It launches full-screen like a native app.
4. After that first visit the service worker caches everything, so the app
   keeps working even when the Mac/server is offline. (If iOS ever purges
   the cache, reopen the URL once while the Mac is serving to restore it.)

If macOS asks about firewall permission the first time, click **Allow**.

For use anywhere without the Mac on the network, put the same folder on any
static web host (GitHub Pages, Netlify, …) and install from that URL the
same way.

## Play on Mac (terminal)

```
python3 backgammon.py        # or double-click Backgammon.command
```

Type moves like `13/8`, `bar/23`, `6/off`; `hint` lists legal moves;
`double` offers the cube; `help` shows everything.

## Rules implemented (both versions)

- Standard opening position and movement directions
- Hitting blots; hit checkers go to the bar and **must** be re-entered
- Bearing off with correct overshoot rules
- Doubles (4 moves)
- Doubling cube with a computer that takes/declines/doubles intelligently
- Gammons (2×) and backgammons (3×) scoring, running match score

## Sound & animation (graphical version)

- Synthesized sound effects (Web Audio, no external files): dice tumble
  rattle, checker click on moves, thud on hits, chime on bear-off, win/lose
  jingles. Toggle with the 🔊/🔇 button (preference is remembered).
- Dice tumble animation on every roll; checkers fly between points with a
  smooth slide; hit checkers fly to the bar; borne-off checkers fly to the
  tray.
- Dice come from cryptographic randomness (crypto.getRandomValues with
  rejection sampling — no modulo bias), verified uniform by a chi-square
  test in `tests/`.

## Rules fidelity (audited)

Verified by automated test suites (`tests/`): 800+ computer-vs-computer
games per engine check legal move generation, checker conservation,
termination, and the rule that a player uses as many dice as legally
possible.

Implemented per the official rules:
- Standard setup, movement directions, blocked points (2+ enemies)
- Hitting blots; forced bar re-entry before any other move
- Bear-off only once all 15 checkers are in the home board; exact and
  overshoot rules per the official law (an overshoot die must be used on
  the highest occupied point — the checker farthest from being borne off)
- Doubles = 4 moves; a turn ends only when no legal move remains
- Doubling cube; declining a double loses the game at the current value
- Gammo (2x) / backgammo (3x) scoring; match play
- Undo button: takes back your last move (after the computer replies it
  takes back the whole exchange)

Known casual concessions (deliberate, for playability):
- You may offer the cube double during your turn after seeing your roll
  (official rules require offering it before the roll)
- The "must play the higher die when only one die can be used" edge-case
  rule is not enforced (your move choices are otherwise fully legal)
- White always moves first, every game

## The computer opponent

Exhaustive search over every legal way to use your dice, scored with a
positional evaluation (pip count, made points, blots, borne-off progress).
A solid casual opponent — beatable, but it punishes loose checkers.

## Options (terminal version)

```
python3 backgammon.py --demo        # watch computer vs computer
python3 backgammon.py --seed 42     # reproducible dice
python3 backgammon.py --no-color    # plain text board
```