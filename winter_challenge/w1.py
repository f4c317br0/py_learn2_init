import sys


def winter():
    input = sys.stdin.buffer.readline
    n, q = map(int, input().split())
    a = list(map(int, input().split()))
    queries = []
    for i in range(q):
        k, x = map(int, input().split())
        queries.append((x, k, i))
    vals = sorted(set(a))
    m = len(vals)
    a.sort()
    queries.sort()
    cnt = [0] * (m + 1)
    sums = [0] * (m + 1)

    ans = [0] * q

    ptr = 0
    total_count = 0
    total_sum = 0

    def add(pos, color):
        i = pos

        while i <= m:
            cnt[i] += 1
            sums[i] += color
            i += i & -i

    def sum_k_smallest(t):
        if t == 0:
            return 0
        idx = 0
        count = 0
        total = 0
        bit = 1 << (m.bit_length() - 1)
        while bit:
            nxt = idx + bit
            if nxt <= m and count + cnt[nxt] < t:
                idx = nxt
                count += cnt[nxt]
                total += sums[nxt]
            bit >>= 1
        return total + (t - count) * vals[idx]

    for x, k, query_id in queries:
        while ptr < n and a[ptr] <= x:
            color = a[ptr]
            pos = bisect_left(vals, color) + 1
            add(pos, color)
            total_count += 1
            total_sum += color
            ptr += 1
        if total_count < k:
            ans[query_id] = -1
            continue
        smallest = sum_k_smallest(total_count - k)
        largest_sum = total_sum - smallest

        ans[query_id] = k * x - largest_sum
    sys.stdout.write('\n'.join(map(str, ans)))


from bisect import bisect_left

if __name__ == "__main__":
    winter()
