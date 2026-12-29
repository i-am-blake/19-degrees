"""Shared by the rank tests (heat19.py, rain19.py, beach19.py).
A bite's month is ranked against L other years at the same place and time of year. It counts as "in the top" when its
rank is at or above a cut (0.75 or 0.9). With no link at all the rank is equally likely to be any of the L + 1 places,
so the share of months in the top is (places at or above the cut) / (L + 1). That is exactly a quarter or a tenth only
for some L: with 20 other years, the "top tenth" is three places of 21, about 14%.
share() gives the exact figure for one bite; tail() the chance of at least k bites in the top when every bite has its
own share (an exact one-sided test); two() the same on both sides."""
def share(L, cut): return sum(k / L >= cut for k in range(L + 1)) / (L + 1)
def dist(ps):
    d = [1.0]
    for p in ps:
        n = [0.0] * (len(d) + 1)
        for i, v in enumerate(d): n[i] += v * (1 - p); n[i + 1] += v * p
        d = n
    return d
def tail(ps, k): return min(1.0, sum(dist(ps)[k:]))
def two(ps, k):
    d = dist(ps); e = sum(ps); return min(1.0, sum(v for i, v in enumerate(d) if abs(i - e) >= abs(k - e) - 1e-9))
def summary(pairs, keys=(("q", 0.75), ("t", 0.9)), places=3):
    """pairs: (rank, L) for each bite. Returns counts, the share chance gives, the ratio and the one-sided p for each cut."""
    n = len(pairs); out = {"n": n}
    for key, cut in keys:
        k = sum(p >= cut for p, _ in pairs); ps = [share(L, cut) for _, L in pairs]; e = sum(ps)
        out.update({key: k, key + "_pct": round(100 * k / n), key + "_exp": round(e, 1), key + "_exp_pct": round(100 * e / n),
                    key + "_ratio": round(k / e, 2), key + "_p": round(tail(ps, k), places)})
    return out
