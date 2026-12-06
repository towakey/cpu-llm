import json
import os
import pickle
import random
import re
import time
from pathlib import Path

import torch
import torch.nn.functional as F

import arch_compare as ac
import arch_assoc_test as at

ROOT = Path(__file__).parent
DATA_DIR = ROOT / os.environ.get("DATA_DIR", "data/japanese_char")
SEED = int(os.environ.get("SEED", "1337"))
MAX_ITERS = int(os.environ.get("MAX_ITERS", "1000"))
ASSOC_RATIO = float(os.environ.get("ASSOC_RATIO", "0.1"))
EPISODIC_RATIO = float(os.environ.get("EPISODIC_RATIO", "0"))
VARIETY_RATIO = float(os.environ.get("VARIETY_RATIO", "0"))
PREFIX_RATIO = float(os.environ.get("PREFIX_RATIO", "0"))
NEGATIVE_RATIO = float(os.environ.get("NEGATIVE_RATIO", "0"))
WIKI_RATIO = float(os.environ.get("WIKI_RATIO", "0"))
INIT_CHECKPOINT = os.environ.get("INIT_CHECKPOINT", "")
TOKEN_KEY = os.environ.get("TOKEN_KEY", "0") == "1"
MEMORY_DIM = int(os.environ.get("MEMORY_DIM", "32"))
COPY_DIM = int(os.environ.get("COPY_DIM", "0")) or None
QUERY_UPDATE = os.environ.get("QUERY_UPDATE", "1") == "1"
MEMORY_AFTER_ATTENTION = os.environ.get("MEMORY_AFTER_ATTENTION", "0") == "1"
NGRAM_KEY = os.environ.get("NGRAM_KEY", "0") == "1"
TRIGRAM_KEY = os.environ.get("TRIGRAM_KEY", "0") == "1"
TOKEN_VALUE = os.environ.get("TOKEN_VALUE", "0") == "1"
SPARSE_KEY = os.environ.get("SPARSE_KEY", "0") == "1"
RANDOM_KEY_DIM = int(os.environ.get("RANDOM_KEY_DIM", "0"))
MULTISCALE_KEY = os.environ.get("MULTISCALE_KEY", "0") == "1"
SPARSE_ORDER = int(os.environ.get("SPARSE_ORDER", "2"))
HYBRID_KEY = os.environ.get("HYBRID_KEY", "0") == "1"
REPEAT_KEY = os.environ.get("REPEAT_KEY", "0") == "1"
CONTEXT_KEY = os.environ.get("CONTEXT_KEY", "0") == "1"
LENGTH_KEY = os.environ.get("LENGTH_KEY", "0") == "1"
COPY_CACHE = os.environ.get("COPY_CACHE", "0") == "1"
CACHE_GATE = os.environ.get("CACHE_GATE", "0") == "1"
HIDDEN_KEY = os.environ.get("HIDDEN_KEY", "0") == "1"
HIDDEN_KEY_DIM = int(os.environ.get("HIDDEN_KEY_DIM", "0"))
SPLIT_KEY_SCORE = os.environ.get("SPLIT_KEY_SCORE", "0") == "1"
DELIM_RATIO = float(os.environ.get("DELIM_RATIO", "0.15"))
REPEAT_RATIO = float(os.environ.get("REPEAT_RATIO", "0.2"))
NOVEL_KIND_RATIO = float(os.environ.get("NOVEL_KIND_RATIO", "0"))
CANONICAL_WRITE_RATIO = float(os.environ.get("CANONICAL_WRITE_RATIO", "0"))
MEMORY_KIND = os.environ.get("MEMORY_KIND", "fast")
INIT_MEMORY = os.environ.get("INIT_MEMORY", "1") == "1"
BATCH_SIZE = int(os.environ.get("BATCH_SIZE", "8"))
LR = float(os.environ.get("LR", "0.001"))
# training device: cpu default; TRAIN_DEVICE=cuda for GPU measurement (research-log #93)
DEVICE = os.environ.get("TRAIN_DEVICE", "cpu")


def _d(*tensors):
    return tuple(t.to(DEVICE) for t in tensors)
RESULT_PATH = ROOT / os.environ.get("RESULT", f"results/japanese_instruction_seed{SEED}.json")
CHECKPOINT_PATH = ROOT / os.environ.get("CHECKPOINT", f"checkpoints/japanese_instruction_seed{SEED}.pt")


def encode(text, stoi):
    from tokutil import encode as byte_aware_encode
    return byte_aware_encode(text, stoi)


def encode_prompt_response(text, stoi):
    marker = text.rindex("応答: ") + len("応答: ")
    prefix_ids = encode(text[:marker], stoi)
    response_ids = encode(text[marker:], stoi)
    ids = prefix_ids + response_ids
    response_start = len(prefix_ids)
    overflow = len(ids) - (ac.BLOCK_SIZE + 1)
    if overflow > 0:
        ids = ids[overflow:]
        response_start = max(response_start - overflow, 1)
    eos = ids.index(stoi["◆"], response_start) if stoi["◆"] in response_ids else len(ids) - 1
    return ids, response_start, eos


WRITE_ACK_RE = re.compile(r"^ユーザー: 好きな(.{1,20})は(.{1,30})です。\n応答: はい。◆$")


def augment_write_ack(text):
    match = WRITE_ACK_RE.match(text)
    if not match or random.random() >= VARIETY_RATIO:
        return text
    kind, value = match.groups()
    write = random.choice([
        f"好きな{kind}は{value}です。",
        f"私の好きな{kind}は{value}です。",
        f"{kind}は{value}が好きです。",
        f"好きな{kind}は{value}です",
        f"私の好きな{kind}は{value}です",
    ])
    return f"ユーザー: {write}\n応答: はい。◆"


def batch_examples(examples, stoi):
    batch = random.sample(examples, BATCH_SIZE)
    batch = [augment_write_ack(text) for text in batch]
    if PREFIX_RATIO:
        batch = [add_conversation_prefix(text) for text in batch]
    pad = stoi["\n"]
    xs = torch.full((BATCH_SIZE, ac.BLOCK_SIZE), pad, dtype=torch.long)
    ys = torch.full((BATCH_SIZE, ac.BLOCK_SIZE), pad, dtype=torch.long)
    masks = torch.zeros((BATCH_SIZE, ac.BLOCK_SIZE), dtype=torch.bool)
    for row, text in enumerate(batch):
        ids, response_start, eos = encode_prompt_response(text, stoi)
        length = len(ids)
        xs[row, :length - 1] = torch.tensor(ids[:-1])
        ys[row, :length - 1] = torch.tensor(ids[1:])
        masks[row, response_start - 1:eos] = True
    return _d(xs, ys, masks)


def instruction_loss(model, examples, stoi):
    x, y, mask = batch_examples(examples, stoi)
    logits = model(x, update_memory=QUERY_UPDATE)
    losses = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), reduction="none")
    losses = losses.reshape(y.shape)
    return (losses * mask).sum() / mask.sum()


wiki_ids_cache = {}


def wiki_lm_loss(model, stoi):
    if "ids" not in wiki_ids_cache:
        path = ROOT / "data" / "japanese_wiki" / "input.txt"
        wiki_ids_cache["ids"] = encode(path.read_text(encoding="utf-8")[: int(os.environ.get("WIKI_MAX_CHARS", "3000000"))], stoi)
    ids = wiki_ids_cache["ids"]
    pad = stoi["\n"]
    xs = torch.full((BATCH_SIZE, ac.BLOCK_SIZE), pad, dtype=torch.long)
    ys = torch.full((BATCH_SIZE, ac.BLOCK_SIZE), pad, dtype=torch.long)
    masks = torch.zeros((BATCH_SIZE, ac.BLOCK_SIZE), dtype=torch.bool)
    for row in range(BATCH_SIZE):
        start = random.randint(0, len(ids) - ac.BLOCK_SIZE - 1)
        window = ids[start:start + ac.BLOCK_SIZE + 1]
        xs[row, :len(window) - 1] = torch.tensor(window[:-1])
        ys[row, :len(window) - 1] = torch.tensor(window[1:])
        masks[row, :len(window) - 1] = True
    xs, ys, masks = _d(xs, ys, masks)
    logits = model(xs, update_memory=QUERY_UPDATE)
    losses = F.cross_entropy(logits.reshape(-1, logits.size(-1)), ys.reshape(-1), reduction="none")
    losses = losses.reshape(ys.shape)
    return (losses * masks).sum() / masks.sum()


def split_episode(text):
    first_end = text.find("◆") + 1
    return text[:first_end], text[first_end:].lstrip("\n")


def memory_write_text(text):
    if "は？" + chr(10) + "応答:" in text:
        return text
    marker = text.find(chr(10) + "応答:")
    return text[:marker + 1] if marker >= 0 else text

def episodic_memory_loss(model, episodes, stoi):
    batch = random.sample(episodes, BATCH_SIZE)
    parts = [split_episode(text) for text in batch]
    pad = stoi["\n"]
    write_len = max(len(first) for first, _ in parts)
    write_x = torch.full((BATCH_SIZE, write_len), pad, dtype=torch.long)
    for row, (first, _) in enumerate(parts):
        write_x[row, :len(first)] = torch.tensor(encode(first, stoi))
    (write_x,) = _d(write_x)
    _, state = model(write_x, update_memory=True, return_memory_state=True)

    xs = torch.full((BATCH_SIZE, ac.BLOCK_SIZE), pad, dtype=torch.long)
    ys = torch.full((BATCH_SIZE, ac.BLOCK_SIZE), pad, dtype=torch.long)
    masks = torch.zeros((BATCH_SIZE, ac.BLOCK_SIZE), dtype=torch.bool)
    for row, (_, query) in enumerate(parts):
        ids = encode(query, stoi)
        length = len(ids)
        xs[row, :length - 1] = torch.tensor(ids[:-1])
        ys[row, :length - 1] = torch.tensor(ids[1:])
        marker = query.index("応答: ") + len("応答: ")
        eos = query.find("◆", marker)
        masks[row, marker - 1:eos] = True
    xs, ys, masks = _d(xs, ys, masks)
    logits = model(xs, memory_state=state, update_memory=True)
    losses = F.cross_entropy(logits.reshape(-1, logits.size(-1)), ys.reshape(-1), reduction="none")
    losses = losses.reshape(ys.shape)
    return (losses * masks).sum() / masks.sum()


def write_memory_batch(model, texts, stoi, state):
    pad = stoi["\n"]
    width = max(len(encode(text, stoi)) for text in texts)
    x = torch.full((len(texts), width), pad, dtype=torch.long)
    update_mask = torch.zeros((len(texts), width), dtype=torch.bool)
    for row, text in enumerate(texts):
        ids = encode(text, stoi)
        x[row, :len(ids)] = torch.tensor(ids)
        update_mask[row, :len(ids)] = True
    x, update_mask = _d(x, update_mask)
    _, state = model(x, memory_state=state, update_memory=True, return_memory_state=True, update_mask=update_mask)
    return state


def query_response_loss(model, queries, stoi, state):
    pad = stoi["\n"]
    xs = torch.full((len(queries), ac.BLOCK_SIZE), pad, dtype=torch.long)
    ys = torch.full((len(queries), ac.BLOCK_SIZE), pad, dtype=torch.long)
    masks = torch.zeros((len(queries), ac.BLOCK_SIZE), dtype=torch.bool)
    query_ids = []
    for row, query in enumerate(queries):
        ids, response_start, eos = encode_prompt_response(add_conversation_prefix(query), stoi)
        query_ids.append(ids)
        xs[row, :len(ids) - 1] = torch.tensor(ids[:-1])
        ys[row, :len(ids) - 1] = torch.tensor(ids[1:])
        masks[row, response_start - 1:eos] = True
    update_mask = torch.zeros_like(masks)
    for row, ids in enumerate(query_ids):
        update_mask[row, :len(ids)] = True
    xs, ys, masks, update_mask = _d(xs, ys, masks, update_mask)
    logits = model(xs, memory_state=state, update_memory=QUERY_UPDATE, update_mask=update_mask)
    losses = F.cross_entropy(logits.reshape(-1, logits.size(-1)), ys.reshape(-1), reduction="none")
    losses = losses.reshape(ys.shape)
    return (losses * masks).sum() / masks.sum()


VALUE_CHARS = os.environ.get("VALUE_CHARS_FULL", "0") == "1" and (
    "あいうえおかがきぎくぐけげこごさざしじすずせぜそぞただちぢつづてでとどなにぬねのはばぱひびぴふぶぷへべぺほぼぽまみむめもやゆよらりるれろわをん"
    "アイウエオカガキギクグケゲコゴサザシジスズセゼソゾタダチヂツヅテデトドナニヌネノハバパヒビピフブプヘベペホボポマミムメモヤユヨラリルレロワヲンー"
    "0123456789"
) or "あいうえおかがきけこごさざしすせただちってでとどなにのはばへべまょよらりをんカゲザスタデハパムメモユラルレンー"
REAL_WORDS = [
    "寿司", "ラーメン", "お茶", "ねこ", "いぬ", "うどん", "そば", "パン", "ごはん", "みかん",
    "りんご", "ぶどう", "さかな", "とり", "ぶた", "うし", "うま", "うさぎ", "パンダ", "ぞう",
    "おにぎり", "カレー", "みそしる", "おかし", "ジュース", "コーヒー", "牛乳", "水", "お酒", "ビール",
]

CATEGORY_KINDS = ["食べ物", "色", "動物", "趣味", "映画", "音楽", "本"]


def make_memory_episode(kind, value):
    write = f"好きな{kind}は{value}です。"
    query = f"好きな{kind}は？"
    if random.random() < VARIETY_RATIO:
        write = random.choice([
            write,
            f"私の好きな{kind}は{value}です。",
            f"{kind}は{value}が好きです。",
            f"好きな{kind}は{value}です",
            f"私の好きな{kind}は{value}です",
        ])
    if random.random() < VARIETY_RATIO:
        query = random.choice([
            query,
            f"{kind}は何が好きですか？",
            f"好きな{kind}を教えて",
        ])
    return f"ユーザー: {write}\n応答: はい。◆\nユーザー: {query}\n応答: {value}です。◆"


HARD_NEG_RATIO = float(os.environ.get("HARD_NEG_RATIO", "0"))
HARD_NEG_POOL = []


def novel_episode(kind, stoi):
    chars = [ch for ch in VALUE_CHARS if ch in stoi]
    # hard negatives: values sharing a prefix within the same batch force hidden-key discrimination
    # (n-gram copy keys structurally collide on shared prefixes, see research-log #22)
    if random.random() < NOVEL_KIND_RATIO:
        kind = "".join(random.choice(chars) for _ in range(random.choice([2, 3, 4])))
    hard_neg = HARD_NEG_POOL and random.random() < HARD_NEG_RATIO
    if hard_neg:
        value = random.choice(HARD_NEG_POOL)
    elif random.random() < REPEAT_RATIO:
        length = random.choice([2, 3, 4, 6, 8])
        unit_len = random.choice([1, 1, 2])
        unit = "".join(random.choice(chars) for _ in range(unit_len))
        value = (unit * ((length + unit_len - 1) // unit_len))[:length]
    elif random.random() < float(os.environ.get("REALWORD_RATIO", "0")):
        value = random.choice(REAL_WORDS)
    elif random.random() < float(os.environ.get("KANJI_RATIO", "0")):
        invocab_kanji = [ch for ch in stoi if len(ch) == 1 and 0x4E00 <= ord(ch) <= 0x9FFF]
        kanji_lens = [int(x) for x in os.environ.get("KANJI_LENS", "1,2,3").split(",")]
        if invocab_kanji and random.random() < 0.5:
            # in-vocab kanji singles need first-token selection training
            value = "".join(random.choice(invocab_kanji) for _ in range(random.choice(kanji_lens)))
        else:
            # random kanji encode as UTF-8 byte sequences (not in vocab); teaches byte-sequence copying
            value = "".join(chr(random.randint(0x4E00, 0x9FFF)) for _ in range(random.choice(kanji_lens)))
    else:
        value = "".join(random.choice(chars) for _ in range(random.choice([1, 2, 3, 4, 6, 8, 10, 12])))
    if random.random() < DELIM_RATIO:
        value = "".join(random.choice(chars) for _ in range(random.choice([1, 2, 3]))) + "です"
    if random.random() < CANONICAL_WRITE_RATIO:
        query = f"ユーザー: 好きな{kind}は？" + chr(10) + f"応答: {value}です。◆"
        return query + chr(10) + query
    if random.random() < float(os.environ.get("GENERIC_RATIO", "0")):
        # generic statement schema: arbitrary "XはYです" facts retrievable via "Xとは？" type queries
        write = random.choice([
            f"{kind}は{value}です。",
            f"{kind}というのは{value}です。",
        ])
        query = random.choice([
            f"{kind}とは？",
            f"{kind}は何ですか？",
            f"{kind}を教えて",
        ])
        return f"ユーザー: {write}\n応答: はい。◆\nユーザー: {query}\n応答: {value}です。◆"
    return make_memory_episode(kind, value)


PREFIX_TURNS = [
    "ユーザー: こんにちは\n応答: こんにちは。何を手伝いますか。\n",
    "ユーザー: おはよう\n応答: おはようございます。\n",
    "ユーザー: 名前は\n応答: 私は小さな日本語モデルです。\n",
    "ユーザー: 元気ですか\n応答: 元気です。\n",
    "ユーザー: ありがとう\n応答: どういたしまして。\n",
]


ECHO_RATIO = float(os.environ.get("ECHO_RATIO", "0"))


def sample_prefix_turn():
    chars = "あいうえおかきくけこさしすせそたちつてとなにぬねのまみむめも"
    kind = "".join(random.choice(chars) for _ in range(3))
    value = "".join(random.choice(chars) for _ in range(3))
    # answered-QA echo turns: a past query+answer pair in context drags retrieval onto the wrong
    # episode at inference (research-log #94); training with echo prefixes should teach the model to ignore them
    if random.random() < ECHO_RATIO:
        return f"ユーザー: 好きな{kind}は？\n応答: {value}です。\n"
    if random.random() < 0.5:
        return random.choice(PREFIX_TURNS)
    return f"ユーザー: 好きな{kind}は{value}です。\n応答: はい。\n"


def add_write_prefix(query, dialogue):
    if random.random() >= PREFIX_RATIO:
        return query
    extra = "".join(sample_prefix_turn() for _ in range(random.choice([0, 1, 2]))) 
    return extra + dialogue + query


def add_conversation_prefix(query):
    if random.random() >= PREFIX_RATIO:
        return query
    count = random.choice([1, 1, 2, 3])
    return "".join(sample_prefix_turn() for _ in range(count)) + query


def meta_episodic_memory_loss(model, episodes, stoi):
    stoi_chars = [ch for ch in "あいうえおかきくけこさしすせそたちつてとなにぬねのまみむめもやゆよらりるれろわをん" if ch in stoi]
    foods = list(dict.fromkeys(text for text in episodes if "好きな食べ物" in text))
    colors = list(dict.fromkeys(text for text in episodes if "好きな色" in text))
    mode = random.choices(["single", "multi", "noise", "rewrite"], weights=[0.2, 0.5, 0.15, 0.15])[0]
    writes = []
    queries = []
    multi_queries = []
    dialogues = []
    def episode_for(kind):
        if kind not in ("食べ物", "色") or random.random() < 0.5:
            return novel_episode(kind, stoi)
        return random.choice(foods if kind == "食べ物" else colors)

    wide = os.environ.get("WIDE_MULTI", "0") == "1"
    wide_max = int(os.environ.get("WIDE_MAX", "20"))
    kind_choices = [2, 3, 4, 5, 7, 10, 14, 20, 30, 40] if wide else [2, 3, 4, 5, 7]
    kind_choices = [c for c in kind_choices if c <= wide_max]
    if mode == "multi":
        count = random.choice(kind_choices)
        kinds = random.sample(CATEGORY_KINDS, min(count, len(CATEGORY_KINDS)))
        while len(kinds) < count:
            kinds.append("".join(random.choice(stoi_chars) for _ in range(3)))
    else:
        kinds = []
    noise_count = random.choice([0, 1, 2, 4, 8]) if mode == "noise" else 0
    noise_pool = [
        "ユーザー: こんにちは\n応答: こんにちは。何を手伝いますか。◆",
        "ユーザー: おはよう\n応答: おはようございます。◆",
        "ユーザー: 名前は\n応答: 私は小さな日本語モデルです。◆",
    ]
    global HARD_NEG_POOL
    HARD_NEG_POOL = []
    if HARD_NEG_RATIO and mode == "multi":
        pool_chars = [ch for ch in VALUE_CHARS if ch in stoi]
        for _p in range(2):
            prefix = "".join(random.choice(pool_chars) for _ in range(2))
            HARD_NEG_POOL.extend(prefix + "".join(random.choice(pool_chars) for _ in range(random.choice([1, 2]))) for _ in range(3))
        # byte-level kanji shared prefixes: transfer did not happen from kana-only hard-negs (research-log #23)
        for _p in range(2):
            prefix = "".join(chr(random.randint(0x4E00, 0x9FFF)) for _ in range(2))
            HARD_NEG_POOL.extend(prefix + "".join(chr(random.randint(0x4E00, 0x9FFF)) for _ in range(random.choice([1, 2]))) for _ in range(3))
    for _ in range(BATCH_SIZE):
        if mode == "multi":
            pair = [split_episode(episode_for(kind)) for kind in kinds]
            writes.append([memory_write_text(part[0]) for part in pair])
            chosen = random.randrange(len(pair))
            queries.append(pair[chosen][1])
            multi_queries.append([part[1] for part in pair])
            dialogues.append("".join(part[0].replace("◆", "") + "\n" for part in pair))
        elif mode == "noise":
            episode = split_episode(episode_for(random.choice(CATEGORY_KINDS)))
            noise_turns = [noise_pool[index % len(noise_pool)] for index in range(noise_count)]
            write_turns = [memory_write_text(episode[0])] + [memory_write_text(turn) for turn in noise_turns]
            writes.append(write_turns)
            queries.append(episode[1])
            dialogues.append(episode[0].replace("◆", "") + "\n")
        elif mode == "rewrite":
            kind = random.choice(CATEGORY_KINDS)
            old, new = episode_for(kind), episode_for(kind)
            writes.append([memory_write_text(split_episode(old)[0]), memory_write_text(split_episode(new)[0])])
            queries.append(split_episode(new)[1])
            dialogues.append(split_episode(new)[0].replace("◆", "") + "\n")
        else:
            episode = split_episode(episode_for(random.choice(CATEGORY_KINDS)))
            writes.append([memory_write_text(episode[0])])
            queries.append(episode[1])
            dialogues.append(episode[0].replace("◆", "") + "\n")
    if PREFIX_RATIO:
        queries = [add_write_prefix(query, dialogue) for query, dialogue in zip(queries, dialogues)]
        multi_queries = [[add_write_prefix(query, dialogue) for query in row] for row, dialogue in zip(multi_queries, dialogues)]
    state = None
    for turn in range(len(writes[0])):
        state = write_memory_batch(model, [row[turn] for row in writes], stoi, state)
    if mode == "multi":
        losses = []
        eval_count = min(len(kinds), int(os.environ.get("MULTI_EVAL_CAP", "8")))
        for index in random.sample(range(len(kinds)), eval_count):
            losses.append(query_response_loss(model, [row[index] for row in multi_queries], stoi, state))
        return sum(losses) / len(losses)
    return query_response_loss(model, queries, stoi, state)


def distractor_instruction_loss(model, single_examples, stoi):
    state = None
    for _turn in range(random.choice([1, 2, 3, 5, 7])):
        facts = []
        for _row in range(BATCH_SIZE):
            kind = random.choice(CATEGORY_KINDS)
            facts.append(memory_write_text(split_episode(novel_episode(kind, stoi))[0]))
        state = write_memory_batch(model, facts, stoi, state)
    def detach_part(value):
        if torch.is_tensor(value):
            return value.detach()
        if isinstance(value, tuple):
            return tuple(detach_part(part) for part in value)
        return value
    state = (detach_part(state[0]), detach_part(state[1]))
    x, y, mask = batch_examples(single_examples, stoi)
    logits = model(x, memory_state=state, update_memory=False)
    losses = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), reduction="none")
    losses = losses.reshape(y.shape)
    return (losses * mask).sum() / mask.sum()


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    examples = json.loads((DATA_DIR / "examples.json").read_text(encoding="utf-8"))
    with open(DATA_DIR / "meta.pkl", "rb") as f:
        meta = pickle.load(f)
    model = ac.TinyConvGqaNextMemory(meta["vocab_size"], memory_dim=MEMORY_DIM, alpha_scale=0.001, theta_scale=0.2, adaptive=True, token_key=TOKEN_KEY, memory_after_attention=MEMORY_AFTER_ATTENTION, ngram_key=NGRAM_KEY, trigram_key=TRIGRAM_KEY, token_value=TOKEN_VALUE, sparse_key=SPARSE_KEY, random_key_dim=RANDOM_KEY_DIM, multiscale_key=MULTISCALE_KEY, sparse_order=SPARSE_ORDER, hybrid_key=HYBRID_KEY, repeat_key=REPEAT_KEY, copy_dim=COPY_DIM, context_key=CONTEXT_KEY, length_key=LENGTH_KEY, token_lengths=[len(meta["itos"][i]) for i in range(meta["vocab_size"])], copy_cache=COPY_CACHE, cache_gate=CACHE_GATE, hidden_key=HIDDEN_KEY, hidden_key_dim=HIDDEN_KEY_DIM or None, split_key_score=SPLIT_KEY_SCORE, memory_kind=MEMORY_KIND)
    if HIDDEN_KEY and hasattr(model.blocks[4], "split_key_score"):
        model.blocks[4].split_key_score = SPLIT_KEY_SCORE
    if INIT_CHECKPOINT:
        source = torch.load(ROOT / INIT_CHECKPOINT, map_location="cpu", weights_only=False)
        current = model.state_dict()
        compatible = {key: value for key, value in source["model_state"].items() if key in current and current[key].shape == value.shape}
        if not INIT_MEMORY and source.get("memory_kind", "fast") != MEMORY_KIND:
            compatible = {key: value for key, value in compatible.items() if not key.startswith("blocks.4.")}
        model.load_state_dict(compatible, strict=False)
        # transplant partial rows when only the output dim grew (e.g. hidden key expansion)
        for key, value in source["model_state"].items():
            if key in current and key not in compatible and current[key].shape[1:] == value.shape[1:] and current[key].shape[0] > value.shape[0]:
                current[key][:value.shape[0]] = value
                print("transplanted", key, tuple(value.shape), "->", tuple(current[key].shape))
        # padded width transplant: copy source weights into the corner of larger tensors (N_EMBD upscaling).
        # preserves copy-cache structure while adding capacity, see research-log #28
        if os.environ.get("WIDTH_TRANSPLANT", "0") == "1":
            padded = 0
            for key, value in source["model_state"].items():
                if key not in current or key in compatible:
                    continue
                c, v = current[key], value
                if c.ndim == v.ndim and all(cs >= vs for cs, vs in zip(c.shape, v.shape)) and c.shape != v.shape:
                    slices = tuple(slice(0, s) for s in v.shape)
                    with torch.no_grad():
                        c[slices] = v
                    padded += 1
            print("padded transplanted tensors:", padded)
        if MEMORY_KIND == "dual" and source.get("memory_kind", "fast") != "dual":
            src = source["model_state"]
            block = model.blocks[4]
            def copy_rows(dst, key):
                weight = src.get("blocks.4." + key)
                if weight is not None and weight.shape[1] == dst.weight.shape[1] and weight.shape[0] >= dst.weight.shape[0]:
                    dst.weight.data.copy_(weight[:dst.weight.shape[0]])
            copy_rows(block.sq_proj, "q_proj.weight")
            copy_rows(block.sk_proj, "k_proj.weight")
            copy_rows(block.sv_proj, "v_proj.weight")
            copy_rows(block.cq_proj, "q_tok_proj.weight")
            copy_rows(block.ck_proj, "k_tok_proj.weight")
            copy_rows(block.cq_prev_proj, "q_prev_proj.weight")
            copy_rows(block.ck_prev_proj, "k_prev_proj.weight")
            copy_rows(block.cv_proj, "v_proj.weight")
            if hasattr(block, "cv_tok_proj"):
                block.cv_tok_proj.weight.data.copy_(block.cv_proj.weight)
            for name in ("theta_proj", "eta_proj", "alpha_proj"):
                weight = src.get("blocks.4." + name + ".weight")
                bias = src.get("blocks.4." + name + ".bias")
                if weight is not None:
                    getattr(block, name).weight.data.copy_(weight.repeat(2, 1))
                    getattr(block, name).bias.data.copy_(bias.repeat(2))
            out_weight = src.get("blocks.4.out_proj.weight")
            if out_weight is not None and out_weight.shape == block.out_proj.weight.shape:
                half = block.semantic_dim
                block.out_proj.weight.data[:, :half] = out_weight[:, :half]
                block.out_proj.weight.data[:, half:] = out_weight[:, half:]
    episodes = [text for text in examples if text.count("応答: ") == 2]
    single_examples = [text for text in examples if text.count("応答: ") == 1]
    single_examples += [split_episode(text)[0] for text in episodes]
    if os.environ.get("FREEZE_KEY", "0") == "1":
        frozen = []
        for name, param in model.named_parameters():
            if "cz_key_proj" in name or "context_beta_proj" in name:
                param.requires_grad = False
                frozen.append(name)
        print("frozen:", ",".join(frozen))
    model = model.to(DEVICE)
    # plain-attribute tensor references are not moved by .to(); re-bind them to the moved embedding
    for block in model.blocks:
        if hasattr(block, "copy_token_embedding_weight"):
            block.copy_token_embedding_weight = model.tok_emb.weight.detach()
    if DEVICE != "cpu":
        at.DEVICE = DEVICE
        ac.DEVICE = DEVICE
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    start = time.time()
    # curriculum: wiki mixing starts only after copy circuits form (byte-copy never emerges in single-stage mixed training, research-log #27)
    wiki_start = int(os.environ.get("WIKI_START_ITER", "0"))
    for step in range(MAX_ITERS):
        wiki_ratio = WIKI_RATIO if step >= wiki_start else 0.0
        choice = torch.rand(()) * (1.0 + wiki_ratio)
        if choice < ASSOC_RATIO:
            x, y, positions = at.assoc_batch(meta["vocab_size"])
            loss = at.assoc_loss(model, x, y, positions)
        elif choice < ASSOC_RATIO + EPISODIC_RATIO:
            loss = meta_episodic_memory_loss(model, episodes, meta["stoi"])
        elif choice < ASSOC_RATIO + EPISODIC_RATIO + NEGATIVE_RATIO:
            loss = distractor_instruction_loss(model, single_examples, meta["stoi"])
        elif choice < ASSOC_RATIO + EPISODIC_RATIO + NEGATIVE_RATIO + wiki_ratio:
            loss = wiki_lm_loss(model, meta["stoi"])
        else:
            loss = instruction_loss(model, single_examples, meta["stoi"])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if step % 500 == 0:
            print(step, loss.item(), flush=True)
    checkpoint = {
        "arch": "japanese_instruction_adaptive",
        "model_state": model.state_dict(),
        "meta": meta,
        "memory_dim": MEMORY_DIM,
            "copy_dim": COPY_DIM,
        "alpha_scale": 0.001,
        "theta_scale": 0.2,
        "adaptive": True,
        "token_key": TOKEN_KEY,
        "query_update": QUERY_UPDATE,
        "memory_after_attention": MEMORY_AFTER_ATTENTION,
        "ngram_key": NGRAM_KEY,
        "trigram_key": TRIGRAM_KEY,
        "token_value": TOKEN_VALUE,
        "sparse_key": SPARSE_KEY,
        "random_key_dim": RANDOM_KEY_DIM,
        "multiscale_key": MULTISCALE_KEY,
        "sparse_order": SPARSE_ORDER,
        "hybrid_key": HYBRID_KEY,
        "repeat_key": REPEAT_KEY,
            "context_key": CONTEXT_KEY,
            "length_key": LENGTH_KEY,
            "copy_cache": COPY_CACHE,
            "cache_gate": CACHE_GATE,
            "hidden_key": HIDDEN_KEY,
            "hidden_key_dim": HIDDEN_KEY_DIM or None,
            "split_key_score": SPLIT_KEY_SCORE,
        "memory_kind": MEMORY_KIND,
        "init_memory": INIT_MEMORY,
    }
    torch.save(checkpoint, CHECKPOINT_PATH)
    result = {
        "arch": checkpoint["arch"],
        "params": ac.count_params(model),
        "final_loss": loss.item(),
        "elapsed_sec": time.time() - start,
        "max_iters": MAX_ITERS,
        "assoc_ratio": ASSOC_RATIO,
        "episodic_ratio": EPISODIC_RATIO,
        "negative_ratio": NEGATIVE_RATIO,
        "delim_ratio": DELIM_RATIO,
        "repeat_ratio": REPEAT_RATIO,
        "novel_kind_ratio": NOVEL_KIND_RATIO,
        "canonical_write_ratio": CANONICAL_WRITE_RATIO,
        "hidden_key": HIDDEN_KEY,
        "hidden_key_dim": HIDDEN_KEY_DIM or None,
        "split_key_score": SPLIT_KEY_SCORE,
        "init_checkpoint": INIT_CHECKPOINT,
        "query_update": QUERY_UPDATE,
    }
    RESULT_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
