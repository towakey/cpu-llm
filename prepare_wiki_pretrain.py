"""Prepare mixed-corpus tokenizer and encoded wiki LM windows for pretrain pilot.

- Retrains the byte-fallback BPE on wiki articles + the existing template corpus
  so both compress well (vocab 1500).
- Encodes all articles to token ids once, splits 95/5 train/val by article,
  and saves flat id tensors for fast random-window sampling.
"""
import json
import random
import time
from pathlib import Path

import torch

from bpe_tokenizer import SimpleBPETokenizer

ROOT = Path(__file__).parent
WIKI = ROOT / "data" / "wiki_ja"
OUT = ROOT / "data" / "wiki_pretrain"
VOCAB_SIZE = 2000


def main():
    random.seed(1337)
    OUT.mkdir(parents=True, exist_ok=True)
    articles = json.loads((WIKI / "articles.json").read_text(encoding="utf-8"))
    print(f"{len(articles)} articles loaded")

    # template corpus text so instructional templates keep merging well
    tmpl_examples = json.loads((ROOT / "data/japanese_bpe/train_examples.json").read_text(encoding="utf-8"))
    tmpl_texts = [ex["prompt"] + ex["response"] for ex in tmpl_examples]

    if (OUT / "tokenizer.json").exists():
        tok = SimpleBPETokenizer.load(OUT / "tokenizer.json")
        print(f"tokenizer reused, vocab={tok.vocab_size}")
    else:
        t0 = time.time()
        corpus_texts = [a["text"] for a in articles] + tmpl_texts
        tok = SimpleBPETokenizer().train(corpus_texts, vocab_size=VOCAB_SIZE, min_freq=2, max_token_len=6)
        print(f"tokenizer trained in {time.time() - t0:.1f}s, vocab={tok.vocab_size}")
        tok.save(OUT / "tokenizer.json")

    # encode articles; split train/val by article
    articles.sort(key=lambda a: a['title'])
    n_val = max(1, int(len(articles) * 0.05))
    val_articles, train_articles = articles[:n_val], articles[n_val:]

    def encode_all(rows):
        chunks = []
        total_chars = 0
        total_ids = 0
        for a in rows:
            ids = tok.encode(a["text"])
            if len(ids) < 70:
                continue
            chunks.append(ids)
            total_chars += len(a["text"])
            total_ids += len(ids)
        return chunks, total_chars, total_ids

    train_chunks, tc_chars, tc_ids = encode_all(train_articles)
    val_chunks, vc_chars, vc_ids = encode_all(val_articles)
    torch.save(train_chunks, OUT / "train_chunks.pt")
    torch.save(val_chunks, OUT / "val_chunks.pt")

    stats = {
        "vocab_size": tok.vocab_size,
        "train_articles": len(train_chunks),
        "val_articles": len(val_chunks),
        "train_tokens": tc_ids,
        "val_tokens": vc_ids,
        "train_chars_per_token": round(tc_chars / max(tc_ids, 1), 3),
        "val_chars_per_token": round(vc_chars / max(vc_ids, 1), 3),
    }
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
