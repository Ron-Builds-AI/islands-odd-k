# A second, independent recompute for the islands note, 2026-11-27.
# Exact Python integers and fractions only. It shares no code with note_numbers_2026-11-27.py. The one thing it takes
# from that script is the order of the random draws in N5 (seed 20261127), so that the same k are walked.
import json, os, random, sys, time
from fractions import Fraction as F
from math import comb, isqrt

T0 = time.time(); sys.set_int_max_str_digits(0)
FAILS = []
def say(*a):
    print(*a); sys.stdout.flush()
def need(c, name):
    if not c:
        FAILS.append(name); say("   FAIL:", name)

def v2(n):
    n = abs(int(n)); assert n
    return (n & -n).bit_length() - 1
def v2f(fr):
    fr = F(fr)
    if fr == 0: return 10**9
    return v2(fr.numerator) - v2(fr.denominator)
def q(t, x, k): return t*(t-1) - k*t*x + 2*x*(x-1)
def Jx(P, k): return (k*P[1] + 1 - P[0], P[1])
def Jt(P, k): return (P[0], F(k*P[0], 2) + 1 - P[1])
def whole(P): return F(P[0]).denominator == 1 and F(P[1]).denominator == 1

def island_from(P, k, cap=3000):
    # connected piece of G_k through the whole point P, by both jumps, as an ordered path when it is one
    P = (int(P[0]), int(P[1]))
    seen = {P}; order = [P]
    # walk one way then the other
    for first in (0, 1):
        cur = P; use = first
        while True:
            nxt = Jx(cur, k) if use == 0 else Jt(cur, k)
            if not whole(nxt): break
            nxt = (int(nxt[0]), int(nxt[1]))
            if nxt == cur: return None  # fixed point
            if nxt in seen: return None  # a cycle
            seen.add(nxt)
            if first == 0: order.append(nxt)
            else: order.insert(0, nxt)
            cur = nxt; use = 1 - use
            if len(order) > cap: return None
    return order

def island_ok(isl, k, conic_all=True):
    if isl is None: return False
    s = v2(k + 3)
    ok = len(isl) == 2*s + 4 and len(set(isl)) == len(isl)
    ok = ok and all(p[0] >= 0 and p[1] >= 0 for p in isl)
    ok = ok and isl[0][0] % 2 == 1 and isl[-1][0] % 2 == 1 and all(p[0] % 2 == 0 for p in isl[1:-1])
    pts = isl if conic_all else (isl[0], isl[-1])
    ok = ok and all(q(p[0], p[1], k) == 0 for p in pts)
    return ok

# ---------------- A. the equation against the definition
def gbinom(z, j):
    if j < 0: return 0
    num = 1
    for i in range(j): num *= (z - i)
    f = 1
    for i in range(2, j+1): f *= i
    return F(num, f)
pairs = mism = dis = 0
for k in range(3, 26, 2):
    c = (1, k, 2)
    for p in range(-30, 2):
        for l in range(0, 101):
            n = p + l
            if n < 0: continue
            pairs += 1
            s = -l
            Q = sum(c[m]*gbinom(s + n - m - 1, n - m) for m in range(0, min(2, n) + 1))
            def C(a, b): return comb(a, b) if 0 <= b <= a else 0
            R = (-1)**n * (C(l, -p) - k*C(l, 1-p) + 2*C(l, 2-p))
            if Q != R: mism += 1
            if (Q == 0) != (q(2-p, l+p, k) == 0): dis += 1
say("A. pairs", pairs, "eq(1) mismatches", mism, "Q=0 iff q=0 disagreements", dis)
need(pairs == 33204 and mism == 0 and dis == 0, "A")
need((comb(19,4), comb(19,5), comb(19,6)) == (3876, 11628, 27132) and 3876 - 5*11628 + 2*27132 == 0, "A binomials")

# ---------------- B. identities, as polynomials, by grids larger than the degrees
bad = 0
for k in range(-3, 4):
    for t in range(-2, 3):
        for x in range(-2, 3):
            D = k*k - 8; N = 8*(k+3); X = D*x + k + 4; Y = 2*t - k*x - 1
            if X*X - D*Y*Y - N != -4*D*q(t, x, k): bad += 1
            # Luca and Szalay's forms at (A,B,C)=(1,-k,2), n-K = x, K+2 = t
            A_, B_, C_ = 1, -k, 2
            if (B_*B_ - 4*A_*C_, D*x - A_*(B_ - 2*C_), 2*A_*t + B_*x - A_, 4*A_*A_*C_*(A_ - B_ + C_)) != (D, X, Y, N): bad += 1
            if A_*t*t + B_*t*x + C_*x*x - A_*t - C_*x != q(t, x, k): bad += 1
say("B. Pell identity and the LS forms at (1,-k,2): failures", bad); need(bad == 0, "B")
bad = 0
for k in range(3, 2102, 2):
    kk = F(k)
    det = F(1)*(2*0 - 1) - F(-k, 2)*(F(-k, 2)*0 - F(1, 2)) + F(-1, 2)*(F(k, 2) + 1)  # [[1,-k/2,-1/2],[-k/2,2,-1],[-1/2,-1,0]]
    if det != F(-(k+3), 2): bad += 1
    c = F(2*(k+2), 8 - k*k); xc = F(k+4, 8 - k*k)
    if 2*c - k*xc - 1 != 0 or -k*c + 4*xc - 2 != 0: bad += 1
    M = lambda P: Jx(Jt(P, k), k)
    if M((c, xc)) != (c, xc): bad += 1
    for P in ((F(3), F(7)), (F(-2, 3), F(5, 7))):
        if M(P) != ((kk*kk/2 - 1)*P[0] - k*P[1] + k + 1, kk/2*P[0] - P[1] + 1): bad += 1
        if Jt(Jx(M(P), k), k) != P: bad += 1
    if (kk*kk/2 - 1)*(-1) + kk*kk/2 != 1: bad += 1
say("B. determinant, centre, M at odd k 3..2101 (%d k): failures" % len(range(3, 2102, 2)), bad); need(bad == 0, "B2")
bad = 0; cnt = 0
for k in range(3, 300002, 2):
    cnt += 1
    D = k*k - 8; N = 8*(k+3)
    I = F(k*k*(k+3), 8 - k*k)
    if I != F(-k*k*N, 8*D) or v2f(I) != v2(k+3) or v2f(F(2*(k+2), 8-k*k)) != 1: bad += 1
    if (2 - F(k*k-4, 2))*F(2*(k+2), 8-k*k) != k + 2: bad += 1
say("B. I, v2(I), v2(c) at odd k 3..300001 (%d k): failures" % cnt, bad); need(bad == 0 and cnt == 150000, "B3")
sq = [k for k in range(3, 100001, 2) if isqrt(k*k-8)**2 == k*k-8]
need(sq == [3], "square D")
# the invariant's value, with symbols replaced by a grid in (k, b0, a0 root): take any rational point by choosing b0 and solving is not
# rational in general, so check the display's algebra as polynomial identities in (k, b)
bad = 0
for k in range(-6, 9):
    if 8 - k*k == 0: continue
    for b in range(-4, 5):
        kk = F(k); T = (kk*kk - 4)/2; c = F(2*(k+2), 8 - k*k); S = 1 + k*b; Pi = 2*b*(b-1)
        line1 = S*S - (2+T)*Pi - (2-T)*c*S + (2-T)*c*c
        if line1 != -(k+1) + (k+2)*c or line1 != F(k*k*(k+3), 8 - k*k): bad += 1
for a0 in range(-2, 3):
    for a1 in range(-2, 3):
        for c in (F(-1), F(0), F(2), F(1, 3)):
            for T in (F(0), F(1), F(5, 2)):
                y0, y1 = a0 - c, a1 - c
                S, Pi = a0 + a1, a0*a1
                if y0*y0 - T*y0*y1 + y1*y1 != S*S - (2+T)*Pi - (2-T)*c*S + (2-T)*c*c: bad += 1
                if 4*(y0*y0 - T*y0*y1 + y1*y1) != (2-T)*(y0+y1)**2 + (2+T)*(y1-y0)**2: bad += 1
say("B. the invariant's value, three steps and the quarter form: failures", bad); need(bad == 0, "B4")

# ---------------- C. island of (0,0), odd k 3..300001
tot = miss = nk = 0
for k in range(3, 300002, 2):
    nk += 1
    isl = island_from((0, 0), k)
    if not island_ok(isl, k) or not {(0, 0), (0, 1), (1, 0)} <= set(isl): miss += 1
    else: tot += len(isl)
say("C. odd k 3..300001: k", nk, "members", tot, "misses", miss, "  %.1f s" % (time.time() - T0))
need((nk, tot, miss) == (150000, 1199984, 0), "C")

# ---------------- D. larger k (same draws as the note's N5)
rng = random.Random(20261127)
ks = []
for e in list(range(1, 200)) + [256, 300, 400]:
    for u in (1, 3, 5, 7, 11, 2**61 - 1):
        kk = 2**e*u - 3
        if kk >= 3: ks.append(kk)
nstruct = len(ks)
for _ in range(1500):
    ks.append(2*rng.randint(1, 10**rng.randint(2, 60)) + 1)
tot = miss = 0; longest = 0
for k in ks:
    isl = island_from((0, 0), k)
    if not island_ok(isl, k, conic_all=False): miss += 1; continue
    tot += len(isl); longest = max(longest, len(isl))
say("D. larger k:", len(ks), "distinct", len(set(ks)), "structured", nstruct, "largest digits", max(len(str(v)) for v in ks),
    "longest", longest, "members", tot, "misses", miss, "  %.1f s" % (time.time() - T0))
need((len(ks), len(set(ks)), nstruct, max(len(str(v)) for v in ks), longest, tot, miss) == (2710, 2702, 1210, 139, 804, 266864, 0), "D")

# ---------------- E. the recount listing
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "recount_islands.jsonl")
nisl = 0; per_k = {}; ends = 0; ends_even = 0; exact = 0; higher = 0; bad = 0; steps = 0; shared = 0; klist = []
maxheight_first = 0
for line in open(path):
    rec = json.loads(line); k = rec["k"]; klist.append(k); s = v2(k+3)
    per_k[k] = len(rec["islands"])
    pastpts = set()
    for raw in rec["islands"]:
        nisl += 1
        isl = [(int(a), int(b)) for a, b in raw]
        mid = isl[len(isl)//2]
        mine = island_from(mid, k)
        if mine is None or not island_ok(mine, k) or set(mine) != set(isl) or len(isl) != 2*s + 4: bad += 1; continue
        for E in (mine[0], mine[-1]):
            ends += 1
            # walk in fractions: W_0 = E, W_1 = Jx E, ...; a_j, b_j for j from -10 to s+12
            a = {0: F(E[0])}; b = {0: F(E[1])}
            for j in range(0, s + 13):
                a[j+1] = k*b[j] + 1 - a[j]; b[j+1] = F(k, 2)*a[j+1] + 1 - b[j]
            for j in range(0, -11, -1):
                b[j-1] = F(k, 2)*a[j] + 1 - b[j]; a[j-1] = k*b[j-1] + 1 - a[j]
            c = F(2*(k+2), 8 - k*k); Tt = F(k*k - 4, 2); I = F(k*k*(k+3), 8 - k*k)
            y = {j: a[j] - c for j in a}
            ok = True
            for j in range(-9, s + 12):
                if a[j+1] != Tt*a[j] - a[j-1] + k + 2: ok = False
                if y[j]**2 - y[j-1]*y[j+1] != I or y[j-1]**2 - Tt*y[j-1]*y[j] + y[j]**2 != I: ok = False
            for j in range(-10, s + 13):
                want = min(j, s + 2 - j)
                if s % 2 == 0 and j == s//2 + 1:
                    if v2f(y[j]) < s//2 + 2: ok = False
                elif v2f(y[j]) != want: ok = False
                if q(a[j], b[j], k) != 0: ok = False
                if j + 1 in a and q(a[j+1], b[j], k) != 0: ok = False
            # whole exactly at positions 0..2s+3: W_2j = (a_j,b_j), W_2j+1 = (a_j+1,b_j)
            for j in range(-10, s + 12):
                for pos, P in ((2*j, (a[j], b[j])), (2*j+1, (a[j+1], b[j]))):
                    if whole(P) != (0 <= pos <= 2*s + 3): ok = False
            # Lucas form
            U = [0, 1]
            for n in range(2, s + 14): U.append((k*k - 4)*U[-1] - 4*U[-2])
            for j in range(1, s + 13):
                if F(2)**(j-1)*y[j] != y[1]*U[j] - 2*y[0]*U[j-1] or U[j] % 2 == 0: ok = False
            if s % 2 == 0:
                ends_even += 1
                if v2f(y[s//2 + 1]) == s//2 + 2: exact += 1
                else: higher += 1
            # 20 steps past this end, law (c)
            P = (F(E[0]), F(E[1])); use = 1
            for jj in range(1, 21):
                P = Jt(P, k) if use == 1 else Jx(P, k); use = 1 - use; steps += 1
                if whole(P) or v2f(P[0]) != -(jj//2) or v2f(P[1]) != -((jj+1)//2): ok = False
                if P in pastpts: shared += 1
                pastpts.add(P)
            if not ok: bad += 1
say("E. listing: k", len(klist), "range", min(klist), max(klist), "all odd", all(k % 2 for k in klist), "islands", nisl,
    "k=3:", per_k[3], "k=5:", per_k[5], "k>=5:", nisl - per_k[3])
say("   ends", ends, "ends with s even", ends_even, "exact", exact, "higher", higher, "past steps", steps, "shared", shared,
    "failures", bad, "  %.1f s" % (time.time() - T0))
need((len(klist), min(klist), max(klist), nisl, per_k[3], per_k[5], nisl - per_k[3]) == (1050, 3, 2101, 2420, 1, 56, 2419), "E counts")
need((ends, ends_even, exact, higher, steps, shared, bad) == (4840, 1556, 786, 770, 96800, 0, 0), "E checks")

# ---------------- F. k = 3
sols = []
for X in range(-60, 61):
    for Y in range(-60, 61):
        if X*X - Y*Y == 48: sols.append((X, Y))
# bound: |X|+|Y| divides... (X-Y)(X+Y)=48 so |X|,|Y| <= 49/2+..; 60 is enough
zeros = []
for X, Y in sols:
    x = F(X - 7, 1); t = F(Y + 3*x + 1, 2)
    if x.denominator == 1 and t.denominator == 1: zeros.append((int(t), int(x)))
Z3 = sorted(z for z in zeros if z[0] >= 0 and z[1] >= 0)
say("F. k=3: solutions", len(sols), "whole zeros", len(zeros), "Z_3", Z3, "island", island_from((0, 0), 3))
need(len(sols) == 12 and len(zeros) == 12 and Z3 == [(0,0),(0,1),(1,0),(4,1),(4,6),(15,6)], "F")
need(island_from((0, 0), 3) == [(1,0),(0,0),(0,1),(4,1),(4,6),(15,6)] or island_from((0, 0), 3) == [(1,0),(0,0),(0,1),(4,1),(4,6),(15,6)][::-1], "F island")
for (t, x) in ((4, 6), (15, 6)):
    n, K = t + x - 2, t - 2
    say("   (t,x)", (t, x), "(n,K)", (n, K), "in LS range", 1 <= K < K + 2 <= n - 1, comb(n, K) - 3*comb(n, K+1) + 2*comb(n, K+2))
    need(comb(n, K) - 3*comb(n, K+1) + 2*comb(n, K+2) == 0 and 1 <= K < K+2 <= n-1, "F LS")
need(not (1 <= 2 < 4 <= (4+1-2) - 1), "F (4,1) outside range")

# ---------------- G. other branch, k = 1
k = 5
need(Jx((-2, -1), 5) == (-2, -1) and q(-2, -1, 5) == 0, "G fix")
piece = [(-2, -1)]; cur = (-2, -1); use = 1
while True:
    nxt = Jt(cur, 5) if use else Jx(cur, 5)
    if not whole(nxt) or nxt == cur: break
    cur = (int(nxt[0]), int(nxt[1])); piece.append(cur); use = 1 - use
say("G. k=5 other branch piece", piece, "v2(k+3)+2 =", v2(8) + 2)
need(piece == [(-2,-1),(-2,-3),(-12,-3),(-12,-26),(-117,-26)], "G piece")
need(q(2, 1, 1) == 0 and Jt((2, 1), 1) == (2, 1) and 1 - 8 == -7, "G k=1")

# ---------------- H. Remark on infinitely many islands, k = 5..31
def fund_unit_norm1(D):
    # least solution of u^2 - D v^2 = 1 by continued fraction
    a0 = isqrt(D); m, d, a = 0, 1, a0
    h1, h0, k1, k0 = 1, 0, 0, 1
    h, kq = a*h1 + h0, a*k1 + k0; h0, h1, k0, k1 = h1, h, k1, kq
    while h1*h1 - D*k1*k1 != 1:
        m = d*a - m; d = (D - m*m)//d; a = (a0 + m)//d
        h, kq = a*h1 + h0, a*k1 + k0; h0, h1, k0, k1 = h1, h, k1, kq
    return h1, k1
def mul(p, r, D, mod=None):
    u = p[0]*r[0] + D*p[1]*r[1]; v = p[0]*r[1] + p[1]*r[0]
    return (u % mod, v % mod) if mod else (u, v)
resH = []
for k in range(5, 32, 2):
    D = k*k - 8; u, v = fund_unit_norm1(D)
    # is it the least? brute check for small v
    need(all(isqrt(1 + D*w*w)**2 != 1 + D*w*w for w in range(1, min(v, 200000))), "H least unit k=%d" % k)
    mod = 2*D; r = 1; cur = (u % mod, v % mod)
    while cur != (1, 0):
        cur = mul(cur, (u, v), D, mod); r += 1
    # power r exactly
    pw = (1, 0); base = (u, v); e = r
    while e:
        if e & 1: pw = mul(pw, base, D)
        base = mul(base, base, D); e >>= 1
    Xm, Ym = mul((k + 4, -1), pw, D)
    x = F(Xm - k - 4, D); t = F(Ym + k*x + 1, 2)
    ok = x.denominator == 1 and t.denominator == 1 and x % 2 == 0 and t >= 0 and x > 0 and q(int(t), int(x), k) == 0
    isl0 = island_from((0, 0), k); islm = island_from((int(t), int(x)), k)
    ok = ok and (int(t), int(x)) not in isl0 and island_ok(islm, k)
    need(ok, "H k=%d" % k)
    resH.append((k, r, len(str(int(x)))))
say("H.", resH)
need(resH[0] == (5, 34, 62), "H k=5")

# ---------------- I. worked examples
i5 = island_from((0, 0), 5)
if i5[0] != (1, 0): i5 = i5[::-1]
say("I. k=5 island", i5)
need(i5 == [(1,0),(0,0),(0,1),(6,1),(6,15),(70,15),(70,161),(736,161),(736,1680),(7665,1680)], "I k5")
say("   landings", Jt(i5[0], 5)[1], Jt(i5[-1], 5)[1])
need((Jt(i5[0], 5)[1], Jt(i5[-1], 5)[1]) == (F(7, 2), F(34967, 2)), "I landings")
vp = sorted(((2 - t, t + x - 2) for t, x in i5 if t >= 1 and t + x >= 2), reverse=True)
say("   vanishing pairs", vp)
need(len(vp) == 7 and set(vp) == set([(-4,5),(-4,19),(-68,83),(-68,229),(-734,895),(-734,2414),(-7663,9343)]), "I pairs k5")
def profile(k, E, lo, hi):
    a = {0: F(E[0])}; b = {0: F(E[1])}
    for j in range(0, hi + 1):
        a[j+1] = k*b[j] + 1 - a[j]; b[j+1] = F(k, 2)*a[j+1] + 1 - b[j]
    for j in range(0, lo - 1, -1):
        b[j-1] = F(k, 2)*a[j] + 1 - b[j]; a[j-1] = k*b[j-1] + 1 - a[j]
    c = F(2*(k+2), 8 - k*k)
    return [a[j] for j in range(lo, hi+1)], [v2f(a[j] - c) for j in range(lo, hi+1)]
A, V = profile(5, (1, 0), -2, 7)
say("   a_j", [str(z) for z in A]); say("   v2(y_j)", V, "min", [min(j, 5 - j) for j in range(-2, 8)])
need([str(z) for z in A] == ['759/4','35/2','1','0','6','70','736','7665','159507/2','3319015/4'] and V == [-2,-1,0,1,2,2,1,0,-1,-2], "I table")
need((F(-14, 17), F(21, 2), F(-200, 17)) == (F(2*7, 8-25), F(21, 2), F(25*8, 8-25)), "I constants")
for k, n, end, prof in ((9, 8, (15247, 1738), [0,1,4,1,0]), (13, 12, (656788289, 51134656), [0,1,2,4,2,1,0]),
                        (29, 14, (386066595883585, 13344451792320), [0,1,2,3,3,2,1,0]), (3, 6, (15, 6), None)):
    isl = island_from((0, 0), k)
    if isl[0] != (1, 0): isl = isl[::-1]
    s = v2(k+3)
    A, V = profile(k, (1, 0), 0, s + 2)
    say("   k=%d" % k, len(isl), isl[-1], V)
    need(len(isl) == n and isl[-1] == end and (prof is None or V == prof), "I k=%d" % k)
i9 = island_from((0, 0), 9)
if i9[0] != (1, 0): i9 = i9[::-1]
vp9 = sorted((2 - t, t + x - 2) for t, x in i9 if t >= 1 and t + x >= 2)
say("   k=9 pairs", vp9, "landings", Jt(i9[0], 9)[1], Jt(i9[-1], 9)[1])
need(set(vp9) == {(-8,9),(-8,53),(-394,439),(-394,2132),(-15245,16983)} and (Jt(i9[0], 9)[1], Jt(i9[-1], 9)[1]) == (F(11,2), F(133749,2)), "I k9")
i9b = island_from((12297247, 53935738), 9)
say("   k=9 second island", len(i9b), min(i9b, key=lambda p: p[0]+p[1]), "q", q(12297247, 53935738, 9))
need(len(i9b) == 8 and min(i9b, key=lambda p: p[0]+p[1]) == (12297247, 53935738) and (2-12297247, 12297247+53935738-2) == (-12297245, 66232983), "I k9 second")
# is that the second island by height at k=9 in the listing?
rec9 = [json.loads(l) for l in open(path) if json.loads(l)["k"] == 9][0]
lows = sorted(min(int(a)+int(b) for a, b in isl) for isl in rec9["islands"])
say("   k=9 listing: lowest heights of the first three islands", lows[:3], "12297247+53935738 =", 12297247+53935738)
say("J. ranges: odd 5..399:", len(range(5, 400, 2)), " odd 3..2101:", len(range(3, 2102, 2)), " odd 5..2101:", len(range(5, 2102, 2)))
need((len(range(5, 400, 2)), len(range(3, 2102, 2)), len(range(5, 2102, 2))) == (198, 1050, 1049), "J")
say("FAILS:", FAILS if FAILS else "none", " total %.1f s" % (time.time() - T0))
