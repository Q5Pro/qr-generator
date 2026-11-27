#!/usr/bin/env python3
"""
QR Code Generator - Generate QR codes as ASCII art in the terminal.
Made in discord.gg/codeshare · astra-dev.com.tr
"""

import sys
import math


# Reed-Solomon GF(256) arithmetic
GF_EXP = [0] * 512
GF_LOG = [0] * 256

def _init_gf():
    x = 1
    for i in range(255):
        GF_EXP[i] = x
        GF_LOG[x] = i
        x <<= 1
        if x & 0x100:
            x ^= 0x11d
    for i in range(255, 512):
        GF_EXP[i] = GF_EXP[i - 255]

_init_gf()

def gf_mul(x, y):
    if x == 0 or y == 0:
        return 0
    return GF_EXP[GF_LOG[x] + GF_LOG[y]]

def gf_div(x, y):
    if y == 0:
        raise ZeroDivisionError
    if x == 0:
        return 0
    return GF_EXP[(GF_LOG[x] + 255 - GF_LOG[y]) % 255]

def gf_poly_mul(p, q):
    result = [0] * (len(p) + len(q) - 1)
    for i, pi in enumerate(p):
        for j, qj in enumerate(q):
            result[i + j] ^= gf_mul(pi, qj)
    return result

def rs_generator(n):
    g = [1]
    for i in range(n):
        g = gf_poly_mul(g, [1, GF_EXP[i]])
    return g

def rs_encode(msg, n_ec):
    gen = rs_generator(n_ec)
    msg_ext = msg + [0] * n_ec
    for i in range(len(msg)):
        coef = msg_ext[i]
        if coef != 0:
            for j, g in enumerate(gen):
                msg_ext[i + j] ^= gf_mul(g, coef)
    return msg_ext[len(msg):]


# QR alphanumeric charset
ALPHANUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"

# QR version capacities (version, ec_level='M', data bytes)
# Simplified: only version 1-5, error correction M
QR_CAPS = {
    1: 16, 2: 28, 3: 44, 4: 64, 5: 86,
}

QR_EC_CODEWORDS = {
    1: 10, 2: 16, 3: 26, 4: 36, 5: 48,
}

QR_ALIGN = {
    1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30],
}


def encode_numeric(data):
    bits = []
    for i in range(0, len(data), 3):
        chunk = data[i:i+3]
        n = int(chunk)
        if len(chunk) == 3:
            bits.extend(format(n, '010b'))
        elif len(chunk) == 2:
            bits.extend(format(n, '07b'))
        else:
            bits.extend(format(n, '04b'))
    return bits, len(data)


def encode_alphanum(data):
    bits = []
    for i in range(0, len(data), 2):
        if i + 1 < len(data):
            v = ALPHANUM.index(data[i]) * 45 + ALPHANUM.index(data[i+1])
            bits.extend(format(v, '011b'))
        else:
            bits.extend(format(ALPHANUM.index(data[i]), '06b'))
    return bits, len(data)


def encode_byte(data):
    encoded = data.encode('utf-8')
    bits = []
    for b in encoded:
        bits.extend(format(b, '08b'))
    return bits, len(encoded)


def choose_mode(data):
    if data.isdigit():
        return 'numeric'
    if all(c in ALPHANUM for c in data.upper()):
        return 'alphanum'
    return 'byte'


def build_data_bits(data, version):
    mode = choose_mode(data)
    bits = []

    # Mode indicator
    if mode == 'numeric':
        bits.extend('0001')
        encoded, length = encode_numeric(data)
        char_count_len = 10
    elif mode == 'alphanum':
        bits.extend('0010')
        encoded, length = encode_alphanum(data.upper())
        char_count_len = 9
    else:
        bits.extend('0100')
        encoded, length = encode_byte(data)
        char_count_len = 8

    # Character count
    bits.extend(format(length, f'0{char_count_len}b'))
    bits.extend([int(b) for b in encoded])

    # Terminator
    bits.extend('0000')

    # Pad to byte boundary
    while len(bits) % 8:
        bits.append(0)

    # Pad bytes
    cap_bits = QR_CAPS[version] * 8
    pad_bytes = [0xEC, 0x11]
    idx = 0
    while len(bits) < cap_bits:
        bits.extend(format(pad_bytes[idx % 2], '08b'))
        idx += 1

    return bits[:cap_bits]


def bits_to_bytes(bits):
    result = []
    for i in range(0, len(bits), 8):
        result.append(int(''.join(str(b) for b in bits[i:i+8]), 2))
    return result


SIZE = {1: 21, 2: 25, 3: 29, 4: 33, 5: 37}


def make_matrix(version):
    size = SIZE[version]
    m = [[None] * size for _ in range(size)]
    return m


def set_finder(m, r, c):
    pat = [1,1,1,1,1,1,1]
    for i in range(7):
        m[r+i][c] = 1
        m[r+i][c+6] = 1
        m[r][c+i] = 1
        m[r+6][c+i] = 1
    for i in range(1, 6):
        for j in range(1, 6):
            m[r+i][c+j] = 0
    for i in range(2, 5):
        for j in range(2, 5):
            m[r+i][c+j] = 1


def set_timing(m, size):
    for i in range(8, size-8):
        v = 1 if i % 2 == 0 else 0
        if m[6][i] is None:
            m[6][i] = v
        if m[i][6] is None:
            m[i][6] = v


def set_alignment(m, version):
    pos = QR_ALIGN[version]
    if not pos:
        return
    centers = [(r, c) for r in pos for c in pos
               if not ((r == 6 and c == 6) or (r == 6 and c == pos[-1]) or (r == pos[-1] and c == 6))]
    for (r, c) in centers:
        for dr in range(-2, 3):
            for dc in range(-2, 3):
                v = 1 if (abs(dr) == 2 or abs(dc) == 2) else (1 if dr == 0 and dc == 0 else 0)
                m[r+dr][c+dc] = v


def set_format_info(m, mask, size):
    # Format info (EC level M = 00, mask pattern)
    ec_bits = 0  # M level = 00
    fmt = (ec_bits << 3) | mask
    # BCH code
    g = 0x537
    rem = fmt << 10
    for _ in range(10):
        if rem & (1 << (9 + 10 - _)):
            rem ^= g << (9 - _)
    fmt = ((fmt << 10) | rem) ^ 0x5412
    bits = format(fmt, '015b')

    # Place format info
    pos1 = [(8,0),(8,1),(8,2),(8,3),(8,4),(8,5),(8,7),(8,8),(7,8),(5,8),(4,8),(3,8),(2,8),(1,8),(0,8)]
    pos2 = [(size-1,8),(size-2,8),(size-3,8),(size-4,8),(size-5,8),(size-6,8),(size-7,8),(8,size-8),(8,size-7),(8,size-6),(8,size-5),(8,size-4),(8,size-3),(8,size-2),(8,size-1)]
    for i, (r, c) in enumerate(pos1):
        m[r][c] = int(bits[i])
    for i, (r, c) in enumerate(pos2):
        m[r][c] = int(bits[i])


def place_data(m, data_bits, size):
    idx = 0
    col = size - 1
    going_up = True
    while col >= 0:
        if col == 6:
            col -= 1
        for step in range(size):
            row = (size - 1 - step) if going_up else step
            for dc in range(2):
                c = col - dc
                if m[row][c] is None:
                    bit = data_bits[idx] if idx < len(data_bits) else 0
                    m[row][c] = bit
                    idx += 1
        going_up = not going_up
        col -= 2


def apply_mask(m, mask, size):
    out = [row[:] for row in m]
    for r in range(size):
        for c in range(size):
            if m[r][c] in (0, 1):
                masked = False
                if mask == 0: masked = (r + c) % 2 == 0
                elif mask == 1: masked = r % 2 == 0
                elif mask == 2: masked = c % 3 == 0
                elif mask == 3: masked = (r + c) % 3 == 0
                elif mask == 4: masked = (r//2 + c//3) % 2 == 0
                elif mask == 5: masked = (r*c)%2 + (r*c)%3 == 0
                elif mask == 6: masked = ((r*c)%2 + (r*c)%3) % 2 == 0
                elif mask == 7: masked = ((r+c)%2 + (r*c)%3) % 2 == 0
                if masked:
                    out[r][c] ^= 1
    return out


def generate_qr(text, version=None):
    if version is None:
        for v in range(1, 6):
            needed = QR_CAPS[v] - QR_EC_CODEWORDS[v]
            if len(text.encode('utf-8')) <= needed:
                version = v
                break
        if version is None:
            raise ValueError("Text too long for supported versions (max ~38 bytes)")

    data_bits = build_data_bits(text, version)
    data_bytes = bits_to_bytes(data_bits)

    ec_count = QR_EC_CODEWORDS[version]
    ec_bytes = rs_encode(data_bytes, ec_count)
    all_bytes = data_bytes + ec_bytes
    all_bits = []
    for b in all_bytes:
        all_bits.extend([int(x) for x in format(b, '08b')])

    size = SIZE[version]
    m = make_matrix(version)

    # Finder patterns
    set_finder(m, 0, 0)
    set_finder(m, 0, size-7)
    set_finder(m, size-7, 0)

    # Separators (already None → will be forced 0)
    for i in range(8):
        for pos in [(7, i),(i, 7),(7, size-1-i),(size-1-i, 7),(size-8+i, 0+i%8),(7, i)]:
            pass
    for r in range(8):
        for c in range(8):
            if m[r][c] is None: m[r][c] = 0
            if m[r][size-8+c] is None: m[r][size-8+c] = 0
            if m[size-8+r][c] is None: m[size-8+r][c] = 0

    set_timing(m, size)
    set_alignment(m, version)
    m[size-8][8] = 1  # dark module

    # Format info placeholder
    set_format_info(m, 0, size)

    # Mark format/finder as fixed
    fixed = [[m[r][c] is not None for c in range(size)] for r in range(size)]

    place_data(m, all_bits, size)

    # Choose best mask
    best_mask, best_matrix = 0, None
    for mask in range(8):
        candidate = apply_mask(m, mask, size)
        set_format_info(candidate, mask, size)
        # Simple penalty: just use mask 0 for simplicity
        if best_matrix is None:
            best_matrix = candidate
            best_mask = mask

    set_format_info(best_matrix, best_mask, size)
    return best_matrix


def print_qr(matrix, border=2, invert=False, dense=False):
    size = len(matrix)
    if dense:
        # Use half-blocks for 2x resolution
        FULL = "█"
        TOP  = "▀"
        BOT  = "▄"
        EMPTY = " "

        # Add border
        pad = border
        total = size + 2 * pad
        rows = [[0]*(total) for _ in range(total + (total%2))]
        for r in range(size):
            for c in range(size):
                v = matrix[r][c]
                if invert:
                    v = 1 - v
                rows[r + pad][c + pad] = v

        for r in range(0, len(rows), 2):
            line = []
            for c in range(total):
                top = rows[r][c]
                bot = rows[r+1][c] if r+1 < len(rows) else 0
                if top and bot:
                    line.append(FULL)
                elif top:
                    line.append(TOP)
                elif bot:
                    line.append(BOT)
                else:
                    line.append(EMPTY)
            print(''.join(line))
    else:
        DARK  = "██"
        LIGHT = "  "
        for _ in range(border):
            print(LIGHT * (size + border * 2))
        for row in matrix:
            line = LIGHT * border
            for cell in row:
                v = cell if not invert else (1 - cell)
                line += DARK if v else LIGHT
            line += LIGHT * border
            print(line)
        for _ in range(border):
            print(LIGHT * (size + border * 2))


def usage():
    print("""QR Code Generator
Usage:
  qr.py <text>              Generate QR code for text/URL
  qr.py <text> --dense      Use half-block characters (smaller)
  qr.py <text> --border N   Set border size (default: 2)
  qr.py <text> --invert     Invert colors
  qr.py <text> --version N  Force QR version (1-5)

Examples:
  qr.py "Hello World"
  qr.py "https://astra-dev.com.tr" --dense
  qr.py "https://discord.gg/codeshare" --border 4
""")


def main():
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        usage()
        return

    text = args[0]
    dense = '--dense' in args
    invert = '--invert' in args
    border = 2
    version = None

    if '--border' in args:
        idx = args.index('--border')
        if idx + 1 < len(args):
            border = int(args[idx + 1])

    if '--version' in args:
        idx = args.index('--version')
        if idx + 1 < len(args):
            version = int(args[idx + 1])

    try:
        matrix = generate_qr(text, version)
        print(f"\nQR Code for: {text!r}  (version {len(matrix[0])//4 - 4})\n")
        print_qr(matrix, border=border, invert=invert, dense=dense)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
