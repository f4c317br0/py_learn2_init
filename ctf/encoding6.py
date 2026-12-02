import base64
from urllib.parse import unquote


def url_encode(input_bytes: bytes) -> str:
    return "".join(f"%{b:02x}" for b in input_bytes)


def base64_encode(input_bytes: bytes) -> str:
    return base64.b64encode(input_bytes).decode("utf-8")


def check_password(password: str) -> bool:
    url_encoded = url_encode(password.encode("utf-8"))
    base64_encoded = base64_encode(url_encoded.encode("utf-8"))
    expected = (
        "JTYzJTMwJTZlJTc2JTMzJTcyJTc0JTMxJTZlJTY3JTVm"
        "JTY2JTcyJTMwJTZkJTVmJTYyJTYxJTM1JTY1JTVmJTM2"
        "JTM0JTVmJTM3JTM1JTM4JTM2JTM1JTYzJTYzJTMz"
    )
    return base64_encoded == expected


def decode_password(expected: str) -> str:
    url_encoded = base64.b64decode(expected).decode("utf-8")

    return unquote(url_encoded)


expected = (
    "JTYzJTMwJTZlJTc2JTMzJTcyJTc0JTMxJTZlJTY3JTVm"
    "JTY2JTcyJTMwJTZkJTVmJTYyJTYxJTM1JTY1JTVmJTM2"
    "JTM0JTVmJTM3JTM1JTM4JTM2JTM1JTYzJTYzJTMz"
)

print(decode_password(expected))
