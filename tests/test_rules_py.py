import sys, random
sys.path.insert(0, "/Users/krzysztofsniadek/.lmstudio/apps/bionic/projects/d49037d8-47f4-5808-9028-c707de117f8f/workspace")
import backgammon as bg

rng = random.Random(11)

def make_board(cells):
    b = [0] * 24
    for i, v in cells.items():
        b[i] = v
    return (tuple(b), (0, 0), (0, 0))

# --- white bear-off overshoot ---
pos = make_board({0: 1, 2: 1})            # points 1 and 3
assert bg.can_bear_off(pos[0], bg.WHITE, 0, 6) == True,  "overshoot from lowest point always allowed"
assert bg.can_bear_off(pos[0], bg.WHITE, 2, 6) == False, "overshoot from 3 blocked while point 1 occupied"
pos = make_board({2: 1})
assert bg.can_bear_off(pos[0], bg.WHITE, 2, 6) == True,  "overshoot allowed once lower points empty"
# exact bear-off always allowed, even with checkers on lower points
pos = make_board({0: 1, 5: 1})            # points 1 and 6
assert bg.can_bear_off(pos[0], bg.WHITE, 5, 6) == True,  "exact bear-off from 6 with a 6"
assert bg.can_bear_off(pos[0], bg.WHITE, 5, 3) == False, "smaller die must move on board"

# --- black bear-off overshoot (mirror) ---
pos = make_board({23: -1, 21: -1})        # points 24 and 22
assert bg.can_bear_off(pos[0], bg.BLACK, 23, 1) == True,  "exact black bear-off 24+1=25"
assert bg.can_bear_off(pos[0], bg.BLACK, 21, 4) == False, "black overshoot blocked while point 24 occupied"
pos = make_board({21: -1})
assert bg.can_bear_off(pos[0], bg.BLACK, 21, 4) == True,  "black overshoot allowed when higher points empty"
pos = make_board({18: -1, 20: -1})        # points 19 and 21
assert bg.can_bear_off(pos[0], bg.BLACK, 20, 5) == True,  "black overshoot from 21 with 5 allowed (22-24 empty)"
assert bg.can_bear_off(pos[0], bg.BLACK, 20, 2) == False, "black 21+2=23 is an on-board move, not bear-off"

# --- premature bear-off gate: all checkers must be home first ---
b = [0] * 24; b[2] = 1; b[10] = 1          # white points 3 and 11
pos = (tuple(b), (0, 0), (0, 0))
mv = bg.legal_moves(pos, bg.WHITE, [5])
assert not any(d == bg.OFF for (s, d, die) in mv), "no bear-off while a checker is outside home"
assert any(s == 10 and d == 5 for (s, d, die) in mv), "outer checker still moves on board"
b = [0] * 24; b[2] = 1; b[4] = 1           # white points 3 and 5 (all home)
pos = (tuple(b), (0, 0), (0, 0))
mv = bg.legal_moves(pos, bg.WHITE, [5])
assert any(s == 4 and d == bg.OFF for (s, d, die) in mv), "exact bear-off once all home"
assert any(s == 2 and d == bg.OFF for (s, d, die) in mv), "overshoot bear-off once all home"
b = [0] * 24; b[21] = -1; b[13] = -1       # black points 22 and 14
pos = (tuple(b), (0, 0), (0, 0))
mv = bg.legal_moves(pos, bg.BLACK, [5])
assert not any(d == bg.OFF for (s, d, die) in mv), "no black bear-off while a checker is outside home"
b = [0] * 24; b[19] = -1; b[21] = -1       # black points 20 and 22 (all home)
pos = (tuple(b), (0, 0), (0, 0))
mv = bg.legal_moves(pos, bg.BLACK, [5])
assert any(s == 19 and d == bg.OFF for (s, d, die) in mv), "black exact bear-off once all home"
assert any(s == 21 and d == bg.OFF for (s, d, die) in mv), "black overshoot bear-off once all home"

# --- forced bar entry ---
pos = (tuple([0] * 24), (2, 0), (0, 0))
mv = bg.legal_moves(pos, bg.WHITE, [3, 5])
assert mv and all(s == bg.BAR for (s, d, die) in mv), "on bar -> only entry moves"
assert all(d == 24 - die for (s, d, die) in mv), "white enters at 25-die"
pos = (tuple([0] * 24), (0, 2), (0, 0))
mv = bg.legal_moves(pos, bg.BLACK, [3, 5])
assert mv and all(d == die - 1 for (s, d, die) in mv), "black enters at die"

# --- hitting and blocking ---
b = [0] * 24; b[13] = 1; b[10] = -1
p = (tuple(b), (0, 0), (0, 0))
assert any(s == 13 and d == 10 for (s, d, _) in bg.legal_moves(p, bg.WHITE, [3])), "blot is hittable"
nw = bg.apply_move(p, bg.WHITE, 13, 10)
assert nw[0][10] == 1 and nw[1][1] == 1, "hit sends blot to bar"
b[10] = -2
p = (tuple(b), (0, 0), (0, 0))
assert not any(s == 13 and d == 10 for (s, d, _) in bg.legal_moves(p, bg.WHITE, [3])), "2+ enemies block"

# --- 400 games: legality, conservation, termination, MAX-DICE-USAGE rule ---
def total(pos, player):
    board, bar, off = pos
    on_board = sum(c if player == bg.WHITE else -c for c in board if (c > 0 if player == bg.WHITE else c < 0))
    return on_board + bar[player] + off[player]

wins = [0, 0]
max_turns = 0
for g in range(400):
    game = bg.Game(seed=rng.randrange(10**9))
    pos = game.pos
    player = bg.WHITE
    turns = 0
    while True:
        turns += 1
        assert turns <= 400, "game did not terminate"
        dice = game.roll()
        dice_rem = [dice[0], dice[1]] if dice[0] != dice[1] else [dice[0]] * 4
        seq = bg.best_sequence(pos, player, dice_rem, rng)
        cur = pos
        for (src, dst, die) in seq:
            legal = bg.legal_moves(cur, player, dice_rem)
            assert any(s == src and d == dst for (s, d, _) in legal), "illegal move generated"
            cur = bg.apply_move(cur, player, src, dst)
            assert total(cur, bg.WHITE) == 15 and total(cur, bg.BLACK) == 15, "checkers leaked"
            dice_rem.remove(die)
        # RULE: a player must use as many dice as legally possible
        assert bg.legal_moves(cur, player, dice_rem) == [], \
            f"engine left a legal move unused (game {g}): max-dice rule violated"
        pos = cur
        player = bg.BLACK if player == bg.WHITE else bg.WHITE
        if pos[2][bg.WHITE] >= 15:
            wins[0] += 1; break
        if pos[2][bg.BLACK] >= 15:
            wins[1] += 1; break
    max_turns = max(max_turns, turns)

print(f"PYTHON RULE AUDIT PASSED — 400 games, longest {max_turns} turns, W/B {wins[0]}/{wins[1]}")