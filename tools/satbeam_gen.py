"""Make a grid for the `satbeam` game (space version of sunbeam) with exactly one solution.

Usage: python3 tools/satbeam_gen.py WORD SEED   (try a few seeds; it keeps the grid with the most satellites)
The beam goes straight up from a dish on Earth (bottom edge, column `launch`), bounces off
satellites, and must come back down to Earth at the column `land`, lighting WORD in order.
In the printed grid, / is an "f" satellite and \\ a "b" satellite in index.html rows; # is an asteroid.
"""
import random, itertools, sys

R, C = 8, 6
WORD = sys.argv[1].upper() if len(sys.argv) > 1 else "BACKTOYOU"
DECOYS = "MERS"
MAXRUN = 3   # longest straight stretch of the beam (in cells) between satellites
DIRS = {"E": (0, 1), "W": (0, -1), "N": (-1, 0), "S": (1, 0)}
SLASH = {"E": "N", "N": "E", "W": "S", "S": "W"}
BACK = {"E": "S", "S": "E", "W": "N", "N": "W"}
TURN = {("E","N"):0,("N","E"):0,("W","S"):0,("S","W"):0,("E","S"):1,("S","E"):1,("W","N"):1,("N","W"):1}
SIDES = {"E":"NS","W":"NS","N":"EW","S":"EW"}

def trace(stones, rocks, config, c0):
    r, c, d = R - 1, c0, "N"
    cells = []
    for _ in range(400):
        if not (0 <= r < R and 0 <= c < C): return cells, (r, c)
        if (r, c) in rocks: return cells, None
        cells.append((r, c))
        if (r, c) in stones: d = (SLASH if config[stones.index((r, c))] == 0 else BACK)[d]
        dr, dc = DIRS[d]; r, c = r + dr, c + dc
    return cells, None

def lit(cells, pads):
    seen, out = set(), []
    for cell in cells:
        if cell in pads and cell not in seen: seen.add(cell); out.append(pads[cell])
    return "".join(out)

def walk(rng):
    c0 = rng.randrange(0, C)
    r, c, d = R - 1, c0, "N"
    seen, stones, config, cells = set(), [], [], []
    while 0 <= r < R and 0 <= c < C:
        if (r, c) in seen: return None
        seen.add((r, c)); cells.append((r, c))
        run = len(cells) - (cells.index(stones[-1]) if stones else 0)
        if len(cells) > 1 and (rng.random() < 0.45 or run >= MAXRUN):
            nd = rng.choice(SIDES[d]); stones.append((r, c)); config.append(TURN[(d, nd)]); d = nd
        dr, dc = DIRS[d]; r, c = r + dr, c + dc
    if r != R or c == c0: return None
    return c0, stones, config, cells, (r, c)

def attempt(rng):
    w = walk(rng)
    if not w: return None
    c0, stones, config, cells, ex = w
    if not (11 <= len(stones) <= 14): return None
    water = [x for x in cells if x not in stones]
    if len(water) < len(WORD): return None
    idx = sorted(rng.sample(range(len(water)), len(WORD)))
    pads = {water[i]: WORD[k] for k, i in enumerate(idx)}
    off = [(a, b) for a in range(R) for b in range(C) if (a, b) not in cells]
    if len(off) < 3 + len(DECOYS): return None
    picks = rng.sample(off, 3 + len(DECOYS))
    rocks = set(picks[:3])
    for ch, cell in zip(DECOYS, picks[3:]): pads[cell] = ch
    wins = hits = 0
    for cfg in itertools.product((0, 1), repeat=len(stones)):
        cs, e2 = trace(stones, rocks, cfg, c0)
        if e2 == ex:
            hits += 1
            if lit(cs, pads) == WORD:
                wins += 1
                if wins > 1: return None
    if wins != 1 or hits < 12: return None
    # starting turns: about half the satellites start the right way, but the opening view
    # must give away at most the first letter and must not already reach home
    for _ in range(200):
        start = [v if rng.random() < .45 else 1 - v for v in config]
        if start == config: continue
        cs, e2 = trace(stones, rocks, start, c0)
        shown = lit(cs, pads)
        k = 0
        while k < len(shown) and k < len(WORD) and shown[k] == WORD[k]: k += 1
        if k <= 1 and e2 != ex: break
    else: return None
    ok = [list(stones[i]) for i in range(len(stones)) if start[i] == config[i]]
    return dict(launch=c0, land=ex[1], stones=stones, rocks=rocks, config=config, pads=pads, pathlen=len(cells), hits=hits, ok=ok)

rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
best = None
for t in range(60000):
    a = attempt(rng)
    if a and (best is None or (len(a["stones"]), a["pathlen"]) > (len(best["stones"]), best["pathlen"])): best = a
if not best: sys.exit("No grid found; try another seed.")
g = [["." for _ in range(C)] for _ in range(R)]
for (r, c) in best["rocks"]: g[r][c] = "#"
for (r, c), ch in best["pads"].items(): g[r][c] = ch
for k, (r, c) in enumerate(best["stones"]): g[r][c] = "f" if best["config"][k] == 0 else "b"
print(f'launch: {best["launch"]}, land: {best["land"]}, satellites: {len(best["stones"])}, path: {best["pathlen"]}, configs landing home: {best["hits"]}')
print("ok: " + str(best["ok"]).replace(" ", ""))
print("rows: [" + ", ".join('"' + "".join(row) + '"' for row in g) + "]")
