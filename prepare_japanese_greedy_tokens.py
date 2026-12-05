import json
import pickle
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "data" / "japanese_char"
DST = ROOT / __import__("os").environ.get("OUT_DIR", "data/japanese_greedy")
VOCAB_SIZE = int(__import__("os").environ.get("VOCAB_SIZE", "384"))
MAX_LEN = 8


def main():
    text = (SRC / "input.txt").read_text(encoding="utf-8")
    chars = sorted(set(text))
    counts = Counter()
    for size in range(2, MAX_LEN + 1):
        counts.update(text[pos:pos + size] for pos in range(len(text) - size + 1))
    byte_pieces = set()
    if __import__("os").environ.get("BYTE_TOKENS", "0") == "1":
        byte_pieces = {chr(b) for b in range(0x80, 0x100)}
    pieces = set(chars) | byte_pieces
    ranked = sorted(counts, key=lambda piece: counts[piece] * (len(piece) - 1), reverse=True)
    for piece in ranked:
        if len(pieces) >= VOCAB_SIZE:
            break
        if counts[piece] < 8 or "◆" in piece:
            continue
        pieces.add(piece)
    # byte tokens sort last so vocab indices stay compatible with non-byte builds (transplant chaining)
    tokens = sorted(pieces, key=lambda piece: (piece in byte_pieces, -len(piece), piece))
    stoi = {piece: index for index, piece in enumerate(tokens)}
    itos = {index: piece for piece, index in stoi.items()}
    DST.mkdir(parents=True, exist_ok=True)
    (DST / "input.txt").write_text(text, encoding="utf-8")
    (DST / "examples.json").write_text((SRC / "examples.json").read_text(encoding="utf-8"), encoding="utf-8")
    meta = {"vocab_size": len(tokens), "stoi": stoi, "itos": itos, "eos": "◆", "tokenizer": "greedy-longest"}
    with open(DST / "meta.pkl", "wb") as f:
        pickle.dump(meta, f)
    encoded = []
    pos = 0
    max_len = max(len(piece) for piece in stoi)
    while pos < len(text):
        for size in range(min(max_len, len(text) - pos), 0, -1):
            piece = text[pos:pos + size]
            if piece in stoi:
                encoded.append(piece)
                pos += size
                break
    print({"vocab_size": len(tokens), "chars": len(text), "tokens": len(encoded), "compression": round(len(text) / len(encoded), 3)})


if __name__ == "__main__":
    main()
