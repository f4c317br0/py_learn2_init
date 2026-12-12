n = int(input())
res = []
while n != 1:
    res.append(n)
    n = n // 2 if n % 2 == 0 else n * 3 + 1
    print(n)
print(f'max - {max(res)}')