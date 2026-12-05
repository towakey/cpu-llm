import json
import os
import random
import time
from pathlib import Path

import torch
import torch.nn.functional as F

from bpe_tokenizer import SimpleBPETokenizer
from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data" / "japanese_bpe"
CKPT_PATH = ROOT / os.environ.get("CKPT", "checkpoints/cpu_delta_japanese_bpe_seed1337.pt")
RESULT_PATH = ROOT / "results" / "japanese_bpe_eval.json"

SEED = int(os.environ.get("SEED", "1337"))
MAX_ITERS = int(os.environ.get("MAX_ITERS", "2800"))
BATCH_SIZE = int(os.environ.get("BATCH_SIZE", "8"))
LR = float(os.environ.get("LR", "2e-3"))
THREADS = int(os.environ.get("CPU_THREADS", "4"))


def encode_pair(prompt: str, response: str, tok: SimpleBPETokenizer, block_size: int):
    p_ids = tok.encode(prompt)
    r_ids = tok.encode(response)
    ids = (p_ids + r_ids)[: block_size + 1]
    pad = tok.pad_id
    x = [pad] * block_size
    y = [pad] * block_size
    mask = [False] * block_size
    n = len(ids) - 1
    for i in range(n):
        x[i] = ids[i]
        y[i] = ids[i + 1]
    resp_start = max(0, len(p_ids) - 1)
    for i in range(resp_start, n):
        mask[i] = True
    return x, y, mask


def sample_instruction_batch(examples: list[dict], tok: SimpleBPETokenizer, block_size: int, batch_size: int):
    batch = random.sample(examples, min(batch_size, len(examples)))
    xs, ys, masks = [], [], []
    for ex in batch:
        x, y, m = encode_pair(ex["prompt"], ex["response"], tok, block_size)
        xs.append(x)
        ys.append(y)
        masks.append(m)
    return (
        torch.tensor(xs, dtype=torch.long),
        torch.tensor(ys, dtype=torch.long),
        torch.tensor(masks, dtype=torch.bool),
    )


def sample_cross_episode_batch(
    episodes: list[tuple[str, str, str]], tok: SimpleBPETokenizer, block_size: int, batch_size: int
):
    """
    Two-episode persistent memory training:
      Episode 1 (teach or teach+rewrite) -> updates persistent memory state M
      Episode 2 (separate query prompt, no Episode 1 tokens in context!) -> must answer using M!
    """
    batch = random.sample(episodes, min(batch_size, len(episodes)))
    ep1_len = 40
    ep2_len = 32
    pad = tok.pad_id
    ep1_x = torch.full((len(batch), ep1_len), pad, dtype=torch.long)
    ep2_x = torch.full((len(batch), ep2_len), pad, dtype=torch.long)
    ep2_y = torch.full((len(batch), ep2_len), pad, dtype=torch.long)
    ep2_m = torch.zeros((len(batch), ep2_len), dtype=torch.bool)

    for row, (ep1_text, q_prompt, q_resp) in enumerate(batch):
        ids1 = tok.encode(ep1_text)[:ep1_len]
        ep1_x[row, : len(ids1)] = torch.tensor(ids1, dtype=torch.long)
        x, y, m = encode_pair(q_prompt, q_resp, tok, ep2_len)
        ep2_x[row] = torch.tensor(x, dtype=torch.long)
        ep2_y[row] = torch.tensor(y, dtype=torch.long)
        ep2_m[row] = torch.tensor(m, dtype=torch.bool)
    return ep1_x, ep2_x, ep2_y, ep2_m


TEACH_TEMPLATES = [
    # Verified zero-<|unk|> under the wiki-era tokenizer. User phrasing diversity for memory writes:
    # fact-first/command-first/casual/polite variants (iter13: OOD phrasing caused degenerate output).
    ("覚えてください。私の{attr}は{val}です。", "{attr}は{val}ですね。覚えました。"),
    ("私の{attr}は{val}です。覚えてください。", "承知しました。{attr}は{val}ですね。"),
    ("私の{attr}は{val}です。覚えておいてください。", "承知しました。{attr}は{val}ですね。"),
    ("覚えておいて。私の{attr}は{val}です。", "{attr}は{val}ですね。覚えました。"),
    ("私の{attr}は{val}です。忘れないでください。", "承知しました。{attr}は{val}ですね。"),
    ("覚えておいてください。私の{attr}は{val}です。", "{attr}は{val}ですね。覚えました。"),
    ("私の{attr}は{val}です。メモして。", "承知しました。{attr}は{val}ですね。"),
]


QUERY_TEMPLATES = [
    # attr-agnostic query phrasing variants (iter13: untrained query phrasings never
    # triggered memory retrieval at all). Standard form weighted 2x.
    "私の{attr}は{qword}",
    "私の{attr}は{qword}",
    "私の{attr}を教えてください",
    "私の{attr}を教えて",
    "私の{attr}は何でしたっけ",
]


def build_query_prompt(attr: str, q_word: str) -> str:
    return "ユーザー: " + random.choice(QUERY_TEMPLATES).format(attr=attr, qword=q_word) + "\n応答: "


def build_teach_ids(tok: SimpleBPETokenizer, attr: str, val_ids: list[int], eos: int | None) -> list[int]:
    """Piecewise teach-turn encoding with randomized user phrasing (value ids inserted raw)."""
    user_tmpl, resp_tmpl = random.choice(TEACH_TEMPLATES)
    u_pre, u_post = user_tmpl.split("{val}")
    u_pre = u_pre.format(attr=attr)
    u_post = u_post.format(attr=attr)
    r_pre, r_post = resp_tmpl.split("{val}")
    r_pre = r_pre.format(attr=attr)
    r_post = r_post.format(attr=attr)
    return (
        tok.encode("ユーザー: " + u_pre)
        + val_ids
        + tok.encode(u_post + "\n応答: " + r_pre)
        + val_ids
        + tok.encode(r_post)
        + ([eos] if eos is not None else [])
    )


def sample_multi_fact_memory_batch(tok: SimpleBPETokenizer, batch_size: int, corpus_ids: list[int] | None = None):
    """K distinct facts taught in K separate episodes chained through persistent memory,
    then one of them is queried in a fresh context. Teaches interference-resistant writes:
    overwriting an earlier fact is penalized when that fact is the one being queried.
    Values include random-id spans so open-vocabulary memory recall is trained directly."""
    pad = tok.pad_id
    eos = tok.eos_id
    special_end = len(tok.special_tokens)
    teach_len = 40
    q_len = 32
    K = random.choice([1, 2, 2, 3, 3, 4])

    teach_x = torch.full((K, batch_size, teach_len), pad, dtype=torch.long)
    q_x = torch.full((batch_size, q_len), pad, dtype=torch.long)
    q_y = torch.full((batch_size, q_len), pad, dtype=torch.long)
    q_m = torch.zeros((batch_size, q_len), dtype=torch.bool)

    for row in range(batch_size):
        attrs = random.sample(ATTR_SLOTS, K)
        facts = []
        for attr, q_word in attrs:
            span_len = random.randint(1, 3)
            if corpus_ids and random.random() < 0.5:
                start = random.randint(0, len(corpus_ids) - span_len - 1)
                val_ids = list(corpus_ids[start : start + span_len])
            else:
                val_ids = [random.randint(special_end, tok.vocab_size - 1) for _ in range(span_len)]
            facts.append((attr, q_word, val_ids))
        for k, (attr, _, val_ids) in enumerate(facts):
            ids = build_teach_ids(tok, attr, val_ids, eos)[:teach_len]
            teach_x[k, row, : len(ids)] = torch.tensor(ids, dtype=torch.long)
        qi = random.randrange(K)
        attr, q_word, val_ids = facts[qi]
        p_ids = tok.encode(build_query_prompt(attr, q_word))
        r_ids = tok.encode(f"あなたの{attr}は") + val_ids + tok.encode("です。") + ([eos] if eos is not None else [])
        ids = (p_ids + r_ids)[: q_len + 1]
        x = [pad] * q_len
        y = [pad] * q_len
        m = [False] * q_len
        n = len(ids) - 1
        for i in range(n):
            x[i] = ids[i]
            y[i] = ids[i + 1]
        for i in range(max(0, len(p_ids) - 1), n):
            m[i] = True
        q_x[row] = torch.tensor(x, dtype=torch.long)
        q_y[row] = torch.tensor(y, dtype=torch.long)
        q_m[row] = torch.tensor(m, dtype=torch.bool)
    return teach_x, q_x, q_y, q_m, K


REWRITE_TEMPLATES = [
    # Verified zero-<|unk|> under the current tokenizer (uncovered chars destroy information)
    ("訂正します。私の{attr}は{val}に変更します。", "了解です。{attr}を{val}に更新しました。"),
    ("私の{attr}は{val}にしました。", "承知しました。{attr}は{val}ですね。"),
    ("変更します。私の{attr}は{val}です。", "了解です。{attr}を{val}に更新しました。"),
    ("私の{attr}は{val}でした。", "承知しました。{attr}は{val}ですね。"),
    ("新しく私の{attr}は{val}にします。", "了解です。{attr}を{val}に更新しました。"),
    ("私の{attr}は{val}に変えました。", "了解です。{attr}を{val}に更新しました。"),
    ("やめました。私の{attr}は{val}です。", "承知しました。{attr}は{val}ですね。"),
]


def sample_multi_fact_rewrite_batch(tok: SimpleBPETokenizer, batch_size: int, corpus_ids: list[int] | None = None):
    """K facts chained through memory, then ONE fact is rewritten, then either the rewritten
    fact (expect new value) or a bystander fact (expect old value) is queried.
    Teaches key-local selective overwrite in a crowded memory."""
    pad = tok.pad_id
    eos = tok.eos_id
    special_end = len(tok.special_tokens)
    teach_len = 40
    q_len = 32
    K = random.choice([2, 2, 3])

    teach_x = torch.full((K + 1, batch_size, teach_len), pad, dtype=torch.long)
    q_x = torch.full((batch_size, q_len), pad, dtype=torch.long)
    q_y = torch.full((batch_size, q_len), pad, dtype=torch.long)
    q_m = torch.zeros((batch_size, q_len), dtype=torch.bool)

    def sample_value():
        span_len = random.randint(1, 3)
        if corpus_ids and random.random() < 0.5:
            start = random.randint(0, len(corpus_ids) - span_len - 1)
            return list(corpus_ids[start : start + span_len])
        return [random.randint(special_end, tok.vocab_size - 1) for _ in range(span_len)]

    for row in range(batch_size):
        attrs = random.sample(ATTR_SLOTS, K)
        facts = [(attr, q_word, sample_value()) for attr, q_word in attrs]
        for k, (attr, _, val_ids) in enumerate(facts):
            ids = build_teach_ids(tok, attr, val_ids, eos)[:teach_len]
            teach_x[k, row, : len(ids)] = torch.tensor(ids, dtype=torch.long)

        rw_pos = random.randrange(K)
        rw_attr, _, _ = facts[rw_pos]
        rw_val = sample_value()
        user_tmpl, resp_tmpl = random.choice(REWRITE_TEMPLATES)
        # build rewrite episode with value ids inserted piecewise
        user_pre, user_post = user_tmpl.split("{val}")
        user_pre = user_pre.format(attr=rw_attr)
        resp_pre, resp_post = resp_tmpl.split("{val}")
        resp_pre = resp_pre.format(attr=rw_attr)
        rw_ids = (
            tok.encode("ユーザー: " + user_pre)
            + rw_val
            + tok.encode(user_post + "\n応答: " + resp_pre)
            + rw_val
            + tok.encode(resp_post)
            + ([eos] if eos is not None else [])
        )[:teach_len]
        teach_x[K, row, : len(rw_ids)] = torch.tensor(rw_ids, dtype=torch.long)

        # query either the rewritten fact (60%) or a bystander (40%)
        if random.random() < 0.6:
            attr, q_word, val_ids = rw_attr, facts[rw_pos][1], rw_val
        else:
            others = [i for i in range(K) if i != rw_pos]
            oi = random.choice(others)
            attr, q_word, val_ids = facts[oi]
        p_ids = tok.encode(build_query_prompt(attr, q_word))
        r_ids = tok.encode(f"あなたの{attr}は") + val_ids + tok.encode("です。") + ([eos] if eos is not None else [])
        ids = (p_ids + r_ids)[: q_len + 1]
        x = [pad] * q_len
        y = [pad] * q_len
        m = [False] * q_len
        n = len(ids) - 1
        for i in range(n):
            x[i] = ids[i]
            y[i] = ids[i + 1]
        for i in range(max(0, len(p_ids) - 1), n):
            m[i] = True
        q_x[row] = torch.tensor(x, dtype=torch.long)
        q_y[row] = torch.tensor(y, dtype=torch.long)
        q_m[row] = torch.tensor(m, dtype=torch.bool)
    return teach_x, q_x, q_y, q_m, K + 1


ATTR_SLOTS = [
    ("好きな色", "何色ですか"),
    ("好きな食べ物", "何ですか"),
    ("住んでいる場所", "どこですか"),
    ("好きな動物", "何ですか"),
    ("趣味", "何ですか"),
    ("使用OS", "何ですか"),
    ("好きなエディタ", "何ですか"),
    ("プロジェクト名", "何ですか"),
]


def sample_open_vocab_copy_batch(tok: SimpleBPETokenizer, block_size: int, batch_size: int, corpus_ids: list[int] | None = None):
    """Data-leak-free open-vocab induction training using random token spans and random fillers."""
    pad = tok.pad_id
    eos = tok.eos_id
    special_end = len(tok.special_tokens)
    xs, ys, masks = [], [], []
    for _ in range(batch_size):
        attr, q_word = random.choice(ATTR_SLOTS)
        mode = random.random()
        if mode < 0.25:
            # Synthetic repetitive spans (ABCB/ABAB/...): repetitions make single-token
            # induction cues ambiguous, forcing the model to use wider context for copying.
            a, b, c = random.sample(range(special_end, tok.vocab_size), 3)
            val_ids = random.choice(
                [[a, b, c, b], [a, b, a, b], [a, b, b], [a, b, c, c], [a, b, c, a], [a, b, c, b, c]]
            )
        elif mode < 0.5 and corpus_ids:
            # Natural contiguous spans carry repetitions/structure of real text,
            # which uniform random ids never exhibit.
            span_len = random.randint(1, 6)
            start = random.randint(0, len(corpus_ids) - span_len - 1)
            val_ids = list(corpus_ids[start : start + span_len])
        else:
            span_len = random.randint(1, 6)
            val_ids = [random.randint(special_end, tok.vocab_size - 1) for _ in range(span_len)]
        piece1 = tok.encode(f"ユーザー: 私の{attr}は")
        piece2 = tok.encode("です。\n応答: " + attr + "は")
        ids_head = (
            piece1
            + val_ids
            + piece2
            + val_ids
            + tok.encode("ですね。覚えました。\n")
        )
        # Half the time insert a random filler turn (variable distance forces content-based
        # retrieval); half the time use the direct teach->query format matching evaluation.
        if random.random() < 0.5:
            filler_len = random.randint(0, 15)
            filler_ids = [random.randint(special_end, tok.vocab_size - 1) for _ in range(filler_len)]
            ids_head = ids_head + tok.encode("ユーザー: ") + filler_ids + tok.encode("\n応答: はい。\n")
        p_ids = ids_head + tok.encode(f"ユーザー: 私の{attr}は{q_word}\n応答: ")
        r_ids = tok.encode(f"あなたの{attr}は") + val_ids + tok.encode("です。") + ([eos] if eos is not None else [])
        ids = (p_ids + r_ids)[: block_size + 1]
        x = [pad] * block_size
        y = [pad] * block_size
        m = [False] * block_size
        n = len(ids) - 1
        for i in range(n):
            x[i] = ids[i]
            y[i] = ids[i + 1]
        resp_start = max(0, len(p_ids) - 1)
        for i in range(resp_start, n):
            m[i] = True
        # Also supervise the echo-turn copy positions: the model must reproduce the value
        # once in the echo and once in the final answer, doubling copy supervision per example.
        echo_val_start = len(piece1) + len(val_ids) + len(piece2)
        for k in range(len(val_ids)):
            pos = echo_val_start + k - 1
            if 0 <= pos < n:
                m[pos] = True
        xs.append(x)
        ys.append(y)
        masks.append(m)

    return (
        torch.tensor(xs, dtype=torch.long),
        torch.tensor(ys, dtype=torch.long),
        torch.tensor(masks, dtype=torch.bool),
    )


def build_cross_episode_pool(train_examples: list[dict]):
    """Extract (episode1_teach, episode2_query_prompt, episode2_response) triples from multi-turn examples."""
    pool = []
    for ex in train_examples:
        p = ex["prompt"]
        if p.count("ユーザー: ") >= 2:
            # Split into earlier context turns (Episode 1) and final query turn (Episode 2)
            idx = p.rfind("\nユーザー: ")
            if idx != -1:
                ep1 = p[:idx]
                ep2_prompt = p[idx + 1 :]
                pool.append((ep1, ep2_prompt, ex["response"]))
    return pool


def masked_ce_loss(logits: torch.Tensor, targets: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    losses = F.cross_entropy(logits.reshape(-1, logits.size(-1)), targets.reshape(-1), reduction="none")
    losses = losses.reshape(targets.shape)
    return (losses * mask).sum() / mask.sum().clamp(min=1)


@torch.no_grad()
def evaluate_model(model: CPUDeltaLM, tok: SimpleBPETokenizer, eval_examples: list[dict], agent_cases: list[dict]):
    model.eval()
    eos_id = tok.eos_id

    # 1. Core Japanese conversational probes (including paraphrases)
    core_probes = [
        ("こんにちは", "こんにちは。何を手伝いますか。"),
        ("おはよう", "おはようございます。今日もよろしくお願いします。"),
        ("名前は", "私はCPUで動く小型の日本語AIモデルです。"),
        ("自己紹介して", "私はCPUで動く小型の日本語AIモデルです。"),
        ("日本語で答えて", "はい。日本語でお答えします。"),
        ("今日の天気は", "申し訳ありませんが、現在の天気情報にはアクセスできません。"),
        ("ありがとう", "どういたしまして。他にあれば言ってください。"),
        ("何ができますか", "短い会話や、教えてもらった設定を記憶して答えることができます。"),
    ]
    core_rows = []
    for q, expected in core_probes:
        prompt = f"ユーザー: {q}\n応答: "
        gen_ids, reason, _ = model.generate_cached(
            tok.encode(prompt), max_new_tokens=48, temperature=0.0, eos_id=eos_id
        )
        actual = tok.decode(gen_ids, skip_special=True).strip()
        core_rows.append({"prompt": q, "expected": expected, "actual": actual, "exact": actual == expected, "finish": reason})

    # 2. Unseen holdout values in-context 1-shot recall (generalization test)
    holdout_rows = []
    for ex in eval_examples:
        expected = ex["response"].replace("<|eos|>", "").strip()
        gen_ids, _, _ = model.generate_cached(
            tok.encode(ex["prompt"]), max_new_tokens=32, temperature=0.0, eos_id=eos_id
        )
        actual = tok.decode(gen_ids, skip_special=True).strip()
        holdout_rows.append({"expected": expected, "actual": actual, "exact": actual == expected})

    # 3. Cross-session persistent memory & correction (separate episodes via fast-weight memory!)
    persistent_rows = []
    for case in agent_cases:
        # Session 1: teach user attribute -> commit into persistent memory
        teach_ids = tok.encode(case["teach"])
        mem = model.commit_memory(teach_ids, memory_state=None, surprise_threshold=None)

        # Session 2: ask in a completely fresh prompt (no prior turn in context!)
        q_ids = tok.encode(case["query_prompt"])
        gen_old, _, _ = model.generate_cached(
            q_ids, max_new_tokens=32, temperature=0.0, eos_id=eos_id, memory_state=mem, update_memory=False
        )
        ans_old = tok.decode(gen_old, skip_special=True).strip()

        # Session 3: distractor noise episode committed with surprise gate
        noise_text = "ユーザー: 今日はいい天気ですね\n応答: そうですね。過ごしやすいですね。<|eos|>"
        mem_after_noise = model.commit_memory(
            tok.encode(noise_text), memory_state=mem, surprise_threshold=2.5, surprise_temp=0.5
        )
        gen_noise, _, _ = model.generate_cached(
            q_ids, max_new_tokens=32, temperature=0.0, eos_id=eos_id, memory_state=mem_after_noise, update_memory=False
        )
        ans_noise = tok.decode(gen_noise, skip_special=True).strip()

        # Session 4: correction/rewrite -> commit -> query again in fresh context
        mem_rw = model.commit_memory(
            tok.encode(case["rewrite"]), memory_state=mem_after_noise, surprise_threshold=None
        )
        gen_new, _, _ = model.generate_cached(
            q_ids, max_new_tokens=32, temperature=0.0, eos_id=eos_id, memory_state=mem_rw, update_memory=False
        )
        ans_new = tok.decode(gen_new, skip_special=True).strip()

        persistent_rows.append({
            "attr": case["attr"],
            "old_expected": case["expected_old"],
            "old_actual": ans_old,
            "old_exact": ans_old == case["expected_old"],
            "after_noise_actual": ans_noise,
            "after_noise_exact": ans_noise == case["expected_old"],
            "rewrite_expected": case["expected_new"],
            "rewrite_actual": ans_new,
            "rewrite_exact": ans_new == case["expected_new"],
        })

    # 4. Cached CPU generation speed
    sample_prompt = tok.encode("ユーザー: こんにちは\n応答: ")
    t0 = time.perf_counter()
    total_toks = 0
    for _ in range(10):
        gen_ids, _, _ = model.generate_cached(sample_prompt, max_new_tokens=32, temperature=0.0, eos_id=eos_id)
        total_toks += len(gen_ids)
    gen_sec = time.perf_counter() - t0

    return {
        "core_exact": f"{sum(r['exact'] for r in core_rows)}/{len(core_rows)}",
        "holdout_in_context_exact": f"{sum(r['exact'] for r in holdout_rows)}/{len(holdout_rows)}",
        "cross_session_recall_exact": f"{sum(r['old_exact'] for r in persistent_rows)}/{len(persistent_rows)}",
        "cross_session_after_noise_exact": f"{sum(r['after_noise_exact'] for r in persistent_rows)}/{len(persistent_rows)}",
        "cross_session_rewrite_exact": f"{sum(r['rewrite_exact'] for r in persistent_rows)}/{len(persistent_rows)}",
        "cpu_decode_tok_per_sec": round(total_toks / max(gen_sec, 1e-6), 1),
        "core_rows": core_rows,
        "holdout_rows": holdout_rows,
        "persistent_rows": persistent_rows,
    }



def sample_wiki_lm_batch(chunks: list[list[int]], block_size: int, batch_size: int):
    """Random contiguous windows from real Wikipedia text, full LM loss."""
    xs, ys, masks = [], [], []
    for _ in range(batch_size):
        ids = random.choice(chunks)
        start = random.randint(0, len(ids) - block_size - 1)
        window = ids[start : start + block_size + 1]
        xs.append(window[:-1])
        ys.append(window[1:])
        masks.append([True] * block_size)
    return (
        torch.tensor(xs, dtype=torch.long),
        torch.tensor(ys, dtype=torch.long),
        torch.tensor(masks, dtype=torch.bool),
    )


def sample_wiki_seq_batch(chunks: list[list[int]], block_size: int, batch_size: int, n_windows: int = 3):
    """K consecutive windows from the same article per sample: teaches cross-window memory accumulation."""
    seqs = []
    need = n_windows * (block_size + 1) + 1
    for _ in range(batch_size):
        for _try in range(20):
            ids = random.choice(chunks)
            if len(ids) >= need:
                break
        start = random.randint(0, len(ids) - need)
        seqs.append([ids[start + w * (block_size + 1): start + (w + 1) * (block_size + 1)] for w in range(n_windows)])
    return seqs


@torch.no_grad()
def wiki_val_loss(model: CPUDeltaLM, chunks: list[list[int]], block_size: int, n_batches: int = 12) -> float:
    model.eval()
    losses = []
    for _ in range(n_batches):
        x, y, m = sample_wiki_lm_batch(chunks, block_size, 8)
        logits = model(x, update_memory=False)
        losses.append(masked_ce_loss(logits, y, m).item())
    model.train()
    return sum(losses) / len(losses)


def main():
    torch.set_num_threads(THREADS)
    random.seed(SEED)
    torch.manual_seed(SEED)

    use_wiki = os.environ.get("WIKI", "0") == "1"
    use_seqwiki = os.environ.get("SEQWIKI", "0") == "1"
    wiki_dir = ROOT / "data" / "wiki_pretrain"
    tok_path = (wiki_dir / "tokenizer.json") if use_wiki else (DATA_DIR / "tokenizer.json")
    tok = SimpleBPETokenizer.load(tok_path)
    wiki_train_chunks = wiki_val_chunks = None
    if use_wiki:
        wiki_train_chunks = torch.load(wiki_dir / "train_chunks.pt", weights_only=False)
        wiki_val_chunks = torch.load(wiki_dir / "val_chunks.pt", weights_only=False)
    train_examples = json.loads((DATA_DIR / "train_examples.json").read_text(encoding="utf-8"))
    eval_examples = json.loads((DATA_DIR / "eval_examples.json").read_text(encoding="utf-8"))
    agent_cases = json.loads((DATA_DIR / "agent_memory_cases.json").read_text(encoding="utf-8"))
    cross_pool = build_cross_episode_pool(train_examples)
    special_end = len(tok.special_tokens)
    corpus_ids = [
        i
        for ex in train_examples
        for i in tok.encode(ex["prompt"] + ex["response"])
        if i >= special_end
    ]

    cfg = CPUDeltaConfig(
        vocab_size=tok.vocab_size,
        block_size=64,
        n_embd=128,
        n_conv_pre=3,
        n_conv_post=0,
        n_attn_heads=4,
        n_kv_heads=1,
        n_attn_layers=1,
        attn_scale_mode="cos",
        n_mem_heads=int(os.environ.get("N_MEM_HEADS", "2")),
        n_persist_heads=int(os.environ.get("N_PERSIST_HEADS", "2")),
        mem_head_dim=int(os.environ.get("MEM_HEAD_DIM", "64")),
        chunk_size=32,
        persist_alpha_scale=1e-4,
        key_feature="l2",
        tie_weights=True,
    )
    model = CPUDeltaLM(cfg)
    _gate_out = [None]
    def _capture_gate(module, inp, out):
        _gate_out[0] = out
    model.memory_block.gate_proj.register_forward_hook(_capture_gate)
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=MAX_ITERS, eta_min=2e-4)

    t0 = time.time()
    final_loss = 0.0
    for step in range(MAX_ITERS):
        r = torch.rand(()).item()
        if use_wiki and r < 0.35:
            if use_seqwiki:
                seqs = sample_wiki_seq_batch(wiki_train_chunks, cfg.block_size, 4, n_windows=int(os.environ.get("SEQW", "3")))
                loss = torch.zeros(())
                state = None
                nw = len(seqs[0])
                beta_l1 = float(os.environ.get("BETA_L1", "0"))
                for wi in range(nw):
                    x = torch.tensor([seq[wi][:-1] for seq in seqs], dtype=torch.long)
                    y = torch.tensor([seq[wi][1:] for seq in seqs], dtype=torch.long)
                    logits, state = model(x, memory_state=state, update_memory=True, return_memory_state=True)
                    loss = loss + F.cross_entropy(logits.view(-1, logits.size(-1)), y.view(-1))
                    if beta_l1 > 0:
                        loss = loss + beta_l1 * torch.sigmoid(_gate_out[0][..., :model.memory_block.n_heads]).mean()
                loss = loss / nw
            else:
                x, y, m = sample_wiki_lm_batch(wiki_train_chunks, cfg.block_size, BATCH_SIZE)
                logits = model(x, update_memory=True)
                loss = masked_ce_loss(logits, y, m)
        elif cross_pool and r < (0.10 if not use_wiki else 0.42):
            ep1_x, ep2_x, ep2_y, ep2_m = sample_cross_episode_batch(cross_pool, tok, cfg.block_size, BATCH_SIZE)
            # Episode 1 updates persistent fast-weight memory; Episode 2 queries using only that memory
            _, mem_state = model(ep1_x, memory_state=None, update_memory=True, return_memory_state=True, write_mask=(ep1_x != tok.pad_id))
            mem_only = model.memory_block.reset_fast_state((mem_state[0], None))  # episode boundary: wipe fast heads, keep persistent
            logits = model(ep2_x, memory_state=mem_only, update_memory=False)
            loss = masked_ce_loss(logits, ep2_y, ep2_m)
        elif r < (0.25 if not use_wiki else 0.52):
            teach_x, q_x, q_y, q_m, K = sample_multi_fact_memory_batch(tok, BATCH_SIZE, corpus_ids)
            state = None
            for k in range(K):
                wmask = (teach_x[k] != tok.pad_id)
                _, mem_state = model(teach_x[k], memory_state=state, update_memory=True, return_memory_state=True, write_mask=wmask)
                state = model.memory_block.reset_fast_state((mem_state[0], None))  # episode boundary: wipe fast heads
            logits = model(q_x, memory_state=state, update_memory=False)
            loss = masked_ce_loss(logits, q_y, q_m)
        elif r < (0.35 if not use_wiki else 0.60):
            teach_x, q_x, q_y, q_m, n_ep = sample_multi_fact_rewrite_batch(tok, BATCH_SIZE, corpus_ids)
            state = None
            for k in range(n_ep):
                wmask = (teach_x[k] != tok.pad_id)
                _, mem_state = model(teach_x[k], memory_state=state, update_memory=True, return_memory_state=True, write_mask=wmask)
                state = model.memory_block.reset_fast_state((mem_state[0], None))  # episode boundary: wipe fast heads
            logits = model(q_x, memory_state=state, update_memory=False)
            loss = masked_ce_loss(logits, q_y, q_m)
        elif r < (0.65 if not use_wiki else 0.80):
            x, y, m = sample_open_vocab_copy_batch(tok, cfg.block_size, BATCH_SIZE, corpus_ids)
            logits = model(x, update_memory=True)
            loss = masked_ce_loss(logits, y, m)
        else:
            x, y, m = sample_instruction_batch(train_examples, tok, cfg.block_size, BATCH_SIZE)
            logits = model(x, update_memory=True)
            loss = masked_ce_loss(logits, y, m)

        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        scheduler.step()
        final_loss = loss.item()
        if step % 300 == 0 or step == MAX_ITERS - 1:
            print(f"step={step:4d} loss={final_loss:.4f} elapsed={time.time() - t0:.1f}s", flush=True)

    elapsed = time.time() - t0
    eval_res = evaluate_model(model, tok, eval_examples, agent_cases)
    if use_wiki:
        eval_res["wiki_val_loss"] = round(wiki_val_loss(model, wiki_val_chunks, cfg.block_size), 4)
        eval_res["wiki_train_loss_reference"] = round(wiki_val_loss(model, wiki_train_chunks[:10], cfg.block_size), 4)

    ckpt = {
        "arch": "cpu_delta_lm",
        "config": cfg.__dict__,
        "model_state": model.state_dict(),
        "tokenizer": tok.to_dict(),
        "meta": {
            "vocab_size": tok.vocab_size,
            "eos": "<|eos|>",
            "tokenizer_type": "simple_bpe",
        },
    }
    torch.save(ckpt, CKPT_PATH)

    summary = {
        "arch": "cpu_delta_lm_japanese_bpe",
        "params": sum(p.numel() for p in model.parameters()),
        "vocab_size": tok.vocab_size,
        "max_iters": MAX_ITERS,
        "elapsed_sec": round(elapsed, 2),
        "ms_per_iter": round(elapsed / MAX_ITERS * 1000.0, 2),
        "final_loss": round(final_loss, 4),
        "eval": eval_res,
    }
    RESULT_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "eval"}, ensure_ascii=False, indent=2), flush=True)
    print(
        json.dumps(
            {k: v for k, v in eval_res.items() if not k.endswith("_rows")},
            ensure_ascii=False,
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
