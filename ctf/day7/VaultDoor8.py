class VaultDoor8:
    def switch_bits(self, c, p1, p2):
        mask1 = 1 << p1
        mask2 = 1 << p2
        bit1 = c & mask1
        bit2 = c & mask2
        rest = c & ~(mask1 | mask2) & 0xFFFF
        shift = p2 - p1

        result = ((bit1 << shift) | (bit2 >> shift) | rest) & 0xFFFF
        return result

    def scramble(self, password):
        a = [ord(ch) for ch in password]
        for b in range(len(a)):
            c = a[b]
            c = self.switch_bits(c, 1, 2)
            c = self.switch_bits(c, 0, 3)
            c = self.switch_bits(c, 5, 6)
            c = self.switch_bits(c, 4, 7)
            c = self.switch_bits(c, 0, 1)
            c = self.switch_bits(c, 3, 4)
            c = self.switch_bits(c, 2, 5)
            c = self.switch_bits(c, 6, 7)
            a[b] = c
        return a

    def check_password(self, password):
        scrambled = self.scramble(password)
        expected = [
            0xF4, 0xC0, 0x97, 0xF0, 0x77, 0x97, 0xC0, 0xE4,
            0xF0, 0x77, 0xA4, 0xD0, 0xC5, 0x77, 0xF4, 0x86,
            0xD0, 0xA5, 0x45, 0x96, 0x27, 0xB5, 0x77, 0xA4,
            0xD1, 0xF0, 0xE1, 0xD0, 0xE1, 0xD0, 0xA4, 0xB4
        ]
        return scrambled == expected


def main():
    c = input("Enter vault password: ").strip()
    f = c[8:-1]
    vault = VaultDoor8()
    if vault.check_password(f):
        print("Access granted.")
    else:
        print("Access denied!")


if __name__ == "__main__":
    main()
