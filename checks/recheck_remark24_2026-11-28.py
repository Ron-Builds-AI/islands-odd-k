# Recheck of Remark 2.4 of NOTE_islands_odd_k_2026-11-27.tex.
# Checker's own code, written from the note's definitions. It shares no code
# with note_numbers_2026-11-27.py or with checker_recompute_2026-11-27.py.
# Exact Python integers only. One process, below normal priority, card hidden.
#
# usage: python recheck_remark24_2026-11-28.py KMIN KMAX BITCAP SECONDS
#   for each odd k in [KMIN, KMAX]: the unit of norm 1, its order modulo 2D,
#   eta, and for m = 1 and 2 (when eta^m stays under BITCAP bits) the zero of
#   the construction and its island.
import os, sys, time, ctypes
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
try:
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    k32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    k32.SetPriorityClass(k32.GetCurrentProcess(), 0x4000)  # BELOW_NORMAL
except Exception:
    try:
        os.nice(19)
    except Exception:
        pass
from math import isqrt

KMIN, KMAX, BITCAP, BUDGET = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
T0 = time.time()


def v2(n):
    return (n & -n).bit_length() - 1


def unit_norm1(D):
    """Least u + v sqrt(D) > 1 with u^2 - D v^2 = 1, by the continued fraction
    of sqrt(D): the first convergent of norm +1 or -1; a -1 is squared."""
    a0 = isqrt(D)
    assert a0 * a0 != D
    m, d, a = 0, 1, a0
    h0, h1 = 1, a0
    g0, g1 = 0, 1
    while True:
        n = h1 * h1 - D * g1 * g1
        if n == 1:
            return h1, g1, +1
        if n == -1:
            return h1 * h1 + D * g1 * g1, 2 * h1 * g1, -1
        m = d * a - m
        d = (D - m * m) // d
        a = (a0 + m) // d
        h0, h1 = h1, a * h1 + h0
        g0, g1 = g1, a * g1 + g0


def brute_unit(D, vmax):
    """Least v >= 1 with D v^2 + 1 a square, by trial; None past vmax."""
    for v in range(1, vmax + 1):
        w = D * v * v + 1
        u = isqrt(w)
        if u * u == w:
            return u, v
    return None


def mul(p, q, D):
    return p[0] * q[0] + D * p[1] * q[1], p[0] * q[1] + p[1] * q[0]


def power(p, e, D):
    r = (1, 0)
    while e:
        if e & 1:
            r = mul(r, p, D)
        e >>= 1
        if e:
            p = mul(p, p, D)
    return r


def q(k, t, x):
    return t * (t - 1) - k * t * x + 2 * x * (x - 1)


def island(k, P, cap=4000):
    """The connected piece of G_k through P, from the definition: members are
    whole zeros with t, x >= 0; edges are J_x, and J_t when it is whole."""
    assert q(k, *P) == 0 and P[0] >= 0 and P[1] >= 0
    seen = {P}
    todo = [P]
    while todo:
        t, x = todo.pop()
        nb = [(k * x + 1 - t, x)]
        if t % 2 == 0:
            nb.append((t, k * t // 2 + 1 - x))
        for R in nb:
            if R == (t, x):
                raise AssertionError("fixed point")
            if R[0] < 0 or R[1] < 0:
                raise AssertionError("jump left t, x >= 0")
            assert q(k, *R) == 0
            if R not in seen:
                seen.add(R)
                todo.append(R)
                if len(seen) > cap:
                    raise AssertionError("island past cap")
    return seen


def digits(n):
    # decimal digits without a string conversion of a huge number
    if n == 0:
        return 1
    n = abs(n)
    b = n.bit_length()
    est = int(b * 0.30102999566398120) + 1
    # exact correction near a power of ten is skipped above 4000 digits
    if est < 4000:
        return len(str(n))
    return est  # may be 1 too high; marked "about" in the output


fails = 0
done = 0
m2_done = 0
reached = None
print("k s D sign_of_cf_unit bits_eps r bits_eta | m: digits_x whole in_Zk island_len=2s+4 outside_earlier", flush=True)
for k in range(KMIN | 1, KMAX + 1, 2):
    if time.time() - T0 > BUDGET:
        print("STOPPED on the time budget before k =", k)
        break
    D = k * k - 8
    N = 8 * (k + 3)
    s = v2(k + 3)
    u, v, sign = unit_norm1(D)
    ok = (u * u - D * v * v == 1 and u > 1 and v > 0)
    # brute check that this is the least solution, where the trial stays light
    b = brute_unit(D, min(v, 200000))
    if v <= 200000:
        ok = ok and b == (u, v)
    else:
        ok = ok and b is None
    # order modulo 2D, by stepping
    M = 2 * D
    um, vm = u % M, v % M
    cu, cv, r = um, vm, 1
    while not (cu == 1 and cv == 0):
        cu, cv = (cu * um + D * cv * vm) % M, (cu * vm + cv * um) % M
        r += 1
        if r > 8 * M * M:
            raise AssertionError("no order")
    bits_eps = u.bit_length()
    est = r * bits_eps
    line = [k, s, D, sign, bits_eps, r]
    if est > BITCAP:
        print(*line, "about", est, "| SKIPPED: eta past the bit cap", flush=True)
        continue
    eta = power((u, v), r, D)
    ok = ok and eta[0] * eta[0] - D * eta[1] * eta[1] == 1
    ok = ok and eta[0] % M == 1 and eta[1] % M == 0
    line.append(eta[0].bit_length())
    X0, Y0 = k + 4, -1
    ok = ok and X0 * X0 - D * Y0 * Y0 == N and q(k, 0, 0) == 0
    isl0 = island(k, (0, 0))
    ok = ok and len(isl0) == 2 * s + 4
    earlier = set(isl0)
    cur = (X0, Y0)
    out = []
    for m in (1, 2):
        if m * est > BITCAP:
            out.append("m=%d SKIPPED (bit cap)" % m)
            break
        cur = mul(cur, eta, D)
        X, Y = cur
        c1 = X * X - D * Y * Y == N
        c2 = (X - X0) % M == 0 and (Y - Y0) % M == 0
        c3 = (X - k - 4) % D == 0
        x = (X - k - 4) // D
        c4 = (Y + k * x + 1) % 2 == 0 and x % 2 == 0
        t = (Y + k * x + 1) // 2
        c5 = q(k, t, x) == 0
        c6 = x > 0 and t >= 0 and (k * x + 1 - t) >= 0
        whole = c1 and c2 and c3 and c4 and c5
        c7 = (t, x) not in earlier
        isl = island(k, (t, x))
        c8 = len(isl) == 2 * s + 4
        c9 = not (isl & earlier)
        odd_t = sum(1 for P in isl if P[0] % 2 == 1)
        c10 = odd_t == 2
        good = whole and c6 and c7 and c8 and c9 and c10
        ok = ok and good
        dx = digits(x)
        out.append("m=%d %s%d %s %s %d=%d %s" % (m, "about " if dx >= 4000 else "", dx, whole, c6, len(isl), 2 * s + 4, c7 and c9))
        earlier |= isl
        if m == 2 and good:
            m2_done += 1
    if not ok:
        fails += 1
    done += 1
    reached = k
    print(*line, "|", " ; ".join(out), "| OK" if ok else "| FAIL", flush=True)

print("SUMMARY: odd k done", done, "; last k done", reached, "; with m=2 also", m2_done, "; FAILS", fails,
      "; seconds %.1f" % (time.time() - T0))
