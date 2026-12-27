#!/usr/bin/env python3
"""
Backgammon — play against the computer in your Mac's Terminal.

You are WHITE: you move from point 24 toward point 1 and bear off
from your home board (points 1-6).
The computer is BLACK: it moves from point 1 toward point 24.

Usage:
    python3 backgammon.py            # play vs computer
    python3 backgammon.py --demo     # watch computer vs computer
    python3 backgammon.py --seed 42  # reproducible dice

Rules implemented: hitting, bar re-entry (forced), bearing off with
overshoot rules, doubles (4 moves), doubling cube, gammons and
backgammons, match play across games.
"""

import argparse
import math
import os
import random
import sys
import time

WHITE, BLACK = 0, 1
BAR = 24          # source sentinel: checker on the bar
OFF = 24          # destination sentinel: checker borne off
MAX_STACK_SHOWN = 6

# ANSI colors -------------------------------------------------------------

def _use_color():
    if os.environ.get("NO_COLOR"):
        return False
    return sys.stdout.isatty()

USE_COLOR = False  # set in main()

def c(text, code):
    return f"\033[{code}m{text}\033[0m" if USE_COLOR else text

def white_txt(t):
    return c(t, "1;97") if USE_COLOR else t

def black_txt(t):
    return c(t, "90") if USE_COLOR else t

# Position helpers ------------------------------------------------------------
# A position is a tuple: (board, bar, off)
#   board: 24 ints, +n = n white checkers, -n = n black checkers
#   bar:   (white_on_bar, black_on_bar)
#   off:   (white_borne_off, black_borne_off)

def initial_position():
    board = [0] * 24
    # Standard setup. Point number p -> index p-1.
    board[23] = 2    # white 2 on point 24
    board[12] = 5    # white 5 on point 13
    board[7] = 3     # white 3 on point 8
    board[5] = 5     # white 5 on point 6
    board[0] = -2    # black 2 on point 1
    board[11] = -5   # black 5 on point 12
    board[16] = -3   # black 3 on point 17
    board[18] = -5   # black 5 on point 19
    return (tuple(board), (0, 0), (0, 0))

def enemy(player):
    return BLACK if player == WHITE else WHITE

def sign_of(player):
    return 1 if player == WHITE else -1

def is_blocked(board, dest_idx, player):
    """True if landing on dest_idx is illegal (>=2 enemy checkers)."""
    cell = board[dest_idx]
    if player == WHITE:
        return cell <= -2
    return cell >= 2

def entry_idx(player, die):
    """Board index where `player` enters from the bar with `die`."""
    if player == WHITE:
        return 24 - die          # point 25-die
    return die - 1              # point die

def can_bear_off(board, player, src_idx, die):
    """Legality of bearing off from point src_idx+1 with `die`.

    White home = points 1-6 (idx 0-5), black home = points 19-24 (idx 18-23).
    Overshoot dice are only allowed if no checker sits on a 'higher' point
    of the home board (higher = closer to bear-off for that player).
    """
    p = src_idx + 1  # point number
    # Official rule: a die may bear off from point p only if p == die (exact),
    # or p < die AND no own checker sits on a point above p — an overshoot die
    # must be used on the highest occupied point (farthest from being borne off).
    # Black is the mirror image.
    if player == WHITE:
        if p == die:
            return True                      # exact
        if p < die:
            # overshoot: allowed only if no white checkers on points p+1..6
            return all(board[i] <= 0 for i in range(src_idx + 1, 6))
        return False                          # die too small, must move on board
    else:
        if p + die == 25:
            return True                      # exact
        if p + die > 25:
            # overshoot: allowed only if no black checkers on points 19..p-1
            return all(board[i] >= 0 for i in range(0, src_idx))
        return False

def all_home(board, player):
    """True when every checker of `player` sits inside their home board.

    White home = points 1-6 (idx 0-5); black home = points 19-24 (idx 18-23).
    """
    if player == WHITE:
        return all(cell <= 0 for cell in board[6:24])
    return all(cell >= 0 for cell in board[0:18])

def legal_moves(pos, player, dice):
    """All legal single moves for `player` given the remaining `dice` list.

    Returns a list of (src, dst, die); src/dst are 0..23, BAR or OFF.
    """
    board, bar, off = pos
    if bar[player] > 0:
        # Forced: must enter from the bar first.
        moves = []
        for d in sorted(set(dice)):
            idx = entry_idx(player, d)
            if not is_blocked(board, idx, player):
                moves.append((BAR, idx, d))
        return moves

    # Official rule: bearing off is only allowed once all fifteen checkers
    # are in the player's home board (and none is on the bar). Without this
    # gate, a die that fits a home-board point could bear a checker off even
    # while checkers remain on outer points — a premature bear-off.
    may_bear = bar[player] == 0 and all_home(board, player)

    moves = []
    for i in range(24):
        cell = board[i]
        if cell == 0:
            continue
        if (player == WHITE and cell <= 0) or (player == BLACK and cell >= 0):
            continue
        for d in sorted(set(dice)):
            if player == WHITE:
                dest = i - d
                if dest < 0:
                    if may_bear and can_bear_off(board, WHITE, i, d):
                        moves.append((i, OFF, d))
                elif not is_blocked(board, dest, WHITE):
                    moves.append((i, dest, d))
            else:
                dest = i + d
                if dest > 23:
                    if may_bear and can_bear_off(board, BLACK, i, d):
                        moves.append((i, OFF, d))
                elif not is_blocked(board, dest, BLACK):
                    moves.append((i, dest, d))
    return moves

def apply_move(pos, player, src, dst):
    """Return the new position after `player` moves src -> dst."""
    board, bar, off = pos
    board = list(board)
    bar = list(bar)
    off = list(off)

    # remove from source
    if src == BAR:
        bar[player] -= 1
    else:
        board[src] -= sign_of(player)

    # place / hit / bear off
    if dst == OFF:
        off[player] += 1
    else:
        cell = board[dst]
        if (player == WHITE and cell == -1) or (player == BLACK and cell == 1):
            board[dst] = 0
            bar[enemy(player)] += 1
        board[dst] = board[dst] + sign_of(player)

    return (tuple(board), tuple(bar), tuple(off))

# Evaluation / AI ---------------------------------------------------------------

def pip_count(pos, player):
    board, bar, off = pos
    total = bar[player] * 22  # bar checkers ~ average re-entry journey
    for i, cell in enumerate(board):
        if player == WHITE and cell > 0:
            total += cell * (i + 1)
        elif player == BLACK and cell < 0:
            total += (-cell) * (24 - i)
    return total

def made_points(board, player):
    """Count points in the player's home board holding >=2 of their checkers."""
    rng = range(0, 6) if player == WHITE else range(18, 24)
    n = 0
    for i in rng:
        cell = board[i]
        if (player == WHITE and cell >= 2) or (player == BLACK and cell <= -2):
            n += 1
    return n

def blot_count(board, player):
    n = 0
    for cell in board:
        if (player == WHITE and cell == 1) or (player == BLACK and cell == -1):
            n += 1
    return n

def evaluate(pos, for_player):
    """Static evaluation from `for_player`'s point of view (higher = better)."""
    board, bar, off = pos
    w_pip = pip_count(pos, WHITE)
    b_pip = pip_count(pos, BLACK)
    score = 0.0
    score += (w_pip - b_pip) if for_player == BLACK else (b_pip - w_pip)
    mp = made_points(board, for_player) - made_points(board, enemy(for_player))
    score += 5.0 * mp
    bl = blot_count(board, enemy(for_player)) - blot_count(board, for_player)
    score += 2.0 * bl
    # bonus for having borne off checkers
    score += 3.0 * (off[for_player] - off[enemy(for_player)])
    return score

def best_sequence(pos, player, dice, rng, beam=None):
    """Exhaustive search over all dice-usage possibilities (deduplicated).

    Guarantees the rules requirement that a player uses as many dice as
    legally possible; among maximal-length sequences picks the best-scoring.
    Returns list of (src, dst, die).
    """
    def key(p, rem):
        return (p[0], tuple(sorted(rem)))

    frontier = [(pos, list(dice), [])]
    seen = set()
    seen.add(key(pos, tuple(dice)))
    best = None  # (seq_len, score, seq)
    while frontier:
        nxt = []
        for cur, rem, seq in frontier:
            ms = legal_moves(cur, player, rem)
            if not ms:
                # terminal for this branch: dice cannot be used further
                sc = evaluate(cur, player) + rng.uniform(0, 1.5)
                if best is None or len(seq) > best[0] or (len(seq) == best[0] and sc > best[1]):
                    best = (len(seq), sc, seq)
                continue
            for (src, dst, die) in ms:
                np_ = apply_move(cur, player, src, dst)
                new_rem = list(rem)
                new_rem.remove(die)
                k = key(np_, tuple(new_rem))
                if k in seen:
                    continue
                seen.add(k)
                nxt.append((np_, new_rem, seq + [(src, dst, die)]))
        if not nxt:
            break
        frontier = nxt
    return best[2] if best else []

# Rendering ------------------------------------------------------------------------

def fmt_move(src, dst):
    s = "bar" if src == BAR else str(src + 1)
    d = "off" if dst == OFF else str(dst + 1)
    return f"{s}/{d}"

def checker_char(player):
    if USE_COLOR:
        return white_txt("●") if player == WHITE else black_txt("●")
    return "O" if player == WHITE else "X"

def point_column(board, idx, width=6, top=True):
    """Return list of display lines for one point column."""
    cell = board[idx]
    n = abs(cell)
    player = WHITE if cell > 0 else (BLACK if cell < 0 else None)
    shown = min(n, MAX_STACK_SHOWN)
    body = []
    if player is not None:
        ch = checker_char(player)
        for _ in range(shown):
            body.append(ch.center(width))
        if n > MAX_STACK_SHOWN:
            body.append(c(f"+{n - MAX_STACK_SHOWN}", "2").center(width))
    while len(body) < MAX_STACK_SHOWN:
        body.append(" " * width)
    header = c(str(idx + 1), "2;37" if USE_COLOR else "0").center(width)
    if top:
        return [header] + body
    return body + [header]

def render(pos, cube, match_score, title=""):
    board, bar, off = pos
    w = 6
    gap = 4
    # Top row: points 13..18 | 19..24 ; bottom row: 1..6 | 7..12
    top_left = [point_column(board, i, w, top=True) for i in range(12, 18)]
    top_right = [point_column(board, i, w, top=True) for i in range(18, 24)]
    bot_left = [point_column(board, i, w, top=False) for i in range(0, 6)]
    bot_right = [point_column(board, i, w, top=False) for i in range(6, 12)]

    def join_cols(cols, sep=" "):
        height = max(len(col) for col in cols) if cols else 0
        for col in cols:
            while len(col) < height:
                col.insert(0, " " * w)
        return [sep.join(col[r] for col in cols) for r in range(height)]

    top_lines = join_cols(top_left) 
    top_lines_r = join_cols(top_right)
    bot_lines = join_cols(bot_left)
    bot_lines_r = join_cols(bot_right)

    lines = []
    if title:
        lines.append(c(title, "1"))
    lines.append(c("Match — You: {}  Computer: {}   Cube: {}".format(
        match_score[WHITE], match_score[BLACK], cube), "2"))
    lines.append(c(f"Your borne off: {off[WHITE]}/15   On bar: {bar[WHITE]}    "
                   f"Computer borne off: {off[BLACK]}/15   On bar: {bar[BLACK]}", "2"))
    lines.append(c("        BLACK home (19-24) →  bear off", "2"))
    lines.append(" " * (w * 6) + " " + " " * (w * 6))
    for a, b in zip(top_lines, top_lines_r):
        lines.append(a + " " * gap + b)
    for a, b in zip(bot_lines, bot_lines_r):
        lines.append(a + " " * gap + b)
    lines.append(c("        WHITE home (1-6)  ← bear off", "2"))
    return "\n".join(lines)

# Input parsing ----------------------------------------------------------------------

def parse_move_cmd(text, legal, dice):
    """Parse a human move command into a list of (src, dst) requests.

    Accepts: '13/8', '13 8', 'bar/23', '6/off', '6 off', etc.
    Raises ValueError with a helpful message on bad input.
    """
    text = text.strip().lower()
    if not text:
        raise ValueError("type a move like 13/8, or 'help'")

    tokens = text.replace("-", "/").split()
    requests = []
    bare = []
    for tok in tokens:
        if "/" in tok:
            if len(bare) >= 2:
                raise ValueError("mixed move formats; use one move per token")
            parts = tok.split("/")
            if len(parts) != 2:
                raise ValueError(f"cannot read '{tok}'")
            requests.append(parse_endpoint(parts[0], parts[1]))
        else:
            bare.append(tok)
    if len(bare) % 2 != 0:
        raise ValueError("give moves as 'from/to' pairs, e.g. 13/8")
    for i in range(0, len(bare), 2):
        requests.append(parse_endpoint(bare[i], bare[i + 1]))
    if not requests:
        raise ValueError("no move given")
    return requests

def parse_endpoint(a, b):
    def side(tok):
        tok = tok.strip()
        if tok in ("bar", "b", "mid"):
            return BAR
        if tok in ("off", "bear", "o", "off.", "borne"):
            return OFF
        try:
            n = int(tok)
        except ValueError:
            raise ValueError(f"cannot read '{tok}' — use a point 1-24, 'bar' or 'off'")
        if not (1 <= n <= 24):
            raise ValueError("points are numbered 1-24")
        return n - 1
    return (side(a), side(b))

# Game controller ---------------------------------------------------------------------

class Game:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.pos = initial_position()
        self.cube = 1
        self.match_score = [0, 0]
        self.turn = WHITE

    def roll(self):
        d1 = self.rng.randint(1, 6)
        d2 = self.rng.randint(1, 6)
        return (d1, d2)

    def winner(self):
        if self.pos[2][WHITE] >= 15:
            return WHITE
        if self.pos[2][BLACK] >= 15:
            return BLACK
        return None

    def game_points(self, winner):
        loser = enemy(winner)
        board, bar, off = self.pos
        mult = 1
        kind = "single game"
        if off[loser] == 0:
            mult = 2
            kind = "GAMMO"
            if bar[loser] > 0 or any(
                (board[i] > 0) if winner == BLACK else (board[i] < 0)
                for i in (range(18, 24) if winner == BLACK else range(0, 6))
            ):
                mult = 3
                kind = "BACKGAMMO"
        return self.cube * mult, kind

def computer_cube_decision(game, action, eval_score):
    """action: 'double' (computer considering doubling) or 'take' (human doubled)."""
    p_win = 1.0 / (1.0 + math.exp(-eval_score / 18.0))  # black win prob estimate
    if action == "take":
        # Correct take point is ~25% win probability (declining concedes 1 pt,
        # accepting risks 2).
        return p_win >= 0.25
    # Computer considers doubling when it dominates.
    if game.cube >= 64:
        return False
    return p_win >= 0.88 and game.cube <= 8

# UI -----------------------------------------------------------------------------------

def ask(prompt="> "):
    try:
        return input(prompt)
    except EOFError:
        print()
        raise SystemExit(0)

def help_text():
    print(c("""
Commands:
  13/8   or  13 8    move from point 13 to point 8
  bar/23               enter a checkers from the bar onto point 23
  6/off  (or 6/bear)  bear off from point 6
  You may play several moves on one line:  13/8 6/5
  hint                  show all legal moves
  double                offer to double the cube
  board                 redraw the board
  help                  show this help
  quit                  exit the game
""", "2"))

def show_dice(dice):
    if dice[0] == dice[1]:
        print(c(f"You rolled {dice[0]} and {dice[0]} — doubles! You get 4 moves.", "1;33"))
    else:
        print(c(f"You rolled {dice[0]} and {dice[1]}.", "1;33"))

def human_turn(game, dice):
    """Play the human's turn. Returns 'continue' or 'gameover'."""
    dice_rem = [dice[0], dice[1]] if dice[0] != dice[1] else [dice[0]] * 4
    while dice_rem:
        moves = legal_moves(game.pos, WHITE, dice_rem)
        if not moves:
            print(c("No legal moves with the remaining dice — turn passes.", "2"))
            break
        print(render(game.pos, game.cube, game.match_score,
                     title=f"Your turn — dice: {sorted(dice_rem, reverse=True)}"))
        line = ask()
        cmd = line.strip().lower()
        if not cmd:
            continue
        if cmd in ("quit", "exit", "q"):
            raise SystemExit(0)
        if cmd in ("help", "?"):
            help_text()
            continue
        if cmd in ("hint", "moves"):
            uniq = sorted({fmt_move(s, d) for (s, d, _) in moves})
            print(c("Legal moves: " + "  ".join(uniq), "2"))
            continue
        if cmd in ("board", "b"):
            continue  # loop redraws
        if cmd in ("double", "d", "dbl"):
            if game.cube >= 64:
                print(c("The cube is already at maximum.", "2"))
                continue
            eval_score = evaluate(game.pos, BLACK)
            accepted = computer_cube_decision(game, "take", eval_score)
            if accepted:
                game.cube *= 2
                print(c(f"You double — computer accepts. Cube is now {game.cube}.", "1;32"))
            else:
                pts, _ = game.game_points(WHITE)
                print(c(f"Computer declines your double and concedes {pts} point(s).", "1;32"))
                game.match_score[WHITE] += pts
                return "gameover"
            continue
        if cmd in ("new", "restart"):
            game.pos = initial_position()
            game.cube = 1
            game.turn = WHITE
            print(c("New game started (match score kept).", "2"))
            return "continue"
        # try to parse as move(s)
        try:
            requests = parse_move_cmd(cmd, moves, dice_rem)
        except ValueError as e:
            print(c(f"Can't parse '{cmd}': {e}", "1;31"))
            continue
        played = []
        for (src, dst) in requests:
            moves = legal_moves(game.pos, WHITE, dice_rem)
            match = None
            for (s, d, die) in moves:
                if s == src and d == dst:
                    match = (s, d, die)
                    break
            if match is None:
                uniq = sorted({fmt_move(s, d) for (s, d, _) in moves})
                print(c(f"Illegal move {fmt_move(src, dst)}. Legal: " + "  ".join(uniq), "1;31"))
                break
            s, d, die = match
            game.pos = apply_move(game.pos, WHITE, s, d)
            dice_rem.remove(die)
            played.append(fmt_move(s, d))
            if game.winner() == WHITE:
                print(render(game.pos, game.cube, game.match_score))
                return "gameover"
        if played:
            print(c("You played: " + "  ".join(played), "1"))
    return "continue"

def computer_turn(game, demo=False):
    """Play the computer's turn. Returns 'continue' or 'gameover'."""
    time.sleep(0.4 if not demo else 0.2)
    pos = game.pos
    eval_score = evaluate(pos, BLACK)

    # Doubling cube decision
    if game.cube < 64 and computer_cube_decision(game, "double", eval_score):
        game.cube *= 2
        print(c(f"Computer offers a double — cube is now {game.cube}. Accept? [y/n]", "1;33"))
        while True:
            ans = ask("accept? (y/n) ").strip().lower()
            if ans in ("y", "yes"):
                break
            if ans in ("n", "no"):
                pts, _ = game.game_points(BLACK)
                print(c("You decline and concede the game.", "1;31"))
                game.match_score[BLACK] += pts
                return "gameover"
            print(c("Please answer y or n.", "2"))

    dice = game.roll()
    dice_rem = [dice[0], dice[1]] if dice[0] != dice[1] else [dice[0]] * 4
    if dice[0] == dice[1]:
        print(c(f"Computer rolled doubles ({dice[0]}) — 4 moves.", "2"))
    else:
        print(c(f"Computer rolled {dice[0]} and {dice[1]}.", "2"))

    seq = best_sequence(game.pos, BLACK, dice_rem, game.rng)
    played = []
    for (src, dst, die) in seq:
        game.pos = apply_move(game.pos, BLACK, src, dst)
        played.append(fmt_move(src, dst))
        if game.winner() == BLACK:
            print(render(game.pos, game.cube, game.match_score))
            return "gameover"
    if played:
        print(c("Computer played: " + "  ".join(played), "2"))
    else:
        print(c("Computer has no legal moves.", "2"))
    return "continue"

def play_one_game(game, demo=False):
    print()
    print(render(game.pos, game.cube, game.match_score,
                 title="=== BACKGAMMON — you are WHITE (moving 24 → 1) ==="))
    print(c("Type 'help' for commands. Good luck!", "2"))
    while True:
        if demo:
            dice = game.roll()
            show_dice(dice)
            # demo: computer plays white too
            dice_rem = [dice[0], dice[1]] if dice[0] != dice[1] else [dice[0]] * 4
            seq = best_sequence(game.pos, WHITE, dice_rem, game.rng)
            played = []
            for (src, dst, die) in seq:
                game.pos = apply_move(game.pos, WHITE, src, dst)
                played.append(fmt_move(src, dst))
                if game.winner() == WHITE:
                    break
            print(c("Computer (white) played: " + "  ".join(played), "2"))
            print(render(game.pos, game.cube, game.match_score))
            if game.winner() == WHITE:
                return WHITE
            time.sleep(0.5)
            res = computer_turn(game, demo=demo)
            if res == "gameover":
                return BLACK
            continue
        dice = game.roll()
        show_dice(dice)
        res = human_turn(game, dice)
        if res == "gameover":
            w = game.winner()
            if w is None:
                w = WHITE  # computer declined a double: human wins stake
            return w
        if game.winner() == BLACK:
            return BLACK
        res = computer_turn(game, demo=demo)
        if res == "gameover":
            w = game.winner()
            if w is None:
                w = BLACK
            return w

def main():
    global USE_COLOR
    ap = argparse.ArgumentParser(description="Backgammon vs computer")
    ap.add_argument("--demo", action="store_true", help="computer vs computer")
    ap.add_argument("--seed", type=int, default=None, help="random seed")
    ap.add_argument("--no-color", action="store_true", help="disable colors")
    args = ap.parse_args()
    USE_COLOR = _use_color() and not args.no_color

    game = Game(seed=args.seed)
    try:
        while True:
            winner = play_one_game(game, demo=args.demo)
            pts, kind = game.game_points(winner)
            game.match_score[winner] += pts
            who = "You win" if winner == WHITE else "Computer wins"
            print()
            print(c(f"{who}! {kind} — {pts} point(s).", "1;32" if winner == WHITE else "1;31"))
            print(c(f"Match score — You: {game.match_score[WHITE]}  Computer: {game.match_score[BLACK]}", "1"))
            if args.demo:
                time.sleep(1.0)
                continue
            ans = ask("Play another game? [y/N] ").strip().lower()
            if ans not in ("y", "yes"):
                break
    except (KeyboardInterrupt, SystemExit):
        print(c("\nThanks for playing!", "2"))

if __name__ == "__main__":
    main()