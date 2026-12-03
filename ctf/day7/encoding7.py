import struct

nums = [
    1096770097,
    1952395366,
    1600270708,
    1601398833,
    1716808014,
    1734293349,
    943011681,
    1701066850,
]
password_bytes = struct.pack(">8i", *nums)
password = password_bytes.decode("utf-8")
print(password)
