import sys
from bisect import bisect_right


def stupid():
    MOD = 998244353
    TOP = 10 ** 18
    data = sys.stdin.buffer.read().split()
    s = data[0].decode()
    q = int(data[1])
    n = len(s)
    edge = 2 * n + 1
    queries = []
    endpoints_set = set()
    pos = 2
    for _ in range(q):
        l = int(data[pos])
        r = int(data[pos + 1])
        pos += 2
        queries.append((l, r))
        endpoints_set.add(l - 1)
        endpoints_set.add(r)
    endpoints = sorted(endpoints_set)
    endpoint_id = {v: i for i, v in enumerate(endpoints)}
    del endpoints_set
    funcs = {}
    for i in range(n):
        m = 0
        c = 0
        t = 0
        for k in range(n + 1):
            if k > 0:
                ch = s[(i + k - 1) % n]
                if ch == 'A':
                    c -= 1
                else:
                    m += 1
                    c = 2 * c + (ch == 'C')
                if m == 60:
                    break
            t = max(t, ((1 << m) - c) >> m)
            key = (m, c)
            old = funcs.get(key)
            if old is None:
                funcs[key] = t
            elif t < old:
                funcs[key] = t
    by_x = [[] for _ in range(edge)]
    groups = [[] for _ in range(60)]
    for (m, c), t in funcs.items():
        hi = min(edge - 1, (TOP - c) >> m)
        for x in range(t, hi + 1):
            by_x[x].append((x << m) + c)
        d = (edge << m) + c
        if d <= TOP:
            groups[m].append((d >> m, d & ((1 << m) - 1)))
    ys = []
    for v in by_x:
        v.sort()

        last = None
        for value in v:
            if value != last:
                ys.append(value)
                last = value
    ys.sort()
    del by_x
    del funcs
    values = [bisect_right(ys, r) for r in endpoints]
    for m in range(60):
        pts = sorted((a, b) for a, b in groups[m] if a <= edge)
        if not pts:
            continue
        coords = sorted(set(b for a, b in pts))
        rank = {v: i + 1 for i, v in enumerate(coords)}
        bit = [0] * (len(coords) + 1)
        bit_size = len(coords)
        ptr = 0
        length = 0
        total = 0
        mask = (1 << m) - 1
        for i, r in enumerate(endpoints):
            hi = r >> m
            idx = min(hi, edge)
            x = r & mask

            while ptr < len(pts) and pts[ptr][0] <= idx:
                a, b = pts[ptr]

                j = rank[b]
                while j <= bit_size:
                    bit[j] += 1
                    j += j & -j

                length += 1
                total += a
                ptr += 1
            j = bisect_right(coords, x)
            not_greater = 0

            while j > 0:
                not_greater += bit[j]
                j -= j & -j

            values[i] += (
                    length * ((hi + 1) % MOD)
                    - total
                    - (length - not_greater)
            )

    values = [v % MOD for v in values]

    out = []

    for l, r in queries:
        fr = values[endpoint_id[r]]
        fl = values[endpoint_id[l - 1]]

        out.append(str((fr - fl + MOD) % MOD))

    sys.stdout.write('\n'.join(out))


stupid()
