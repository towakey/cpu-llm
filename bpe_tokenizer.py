from collections import Counter
import json
from pathlib import Path
import re


DEFAULT_SPECIAL_TOKENS = ["<|pad|>", "<|unk|>", "<|eos|>", "<|user|>", "<|assistant|>", "<|system|>"]

# Byte-fallback sentinel tokens: any Unicode character not covered by the vocab is
# encoded as its UTF-8 bytes using these tokens, so input is never destroyed to <|unk|>.
BYTE_TOKENS = [f"<0x{i:02x}>" for i in range(256)]
BYTE_TOKEN_SET = set(BYTE_TOKENS)


def _is_byte_token(tok: str) -> bool:
    return len(tok) == 6 and tok.startswith("<0x") and tok.endswith(">")


class SimpleBPETokenizer:
    """Dependency-free character-seeded BPE tokenizer designed for Japanese + English CPU LLMs."""

    def __init__(
        self,
        vocab: list[str] | None = None,
        merges: list[tuple[str, str]] | None = None,
        special_tokens: list[str] | None = None,
    ):
        self.special_tokens = list(special_tokens or DEFAULT_SPECIAL_TOKENS)
        self.vocab = list(vocab or [])
        self.merges = [tuple(m) for m in (merges or [])]
        self._rebuild_maps()

    def _rebuild_maps(self):
        self.stoi = {tok: i for i, tok in enumerate(self.vocab)}
        self.itos = {i: tok for i, tok in enumerate(self.vocab)}
        self.merge_ranks = {pair: rank for rank, pair in enumerate(self.merges)}
        self._special_set = set(self.special_tokens)
        if self.special_tokens:
            escaped = sorted((re.escape(t) for t in self.special_tokens), key=len, reverse=True)
            self._special_re = re.compile("(" + "|".join(escaped) + ")")
        else:
            self._special_re = None

    @property
    def vocab_size(self) -> int:
        return len(self.vocab)

    @property
    def pad_id(self) -> int:
        return self.stoi.get("<|pad|>", 0)

    @property
    def unk_id(self) -> int:
        return self.stoi.get("<|unk|>", 1)

    @property
    def eos_id(self) -> int | None:
        return self.stoi.get("<|eos|>")

    @staticmethod
    def _pretokenize(text: str) -> list[str]:
        # Split on newlines, spaces, and punctuation boundaries while keeping every character lossless.
        return re.findall(r"\n|[。、！？!?]|[^\n\s。、！？!?]+|[ \t]+", text)

    def train(
        self,
        texts: list[str],
        vocab_size: int = 768,
        min_freq: int = 2,
        max_token_len: int = 6,
    ) -> "SimpleBPETokenizer":
        word_counts: Counter[tuple[str, ...]] = Counter()
        char_counts: Counter[str] = Counter()
        for text in texts:
            parts = self._special_re.split(text) if self._special_re else [text]
            for part in parts:
                if not part or part in self._special_set:
                    continue
                for chunk in self._pretokenize(part):
                    char_counts.update(chunk)
                    word_counts[tuple(chunk)] += 1

        vocab = list(self.special_tokens)
        vocab.extend(BYTE_TOKENS)
        # Rare chars are not seeded: byte fallback covers them. Char seeds are also capped
        # at 40% of the vocab budget (most frequent first) so merges always get the majority:
        # merged multi-char tokens compress far better than rare single chars ever can.
        char_budget = max(0, int(vocab_size * 0.4) - len(vocab))
        seed_chars = [c for c, n in char_counts.most_common() if n >= min_freq and c not in self._special_set]
        vocab.extend(sorted(seed_chars[:char_budget]))

        merges: list[tuple[str, str]] = []
        while len(vocab) < vocab_size:
            pair_counts: Counter[tuple[str, str]] = Counter()
            for word, count in word_counts.items():
                if len(word) < 2:
                    continue
                for i in range(len(word) - 1):
                    a, b = word[i], word[i + 1]
                    if len(a) + len(b) <= max_token_len:
                        pair_counts[(a, b)] += count
            if not pair_counts:
                break
            best_pair, best_freq = pair_counts.most_common(1)[0]
            if best_freq < min_freq:
                break
            merged_tok = best_pair[0] + best_pair[1]
            merges.append(best_pair)
            if merged_tok not in vocab:
                vocab.append(merged_tok)

            a, b = best_pair
            new_counts: Counter[tuple[str, ...]] = Counter()
            for word, count in word_counts.items():
                if len(word) < 2:
                    new_counts[word] += count
                    continue
                out: list[str] = []
                i = 0
                n = len(word)
                while i < n:
                    if i + 1 < n and word[i] == a and word[i + 1] == b:
                        out.append(merged_tok)
                        i += 2
                    else:
                        out.append(word[i])
                        i += 1
                new_counts[tuple(out)] += count
            word_counts = new_counts

        self.vocab = vocab
        self.merges = merges
        self._rebuild_maps()
        return self

    def _encode_chunk(self, chunk: str) -> list[int]:
        symbols = list(chunk)
        while len(symbols) >= 2:
            best_rank = None
            best_idx = -1
            for i in range(len(symbols) - 1):
                rank = self.merge_ranks.get((symbols[i], symbols[i + 1]))
                if rank is not None and (best_rank is None or rank < best_rank):
                    best_rank = rank
                    best_idx = i
            if best_idx < 0:
                break
            merged = symbols[best_idx] + symbols[best_idx + 1]
            symbols = symbols[:best_idx] + [merged] + symbols[best_idx + 2 :]
        ids: list[int] = []
        byte_ids = {b: self.stoi[t] for b, t in enumerate(BYTE_TOKENS) if t in self.stoi}
        for sym in symbols:
            idx = self.stoi.get(sym)
            if idx is not None:
                ids.append(idx)
            elif len(sym) == 1 and byte_ids:
                ids.extend(byte_ids[b] for b in sym.encode("utf-8") if b in byte_ids)
            else:
                ids.append(self.unk_id)
        return ids

    def encode(self, text: str) -> list[int]:
        if not text:
            return []
        ids: list[int] = []
        parts = self._special_re.split(text) if self._special_re else [text]
        for part in parts:
            if not part:
                continue
            if part in self._special_set:
                ids.append(self.stoi[part])
                continue
            for chunk in self._pretokenize(part):
                ids.extend(self._encode_chunk(chunk))
        return ids

    def decode(self, ids: list[int], skip_special: bool = False) -> str:
        out = []
        pending = bytearray()
        for idx in ids:
            tok = self.itos.get(int(idx), "")
            if _is_byte_token(tok):
                pending.append(int(tok[3:5], 16))
                continue
            if pending:
                out.append(bytes(pending).decode("utf-8", errors="replace"))
                pending.clear()
            if skip_special and tok in self._special_set:
                continue
            out.append(tok)
        if pending:
            out.append(bytes(pending).decode("utf-8", errors="replace"))
        return "".join(out)

    def to_dict(self) -> dict:
        return {
            "type": "simple_bpe",
            "special_tokens": self.special_tokens,
            "vocab": self.vocab,
            "merges": [list(m) for m in self.merges],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SimpleBPETokenizer":
        return cls(
            vocab=data["vocab"],
            merges=[tuple(m) for m in data["merges"]],
            special_tokens=data.get("special_tokens", DEFAULT_SPECIAL_TOKENS),
        )

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "SimpleBPETokenizer":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
