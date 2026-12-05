"""Shared byte-aware greedy tokenizer.

Unknown chars are encoded as latin-1 byte chars of their UTF-8 bytes; vocabs
built with BYTE_TOKENS=1 reserve chr(0x80..0xFF) as tokens so any kanji is
representable as a 3-byte sequence and the copy cache can copy it verbatim.

shortcut: latin-1 chars (é etc.) are indistinguishable from byte tokens at
decode time; the corpus is pure Japanese+ASCII so this never happens in practice.
"""


def encode(text, stoi):
    ids = []
    pos = 0
    max_len = max((len(token) for token in stoi), default=1)
    while pos < len(text):
        for size in range(min(max_len, len(text) - pos), 0, -1):
            piece = text[pos:pos + size]
            if piece in stoi:
                ids.append(stoi[piece])
                pos += size
                break
        else:
            ch = text[pos]
            encoded = False
            for b in ch.encode("utf-8"):
                bc = chr(b)
                if bc in stoi:
                    ids.append(stoi[bc])
                    encoded = True
                elif b < 0x80 and bc in stoi:
                    ids.append(stoi[bc])
                    encoded = True
            if not encoded:
                ids.append(stoi.get(chr(10), 0))
            pos += 1
    return ids


def is_byte_piece(piece):
    return len(piece) == 1 and 0x80 <= ord(piece) <= 0xFF


def decode(ids, itos):
    out = []
    buf = bytearray()
    for i in ids:
        piece = itos[int(i)] if isinstance(itos, dict) else itos[int(i)]
        if is_byte_piece(piece):
            buf.extend(piece.encode("latin-1"))
            continue
        if buf:
            out.append(bytes(buf).decode("utf-8", errors="replace"))
            buf = bytearray()
        out.append(piece)
    if buf:
        out.append(bytes(buf).decode("utf-8", errors="replace"))
    return "".join(out)
