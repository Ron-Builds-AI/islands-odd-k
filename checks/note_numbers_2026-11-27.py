# note_numbers_2026-11-27.py
# Recomputes every computed number in NOTE_islands_odd_k_2026-11-27.tex.
# Exact Python integers and fractions only. One process. At its start it lowers its own priority to below normal and
# puts itself in a Windows job object capped at 1 GiB of committed memory; at its end it reports its peak working set.
# Run it with CUDA_VISIBLE_DEVICES=-1; nothing here touches a graphics card.
# Reads, as data only: the 11-27 recount listing (recount_islands.jsonl, recount_summary.tsv) in
# data/ beside this script. Writes only note_numbers_output_2026-11-27.txt beside this script.
# The large-k set of section N5 is generated exactly as in the 11-27 proof check's script (seed 20261127), so that the
# same k are walked; every walk and every check below is this script's own.
# History: written in two passes on 2026-11-27. The second pass kept N1 to N4 and N6 to N11, made N5 light (the conic is
# checked exactly at both ends of each island instead of at every member, since both jumps keep q exactly; that one change
# took N5 from about 245 s to a few seconds) and added the Luca and Szalay coordinates at k = 3 (N7) and the vanishing
# pairs at k = 5 (N10).

import sys, os, json, time, random, ctypes
from fractions import Fraction as F
from math import isqrt, comb, factorial

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "note_numbers_output_2026-11-27.txt")
LISTING = os.path.join(HERE, "data", "recount_islands.jsonl")
SUMMARY = os.path.join(HERE, "data", "recount_summary.tsv")

LINES = []
T0 = time.time()
FAILS = []


def log(s=""):
    print(s, flush=True)
    LINES.append(s)


def el():
    return "%.1f s" % (time.time() - T0)


def need(cond, what):
    if not cond:
        FAILS.append(what)
    return cond


# ---------------------------------------------------------------- process controls
def process_controls():
    notes = []
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        k32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        k32.SetPriorityClass.restype = ctypes.c_int
        hp = k32.GetCurrentProcess()
        ok = k32.SetPriorityClass(hp, 0x00004000)  # BELOW_NORMAL_PRIORITY_CLASS
        notes.append("priority set to below normal: %s" % bool(ok))

        class IOC(ctypes.Structure):
            _fields_ = [(n, ctypes.c_ulonglong) for n in ("r", "w", "o", "rt", "wt", "ot")]

        class BASIC(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                        ("LimitFlags", ctypes.c_ulong), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", ctypes.c_ulong),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", ctypes.c_ulong),
                        ("SchedulingClass", ctypes.c_ulong)]

        class EXT(ctypes.Structure):
            _fields_ = [("Basic", BASIC), ("Io", IOC), ("ProcessMemoryLimit", ctypes.c_size_t),
                        ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                        ("PeakJobMemoryUsed", ctypes.c_size_t)]

        k32.CreateJobObjectW.restype = ctypes.c_void_p
        k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        k32.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
        k32.SetInformationJobObject.restype = ctypes.c_int
        k32.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        k32.AssignProcessToJobObject.restype = ctypes.c_int
        job = k32.CreateJobObjectW(None, None)
        info = EXT()
        info.Basic.LimitFlags = 0x00000100  # JOB_OBJECT_LIMIT_PROCESS_MEMORY
        info.ProcessMemoryLimit = 1 << 30
        ok1 = k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
        ok2 = k32.AssignProcessToJobObject(job, hp) if ok1 else 0
        notes.append("1 GiB committed-memory cap (job object) set: %s" % bool(ok1 and ok2))
        globals()["_JOB_HANDLE"] = job
    except Exception as e:  # report and go on; the work below is small
        notes.append("process controls not set: %r" % (e,))
    return notes


def peak_mib():
    try:
        class PMC(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
        k32 = ctypes.WinDLL("kernel32")
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        psapi = ctypes.WinDLL("psapi")
        psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(PMC), ctypes.c_ulong]
        pmc = PMC()
        pmc.cb = ctypes.sizeof(PMC)
        psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
        return pmc.PeakWorkingSetSize / 2 ** 20, pmc.PeakPagefileUsage / 2 ** 20
    except Exception:
        return None, None


# ---------------------------------------------------------------- the objects, from the working page's section 2.2
def v2i(n):
    n = abs(n)
    c = 0
    while n % 2 == 0:
        n //= 2
        c += 1
    return c


def v2(z):
    z = F(z)
    if z == 0:
        return None
    return v2i(z.numerator) - v2i(z.denominator)


def q(t, x, k):
    return t * (t - 1) - k * t * x + 2 * x * (x - 1)


def Jx(P, k):
    return (k * P[1] + 1 - P[0], P[1])


def Jt(P, k):  # on any rational point
    return (P[0], F(k, 2) * P[0] + 1 - P[1])


def Jt_whole(P, k):  # on a whole point: None when the landing is not whole
    if (k * P[0]) % 2:
        return None
    return (P[0], (k * P[0]) // 2 + 1 - P[1])


def island(k, P, cap=20000):
    """The connected piece of G_k through the whole point P, in walk order, by whole jumps both ways."""
    flags = []
    sides = []
    for first in (0, 1):  # 0: J_x leaves P, 1: J_t leaves P
        path = []
        cur = P
        kind = first
        while True:
            nxt = Jx(cur, k) if kind == 0 else Jt_whole(cur, k)
            if nxt is None:
                break
            if nxt == cur:
                flags.append(("fixed", cur, "J_x" if kind == 0 else "J_t"))
                break
            path.append(nxt)
            cur = nxt
            kind ^= 1
            if len(path) > cap:
                flags.append(("cap",))
                break
        sides.append(path)
    return sides[0][::-1] + [P] + sides[1], flags


def island_ok(k, isl, flags):
    s = v2i(k + 3)
    return (not flags and len(isl) == 2 * s + 4 and len(set(isl)) == len(isl)
            and all(p[0] >= 0 and p[1] >= 0 and q(p[0], p[1], k) == 0 for p in isl)
            and isl[0][0] % 2 == 1 and isl[-1][0] % 2 == 1 and all(p[0] % 2 == 0 for p in isl[1:-1]))


def consts(k):
    T = F(k * k - 4, 2)
    c = F(2 * (k + 2), 8 - k * k)
    xc = F(k + 4, 8 - k * k)
    I = F(k * k * (k + 3), 8 - k * k)
    return T, c, xc, I


def walk_frac(k, E, lo, hi):
    """W_0 = E (exact). Returns dicts a, b with W_(2j) = (a_j, b_j), W_(2j+1) = (a_(j+1), b_j), for lo-1 <= j <= hi+1."""
    a = {0: F(E[0])}
    b = {0: F(E[1])}
    for j in range(0, hi + 1):
        a[j + 1] = k * b[j] + 1 - a[j]
        b[j + 1] = F(k, 2) * a[j + 1] + 1 - b[j]
    for j in range(0, lo - 1, -1):
        b[j - 1] = F(k, 2) * a[j] + 1 - b[j]
        a[j - 1] = k * b[j - 1] + 1 - a[j]
    return a, b


def lucas_U(P, Q, n):
    U = [0, 1]
    for i in range(1, n):
        U.append(P * U[i] - Q * U[i - 1])
    return U


def tent_ok(j, s, val):
    if s % 2 == 0 and j == s // 2 + 1:
        return val is None or val >= s // 2 + 2
    return val == min(j, s + 2 - j)


def run():
    for note in process_controls():
        log("process: " + note)
    log("python %s; started %s" % (sys.version.split()[0], time.strftime("%Y-%m-%d %H:%M:%S")))
    log("")

    # ------------------------------------------------------------ N1
    log("N1. The equation, the conic, and Luca and Szalay's form by upper negation")

    def gbin(z, j):  # the generalized binomial of the page: z(z-1)...(z-j+1)/j!, zero for j < 0
        if j < 0:
            return 0
        num = 1
        for i in range(j):
            num *= (z - i)
        return F(num, factorial(j))

    def Qdef(n, s, k):
        c = (1, k, 2)
        return sum(c[m] * gbin(s + n - m - 1, n - m) for m in range(0, min(2, n) + 1))

    def Crow(l, j):
        return comb(l, j) if 0 <= j <= l else 0

    pairs = bad_neg = bad_q = nz = 0
    for k in range(3, 26, 2):
        for p in range(-30, 2):
            for l in range(0, 101):
                x = p + l
                if x < 0:
                    continue
                t = 2 - p
                Qv = Qdef(x, -l, k)
                rhs = (-1) ** x * (Crow(l, -p) - k * Crow(l, 1 - p) + 2 * Crow(l, 2 - p))
                pairs += 1
                if Qv != rhs:
                    bad_neg += 1
                if (Qv == 0) != (q(t, x, k) == 0):
                    bad_q += 1
                if Qv == 0:
                    nz += 1
    need(bad_neg == 0 and bad_q == 0, "N1 window")
    log("  window: odd k 3 to 25 (12 k), p from -30 to 1, l from 0 to 100, n = p + l >= 0: %d pairs" % pairs)
    log("  Q_(p+l)(-l) from the definition equals (-1)^x [C(l,-p) - k C(l,1-p) + 2 C(l,2-p)]: mismatches %d" % bad_neg)
    log("  Q_(p+l)(-l) = 0 exactly when q(t, x) = 0 (t = 2 - p, x = l + p): disagreements %d; vanishing pairs found %d"
        % (bad_q, nz))
    # the example at k = 5
    k = 5
    t, x = 6, 15
    p, l = 2 - t, x - (2 - t)
    n, K = l, -p
    c4, c5, c6 = comb(n, K), comb(n, K + 1), comb(n, K + 2)
    need(q(t, x, k) == 0 and c4 - 5 * c5 + 2 * c6 == 0 and (K + 2, n - K) == (t, x), "N1 example")
    log("  example k = 5: (t, x) = (6, 15) is (p, l) = (%d, %d) and (n, K) = (%d, %d); C(19,4) = %d, C(19,5) = %d, "
        "C(19,6) = %d; %d - 5*%d + 2*%d = %d; q(6,15) = %d"
        % (p, l, n, K, c4, c5, c6, c4, c5, c6, c4 - 5 * c5 + 2 * c6, q(6, 15, 5)))
    # Luca and Szalay's range 1 <= K < K + 2 <= n - 1 in (t, x)
    mism = 0
    for t in range(1, 80):
        for x in range(0, 80):
            K = t - 2
            n = t + x - 2
            if (1 <= K and K + 2 <= n - 1) != (t >= 3 and x >= 3):
                mism += 1
    need(mism == 0, "N1 range")
    log("  their range 1 <= K < K+2 <= n-1 is t >= 3 and x >= 3 (t 1 to 79, x 0 to 79): mismatches %d" % mism)
    # points of Z_k with t in {0, 1}
    extra = set()
    for k in range(3, 102, 2):
        for t in (0, 1):
            for x in range(0, 1001):
                if q(t, x, k) == 0:
                    extra.add((t, x))
    need(extra == {(0, 0), (0, 1), (1, 0)}, "N1 small zeros")
    log("  zeros with t in {0, 1}, odd k 3 to 101, x up to 1000: %s" % sorted(extra))
    log("  " + el())
    log("")

    # ------------------------------------------------------------ N2
    log("N2. The conic, its centre, the map M, the Pell form, and the constants")
    # Pell form, a polynomial identity: degree <= 4 in k, <= 2 in t and in x; grid 6 x 4 x 4
    badp = 0
    npts = 0
    for k in range(0, 6):
        D = k * k - 8
        N = 8 * (k + 3)
        for t in range(0, 4):
            for x in range(0, 4):
                X = D * x + k + 4
                Y = 2 * t - k * x - 1
                npts += 1
                if X * X - D * Y * Y - N != -4 * D * q(t, x, k):
                    badp += 1
    need(badp == 0, "N2 Pell identity")
    log("  X^2 - D Y^2 - N = -4 D q(t, x), with D = k^2 - 8, N = 8(k + 3), X = D x + k + 4, Y = 2t - k x - 1: "
        "%d grid points (k 0..5, t 0..3, x 0..3; degrees 4, 2, 2), failures %d" % (npts, badp))

    # determinant of the conic: degree <= 2 in k; 16 points
    def det3(m):
        return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))

    badd = 0
    for k in range(-5, 11):
        h = F(1, 2)
        m = [[F(1), -k * h, -h], [-k * h, F(2), F(-1)], [-h, F(-1), F(0)]]
        if det3(m) != F(-(k + 3), 2):
            badd += 1
    need(badd == 0, "N2 determinant")
    log("  the conic's 3x3 determinant is -(k + 3)/2 (16 values of k, degree <= 2): failures %d; at k = 3 it is %s"
        % (badd, F(-6, 2)))
    # A t(t-1) + B t x + C x(x-1) with B = A + C factors as (A t + C x)(t + x - 1); determinant A C (B - A - C)/4
    badf = 0
    for A in range(-3, 4):
        for C in range(-3, 4):
            B = A + C
            for t in range(-3, 4):
                for x in range(-3, 4):
                    if A * t * (t - 1) + B * t * x + C * x * (x - 1) != (A * t + C * x) * (t + x - 1):
                        badf += 1
    need(badf == 0, "N2 split case")
    log("  with B = A + C the form factors as (A t + C x)(t + x - 1): failures %d" % badf)
    # centre, M, determinant, trace, at every odd k 3 to 2101
    badm = 0
    nk = 0
    for k in range(3, 2102, 2):
        nk += 1
        T, c, xc, I = consts(k)
        ok = (2 * c - 1 - k * xc == 0) and (-k * c + 4 * xc - 2 == 0)

        def Mmap(P):
            return Jx(Jt(P, k), k)

        ok = ok and Mmap((c, xc)) == (c, xc)
        e1 = Mmap((c + 1, xc))
        e2 = Mmap((c, xc + 1))
        L = ((e1[0] - c, e2[0] - c), (e1[1] - xc, e2[1] - xc))
        det = L[0][0] * L[1][1] - L[0][1] * L[1][0]
        tr = L[0][0] + L[1][1]
        ok = ok and L == ((F(k * k, 2) - 1, F(-k)), (F(k, 2), F(-1))) and det == 1 and tr == T and tr.denominator == 2
        P0 = (F(3, 7), F(5, 11))
        ok = ok and Jt(Jx(Mmap(P0), k), k) == P0
        ok = ok and Mmap((F(0), F(0))) == (F(k + 1), F(1))
        if not ok:
            badm += 1
    need(badm == 0, "N2 M")
    log("  centre (2(k+2)/(8-k^2), (k+4)/(8-k^2)) is where both partial derivatives vanish; M = J_x after J_t fixes it,")
    log("  has linear part [[k^2/2 - 1, -k], [k/2, -1]], determinant 1, trace k^2/2 - 2 with denominator 2, and"
        " J_t after J_x undoes it: odd k 3 to 2101, %d k, failures %d" % (nk, badm))
    # eigenvalues at k = 3
    T3 = F(5, 2)
    ev = [lam for lam in (F(2), F(1, 2)) if lam * lam - T3 * lam + 1 == 0]
    need(ev == [F(2), F(1, 2)], "N2 k=3 eigenvalues")
    log("  at k = 3 the eigenvalues of M are %s and %s (rational: D = 1)" % (ev[0], ev[1]))
    # D a square only at k = 3
    sq = [k for k in range(3, 1000002, 2) if isqrt(k * k - 8) ** 2 == k * k - 8]
    need(sq == [3], "N2 D square")
    log("  odd k from 3 to 1000001 with k^2 - 8 a square: %s" % sq)
    # the constants
    badc = 0
    nk = 0
    for k in range(3, 300002, 2):
        nk += 1
        T, c, xc, I = consts(k)
        D = k * k - 8
        N = 8 * (k + 3)
        if not (v2(c) == 1 and v2(I) == v2i(k + 3) and (2 - T) * c == k + 2 and I == -F(k * k * N, 8 * D)):
            badc += 1
    need(badc == 0, "N2 constants")
    log("  v2(c) = 1, (2 - T) c = k + 2, I = k^2 (k+3)/(8 - k^2) = -k^2 N/(8 D), v2(I) = v2(k+3): odd k 3 to 300001, "
        "%d k, failures %d" % (nk, badc))
    for k in (3, 5, 9, 13):
        T, c, xc, I = consts(k)
        log("  k = %d: D = %d, N = %d, T = %s, c = %s, x_c = %s, I = %s, s = v2(k+3) = %d, v2(I) = %d"
            % (k, k * k - 8, 8 * (k + 3), T, c, xc, I, v2i(k + 3), v2(I)))
    log("  " + el())
    log("")

    # ------------------------------------------------------------ N3
    log("N3. The value of the invariant, both steps as polynomial identities on grids sized to their degrees")
    badA = 0
    nA = 0
    for a0 in range(4):
        for a1 in range(4):
            for T in range(3):
                for c in range(4):
                    y0, y1 = a0 - c, a1 - c
                    S, P = a0 + a1, a0 * a1
                    lhs = y0 * y0 - T * y0 * y1 + y1 * y1
                    rhs = S * S - (2 + T) * P - (2 - T) * c * S + (2 - T) * c * c
                    nA += 1
                    if lhs != rhs:
                        badA += 1
    need(badA == 0, "N3 step A")
    log("  step A: y0^2 - T y0 y1 + y1^2 = S^2 - (2+T)P - (2-T)cS + (2-T)c^2 with y_i = a_i - c, S = a0 + a1, P = a0 a1:")
    log("    %d points (a0, a1, c in 0..3, T in 0..2; degrees at most 2, 2, 2, 1), failures %d" % (nA, badA))
    badB = 0
    nB = 0
    for k in range(-7, 9):
        for b in range(-5, 6):
            T, c, xc, I = consts(k)
            S = 1 + k * b
            P = 2 * b * (b - 1)
            Fv = (8 - k * k) * (S * S - (2 + T) * P - (2 - T) * c * S + (2 - T) * c * c - (-(k + 1) + (k + 2) * c))
            nB += 1
            if Fv != 0:
                badB += 1
    need(badB == 0, "N3 step B")
    badC = 0
    for k in range(-7, 9):
        T, c, xc, I = consts(k)
        if (8 - k * k) * ((-(k + 1) + (k + 2) * c) - I) != 0:
            badC += 1
    need(badC == 0, "N3 step C")
    log("  step B: with S = 1 + k b, P = 2b(b-1), T = (k^2-4)/2, c = 2(k+2)/(8-k^2), (8-k^2)[that expression"
        " - (-(k+1) + (k+2)c)] = 0:")
    log("    %d points (k -7..8, b -5..5; degrees at most 4 and 2), failures %d" % (nB, badB))
    log("  step C: -(k+1) + (k+2)c = k^2 (k+3)/(8-k^2), times 8 - k^2 (degree at most 3): 16 values of k, failures %d"
        % badC)
    log("  " + el())
    log("")

    # ------------------------------------------------------------ N4
    log("N4. The island of (0, 0) at every odd k from 3 to 300001 (the proof check's S1 range)")
    miss = 0
    nk = 0
    members = 0
    vp_bad = 0
    for k in range(3, 300002, 2):
        isl, fl = island(k, (0, 0))
        nk += 1
        members += len(isl)
        if not island_ok(k, isl, fl):
            miss += 1
        if not {(0, 0), (0, 1), (1, 0)} <= set(isl):
            vp_bad += 1
    need(miss == 0 and vp_bad == 0, "N4")
    log("  %d k, %d members in all, misses %d (length 2 v2(k+3) + 4, distinct, on the conic, t, x >= 0, t odd at both"
        " ends and even inside, no fixed point); the three small zeros in it at every k: failures %d"
        % (nk, members, miss, vp_bad))
    log("  " + el())
    log("")

    # ------------------------------------------------------------ N5
    log("N5. The island of (0, 0) at the proof check's larger k (its S2 set, regenerated from seed 20261127)")
    rng = random.Random(20261127)
    ks = []
    for e in list(range(1, 200)) + [256, 300, 400]:
        for u in (1, 3, 5, 7, 11, 2 ** 61 - 1):
            kk = 2 ** e * u - 3
            if kk >= 3:
                ks.append(kk)
    nstruct = len(ks)
    rand_ks = []
    for _ in range(1500):
        kk = 2 * rng.randint(1, 10 ** rng.randint(2, 60)) + 1
        rand_ks.append(kk)
    ks += rand_ks
    miss = 0
    longest = 0
    longest_k = None
    members5 = 0

    def island_light_ok(k, isl, flags):
        # length, distinct, no fixed point or cap, t, x >= 0, t odd at both ends and even inside; on the conic checked
        # exactly at both ends (every member comes from (0, 0) by J_x and J_t, which keep q exactly; N2 and N4 check q
        # at every member where the numbers are small)
        s = v2i(k + 3)
        return (not flags and len(isl) == 2 * s + 4 and len(set(isl)) == len(isl)
                and all(p[0] >= 0 and p[1] >= 0 for p in isl)
                and isl[0][0] % 2 == 1 and isl[-1][0] % 2 == 1 and all(p[0] % 2 == 0 for p in isl[1:-1])
                and q(isl[0][0], isl[0][1], k) == 0 and q(isl[-1][0], isl[-1][1], k) == 0)

    for kk in ks:
        isl, fl = island(kk, (0, 0), cap=5000)
        members5 += len(isl)
        if not island_light_ok(kk, isl, fl):
            miss += 1
        if len(isl) > longest:
            longest = len(isl)
            longest_k = kk
    need(miss == 0, "N5")
    log("  members in all %d; checked per island: length 2 v2(k+3) + 4, distinct, no fixed point, t, x >= 0, t odd at"
        " both ends and even inside, both ends on the conic exactly" % members5)
    log("  k = 2^e u - 3 for e in 1..199 and 256, 300, 400, u in {1, 3, 5, 7, 11, 2^61 - 1}, k >= 3: %d k" % nstruct)
    log("  random odd k = 2 r + 1, r from 1 to 10^m, m random in 2..60: %d k, digits %d to %d"
        % (len(rand_ks), min(len(str(v)) for v in rand_ks), max(len(str(v)) for v in rand_ks)))
    log("  in all %d k (%d distinct), largest k has %d digits; longest island %d members (v2(k+3) = %d); misses %d"
        % (len(ks), len(set(ks)), max(len(str(v)) for v in ks), longest, v2i(longest_k + 3), miss))
    log("  " + el())
    log("")

    # ------------------------------------------------------------ N6
    log("N6. The 11-27 recount listing (odd k 3 to 2101, every island with a member at height t + x <= 10^200)")
    nlines = 0
    n_isl = 0
    n_isl_from5 = 0
    one_len_bad = 0
    rewalk_bad = 0
    k5_isl = None
    k3_isl = None
    by_k = {}
    ends = 0
    counts = dict(conic=0, R=0, C=0, tent=0, whole=0, past=0, past_whole=0, lucas=0, cross_exact=0, cross_higher=0,
                  meet=0)
    frac_bad = 0
    sum_from_tsv = 0
    with open(SUMMARY) as fs:
        next(fs)
        for row in fs:
            sum_from_tsv += int(row.split("\t")[4])
    k9_second = None
    k9_zero = None
    with open(LISTING) as fh:
        for line in fh:
            rec = json.loads(line)
            k = rec["k"]
            nlines += 1
            isls = [[(int(a), int(b)) for a, b in isl] for isl in rec["islands"]]
            s = v2i(k + 3)
            by_k[k] = len(isls)
            n_isl += len(isls)
            if k >= 5:
                n_isl_from5 += len(isls)
            if set(len(i) for i in isls) != {2 * s + 4}:
                one_len_bad += 1
            T, c, xc, I = consts(k)
            past_points = {}
            for ii, listed in enumerate(isls):
                mid = listed[len(listed) // 2]
                walked, fl = island(k, mid)
                if not (island_ok(k, walked, fl) and (walked == listed or walked == listed[::-1])):
                    rewalk_bad += 1
                if k == 9 and (12297247, 53935738) in listed:
                    k9_second = listed
                if k == 9 and (0, 0) in listed:
                    k9_zero = listed
                for ee, E in enumerate((listed[0], listed[-1])):
                    ends += 1
                    lo, hi = -10, s + 12
                    a, b = walk_frac(k, E, lo, hi)
                    y = {j: a[j] - c for j in a}
                    ok = True
                    for j in range(lo, hi + 1):
                        ok = ok and q(a[j], b[j], k) == 0 and q(a[j + 1], b[j], k) == 0
                        counts["conic"] += 2
                    for j in range(lo + 1, hi):
                        ok = ok and 2 * y[j + 1] == (k * k - 4) * y[j] - 2 * y[j - 1]
                        counts["R"] += 1
                        ok = ok and y[j] ** 2 - y[j - 1] * y[j + 1] == I and y[j] ** 2 - T * y[j] * y[j + 1] + y[j + 1] ** 2 == I
                        counts["C"] += 1
                    for j in range(lo, hi + 1):
                        vv = v2(y[j])
                        ok = ok and tent_ok(j, s, vv)
                        counts["tent"] += 1
                        if s % 2 == 0 and j == s // 2 + 1:
                            counts["cross_exact" if vv == s // 2 + 2 else "cross_higher"] += 1
                    for j in range(lo, hi + 1):
                        for i, Pt in ((2 * j, (a[j], b[j])), (2 * j + 1, (a[j + 1], b[j]))):
                            whole = Pt[0].denominator == 1 and Pt[1].denominator == 1
                            ok = ok and (whole == (0 <= i <= 2 * s + 3))
                            counts["whole"] += 1
                    # 20 steps past the end: the j-th point past W_0 is W_(-j)
                    for jj in range(1, 21):
                        nn = (jj + 1) // 2
                        Pt = (a[-(nn - 1)], b[-nn]) if jj % 2 == 1 else (a[-nn], b[-nn])
                        ok = ok and v2(Pt[0]) == -(jj // 2) and v2(Pt[1]) == -((jj + 1) // 2) and q(Pt[0], Pt[1], k) == 0
                        counts["past"] += 1
                        if Pt[0].denominator == 1 and Pt[1].denominator == 1:
                            counts["past_whole"] += 1
                        key = Pt
                        if key in past_points:
                            counts["meet"] += 1
                        else:
                            past_points[key] = (ii, ee)
                    # Lucas form, U = U(k^2 - 4, 4), all odd
                    U = lucas_U(k * k - 4, 4, hi + 2)
                    for j in range(1, hi + 1):
                        ok = ok and U[j] % 2 == 1 and 2 ** (j - 1) * y[j] == y[1] * U[j] - 2 * y[0] * U[j - 1]
                        counts["lucas"] += 1
                    if not ok:
                        frac_bad += 1
    need(nlines == 1050 and rewalk_bad == 0 and one_len_bad == 0 and frac_bad == 0 and counts["past_whole"] == 0
         and counts["meet"] == 0, "N6")
    log("  k in the listing: %d (odd k 3 to 2101); islands: %d; at odd k 5 to 2101: %d; at k = 3: %d; at k = 5: %d"
        % (nlines, n_isl, n_isl_from5, by_k[3], by_k[5]))
    log("  islands column of recount_summary.tsv sums to %d" % sum_from_tsv)
    log("  k with more than one length, or a length other than 2 v2(k+3) + 4: %d" % one_len_bad)
    log("  every listed island re-walked from a middle member by this script's jumps: same members, length 2 v2(k+3) + 4,"
        " t odd at both ends and even inside: misses %d" % rewalk_bad)
    log("  from each of the %d ends, exact fractions for j from -10 to s + 12: ends failing any check %d" % (ends, frac_bad))
    log("    on the conic %d, (R) %d, (C) both forms %d, tent profile %d, whole exactly at positions 0..2s+3 %d,"
        " Lucas form with every U_n odd %d"
        % (counts["conic"], counts["R"], counts["C"], counts["tent"], counts["whole"], counts["lucas"]))
    log("    at the middle when s is even: order exactly s/2 + 2 at %d ends, higher at %d (ends with s even: %d)"
        % (counts["cross_exact"], counts["cross_higher"], counts["cross_exact"] + counts["cross_higher"]))
    log("    20 steps past each end: %d steps, whole points %d, the law v2(t) = -floor(j/2), v2(x) = -ceil(j/2) at every"
        " step, points shared by two walks at the same k %d" % (counts["past"], counts["past_whole"], counts["meet"]))
    # the paper's (1, 9, 2) chains
    ok9 = (k9_zero is not None and k9_second is not None and len(k9_zero) == 8 and len(k9_second) == 8
           and (473124396, 53935738) in k9_second and (473124396, 2075124045) in k9_second)
    pl = sorted((2 - t, x + t - 2) for (t, x) in k9_zero if t >= 1 and t + x >= 2)
    paper_pl = sorted([(-8, 9), (-8, 53), (-394, 439), (-394, 2132), (-15245, 16983)])
    ends9 = [Jt(k9_zero[0], 9)[1], Jt(k9_zero[-1], 9)[1]]
    foot = min(k9_second, key=lambda P: P[0] + P[1])
    ok9 = ok9 and pl == paper_pl and sorted(ends9) == [F(11, 2), F(133749, 2)] and foot == (12297247, 53935738)
    ok9 = ok9 and (2 - foot[0], foot[1] + foot[0] - 2) == (-12297245, 66232983) and foot[0] % 2 == 1
    need(ok9, "N6 k=9 chains")
    log("  k = 9: island of (0, 0) has %d members, %d vanishing pairs %s, end landings %s and %s; the island with lowest"
        " member (t, x) = %s, that is (p, l) = %s, has %d members and holds (473124396, 53935738) and"
        " (473124396, 2075124045): %s"
        % (len(k9_zero), len(pl), pl, ends9[0], ends9[1], foot, (2 - foot[0], foot[1] + foot[0] - 2), len(k9_second),
           "pass" if ok9 else "FAIL"))
    log("  " + el())
    log("")

    # ------------------------------------------------------------ N7
    log("N7. k = 3: D = 1, X^2 - Y^2 = 48 has finitely many solutions; Z_3")
    k = 3
    D, N = 1, 48
    sols = set()
    for d in range(1, N + 1):
        if N % d:
            continue
        e = N // d
        for (u, v) in ((d, e), (-d, -e)):
            if (u + v) % 2:
                continue
            sols.add(((u + v) // 2, (v - u) // 2))
    zeros_all = []
    for (X, Y) in sols:
        x = X - (k + 4)
        if (Y + k * x + 1) % 2:
            continue
        t = (Y + k * x + 1) // 2
        assert q(t, x, k) == 0
        zeros_all.append((t, x))
    Z3 = sorted(P for P in zeros_all if P[0] >= 0 and P[1] >= 0)
    isl3, fl3 = island(3, (0, 0))
    ok3 = Z3 == sorted(isl3) and island_ok(3, isl3, fl3)
    need(ok3, "N7")
    log("  integer solutions (X, Y): %d; integer zeros (t, x): %d; with t, x >= 0: %d: %s" % (len(sols), len(zeros_all),
                                                                                          len(Z3), Z3))
    log("  one island, in walk order %s, %d members: %s" % (isl3, len(isl3), "pass" if ok3 else "FAIL"))
    # the same zeros in Luca and Szalay's coordinates (n, K) = (t + x - 2, t - 2), (A, B, C) = (1, -3, 2)
    ls = []
    ls_ok = True
    for (t, x) in Z3:
        if t >= 3 and x >= 2:
            n, K = t + x - 2, t - 2
            val = comb(n, K) - 3 * comb(n, K + 1) + 2 * comb(n, K + 2)
            ls_ok = ls_ok and val == 0 and (K + 2, n - K) == (t, x)
            ls.append(((t, x), (n, K), (comb(n, K), comb(n, K + 1), comb(n, K + 2)), K + 2 <= n - 1))
    ls_ok = ls_ok and len(ls) == 2
    need(ls_ok, "N7 LS coordinates")
    log("  zeros with t >= 3 and x >= 2, as (t, x), (n, K), (C(n,K), C(n,K+1), C(n,K+2)), inside 1 <= K < K+2 <= n-1:")
    for row in ls:
        log("    %s" % (row,))
    log("  C(n,K) - 3 C(n,K+1) + 2 C(n,K+2) = 0 at both: %s; D = B^2 - 4AC = %d" % ("pass" if ls_ok else "FAIL", 9 - 8))
    log("  " + el())
    log("")

    # ------------------------------------------------------------ N8
    log("N8. Outside the statement: the other branch at k = 5, and k = 1")
    k = 5
    fixed = Jx((-2, -1), k) == (-2, -1) and q(-2, -1, k) == 0
    pc, flc = island(k, (-2, -1))
    pc_ok = (len(pc) == 5 and all(P[0] <= -1 and P[1] <= -1 and q(P[0], P[1], k) == 0 for P in pc)
             and len(set(pc)) == 5)
    k1 = Jt((2, 1), 1) == (2, 1) and q(2, 1, 1) == 0
    need(fixed and pc_ok and k1, "N8")
    log("  k = 5: J_x fixes (-2, -1): %s; the piece through it on the branch t, x <= -1: %s, %d members = s + 2 = %d: %s"
        % (fixed, pc, len(pc), v2i(8) + 2, "pass" if pc_ok else "FAIL"))
    log("  k = 1: q(2, 1) = 0 and J_t fixes (2, 1): %s; D = %d < 0 (an ellipse)" % (k1, 1 - 8))
    log("  " + el())
    log("")

    # ------------------------------------------------------------ N9
    log("N9. Infinitely many islands at odd k >= 5 (Remark 2.4): the unit's power that fixes the congruences mod 2D")

    def fundamental_unit(D):
        a0 = isqrt(D)
        m, d, a = 0, 1, a0
        h1, h = 1, a0
        q1, qq = 0, 1
        while h * h - D * qq * qq != 1:
            m = d * a - m
            d = (D - m * m) // d
            a = (a0 + m) // d
            h1, h = h, a * h + h1
            q1, qq = qq, a * qq + q1
        return h, qq

    def factor(n):
        f = {}
        p = 2
        while p * p <= n:
            while n % p == 0:
                f[p] = f.get(p, 0) + 1
                n //= p
            p += 1
        if n > 1:
            f[n] = f.get(n, 0) + 1
        return f

    def mul(u, v, D, mod=None):
        r = (u[0] * v[0] + D * u[1] * v[1], u[0] * v[1] + u[1] * v[0])
        return (r[0] % mod, r[1] % mod) if mod else r

    def power(u, n, D, mod=None):
        r = (1, 0)
        bb = (u[0] % mod, u[1] % mod) if mod else u
        while n:
            if n & 1:
                r = mul(r, bb, D, mod)
            bb = mul(bb, bb, D, mod)
            n >>= 1
        return r

    done_k = []
    skipped = []
    for k in range(5, 32, 2):
        D = k * k - 8
        N = 8 * (k + 3)
        eps = fundamental_unit(D)
        mod = 2 * D
        fD = factor(D)
        G = 2
        for p_, e_ in fD.items():
            G *= p_ ** (2 * e_ - 1) * (p_ - 1)
        r = G
        for p_ in factor(G):
            while r % p_ == 0 and power(eps, r // p_, D, mod) == (1, 0):
                r //= p_
        if power(eps, r, D, mod) != (1, 0):
            FAILS.append("N9 order k=%d" % k)
            continue
        digits = r * len(str(eps[0]))
        if digits > 250000:
            skipped.append((k, r, len(str(eps[0]))))
            continue
        A, B = power(eps, r, D)
        X = (k + 4) * A - D * B
        Y = (k + 4) * B - A
        good = (X * X - D * Y * Y == N and (X - k - 4) % D == 0)
        x = (X - k - 4) // D
        good = good and (Y + k * x + 1) % 2 == 0
        t = (Y + k * x + 1) // 2
        isl0, _ = island(k, (0, 0))
        good = good and q(t, x, k) == 0 and t >= 0 and x >= 0 and (t, x) not in isl0 and x % 2 == 0
        isl1, fl1 = island(k, (t, x))
        good = good and island_ok(k, isl1, fl1) and not (set(isl1) & set(isl0))
        need(good, "N9 k=%d" % k)
        done_k.append((k, r, len(str(x))))
    log("  odd k 5 to 31: fundamental unit by the continued fraction of sqrt(D); r = the order of the unit modulo 2D;")
    log("  (k + 4 - sqrt D) times the unit to the power r gives a whole zero (t, x) in Z_k, outside the island of (0, 0),"
        " whose own island has 2 v2(k+3) + 4 members:")
    log("    done (k, r, digits of x): %s" % done_k)
    log("    not computed (the unit to the power r would pass 250000 digits) (k, r, digits of the unit): %s" % skipped)
    log("  " + el())
    log("")

    # ------------------------------------------------------------ N10
    log("N10. Worked examples")
    k = 5
    isl5, _ = island(5, (0, 0))
    log("  k = 5, island of (0, 0) from end to end: %s (%d members)" % (isl5, len(isl5)))
    land = sorted([Jt(isl5[0], 5)[1], Jt(isl5[-1], 5)[1]])
    log("  landings of J_t past the two ends: x = %s and x = %s" % (land[0], land[1]))
    T, c, xc, I = consts(5)
    a, b = walk_frac(5, (1, 0), -2, 7)
    row_a = [str(a[j]) for j in range(-2, 8)]
    row_v = [v2(a[j] - c) for j in range(-2, 8)]
    row_m = [min(j, 3 + 2 - j) for j in range(-2, 8)]
    ok5 = row_v == row_m and len(isl5) == 10 and land == [F(7, 2), F(34967, 2)]
    need(ok5, "N10 k=5")
    log("  from W_0 = (1, 0): j = -2..7; a_j = %s" % row_a)
    log("    v2(y_j) = %s; min(j, s + 2 - j) = %s (s = 3)" % (row_v, row_m))
    for k in (3, 7, 9, 13, 29):
        isl, _ = island(k, (0, 0))
        # walk from the end (1, 0) for the profile
        s = v2i(k + 3)
        T, c, xc, I = consts(k)
        a, b = walk_frac(k, (1, 0), 0, s + 3)
        prof = [v2(a[j] - c) for j in range(0, s + 3)]
        other_end = isl[-1] if isl[0] == (1, 0) else isl[0]
        log("  k = %d: s = %d, island of (0, 0) has %d members, the end away from (1, 0) is %s; v2(y_j), j = 0..s+2: %s"
            % (k, s, len(isl), other_end, prof))
    vp5 = [(2 - P[0], P[1] + P[0] - 2) for P in isl5 if P[0] >= 1 and P[0] + P[1] >= 2]
    log("  vanishing pairs in the island of (0, 0) at k = 5: %d (= 2s + 1), as (p, l): %s" % (len(vp5), vp5))
    T5, c5, xc5, I5 = consts(5)
    log("  k = 5: c = %s, T = %s, I = %s, v2(I) = %d" % (c5, T5, I5, v2(I5)))
    log("  " + el())
    log("")

    # ------------------------------------------------------------ N11
    log("N11. Ranges named in the note")
    log("  odd k from 5 to 399: %d; odd k from 3 to 2101: %d; odd k from 5 to 2101: %d; odd k from 3 to 300001: %d"
        % (len(range(5, 400, 2)), len(range(3, 2102, 2)), len(range(5, 2102, 2)), len(range(3, 300002, 2))))
    log("  2 v2(k+3) + 4 at k = 3, 5, 7, 9, 13, 29, 61, 125, 253: %s"
        % [2 * v2i(k + 3) + 4 for k in (3, 5, 7, 9, 13, 29, 61, 125, 253)])
    log("")


def main():
    try:
        sys.set_int_max_str_digits(0)
        run()
    except Exception as e:
        FAILS.append("exception: %r" % (e,))
        log("EXCEPTION: %r" % (e,))
    finally:
        pk, pp = peak_mib()
        if pk is not None:
            log("peak working set %.1f MiB; peak committed %.1f MiB" % (pk, pp))
        log("FAILURES: %s" % (FAILS if FAILS else "none"))
        log("%s, %s" % ("ALL PASS" if not FAILS else "NOT ALL PASS", el()))
        with open(OUT, "w", encoding="ascii", errors="replace") as fo:
            fo.write("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()
