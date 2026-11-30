from pwn import *
from Crypto.Util.number import inverse

C_pass = 3866059118128440816066897401856426000966295118699899417550986956938429514754327731737414991842543326348611940913710191848472878865665656456524988060185143

io = remote('xebec.cylabacademy.net', 24214)
io.recvuntil(b"N = ")
N = int(io.recvline().strip())
io.recvuntil(b"e = ")
e = int(io.recvline().strip())
s = 2
C_s = pow(s, e, N)
C_blind = (C_pass * C_s) % N
io.sendlineafter(b"vvod: ", str(C_blind).encode())
io.recvuntil(b"vivod text: ")
M_blind = int(io.recvline().strip())
M_pass = (M_blind * inverse(s, N)) % N
print(f"[+]: {M_pass}")
pb = bytes.fromhex(hex(M_pass)[2:])
print(f"[+]: {pb.decode('utf-8', errors='ignore')}")
