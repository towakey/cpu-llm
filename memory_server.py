import atexit
import json
import os
import re
import time

# the parse/match pipeline embeds topics and action surfaces into regex patterns, so a single
# negative write path alone compiles ~1200 distinct patterns — python's default 512-entry cache
# thrashes on every write and recompilation dominates cost (bare negative suru write 542ms).
# 4096 covers the write+query working set with headroom; eviction stays LRU so hot patterns survive
re._MAXCACHE = 4096
import uuid
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

import torch
import torch.nn.functional as F

os.environ.setdefault("COPY_WRITE_MODE", "full")
os.environ.setdefault("INCREMENTAL_DECODE", "1")
os.environ.setdefault("COPY_CHAIN_DIRECT_BYPASS", "1")
os.environ.setdefault("SEMANTIC_WRITE", "0")
import arch_compare as ac

ROOT = Path(__file__).parent
CHECKPOINT_PATH = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_width256_doc1500_seed1337.pt")
MEMORY_PATH = Path(os.environ.get("MEMORY_PATH", str(ROOT / "hermes_fast_memory.pt")))
KNOWLEDGE_PATH = Path(os.environ.get("KNOWLEDGE_PATH", str(ROOT / "hermes_knowledge.json")))
EXPERIENCE_INDEX_PATH = Path(os.environ.get("EXPERIENCE_INDEX_PATH", str(ROOT / "hermes_experience_index.json")))
IMPORTANCE_PATH = Path(os.environ.get("IMPORTANCE_PATH", str(KNOWLEDGE_PATH.with_name(KNOWLEDGE_PATH.stem + "_importance.json"))))


def atomic_write_text(path, text):
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise


def atomic_torch_save(obj, path):
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        torch.save(obj, tmp)
        os.replace(tmp, path)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise


def load_knowledge():
    if KNOWLEDGE_PATH.exists():
        return json.loads(KNOWLEDGE_PATH.read_text(encoding="utf-8"))
    return {}


def save_knowledge(index):
    atomic_write_text(KNOWLEDGE_PATH, json.dumps(index, ensure_ascii=False, indent=1))


def load_experience_index():
    if EXPERIENCE_INDEX_PATH.exists():
        return json.loads(EXPERIENCE_INDEX_PATH.read_text(encoding="utf-8"))
    return {}


def save_experience_index(index):
    atomic_write_text(EXPERIENCE_INDEX_PATH, json.dumps(index, ensure_ascii=False, indent=1))


def load_importance():
    if IMPORTANCE_PATH.exists():
        return json.loads(IMPORTANCE_PATH.read_text(encoding="utf-8"))
    return {}


def save_importance(index):
    atomic_write_text(IMPORTANCE_PATH, json.dumps(index, ensure_ascii=False, indent=1))


# retrieval-grounded conversation: facts about the same topic accumulate into a compound value
# instead of overwriting each other (topic -> list of aspects)
knowledge_index = load_knowledge()
experience_index = load_experience_index()
IMPORTANCE_KEY = "__importance__"
importance_index = load_importance()
legacy_importance = knowledge_index.pop(IMPORTANCE_KEY, None)
if legacy_importance is not None:
    if isinstance(legacy_importance, dict):
        for key, value in legacy_importance.items():
            importance_index.setdefault(key, value)
    save_importance(importance_index)
    save_knowledge(knowledge_index)
IMPORTANCE_HALF_LIFE_DAYS = float(os.environ.get("IMPORTANCE_HALF_LIFE_DAYS", "7"))
IMPORTANCE_MAX = float(os.environ.get("IMPORTANCE_MAX", "8"))
IMPORTANCE_FLUSH_EVERY = int(os.environ.get("IMPORTANCE_FLUSH_EVERY", "10"))
_importance_dirty = 0


def flush_importance():
    global _importance_dirty
    if _importance_dirty:
        save_importance(importance_index)
        _importance_dirty = 0


atexit.register(flush_importance)


def importance_scores():
    return importance_index


def decayed_importance_score(key):
    raw = importance_scores().get(key, 0.0)
    if isinstance(raw, dict):
        score = float(raw.get("score", 0.0))
        stamp = raw.get("date", "")
    else:
        score = float(raw)
        stamp = current_date().isoformat()
    try:
        age_days = max((current_date() - date.fromisoformat(stamp)).days, 0)
    except ValueError:
        age_days = 0
    if IMPORTANCE_HALF_LIFE_DAYS > 0 and age_days:
        score *= 0.5 ** (age_days / IMPORTANCE_HALF_LIFE_DAYS)
    if IMPORTANCE_MAX > 0:
        score = min(score, IMPORTANCE_MAX)
    return score


def bump_importance(key, amount=1.0):
    global _importance_dirty
    score = decayed_importance_score(key) + amount
    if IMPORTANCE_MAX > 0:
        score = min(score, IMPORTANCE_MAX)
    importance_scores()[key] = {"score": score, "date": current_date().isoformat()}
    _importance_dirty += 1
    if IMPORTANCE_FLUSH_EVERY <= 1 or _importance_dirty >= IMPORTANCE_FLUSH_EVERY:
        flush_importance()


def importance_value(key):
    return decayed_importance_score(key)


EXPERIENCE_PATH = Path(os.environ.get("EXPERIENCE_PATH", str(ROOT / "hermes_experience.jsonl")))
PORT = 8000
BLOCK_SIZE = ac.BLOCK_SIZE
RECONSOLIDATION_ENABLED = os.environ.get("RECONSOLIDATION", "1") != "0"
IMPORTANCE_SEEDING = os.environ.get("IMPORTANCE_SEEDING", "1") != "0"

checkpoint = torch.load(CHECKPOINT_PATH, map_location="cpu", weights_only=False)
# width is an architecture hyperparameter stored only in the weight shapes: auto-detect it
# so scaled checkpoints load without a matching N_EMBD env var. explicit env still wins
_tok_weight = checkpoint.get("model_state", {}).get("tok_emb.weight")
if _tok_weight is not None and "N_EMBD" not in os.environ and _tok_weight.shape[1] != ac.N_EMBD:
    ac.N_EMBD = int(_tok_weight.shape[1])
meta = checkpoint["meta"]
stoi = meta["stoi"]
itos = meta["itos"]
model = ac.TinyConvGqaNextMemory(
        meta["vocab_size"],
        memory_dim=checkpoint.get("memory_dim", 32),
        alpha_scale=checkpoint.get("alpha_scale", 0.001),
        theta_scale=checkpoint.get("theta_scale", 0.1),
        adaptive=checkpoint.get("adaptive", False),
        token_key=checkpoint.get("token_key", False),
        memory_after_attention=checkpoint.get("memory_after_attention", False),
        ngram_key=checkpoint.get("ngram_key", False),
        trigram_key=checkpoint.get("trigram_key", False),
        token_value=checkpoint.get("token_value", False),
        sparse_key=checkpoint.get("sparse_key", False),
        random_key_dim=checkpoint.get("random_key_dim", 0),
        multiscale_key=checkpoint.get("multiscale_key", False),
        sparse_order=checkpoint.get("sparse_order", 2),
        hybrid_key=checkpoint.get("hybrid_key", False),
        repeat_key=checkpoint.get("repeat_key", False),
        copy_dim=checkpoint.get("copy_dim"), context_key=checkpoint.get("context_key", False), length_key=checkpoint.get("length_key", False), token_lengths=[len(itos[i]) for i in range(meta["vocab_size"])], copy_cache=checkpoint.get("copy_cache", False), cache_gate=checkpoint.get("cache_gate", False), hidden_key=checkpoint.get("hidden_key", False), hidden_key_dim=checkpoint.get("hidden_key_dim"), split_key_score=checkpoint.get("split_key_score", False), memory_kind=checkpoint.get("memory_kind", "fast"),
    )
model.load_state_dict(checkpoint["model_state"], strict=False)
model.eval()
# inference-time retrieval sharpness override for interference experiments (Q23)
if os.environ.get("HIDDEN_BETA_SCALE"):
    _hidden_beta = float(os.environ["HIDDEN_BETA_SCALE"])
    for block in model.blocks:
        if hasattr(block, "hidden_beta_scale"):
            block.hidden_beta_scale = _hidden_beta
if os.environ.get("CROWD_BETA_FACTOR"):
    _crowd_beta = float(os.environ["CROWD_BETA_FACTOR"])
    for block in model.blocks:
        if hasattr(block, "crowd_beta_factor"):
            block.crowd_beta_factor = _crowd_beta
if os.environ.get("COPY_DEDUPE") == "0":
    for block in model.blocks:
        if hasattr(block, "copy_dedupe"):
            block.copy_dedupe = False
# continuation chaining: inference-time fix for shared-prefix copy interference (Q23, research-log #34)
for block in model.blocks:
    if hasattr(block, "copy_chain_boost"):
        block.copy_chain_boost = float(os.environ.get("COPY_CHAIN_BOOST", "2.0"))
    if hasattr(block, "copy_direct_boost"):
        block.copy_direct_boost = float(os.environ.get("COPY_DIRECT_BOOST", "16.0"))
        block.copy_direct_threshold = float(os.environ.get("COPY_DIRECT_THRESHOLD", "0.5"))
        block.copy_direct_hidden_min = float(os.environ.get("COPY_DIRECT_HIDDEN_MIN", "0.18"))
    if hasattr(block, "copy_episode_compaction"):
        block.copy_episode_eviction = os.environ.get("COPY_EPISODE_EVICTION", "1") != "0"
        block.copy_episode_compaction = os.environ.get("COPY_EPISODE_COMPACTION", "1") != "0"
        block.copy_rewrite_boost = float(os.environ.get("COPY_REWRITE_BOOST", "1"))
        block.copy_episode_eos_token_id = stoi.get(meta.get("eos", "◆"), -1)
        block.copy_episode_prompt_end_token_id = stoi.get("は？\n応答: ", -1)
        block.copy_episode_prompt_start_token_id = stoi.get("ユーザー: ", -1)
        block.copy_episode_separator_token_id = stoi.get("\n", -1)
QUERY_UPDATE = checkpoint.get("query_update", True)

memory_lock = Lock()
request_lock = Lock()
memory_state = None
if MEMORY_PATH.exists():
    saved = torch.load(MEMORY_PATH, map_location="cpu", weights_only=False)
    memory_state = (saved["memory"], saved["momentum"])

onnx_driver = "uninitialized"


def get_onnx_driver():
    global onnx_driver
    if onnx_driver == "uninitialized":
        try:
            if os.environ.get("ONNX_INFERENCE", "1") != "0":
                import onnx_inference
                session, _exportable = onnx_inference.build_session(model)
                onnx_driver = onnx_inference.OnnxCopyDriver(model, session)
            else:
                onnx_driver = None
        except Exception as exc:
            print(f"ONNX_INFERENCE requested but driver build failed: {exc}")
            onnx_driver = None
    return onnx_driver


def clone_part(value):
    if torch.is_tensor(value):
        return value.clone()
    if isinstance(value, tuple):
        return tuple(clone_part(part) for part in value)
    return value


def encode(text):
    import tokutil
    return tokutil.encode(text, stoi) or [stoi.get(chr(10), 0)]


def decode(ids):
    import tokutil
    return tokutil.decode(ids, itos)


def chunks(values, size):
    # overlap one token because chunk position 0 has no previous-token key to write
    for start in range(0, len(values), size - 1):
        yield values[start:start + size]


@torch.no_grad()
def update_memory(ids, state, semantic_update=True, copy_write_force=False):
    for chunk in chunks(ids, BLOCK_SIZE):
        x = torch.tensor([chunk], dtype=torch.long)
        _, state = model(x, memory_state=state, update_memory=True, return_memory_state=True, semantic_update=semantic_update, copy_write_force=copy_write_force, write_only=True)
    return state


def cache_has_tokens(state, token_ids):
    if state is None or not token_ids:
        return False
    mem_c = state[0][1]
    if len(mem_c) < 4:
        return False
    cache_ids = mem_c[3][0].tolist()
    needles = [token_ids]
    if len(token_ids) > 1:
        needles.append(token_ids[1:])
    for needle in needles:
        size = len(needle)
        if any(cache_ids[index:index + size] == needle for index in range(len(cache_ids) - size + 1)):
            return True
    return False


def cache_has_prompt(state, prompt_ids):
    return cache_has_tokens(state, prompt_ids)


USER_FACT_PREFIX = "user:"


def user_fact_key(topic):
    return USER_FACT_PREFIX + topic


def personal_fact_key_name(name):
    # single-user memory: a leading 私の/うちの on a fact key is redundant. stripping it at both
    # write and query keeps `私の誕生日はX` and `誕生日はいつ？` on the same key
    return re.sub(r"^(?:私|うち)の", "", name)


def fact_surface_topic(topic):
    return topic[len(USER_FACT_PREFIX):] if topic.startswith(USER_FACT_PREFIX) else topic


def canonical_fact_text(topic, aspects):
    topic = fact_surface_topic(topic)
    return f"ユーザー: 好きな{topic}は？" + chr(10) + f"応答: {'と'.join(aspects)}です。◆" + chr(10)


def canonical_fact_importance_key(text, topic):
    for key in (user_fact_key(topic), topic):
        aspects = knowledge_index.get(key)
        if aspects and canonical_fact_text(key, aspects) == text:
            return "fact:" + key
    return "fact:" + topic


def canonical_memory_importance(text):
    if not text:
        return 0.0
    fact = re.match(r"ユーザー: 好きな([^は？\n]{1,20})は？\n応答: ", text)
    if fact:
        return importance_value(canonical_fact_importance_key(text, fact.group(1)))
    event = re.match(r"ユーザー: (?:" + QUERY_SUBJECT_PATTERN + r"の)?([^は？\n]{1,15})の経験は？\n応答: ", text)
    if event:
        return importance_value("event:" + event.group(1))
    time_event = re.match(r"ユーザー: (" + EVENT_TIME_PATTERN + r")(?:" + QUERY_SUBJECT_PATTERN + r"は)?(?:何をした？|何をする？)\n応答: ", text)
    if time_event:
        return importance_value("time:" + canonical_time_word(time_event.group(1)))
    return 0.0


def seed_copy_episode_access(state, token_ids, score):
    if state is None or score <= 0:
        return
    mem_c = state[0][1]
    if len(mem_c) < 5:
        return
    block = next((block for block in model.blocks if hasattr(block, "copy_episode_segments")), None)
    if block is None:
        return
    cache_ids = mem_c[3][0].tolist()
    access = mem_c[4][0]
    for needle in (token_ids, token_ids[1:]):
        size = len(needle)
        positions = [index for index in range(len(cache_ids) - size + 1) if cache_ids[index:index + size] == needle]
        if not positions:
            continue
        position = positions[-1]
        for start, end in block.copy_episode_segments(mem_c[3]):
            if start <= position < end:
                access[start:end] = torch.maximum(access[start:end], torch.tensor(float(score), dtype=access.dtype))
                return
        return


@torch.no_grad()
def reconsolidate_text(text, importance=0.0):
    global memory_state
    ids = encode(text)
    with memory_lock:
        if cache_has_tokens(memory_state, ids):
            return False
        state = update_memory(ids, memory_state, semantic_update=False, copy_write_force=True)
        if IMPORTANCE_SEEDING:
            seed_copy_episode_access(state, ids, importance)
        memory_state = (clone_part(state[0]), clone_part(state[1]))
        # no disk save: reconsolidated entries are derived from the persistent indices,
        # so a cold process re-encodes them on first use. saving here cost ~38ms per query
    return True


def reconsolidate_topic(topic):
    aspects = knowledge_index.get(topic)
    if not aspects:
        return False
    return reconsolidate_text(canonical_fact_text(topic, aspects), importance_value("fact:" + topic))


def reconsolidate_experience(topic, subject_query=None, events=None):
    events = experience_index.get(topic) if events is None else list(events)
    if not events:
        return False
    if subject_query is not None:
        expected = canonical_subject_query(subject_query)
        events = [event for event in events if (event_subject(event) or "") == expected]
    if not events:
        return False
    return reconsolidate_text(canonical_event_text(topic, events, subject_query), importance_value("event:" + topic))


def reconsolidate_time_events(time_word, future=False, subject_query=None):
    events = events_for_time(time_word, subject_query, future=future)
    if not events:
        return False
    return reconsolidate_text(canonical_time_event_text(time_word, events, future, subject_query), importance_value("time:" + time_word))


@torch.no_grad()
def generate(prompt, max_tokens=120, temperature=0.8, memory_text=None, return_finish_reason=False):
    global memory_state
    prompt_ids = encode(prompt)
    with memory_lock:
        state = memory_state
        generated = []
        context = list(prompt_ids)
        episode_prompt_ids = prompt_ids
        # tokenizer merges can hide the final user-turn boundary inside a longer token; slice text before encoding
        user_start = prompt.rfind("ユーザー: ")
        if user_start >= 0:
            episode_prompt_ids = encode(prompt[user_start:])
        episode_boost = float(os.environ.get("COPY_EPISODE_PROMPT_BOOST", "4.0"))
        exact_match = None
        episode_result = ac.prompt_episode_bias(
            state, episode_prompt_ids, stoi.get(meta.get("eos", "◆")), episode_boost, return_match=True
        )
        if episode_result is not None:
            episode_bias, exact_match = episode_result
        else:
            episode_bias = None
        span_match = None
        if episode_bias is None:
            span_result = ac.prompt_span_episode_bias(
                state, episode_prompt_ids, stoi.get(meta.get("eos", "◆")), episode_boost, stoi.get("は？\n応答: "), return_match=True
            )
            if span_result is not None:
                episode_bias, span_match = span_result
                boundary_ids = {stoi[x] for x in ("は", "と", "に", "は？\n応答: ", "？\n応答: ", "\n応答: ") if x in stoi}
                if not ac.span_match_is_complete(episode_prompt_ids, span_match, boundary_ids):
                    episode_bias = None
                    span_match = None
        require_copy_match = (
            os.environ.get("COPY_REQUIRE_EPISODE_MATCH", "1") != "0"
            and decode(episode_prompt_ids).endswith("？\n応答: ")
        )
        for block in model.blocks:
            if hasattr(block, "copy_chain_boost"):
                block.copy_episode_bias = episode_bias
                block.copy_direct_byte_token_ids = ac.byte_token_ids(itos)
                block.copy_require_episode_match = require_copy_match
            if hasattr(block, "chain_prev_batched"):
                block.chain_prev_batched = None
        exact_lock = exact_match is not None and os.environ.get("COPY_EPISODE_EXACT_LOCK", "1") != "0"
        if exact_lock:
            for block in model.blocks:
                if hasattr(block, "chain_prev_batched"):
                    block.chain_prev_batched = exact_match["answer_start"]
        elif span_match and span_match["matches"] == 1 and os.environ.get("COPY_EPISODE_SPAN_LOCK", "1") != "0":
            for block in model.blocks:
                if hasattr(block, "chain_prev_batched"):
                    block.chain_prev_batched = span_match["answer_start"]
        chain_block = next((b for b in model.blocks if hasattr(b, "direct_chain_token")), None)
        direct_episode = None
        hit_eos = False
        if not QUERY_UPDATE and chain_block is not None and state is not None and hasattr(chain_block, "direct_chain_episode"):
            direct_episode = chain_block.direct_chain_episode(state[0][1], max_tokens, stoi.get(meta.get("eos", "◆"), -1))
            if direct_episode is not None:
                direct_ids, hit_eos = direct_episode
                generated.extend(direct_ids)
                context.extend(direct_ids)
        for _ in range(0 if direct_episode is not None else max_tokens):
            x = torch.tensor([context[-BLOCK_SIZE:]], dtype=torch.long)
            direct_id = None
            if not QUERY_UPDATE and chain_block is not None and state is not None:
                direct_id = chain_block.direct_chain_token(state[0][1])
            if direct_id is None:
                driver = get_onnx_driver() if not QUERY_UPDATE else None
                if driver is not None and state is not None:
                    logits = driver.forward_step(list(x[0].tolist()), state, episode_bias, require_copy_match)
                else:
                    logits = model(x, memory_state=state, update_memory=QUERY_UPDATE, last_only=not QUERY_UPDATE)
            if direct_id is not None:
                next_id = direct_id
            elif temperature <= 0.01:
                next_id = int(torch.argmax(logits[:, -1, :]))
            else:
                logits = logits[:, -1, :] / max(temperature, 1e-5)
                probs = F.softmax(logits, dim=-1)
                next_id = torch.multinomial(probs, num_samples=1).item()
            if meta.get("eos") and next_id == stoi.get(meta["eos"]):
                hit_eos = True
                break
            generated.append(next_id)
            context.append(next_id)
        if memory_text is None:
            write_ids = prompt_ids + generated
            if meta.get("eos") and meta["eos"] in stoi:
                write_ids = write_ids + [stoi[meta["eos"]]]
        elif memory_text == "":
            write_ids = []
        else:
            write_ids = encode(memory_text)
        canonical_memory = memory_text is not None and (
            memory_text.startswith("ユーザー: 好きな")
            or "の経験は？\n応答: " in memory_text
            or "何をした？\n応答: " in memory_text
            or "何をする？\n応答: " in memory_text
        )
        if write_ids:
            state = update_memory(write_ids, state, copy_write_force=canonical_memory)
            if canonical_memory and IMPORTANCE_SEEDING:
                seed_copy_episode_access(state, write_ids, canonical_memory_importance(memory_text))
        if state is not None and write_ids:
            memory_state = (clone_part(state[0]), clone_part(state[1]))
            atomic_torch_save({"memory": memory_state[0], "momentum": memory_state[1]}, MEMORY_PATH)
    finish_reason = "stop" if (hit_eos or len(generated) < max_tokens) else "length"
    if return_finish_reason:
        return decode(generated).strip(), len(prompt_ids), len(generated), finish_reason
    return decode(generated).strip(), len(prompt_ids), len(generated)


def message_content(message):
    content = message.get("content", "")
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    content = content.strip()
    if content.endswith("?"):
        return content[:-1] + "？"
    if content.endswith(("!", "！")):
        return content[:-1] + "。"
    return content


EVENT_UNCERTAIN_LEAD = r"(?:たぶん|多分|たしか(?!な|に)|もしかして|もしかしたら|おそらく)"
UNCERTAIN_FACT_RE = re.compile(r"^(?:" + EVENT_UNCERTAIN_LEAD + r")[、]?|(?:は|って)" + EVENT_UNCERTAIN_LEAD)
GENERIC_FACT_RE = re.compile(r"(?P<name>(?!好きな)[^は？\s、。]{1,15}?)(?:とは|は|って)(?P<value>[^。？、]{1,30})(?:ですよ|です|だよ|だ|である)[。]?(?=[。、]|$)|(?P<name2>(?!好きな)[^は？\s、。]{1,15}?)は(?P<value2>[^。？、]{1,30})で[、。]|(?P<name3>(?!好きな)[^は？\s、。]{1,15}?)(?:は|って)(?P<value3>[^。？、]{1,30}?い)(?=[。、]|$)")
CORRECTION_PREFIX_RE = re.compile(r"^(?:(?:いや|違う|違います|訂正|本当は|やっぱり|やっぱ|ごめん|すみません|間違えた|まちがえた|嘘|うっそー|うっそ|うそ)[、。:：\s]*)+(?P<rest>.+)$")
DECISION_CANCEL_PREFIX_RE = re.compile(r"^(?:(?:やっぱり|やっぱ|結局)[、。:：\s]*)+(?P<rest>.+)$")
FAVORITE_FACT_RE = re.compile(r"好きな([^は？]{1,20}?)(?:は|って)([^。？、]{1,30})")


def favorite_fact_parts(content):
    stripped = content.strip()
    if stripped.endswith("。"):
        stripped = stripped[:-1]
    # single-user memory: `私の好きな色は青` is the same favorite fact as `好きな色は青`.
    # without stripping here it fell through to the generic path and stored key `好きな色`
    # while queries look up `user:色` — a written memory that can never be retrieved (lying-class)
    stripped = re.sub(r"^(?:私|うち)の", "", stripped)
    correction_prefix = CORRECTION_PREFIX_RE.match(stripped)
    if correction_prefix:
        stripped = correction_prefix.group("rest")
        if stripped.endswith("。"):
            stripped = stripped[:-1]
    stripped = strip_hearsay_particle(stripped)
    if re.search(r"けど|のに|ので", stripped):
        return None
    stripped = re.sub(r"な(?:ん|の)(だ|です)$", lambda m: m.group(1), stripped)
    match = FAVORITE_FACT_RE.fullmatch(stripped)
    if not match:
        return None
    value = match.group(2)
    if value in ("何", "なに", "なん", "誰", "どこ", "いつ", "どれ"):
        return None
    # interrogative-shaped values (`何だっけ`/`何かな`/`誰なの`) are recall questions, never
    # fact values — without this `好きな色って何だっけ` canonicalizes into a fact WRITE with
    # the question itself as the stored value (the interrogative-capture bug class)
    if re.fullmatch(r"(?:何|なに|なん|誰|どこ|いつ|どれ|どんな)(?:だっけ(?:か)?|かな|なの|ですか|か)?", value):
        return None
    if re.search(r"(?:と思う|と思います|かもしれない|かも|けど|けれど|がいい)", value):
        return None
    # terminal かな/かしら is self-directed uncertainty (`好きな食べ物はカレーかな`) — storing
    # the value asserts as fact what was offered as a guess, and the marker fuses into the
    # stored surface (`カレーかなです`). end-anchored so かなしい/かなり mid-word are safe
    if re.search(r"(?:かな|かしら)[。!！]?$", value):
        return None
    for copula in ("ですよ", "である", "です", "だよ", "だ"):
        if value.endswith(copula):
            value = value[:-len(copula)]
            break
    return (match.group(1), value) if value else None


COPULALESS_NOUN_FACT_RE = re.compile(r"(?P<name>(?!好きな)[^は？\s、。]{1,15}?)(?:とは|は|って)(?P<value>[^。？、]{1,30})")
# trailing ん covers the nasal-stem verb fragment (`母は読んだ`/`母は読んだって` → garbage fact
# `母=読ん`): godan む/ぶ/ぬ past splits into stem+ん+だ. katakana ン (パン/マフィン) is a
# different character and stays a valid value. `なん` is the explanatory copula fragment
# (`XはYなんだ`) — the write flow normalizes it away before extraction, so it must pass here
COPULALESS_NOUN_VERB_ENDINGS = ("ました", "でした", "ません", "ない", "ている", "ていた", "てる", "ます", "た", "だ", "い", "る", "う", "く", "ぐ", "す", "つ", "ぬ", "ぶ", "む")


def copulaless_noun_fact_parts(content):
    stripped = strip_hearsay_particle(strip_trailing_noise(content.strip()))
    # `実は` is not a correction (is_correction must stay narrow) but it is a content-free
    # interjection — without stripping it the `は` splits the fact as key `実` + garbage aspect
    stripped = re.sub(r"^(?:実は|正直|ところで|ちなみに|そういえば)[、]?", "", stripped)
    # naming/reporting quotative `ミケっていう`/`ミケという`: the quotative frames the same fact,
    # so strip it rather than losing the write to the verb-ending guard
    stripped = re.sub(r"(?:っていう|って言う|という|と言う)(?:の)?。?$", "", stripped)
    if re.search(r"けど|のに|ので", stripped):
        return None
    if stripped.endswith("。"):
        stripped = stripped[:-1]
    correction_prefix = CORRECTION_PREFIX_RE.match(stripped)
    if correction_prefix:
        stripped = correction_prefix.group("rest")
        if stripped.endswith("。"):
            stripped = stripped[:-1]
    # sentence-final `はず` is inference, not a copula. guard before the regex can split
    # at its `は` and invent a fact like `昨日映画を見た=ず`
    if re.search(r"はず(?:です|だ)?$", stripped):
        return None
    match = COPULALESS_NOUN_FACT_RE.fullmatch(stripped)
    if not match:
        return None
    value = match.group("value")
    if re.search(r"(?:と思う|と思います|かもしれない|かも|けど|けれど|がいい|らしい|はず)", value):
        return None
    # count clefts (`泳いだのは5回だけ`) are occurrence claims/corrections, never noun aspects
    if match.group("name").endswith("の") and re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)回(?:だけ|のみ)?", value):
        return None
    # without morphology a copula-less noun and a verb/adjective sentence are ambiguous;
    # accept only values that do not end in common verb/adjective forms. precision beats recall here
    if value.endswith(COPULALESS_NOUN_VERB_ENDINGS) or value.endswith(("ね", "よ", "な", "わ", "ぞ", "ぜ", "の")) or value in ("何", "なに", "誰", "どこ", "どれ", "いつ") or "を" in value:
        return None
    # nasal-stem verb fragment (`読ん`/`飲ん`/`遊ん`): a hiragana ん-final value that is not the
    # explanatory `なん` copula fragment is never a real noun aspect
    if value.endswith("ん") and not value.endswith("なん") and re.fullmatch(r"[ぁ-ん一-龯]{1,10}ん", value):
        return None
    # conditional fragment (`母は読めば` → garbage fact `母=読めば`): a hiragana ば-final value
    # is the ba-conditional, never a noun aspect
    if value.endswith("ば") and re.fullmatch(r"[ぁ-ん一-龯]{1,10}ば", value):
        return None
    # modal auxiliary fragments (`母は読むべき`/`母は読むつもり` → garbage facts): a verb clause
    # carrying べき/つもり is never a noun aspect
    if re.search(r"[うくぐすつぬぶむる](?:べき|つもり)$", value):
        return None
    if volatile_time_fact_topic(match.group("name")):
        return None
    return (personal_fact_key_name(match.group("name")), value) if value else None


PREFERENCE_PREDICATES = ("好き", "嫌い", "大好き", "大嫌い", "苦手")


def negative_fact_value(value):
    if value.endswith(("危ない", "少ない")):
        return False
    return value.endswith("ない")


def volatile_time_fact_topic(name):
    return bool(
        re.fullmatch(EVENT_TIME_PATTERN, name)
        or re.fullmatch(r"(?:今週|来週|再来週)(?:の)?[月火水木金土日]曜日", name)
    )


def strip_hearsay_particle(text):
    # sentence-final って/だって is casual emphasis/hearsay, not part of the fact. without this
    # `東京は日本の首都だって` stored the broken aspect `日本の首都だって` and answered `...だってです。`
    return re.sub(r"(?:だ)?って[。]?$", "", text)


def generic_fact_parts(text):
    pre_strip = strip_trailing_noise(text)
    text = strip_hearsay_particle(pre_strip)
    # same interjection corruption as the copulaless path: `実は猫はかわいい` otherwise keys as `実`
    text = re.sub(r"^(?:実は|正直|ところで|ちなみに|そういえば)[、]?", "", text)
    # contrastive/causal trailing clauses (`けど/のに/ので`) need clause-level semantics;
    # without it `かわいいけど犬もかわいい` becomes one garbage aspect. reject, never corrupt
    if re.search(r"けど|のに|ので", text):
        return []
    parts = []
    for clause in GENERIC_FACT_RE.finditer(text):
        name = clause.group("name") or clause.group("name2") or clause.group("name3")
        value = clause.group("value") or clause.group("value2") or clause.group("value3")
        # te-form continuity steal (`電車止まってて会社休んだ`): the quotative って of the topic
        # marker is indistinguishable from a godan te-form, and when the verb continues into the
        # て/で-auxiliary the "value" starts with bare て/で — real fact values never do. storing
        # the split would corrupt knowledge with a non-word key and a fragment value (lying-class)
        if value and value[:1] in ("て", "で") and (name + "って" + value) in text:
            continue
        # verb-clause value corruption (`昨日計測館に行って映画を見て本を読んだ`): the quotative
        # って split inside a te-form chain stores the garbage fact `昨日計測館に行=映画を見て本を
        # 読ん` — mid-verb key, fragment value, and the event itself never indexed (write-ack
        # lying + knowledge pollution). fact values are noun/adjective predicates and never
        # carry the object particle を — its presence proves the value is a verb clause
        if value and "を" in value:
            continue
        # godan te-form steal without objects (`昨日歩いて走って泳いだ` → garbage fact
        # `昨日歩いて走=泳い`): the intransitive chain carries no を so the object-particle
        # guard passes, but `走`+`って` is the te-form of 走る — a real fact topic never ends
        # in a verb stem whose って continues into a clause chain
        if value and any((name + "って").endswith(te) for te in ACTIVITY_TE_ACTIONS if te.endswith("って")):
            continue
        # godan ぐ/む/ぶ/ぬ-verb past copula steal (`母は泳いだ`/`母は読んだ` → garbage fact
        # `母=泳い`/`母=読ん`): the bare copula だ reading splits the past tense `いだ`/`んだ` into
        # value+だ. i-adjectives never take bare だ and い/ん-ending nouns are practically
        # nonexistent, so such a value before a trailing だ is always the verb past, not a fact
        if value and re.fullmatch(r"[ぁ-ん一-龯]{1,8}[いん]", value) and not value.endswith("なん") and text.rstrip("。").endswith(value + "だ"):
            continue
        # hearsay-strip fragment (`母は泳いだって`/`母は読んだって` → strip だって → garbage fact
        # `母=泳い`/`母=読ん`): the verb stem is kanji + a single trailing い/ん. the guard must
        # NOT fire on bare adjectives (`母は強い`/`母は弱い` — same kanji+い shape but legitimate
        # aspects): the fragment arises only when the PRE-STRIP input carried the past-tense
        # だって the strip removed — bare adjective inputs never do
        if value and re.fullmatch(r"[一-龯]{1,6}[いん]", value) and (name + "は" + value) in text and pre_strip.rstrip("。").endswith("だって"):
            continue
        # desire-form steal (`母は読みたい` → garbage fact `母=読みたい`): a hiragana たい-final
        # value is the verb desire auxiliary, never an aspect noun — i-adjectives never end in たい
        if value and re.search(r"[ぁ-ん]たい$", value):
            continue
        # desire/imperative auxiliary fragments (`母は読んでほしい`/`母は読んでください` → garbage
        # facts): the てほしい/てください auxiliaries end in い and pass the adjective alternative
        if value and re.search(r"(?:ほしい|ください)$", value):
            continue
        if (
            not personal_fact_key_name(name).startswith("好きな")
            and value not in PREFERENCE_PREDICATES
            and not negative_fact_value(value)
            and not volatile_time_fact_topic(name)
        ):
            parts.append((personal_fact_key_name(name), value))
    return parts


def is_fact_write(content):
    # interrogatives are not writes: `犬は何ですか？` matches the write shape as a substring
    # and would otherwise corrupt the knowledge with the question word as an aspect
    # delete-intent shapes (`最後のは嘘`/`昨日のは嘘`) are never facts either: when the
    # correction pipeline cannot resolve them (empty memory, ambiguous target) the input
    # falls through here and would store the garbage fact `最後の=嘘` — acking a retraction
    # that never happened while polluting the knowledge index
    if BARE_DELETE_RE.fullmatch(content.strip()) or DATE_TOPIC_DELETE_RE.fullmatch(content.strip()) or DATE_DELETE_RE.fullmatch(content.strip()) or BARE_MULTI_DELETE_RE.fullmatch(content.strip()) or BARE_DELETE_ALL_RE.fullmatch(content.strip()):
        return False
    stripped = content.strip()
    if stripped.endswith(("？", "?", "か")):
        return False
    # recall/interrogative markers are never fact statements even without a question mark:
    # `誕生日はいつだっけ` would otherwise be stored as the garbage fact 誕生日=いつだっけ
    if re.search(r"(?:だっけ|っけか|っけ|かな)[。]?$", stripped):
        return False
    if re.search(r"は(?:いつ|何|なに|誰|だれ|どこ|どう|なぜ)(?:だっけ|っけ|かな|ですか|なの|)?[。]?$", stripped):
        return False
    if FACT_QUERY_RE.fullmatch(stripped):
        return False
    if UNCERTAIN_FACT_RE.search(stripped):
        return False
    if re.search(r"はず(?:です|だ)?。?$", stripped):
        return False
    # time-word/weekday subjects cannot bear attribute facts — `日曜は美容院` is a plan
    # report, not the nonsense fact "Sunday is a beauty salon". when the event/plan path
    # rejects the noun (place-noun discrimination is design-level), storing it as a fact
    # pollutes knowledge AND echoes a confabulated confirmation — strictly worse than
    # honest-None. valid time-state writes (`明日は休み`) are claimed by the event path
    # upstream and never reach here
    if re.match(r"^(?:[月火水木金土日]曜(?:日)?|" + "|".join(EVENT_TIME_WORDS) + r")は", stripped):
        return False
    favorite_probe = CORRECTION_PREFIX_RE.match(stripped)
    favorite_probe_text = favorite_probe.group("rest") if favorite_probe else stripped
    if favorite_probe_text.strip().startswith("好きな"):
        return bool(favorite_fact_parts(stripped))
    return bool(favorite_fact_parts(stripped) or copulaless_noun_fact_parts(stripped) or generic_fact_parts(stripped))


def is_correction(content):
    # bare `嘘`/`うそ` ("just kidding") is a delete correction for the user's own adjacent
    # write; the lookahead blocks content uses like `嘘ついた` where 嘘 is the topic
    # hesitation fillers (`えっと、違う`/`あのー、嘘`) precede the correction marker in real
    # speech; the comma makes them unambiguous. strip before both correction tests or the
    # retraction never reaches the pipeline and the retracted memory keeps being reported
    uso_gate = re.sub(r"^(?:(?:あれ|あら|あのー?|えーっと|えっと|えーと|うーん|んー|やっぱり|やっぱ|あ|ああ|え|ええ)[、，])+", "", content.strip())
    if re.match(r"^(?:嘘|うっそー|うっそ|うそ)(?![ぁ-んァ-ン一-龥々])", uso_gate):
        return True
    if BARE_DELETE_RE.fullmatch(uso_gate) or DATE_TOPIC_DELETE_RE.fullmatch(uso_gate) or DATE_DELETE_RE.fullmatch(uso_gate) or BARE_MULTI_DELETE_RE.fullmatch(uso_gate) or BARE_DELETE_ALL_RE.fullmatch(uso_gate):
        return True
    return bool(re.match(r"^(いや|違う|違います|訂正|本当は)[、。:：]?\s*", uso_gate))


EVENT_TIME_WORDS = ("昨日朝方", "今朝方", "明日朝方", "朝方", "昨日", "さくじつ", "ほんじつ", "今日", "今朝", "今晩", "今夜", "昨晩", "昨夜", "きのう", "きょう", "あした", "あさって", "おととい", "ついさっき", "今さっき", "さっき", "先ほど", "さきほど", "夕べ", "今から", "大晦日", "この間", "このあいだ", "この前", "先日", "先々週", "一昨年", "先週末", "先週", "先月", "去年", "今年", "来年", "最近", "一昨日", "明日", "明後日", "来週末", "来週", "来月", "今週末", "今週", "今月", "再来週", "再来月", "先々月")
ABSOLUTE_EVENT_DATE_PATTERN = r"(?:[0-9]{4}年)?[0-9]{1,2}月[0-9]{1,2}日(?:に)?"
EVENT_TIME_PATTERN = "(?:(?:去年|今年|来年)の(?:春|夏|秋|冬)(?:に)?|(?:[0-9]{4}年)?[0-9]{1,2}月(?:[0-9]{1,2}日(?:ごろ|頃)|上旬|中旬|下旬)(?:に)?|(?:先々週|先週|今週|来週|再来週|今度)(?:の)?[月火水木金土日]曜日?(?:に)?|[月火水木金土日]曜日?(?:(?:の(?:午前中|午前|午後|朝|昼|夜|夕方|晩))(?:に|は)?|(?:に|は))|" + "|".join(EVENT_TIME_WORDS) + r"|[0-9]{1,2}日に|[0-9]+日前|[一二三四五六七八九十]日前|[0-9]+日後|[一二三四五六七八九十]日後|[0-9]+週間後|[一二三四五六七八九十]週間後|" + ABSOLUTE_EVENT_DATE_PATTERN + ")"


# shortcut: simple past-tense "XをYました/した/た/だ" events plus leading adjunct chains.
# bare と is accepted only for a small companion lexicon; other noun+と stays part of a compound object.
EVENT_COUNT_NUMBER_CORE = r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)"
EVENT_NUMERIC_QUANTITY_CORE = r"(?:" + EVENT_COUNT_NUMBER_CORE + r"回|(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:人前|時間半|時間|分間|分半|杯|分|週間|日間|ヶ月間|か月間|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|匹|本|冊|枚|丁|袋|曲|羽|頭|台|軒|隻|足|話|ページ|章|巻|行|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)|(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m))"
EVENT_ATTRIBUTIVE_MEASURE_CORE = r"(?:[0-9]+(?:万|千)?|[一二三四五六七八九十百千万]+)(?:ページ|グラム|キログラム|リットル|ミリリットル|センチメートル|メートル|キロメートル|キロ|km|cm|mm|kg|g|ml|cc|カロリー|kcal|円)"
EVENT_QUANTITY_CORE = r"(?:たくさん|いっぱい|少し|かなり|とても|すごく|めちゃくちゃ|めっちゃ|めちゃ|早く|はやく|速く|遅くまで|遅く|おそく|ゆっくり|ぐっすり|そっと|こっそり|急いで|きっちり|お腹いっぱい|腹いっぱい|のんびり|ばたばた|じっくり|ぐったり|ざっと|さくっと|ちらっと|軽く|激しく|強く|弱く|長く|短く|深く|浅く|高く|優しく|厳しく|楽しく|嬉しく|悲しく|寂しく|苦しく|悔しく|怖く|忙しく|寒く|暑く|暖かく|温かく|涼しく|一瞬|きっぱり|きちんと|" + EVENT_NUMERIC_QUANTITY_CORE + r")"


EVENT_COMPANION_WORDS = (
    "友達", "友人", "家族", "母", "父", "兄", "姉", "弟", "妹", "彼", "彼女", "先輩", "後輩", "同僚",
    "上司", "部下", "先生", "同級生", "幼なじみ", "親", "祖父", "祖母", "叔父", "叔母", "いとこ", "息子", "娘", "孫", "子供", "子ども", "恋人", "パートナー",
    "親友", "フレンド", "夫", "妻", "彼氏", "クラスメート", "嫁", "旦那", "親父", "義母", "義父", "義姉", "義兄", "義弟", "義妹", "奥さん", "主人", "嫁さん", "うちの人", "カミさん",
    "部長", "課長", "社長", "取引先", "担当者",
    # kanji variants (`幼馴染` — the list already had ひらがな 幼なじみ) and collective
    # relations (`両親`/`兄弟`/`姉妹`/`同期`/`親戚`) — high-frequency in real speech
    "幼馴染", "同期", "両親", "兄弟", "姉妹", "親戚",
    # kanji-form relatives — いとこ was present but the kanji series was not, and
    # leading-companion strips key off this list: `従兄と映画を見た` fused the whole
    # companion into the topic (write-ack corruption)
    "従兄", "従弟", "従姉", "従妹", "義兄", "義弟", "義姉", "義妹", "義父", "義母", "義理の兄", "義理の弟", "義理の姉", "義理の妹",
    # parent-community relations — constant in child-rearing households
    "ママ友", "パパ友", "近所の人", "ご近所さん",
)
EVENT_COMPANION_CORE = r"(?:(?:" + "|".join(EVENT_COMPANION_WORDS) + r")(?:の人|の方)?|[^をは？\s、。でにへと]{1,10}?(?:さん|くん|君|ちゃん))"
EVENT_SUBJECT_PATTERN = r"(?:(?P<subject>" + EVENT_COMPANION_CORE + r")が)?"
EVENT_COMPANION_PATTERN = r"(?:(?P<companion>" + EVENT_COMPANION_CORE + r")と)?"
EVENT_COMPANION_AFTER_PATTERN = r"(?:(?P<companion_after>" + EVENT_COMPANION_CORE + r")と)?"
EVAL_ADJ_LEXICON = r"面白かった|楽しかった|つまらなかった|おいしかった|美味しかった|まずかった|疲れた|難しかった|やさしかった|優しかった|よくなかった|良くなかった|よかった|良かった|無事だった|無事ではなかった|微妙だった|最高だった|最悪だった|ひどかった|やばかった|寒かった|暑かった|熱かった|ぬるかった|暖かった|温かった|涼しかった|重かった|軽かった|きつかった|緩かった|痛かった|かゆかった|苦かった|辛かった|甘かった|酸っぱかった|塩辛かった|うるさかった|静かだった|暗かった|明るかった|長かった|短かった|安かった|高かった|多かった|少なかった|近かった|遠かった|早かった|遅かった|広かった|狭かった|汚かった|綺麗だった|きれいだった"
EVAL_SENSATION_ADJS = ("疲れた", "痛かった", "かゆかった", "寒かった", "暑かった", "熱かった", "ぬるかった", "暖かった", "温かった", "涼しかった", "重かった", "軽かった", "きつかった", "緩かった", "早かった", "遅かった", "忙しかった")
EVAL_ADJ_EXCESS_LEXICON = "|".join(sorted({a[:-3] + "すぎた" for a in EVAL_ADJ_LEXICON.split("|") if a.endswith("かった") and "なかった" not in a}, key=len, reverse=True))
EVAL_ADJ_WRITE_LEXICON = EVAL_ADJ_LEXICON + ("|" + EVAL_ADJ_EXCESS_LEXICON if EVAL_ADJ_EXCESS_LEXICON else "")
EVAL_SENSATION_WRITE_ADJS = EVAL_SENSATION_ADJS + tuple(a[:-3] + "すぎた" for a in EVAL_SENSATION_ADJS if a.endswith("かった"))
EVAL_ADJ_NEGATIVE_LEXICON = "|".join(sorted({a[:-3] + "くなかった" for a in EVAL_ADJ_LEXICON.split("|") if a.endswith("かった") and "なかった" not in a}, key=len, reverse=True))
EVAL_SENSATION_NEGATIVE_ADJS = tuple(a[:-3] + "くなかった" for a in EVAL_SENSATION_WRITE_ADJS if a.endswith("かった"))
EVAL_ADJ_WRITE_LEXICON = EVAL_ADJ_WRITE_LEXICON + ("|" + EVAL_ADJ_NEGATIVE_LEXICON if EVAL_ADJ_NEGATIVE_LEXICON else "")
EVAL_SENSATION_WRITE_ADJS = EVAL_SENSATION_WRITE_ADJS + EVAL_SENSATION_NEGATIVE_ADJS
EVAL_ADJ_CORRECTION_LEXICON = EVAL_ADJ_WRITE_LEXICON
EVENT_CAUSAL_TE_SURFACE = r"(?:(?:とても|すごく|かなり|少し|めちゃくちゃ|めっちゃ|めちゃ))?(?:[^をは？\s、。]{1,12}?くて|疲れて)"
EVENT_PLACE_PATTERN = r"(?:(?P<place>(?!急いで)" + EVENT_CAUSAL_TE_SURFACE + r"|(?!(?:急いで))(?:[^をは？\s、。]{1,15}?(?:と一緒に|にて|へ|に|で|から))*[^をは？\s、。]{1,15}?(?:と一緒に|にて|へ|に|で|から)))?"
MOVEMENT_PAST_ACTIONS = ("行けました", "行けた", "来られました", "来られた", "来れました", "来れた", "帰れました", "帰れた", "会えました", "会えた", "入れました", "入れた", "乗れました", "乗れた", "連れて行きました", "連れて行った", "連れてきました", "連れてきた", "行ってきました", "行ってきた", "行きました", "行った", "来ました", "来た", "帰りました", "帰った", "向かいました", "向かった", "寄りました", "寄った", "着きました", "着いた", "乗りました", "乗った", "会いました", "会った", "入りました", "入った", "入ってきました", "入ってきた", "出ました", "出た", "出かけました", "出かけた")
MOVEMENT_VERB_PAST = "(?:" + "|".join(MOVEMENT_PAST_ACTIONS) + ")"
MOVEMENT_VERB_FUTURE = r"(?:連れて行く|連れて行きます|連れてくる|連れてきます|行ってくる|行ってきます|行く|行きます|来る|来ます|帰る|帰ります|向かう|向かいます|寄る|寄ります|着く|着きます|乗る|乗ります|会う|会います|入る|入ります|出る|出ます|出かける|出かけます)"
MOVEMENT_FUTURE_POLITE_TO_CASUAL = {
    "連れて行きます": "連れて行く", "連れてきます": "連れてくる",
    "行ってきます": "行ってくる", "行きます": "行く",
    "来ます": "来る", "帰ります": "帰る", "向かいます": "向かう",
    "寄ります": "寄る", "着きます": "着く", "乗ります": "乗る",
    "会います": "会う", "入ります": "入る", "出ます": "出る", "出かけます": "出かける",
}
MOVEMENT_FUTURE_POLITE_QUERY_RE = re.compile("(" + "|".join(sorted(MOVEMENT_FUTURE_POLITE_TO_CASUAL, key=len, reverse=True)) + r")か[?？]?$")
EVENT_MOVEMENT_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<topic>[^をは？\s、。]{1,15})(?P<particle>に|へ)(?:も)?(?P<action>" + MOVEMENT_VERB_PAST + r")(?:よね|よ|ね|の)?。?$"
)
EVENT_MOVEMENT_FUTURE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<topic>[^をは？\s、。]{1,15})(?P<particle>に|へ)(?:も)?(?P<action>" + MOVEMENT_VERB_FUTURE + r")(?:よね|よ|ね|の)?。?$"
)
EVENT_MOVEMENT_LATE_COMPANION_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_PLACE_PATTERN
    + r"(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<topic>[^をは？\s、。]{1,15})(?P<particle>に|へ)"
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<action>" + MOVEMENT_VERB_PAST + r")(?:よね|よ|ね|の)?。?$"
)
EVENT_MOVEMENT_LATE_COMPANION_FUTURE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_PLACE_PATTERN
    + r"(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<topic>[^をは？\s、。]{1,15})(?P<particle>に|へ)"
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<action>" + MOVEMENT_VERB_FUTURE + r")(?:よね|よ|ね|の)?。?$"
)
EVENT_MOVEMENT_SOURCE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + r"(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<topic>[^をは？\s、。]{1,15})(?P<particle>から)"
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<action>" + MOVEMENT_VERB_PAST + r")(?:よね|よ|ね|の)?。?$"
)
EVENT_MOVEMENT_SOURCE_FUTURE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + r"(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<topic>[^をは？\s、。]{1,15})(?P<particle>から)"
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<action>" + MOVEMENT_VERB_FUTURE + r")(?:よね|よ|ね|の)?。?$"
)

EVENT_WRITE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?P<quantity_no>の)?)?(?P<topic>[^をは？\s、。]{1,15})を(?P<action>[^。？]{1,30}(?:ました|した|ていない|てない|でいない|でない|た|だ))(?:よね|よ|ね|の)?。?$"
)
EVENT_SURU_WRITE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?P<quantity_no>の)?)?(?P<topic>[^をはがにへ？\s、。]{2,15}?)(?P<action>しました|していない|してない|した)(?:よね|よ|ね|の)?。?$"
)
EVENT_SURU_FUTURE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?P<quantity_no>の)?)?(?P<topic>[^をはがにへ？\s、。]{2,15}?)(?P<action>やります|やる|する|します)。?$"
)
EVENT_DROP_WO_ACTIONS = (
    "見ました", "見た", "観ました", "観た", "食べました", "食べた", "食いました", "食った", "飲みました", "飲んだ", "呑みました", "呑んだ", "吸いました", "吸った", "贈りました", "贈った",
    "読みました", "読んだ", "呼びました", "呼んだ", "書きました", "書いた", "作りました", "作った", "買いました", "買った",
    "聞きました", "聞いた", "使いました", "使った", "洗いました", "洗った", "送りました", "送った",
    "渡しました", "渡した", "開きました", "開いた", "閉めました", "閉めた", "始めました", "始めた",
    "かきました", "かいた",
    "出しました", "出した", "休みました", "休んだ",
    "繰り返しました", "繰り返した", "引き抜きました", "引き抜いた", "やり抜きました", "やり抜いた",
    "耐え抜きました", "耐え抜いた", "追い抜きました", "追い抜いた", "書き抜きました", "書き抜いた",
    "読み抜きました", "読み抜いた", "見届けました", "見届けた", "追い越しました", "追い越した",
    "振り返りました", "振り返った",
    "取り出しました", "取り出した", "吐き出しました", "吐き出した", "運び出しました", "運び出した",
    "持ち出しました", "持ち出した", "掘り出しました", "掘り出した", "追い出しました", "追い出した",
    "貸し出しました", "貸し出した", "差し入れました", "差し入れた", "取り入れました", "取り入れた",
    "受け渡しました", "受け渡した", "引き渡しました", "引き渡した", "打ち消しました", "打ち消した",
    "切り取りました", "切り取った", "読み取りました", "読み取った", "聞き取りました", "聞き取った",
    "書き取りました", "書き取った", "仕切り直しました", "仕切り直した", "塗り直しました", "塗り直した",
    "取り戻しました", "取り戻した", "乗り換えました", "乗り換えた", "着替えました", "着替えた",
    "言い換えました", "言い換えた", "入れ替えました", "入れ替えた", "切り替えました", "切り替えた",
    "塗り替えました", "塗り替えた", "履き替えました", "履き替えた", "張り替えました", "張り替えた",
    "作り替えました", "作り替えた", "投げ込みました", "投げ込んだ", "放り込みました", "放り込んだ",
    "突っ込みました", "突っ込んだ", "埋め込みました", "埋め込んだ", "組み込みました", "組み込んだ",
    "持ち上げました", "持ち上げた", "取り上げました", "取り上げた", "引き上げました", "引き上げた",
    "仕上げました", "仕上げた", "思いつきました", "思いついた",
    "取り消しました", "取り消した", "乾かしました", "乾かした", "残しました", "残した",
    "食べ残しました", "食べ残した", "申し込みました", "申し込んだ", "届けました", "届けた",
    "履きました", "履いた", "着ました", "着た", "思い出しました", "思い出した",
    "やり直しました", "やり直した", "見直しました", "見直した", "書き直しました", "書き直した",
    "読み直しました", "読み直した", "作り直しました", "作り直した", "受け入れました", "受け入れた",
    "切り捨てました", "切り捨てた", "差し出しました", "差し出した",
    "引きました", "引いた",
    "焦がしました", "焦がした", "炊きました", "炊いた",
    "倒しました", "倒した", "集めました", "集めた",
    "受け取りました", "受け取った", "祝いました", "祝った", "あげました", "あげた",
    "連れました", "連れた", "連れて行きました", "連れて行った", "連れてきました", "連れてきた",
    "連れて行ってきました", "連れて行ってきた",
    "持ちました", "持った", "持って行きました", "持って行った", "持ってきました", "持ってきた",
    "持って行ってきました", "持って行ってきた",
    # short potential positives (`映画見れた` class): ら抜き/godan-e forms are
    # unambiguously potential, unlike full られる forms which also encode passive. 取れた/入れた
    # stay excluded: they collide with spontaneous/intransitive and plain transitive readings
    "見れました", "見れた", "買えました", "買えた", "食べれました", "食べれた", "飲めました", "飲めた",
    "読めました", "読めた", "書けました", "書けた", "作れました", "作れた",
    "聞けました", "聞けた", "聴けました", "聴けた", "送れました", "送れた",
    "見逃しました", "見逃した", "揃えました", "揃えた",
    "聞き逃しました", "聞き逃した", "言い逃しました", "言い逃した",
    "干し直しました", "干し直した", "洗い直しました", "洗い直した", "買い直しました", "買い直した",
    "聞き間違えました", "聞き間違えた", "見間違えました", "見間違えた", "書き間違えました", "書き間違えた",
    "言い間違えました", "言い間違えた", "読み間違えました", "読み間違えた", "飲み間違えました", "飲み間違えた",
    "押し間違えました", "押し間違えた", "送り間違えました", "送り間違えた", "取り間違えました", "取り間違えた",
    "数え間違えました", "数え間違えた",
    "見始めました", "見始めた", "読み始めました", "読み始めた",
    "弾き始めました", "弾き始めた", "書き始めました", "書き始めた",
    "食べ始めました", "食べ始めた", "飲み始めました", "飲み始めた",
    "話し始めました", "話し始めた", "歌い始めました", "歌い始めた",
    "作り始めました", "作り始めた", "使い始めました", "使い始めた",
    "言いかけました", "言いかけた", "やりかけました", "やりかけた", "食べかけました", "食べかけた",
    "読みかけました", "読みかけた", "書きかけました", "書きかけた", "飲みかけました", "飲みかけた",
    "作りかけました", "作りかけた",
    "捨てました", "捨てた", "焼きました", "焼いた", "淹れました", "淹れた",
    "入れました", "入れた", "直しました", "直した",
    "やめました", "やめた", "聴きました", "聴いた", "歌いました", "歌った",
    "踊りました", "踊った", "回りました", "回った",
    "走りました", "走った", "泳ぎました", "泳いだ", "登りました", "登った",
    "確認しました", "確認した", "予約しました", "予約した", "注文しました", "注文した", "投稿しました", "投稿した", "比較しました", "比較した", "交換しました", "交換した", "利用しました", "利用した", "片付けました", "片付けた", "もらいました", "もらった",
    "打ちました", "打った", "ひきました", "ひいた",
    "やりました", "やった",
    "干しました", "干した", "返しました", "返した", "提出しました", "提出した", "浴びました", "浴びた", "済ませました", "済ませた",
    "なくしました", "なくした", "逃しました", "逃した", "抜きました", "抜いた", "頼みました", "頼んだ", "取りました", "取った", "忘れました", "忘れた",
    "クリアしました", "クリアした", "撮りました", "撮った", "消しました", "消した", "沸かしました", "沸かした", "覚えました", "覚えた",
    "磨きました", "磨いた", "切りました", "切った", "切らしました", "切らした", "拭きました", "拭いた", "開けました", "開けた", "つけました", "つけた", "受けました", "受けた",
    "払いました", "払った", "下ろしました", "下ろした", "おろしました", "おろした", "測りました", "測った", "染めました", "染めた", "かけました", "かけた",
    "更新しました", "更新した", "練習しました", "練習した", "現像しました", "現像した", "完成しました", "完成した", "弾きました", "弾いた", "描きました", "描いた", "落としました", "落とした", "変えました", "変えた", "壊しました", "壊した", "挫きました", "挫いた", "痛めました", "痛めた", "回しました", "回した", "抜きました", "抜いた",
    "運転しました", "運転した", "貸しました", "貸した", "借りました", "借りた", "畳みました", "畳んだ", "敷きました", "敷いた", "剃りました", "剃った", "降りました", "降りた", "拾いました", "拾った", "キャンセルしました", "キャンセルした", "変更しました", "変更した", "断りました", "断った", "サボりました", "サボった", "漕ぎました", "漕いだ",
    "茹でました", "茹でた", "蒸しました", "蒸した", "炒めました", "炒めた", "煮ました", "煮た", "揚げました", "揚げた", "浸しました", "浸した",
    "取り込みました", "取り込んだ", "掃きました", "掃いた", "絞りました", "絞った", "叩きました", "叩いた",
    "止めました", "止めた", "選びました", "選んだ", "詰めました", "詰めた", "辞めました", "辞めた", "決めました", "決めた",
    # hiragana variants (`昨日カレーたべた` — casual hiragana-only input). `かった` is deliberately
    # excluded: i-adjective past ends in it (`おもしろかった`) and wo-drop would split mid-word into
    # garbage topics — the lying class the curated list exists to prevent
    "たべました", "たべた", "のみました", "のんだ", "よみました", "よんだ", "みました", "みた",
    "うたいました", "うたった", "ききました", "きいた", "つくりました", "つくった",

)
# te-negative completion forms of the drop-wo lexicon (`宿題はやってない`/`レポートは書いてない`):
# te-stems are euphony-dependent and cannot be derived from the past form (`書いた` godan vs
# `見た` ichidan), so enumerated per verb like the intransitive tables
EVENT_DROP_WO_TENEG_TE = {
    "見て", "観て", "食べて", "飲んで", "呑んで", "吸って", "贈って", "読んで", "呼んで", "書いて", "作って", "買って",
    "聞いて", "使って", "洗って", "送って", "渡して", "開いて", "閉めて", "始めて",
    "片付けて", "もらって", "やって", "打って", "干して", "返して", "提出して", "浴びて",
    "なくして", "逃して", "抜いて", "頼んで", "取って", "忘れて", "済ませて",
    "クリアして", "撮って", "消して", "沸かして", "覚えて", "磨いて", "切って", "切らして", "拭いて", "開けて", "つけて", "受けて",
    "払って", "下ろして", "測って", "染めて", "かけて", "出して", "直して", "焦がして", "倒して", "回して", "見逃して",
    "更新して", "練習して", "現像して", "完成して", "弾いて", "描いて", "落として", "変えて",
    "運転して", "貸して", "借りて", "畳んで", "敷いて", "剃って", "降りて", "拾って", "キャンセルして", "変更して", "茹でて", "蒸して", "炒めて", "煮て", "揚げて", "浸して", "取り込んで", "掃いて", "絞って", "叩いて", "止めて", "選んで", "詰めて", "辞めて", "決めて", "入れて", "断って", "捨てて",
    "繰り返して", "引き抜いて", "やり抜いて", "耐え抜いて", "追い抜いて", "書き抜いて", "読み抜いて",
    "見届けて", "追い越して", "振り返って",
    "取り出して", "吐き出して", "運び出して", "持ち出して", "掘り出して", "追い出して", "貸し出して",
    "差し入れて", "取り入れて", "受け渡して", "引き渡して", "打ち消して", "切り取って", "読み取って",
    "聞き取って", "書き取って", "仕切り直して", "塗り直して", "取り戻して", "乗り換えて", "着替えて",
    "言い換えて", "入れ替えて", "切り替えて", "塗り替えて", "履き替えて", "張り替えて", "作り替えて",
    "投げ込んで", "放り込んで", "突っ込んで", "埋め込んで", "組み込んで", "持ち上げて", "取り上げて",
    "引き上げて", "仕上げて", "思いついて",
    "取り消して", "受け取って", "壊して", "乾かして", "残して", "食べ残して", "振り込んで",
    "届けて", "履いて", "着て", "申し込んで", "思い出して", "やり直して", "見直して",
    "書き直して", "読み直して", "作り直して", "受け入れて", "切り捨てて", "差し出して",
}
EVENT_DROP_WO_ACTIONS = EVENT_DROP_WO_ACTIONS + tuple(
    te + suffix for te in sorted(EVENT_DROP_WO_TENEG_TE) for suffix in ("ない", "いない")
)
# bare compound-verb steal guard: for an objectless input like `思い出した` the lazy topic
# backtracks into stem+tail (`思い`+`出した`) even though the compound is registered, because
# the topic requires >= 1 char. the concatenation test is exact: if topic+action is itself a
# registered action the input was the bare compound — objectless — and the object parse is a
# segmentation artifact. zero false positives by construction: a real object input never has
# topic+action exactly equal to a verb. composite-frame verbs (handled with objects by their
# own frame) are included so their bare forms reject too
DROP_WO_COMPOSITE_FRAME_VERBS = (
    "こぼしました", "こぼした", "引き出しました", "引き出した", "返品しました", "返品した",
    "振り込みました", "振り込んだ", "読み返しました", "読み返した", "読み終わりました", "読み終わった",
    "見直しました", "見直した", "やり直しました", "やり直した", "かけ直しました", "かけ直した",
    "書き直しました", "書き直した", "作り直しました", "作り直した", "聞き返しました", "聞き返した",
    "言い直しました", "言い直した", "飲み忘れました", "飲み忘れた", "食べ過ぎました", "食べ過ぎた",
    "飲み過ぎました", "飲み過ぎた", "使いすぎました", "使いすぎた", "使い過ぎました", "使い過ぎた",
    "食べ終わりました", "食べ終わった", "飲み終わりました", "飲み終わった", "見終わりました", "見終わった",
    "買い忘れました", "買い忘れた", "買い足しました", "買い足した", "出し忘れました", "出し忘れた",
    "炊き忘れました", "炊き忘れた", "消し忘れました", "消し忘れた", "閉め忘れました", "閉め忘れた", "締め忘れました", "締め忘れた",
    "かけ忘れました", "かけ忘れた", "止め忘れました", "止め忘れた", "入れ忘れました", "入れ忘れた",
    "差し忘れました", "差し忘れた", "切り忘れました", "切り忘れた", "言い忘れました", "言い忘れた",
    "書き忘れました", "書き忘れた", "送り忘れました", "送り忘れた", "払い忘れました", "払い忘れた",
    "返し忘れました", "返し忘れた", "置き忘れました", "置き忘れた",
    "買い損なました", "買い損なった", "見損なました", "見損なった", "聞き損なました", "聞き損なった",
    "話し損なました", "話し損なった", "かけ損なました", "かけ損なった", "取り損なました", "取り損なった",
    "落とし損なました", "落とし損なった", "乗り損なました", "乗り損なった", "言い損なました", "言い損なった",
    "書き損なました", "書き損なった", "送り損なました", "送り損なった", "焼きすぎました", "焼きすぎた",
    "焼き過ぎました", "焼き過ぎた", "沸かしすぎました", "沸かしすぎた", "沸かし過ぎました", "沸かし過ぎた",
    "茹ですぎました", "茹ですぎた", "茹で過ぎました", "茹で過ぎた",
    "聞き逃しました", "聞き逃した", "言い逃しました", "言い逃した",
    "干し直しました", "干し直した", "洗い直しました", "洗い直した", "買い直しました", "買い直した",
    "聞き間違えました", "聞き間違えた", "見間違えました", "見間違えた", "書き間違えました", "書き間違えた",
    "言い間違えました", "言い間違えた", "読み間違えました", "読み間違えた", "飲み間違えました", "飲み間違えた",
    "押し間違えました", "押し間違えた", "送り間違えました", "送り間違えた", "取り間違えました", "取り間違えた",
    "見始めました", "見始めた", "読み始めました", "読み始めた",
    "弾き始めました", "弾き始めた", "書き始めました", "書き始めた",
    "食べ始めました", "食べ始めた", "飲み始めました", "飲み始めた",
    "話し始めました", "話し始めた", "歌い始めました", "歌い始めた",
    "作り始めました", "作り始めた", "使い始めました", "使い始めた",
    "言いかけました", "言いかけた", "やりかけました", "やりかけた", "食べかけました", "食べかけた",
    "読みかけました", "読みかけた", "書きかけました", "書きかけた", "飲みかけました", "飲みかけた",
    "作りかけました", "作りかけた",
    "数え間違えました", "数え間違えた", "間違えました", "間違えた",
    # X-出す/見送る bare-compound splits (`乗り出した` → `乗りを出した` inversion, `見送った` →
    # `見を送った`): the whole surface is one compound verb — the stem is never an object
    "見送りました", "見送った", "乗り出しました", "乗り出した", "踏み出しました", "踏み出した",
    "飛び出しました", "飛び出した", "抜き出しました", "抜き出した", "呼び出しました", "呼び出した",
    "締め出しました", "締め出した", "放り出しました", "放り出した", "追い出しました", "追い出した",
    "差し出しました", "差し出した", "申し出ました", "申し出た", "出迎えました", "出迎えた",
    "思いつきました", "思いついた",
    "焼きつけました", "焼きつけた", "焼き付けました", "焼き付けた", "引き下ろしました", "引き下ろした", "引き降ろしました", "引き降ろした",
    # X-つけ composite family (`寝かしつけた`/`言いつけた`/`追いつけた`) — つけた is a drop-wo
    # action, so the bare compound splits into the inversion `Xをつけた` (same #1235 class).
    # 追いつけた is potential-negative (`couldn't catch up`) and 言いつけた `ordered` — none are
    # the simple affirmative the split surface asserts; honest-None is the truthful target
    "寝かしつけました", "寝かしつけた", "寝かし付けました", "寝かし付けた", "言いつけました", "言いつけた", "追いつけました", "追いつけた",
    # force/impact X-つけ family — same split-inversion class (`車ぶつけた` → `車ぶをつけた`
    # catastrophic nonsense, `叩きつけた` → `叩きをつけた`). hiragana-つけ variants corrupt;
    # the kanji-付け forms are already honest-None through the exact test
    "ぶつけました", "ぶつけた", "押しつけました", "押しつけた", "叩きつけました", "叩きつけた", "投げつけました", "投げつけた", "突きつけました", "突きつけた", "すりつけました", "すりつけた", "擦りつけました", "擦りつけた", "塗りつけました", "塗りつけた", "打ちつけました", "打ちつけた", "思いつけました", "思いつけた",
    # X-残す leftover family (`飲み残した`/`書き残した`) — 残した is a drop-wo action, so the
    # bare compound splits into the inversion `Xを残した` (left the drinking?!) — same class.
    # the suffix test catches object-drop forms (`パン飲み残した`) automatically
    "食べ残しました", "食べ残した", "飲み残しました", "飲み残した", "使い残しました", "使い残した", "やり残しました", "やり残した", "書き残しました", "書き残した", "置き残しました", "置き残した", "取り残しました", "取り残した", "見残しました", "見残した", "聞き残しました", "聞き残した", "読み残しました", "読み残した", "言い残しました", "言い残した",
    # X-返す open class (`取り返した`/`見返した`/`引き返した`) — 返した is a drop-wo action,
    # so every bare back/return compound splits into the inversion `Xを返した` (returned the
    # seeing?!). 読み返し/聞き返し were already registered; the class is large but enumerable
    # for the common verbs — high-frequency everyday entries first
    "取り返しました", "取り返した", "奪い返しました", "奪い返した", "追い返しました", "追い返した", "送り返しました", "送り返した", "突き返しました", "突き返した", "跳ね返しました", "跳ね返した", "言い返しました", "言い返した", "やり返しました", "やり返した", "借り返しました", "借り返した", "見返しました", "見返した", "買い返しました", "買い返した", "引き返しました", "引き返した", "折り返しました", "折り返した",
    # X-抜く completion — 食べ抜いた split into `食べを抜いた` (ate the pulling-out?!);
    # 泳ぎ抜く/走り抜く are already honest-None through other guards
    "食べ抜きました", "食べ抜いた",
    # X-出す creation/extraction family (`生み出した`/`作り出した`/`探し出した`) — same split
    # inversion as the #1235 motion batch; 生み出した/編み出した are high-frequency creation
    # verbs. the extraction senses (絞り出し/汲み出し) corrupt identically
    "作り出しました", "作り出した", "生み出しました", "生み出した", "編み出しました", "編み出した", "絞り出しました", "絞り出した", "搾り出しました", "搾り出した", "ひねり出しました", "ひねり出した", "探し出しました", "探し出した", "見つけ出しました", "見つけ出した", "導き出しました", "導き出した", "読み出しました", "読み出した", "汲み出しました", "汲み出した", "くみ出しました", "くみ出した",
    # X-かけ compound verbs (`話しかけた`/`呼びかけた`/`働きかけた`) — かけた is a drop-wo
    # action, so the bare compound splits into the inversion `話しをかけた` (hung the talk?!).
    # genuine object idioms (`声かけた`/`電話かけた` — 声をかける/電話をかける is the canonical
    # reading) stay correct because 声/電話 are real nouns: the exact concatenation never
    # matches for them. 話しかけた is high-frequency social speech
    "話しかけました", "話しかけた", "呼びかけました", "呼びかけた", "問いかけました", "問いかけた", "問い掛けました", "問い掛けた", "働きかけました", "働きかけた", "しかけました", "しかけた", "乗りかけました", "乗りかけた",
    # residual single compounds — `乗り間違えた` (took the wrong train) split into
    # `乗りを間違えた` (mistook the riding?!) — same inversion class
    "乗り間違えました", "乗り間違えた",
    # X-落とす family (`見落とした`/`取り落とした`) — 落とした is a drop-wo action, so the
    # bare compound splits into `見を落とした` (dropped the seeing?!). 見落とした (overlooked)
    # is high-frequency in self-logging. genuine object inputs (`財布落とした` — 財布を落とした
    # correct) never concatenate exactly, so the guard leaves them intact
    "見落としました", "見落とした", "聞き落としました", "聞き落とした", "書き落としました", "書き落とした", "言い落としました", "言い落とした", "取り落としました", "取り落とした", "飲み落としました", "飲み落とした", "食べ落としました", "食べ落とした", "押し落としました", "押し落とした", "突き落としました", "突き落とした", "振り落としました", "振り落とした",
    # residual X-間違え stems not yet covered
    "やり間違えました", "やり間違えた", "かけ間違えました", "かけ間違えた", "読み違えました", "読み違えた", "数え間違えました", "数え間違えた",
    # X-届け/X-入れ/盛りつけ families — `聞き届けた` → `聞きを届けた` (delivered the hearing?!),
    # `仕入れた` → `仕を入れた` (catastrophic — high-frequency business verb), `盛りつけた` →
    # `盛りをつけた` (attached the serving?!). genuine object inputs (`荷物届けた` — 荷物を
    # 届けた correct) never concatenate exactly, so the guard leaves them intact
    "聞き届けました", "聞き届けた", "やり届けました", "やり届けた", "読み届けました", "読み届けた", "見届けました", "見届けた",
    "書き入れました", "書き入れた", "買い入れました", "買い入れた", "仕入れました", "仕入れた", "迎え入れました", "迎え入れた", "採り入れました", "採り入れた",
    "盛りつけました", "盛りつけた",
    # X-通す/X-戻す/X-果たす families — these escape the drop-wo frame entirely because the
    # suru frame captures them as noun+する (`読み通した` → topic `読み通`) — a non-word key
    # unreachable by EVERY natural query (even `読み通しの経験は？` denies: the key lacks the
    # し) while the write acks — the purest write-ack lying class. composite registration
    # feeds DROP_WO_COMPOUND_ONLY_SET and the suru guard rejects the capture
    "読み通しました", "読み通した", "食べ通しました", "食べ通した", "飲み通しました", "飲み通した", "使い通しました", "使い通した", "貫き通しました", "貫き通した",
    "見戻しました", "見戻した", "読み戻しました", "読み戻した", "買い戻しました", "買い戻した", "引き戻しました", "引き戻した", "呼び戻しました", "呼び戻した",
    "使い果たしました", "使い果たした", "食べ果たしました", "食べ果たした",
    # X-着く arrival/state compounds (`落ち着いた`/`辿り着いた`) — the ni-drop/movement machinery
    # inserts に into the compound: `落ち着いた` (calmed down — very high frequency) corrupted
    # into the nonsense `落ちに着いた`, `辿り着いた` into `辿りに着いた`. the stem is a verb
    # stem, never a destination
    "落ち着きました", "落ち着いた", "行き着きました", "行き着いた", "たどり着きました", "たどり着いた", "辿り着きました", "辿り着いた", "寝つきました", "寝ついた", "片付きました", "片付いた", "区切りつきました", "区切りついた",
    # 思い直す (reconsider — high frequency) is a single compound verb, not the redo family
    # (`読み直す` re-reads): the split `思いを直した` claims fixing the thought — meaning inversion
    "思い直しました", "思い直した",
    # X-回る/X-抜く/X-止める/追いかけ/X-逃す bare-compound inversion batch: every bare
    # compound with these tails rewrites into wo-insertion nonsense — `歩き回った` →
    # `歩きを回った` (turned the walking), `考え抜いた` → `考えを抜いた`, `呼び止めた` →
    # `呼びを止めた`, `追いかけた` → `追いをかけた` — write-ack lying meaning inversion.
    # genuine object uses are stem-disjoint (`昼飯抜いた` skipped-lunch pin never
    # concatenates to a registered stem); object+compound forms unaffected
    "歩き回りました", "歩き回った",
    "走り回りました", "走り回った",
    "飛び回りました", "飛び回った",
    "駆け回りました", "駆け回った",
    "泳ぎ回りました", "泳ぎ回った",
    "動き回りました", "動き回った",
    "探し回りました", "探し回った",
    "見回りました", "見回った",
    "言い抜きました", "言い抜いた",
    "考え抜きました", "考え抜いた",
    "戦い抜きました", "戦い抜いた",
    "生き抜きました", "生き抜いた",
    "知り抜きました", "知り抜いた",
    "攻め抜きました", "攻め抜いた",
    "貫き抜きました", "貫き抜いた",
    "打ち抜きました", "打ち抜いた",
    "射抜きました", "射抜いた",
    "掘り抜きました", "掘り抜いた",
    "吐き抜きました", "吐き抜いた",
    "ねばり抜きました", "ねばり抜いた",
    "粘り抜きました", "粘り抜いた",
    "出し抜きました", "出し抜いた",
    "呼び止めました", "呼び止めた",
    "引き止めました", "引き止めた",
    "聞き止めました", "聞き止めた",
    "追いかけました", "追いかけた",
    "乗り逃しました", "乗り逃した", "読み逃しました", "読み逃した",
    # 見逃す/寝過ごす fragment-key capture: the suru frame keys non-word `見逃`/`寝過ご`
    # (missing the し/ごし continuative) — unreachable by `見逃しの経験は？` while acking.
    # composite registration hard-rejects the bare compound; object forms
    # (`大事な場面見逃した` → correct object coverage) never concatenate, unaffected
    "見逃しました", "見逃した", "寝過ごしました", "寝過ごした",
    # unregistered X-終わる completion stems — bare forms corrupted into occurrence
    # nonsense (`泳ぎ終わった` → `泳ぎが終わった` — the swimming ended?!) because 終わった
    # is in the occurrence verb lexicon. composite registration owns the compound parse
    "泳ぎ終わりました", "泳ぎ終わった",
    "走り終わりました", "走り終わった",
    "書き終わりました", "書き終わった",
    "聞き終わりました", "聞き終わった",
    "歌い終わりました", "歌い終わった",
    "遊び終わりました", "遊び終わった",
    "働き終わりました", "働き終わった",
    "話し終わりました", "話し終わった",
)
# む/ぐ-verb masu-stem collision guard (`昨日楽しみました` → nonsense `楽しを見ました`):
# the hiragana 見-actions みた/みました split ANY masu-stem ending in み — the み belongs to
# the stem (楽しむ/悩む/編む are む-verbs), never to a 見-action on an object. genuine usage
# (`映画みた` → 映画を見た) has a true object noun; these enumerated continuative stems are
# never object nouns, so the exact concatenation is unambiguous. te-forms/negatives
# (`楽しみてた`/`楽しみない`) already honest-None — only the みた/みました pair collides
_MU_VERB_COLLISION_CONCATS = tuple(
    stem + tail
    for stem in (
        "楽し", "悩", "痛", "悲し", "励", "摘", "掴", "望", "臨", "挑", "産", "編", "組",
        "悔や", "萎", "縮", "歪", "滲", "軋", "富", "蔑", "憧", "謙", "怠", "憂", "耽",
        "読み込", "思い込", "飛び込", "突っ込", "寝込", "申し込", "盛り込", "書き込",
        "考え込", "吹き込", "染み込", "張り込", "踏み込", "引っ込", "飲み込",
    )
    for tail in ("みた", "みました")
)
DROP_WO_COMPOUND_GUARD_SET = frozenset(EVENT_DROP_WO_ACTIONS) | frozenset(DROP_WO_COMPOSITE_FRAME_VERBS) | frozenset(_MU_VERB_COLLISION_CONCATS)
# compound-only subset for the suru-frame guard: the drop-wo guard can use the full action set
# because an exact concatenation there implies objectless input, but the suru frame legitimately
# parses bare suru nouns that are ALSO object verbs (`練習した`/`変更してない`) — those must not
# reject. only stems that are never suru nouns belong here: the registered compound verbs
# (思い出す/やり直す/…) whose `Xした` surface is one verb, never noun+する
DROP_WO_COMPOUND_ONLY_POSITIVE = (
    "繰り返しました", "繰り返した", "引き抜きました", "引き抜いた", "やり抜きました", "やり抜いた",
    "耐え抜きました", "耐え抜いた", "追い抜きました", "追い抜いた", "書き抜きました", "書き抜いた",
    "読み抜きました", "読み抜いた", "見届けました", "見届けた", "追い越しました", "追い越した",
    "振り返りました", "振り返った",
    "取り出しました", "取り出した", "吐き出しました", "吐き出した", "運び出しました", "運び出した",
    "持ち出しました", "持ち出した", "掘り出しました", "掘り出した", "追い出しました", "追い出した",
    "貸し出しました", "貸し出した", "差し入れました", "差し入れた", "取り入れました", "取り入れた",
    "受け渡しました", "受け渡した", "引き渡しました", "引き渡した", "打ち消しました", "打ち消した",
    "切り取りました", "切り取った", "読み取りました", "読み取った", "聞き取りました", "聞き取った",
    "書き取りました", "書き取った", "仕切り直しました", "仕切り直した", "塗り直しました", "塗り直した",
    "取り戻しました", "取り戻した", "乗り換えました", "乗り換えた", "着替えました", "着替えた",
    "言い換えました", "言い換えた", "入れ替えました", "入れ替えた", "切り替えました", "切り替えた",
    "塗り替えました", "塗り替えた", "履き替えました", "履き替えた", "張り替えました", "張り替えた",
    "作り替えました", "作り替えた", "投げ込みました", "投げ込んだ", "放り込みました", "放り込んだ",
    "突っ込みました", "突っ込んだ", "埋め込みました", "埋め込んだ", "組み込みました", "組み込んだ",
    "持ち上げました", "持ち上げた", "取り上げました", "取り上げた", "引き上げました", "引き上げた",
    "仕上げました", "仕上げた", "思いつきました", "思いついた",
    "取り消しました", "取り消した", "乾かしました", "乾かした", "残しました", "残した",
    "食べ残しました", "食べ残した", "申し込みました", "申し込んだ", "届けました", "届けた",
    "履きました", "履いた", "着ました", "着た", "思い出しました", "思い出した",
    "やり直しました", "やり直した", "見直しました", "見直した", "書き直しました", "書き直した",
    "読み直しました", "読み直した", "作り直しました", "作り直した", "受け入れました", "受け入れた",
    "切り捨てました", "切り捨てた", "差し出しました", "差し出した",
)
DROP_WO_COMPOUND_ONLY_TE = (
    "繰り返して", "引き抜いて", "やり抜いて", "耐え抜いて", "追い抜いて", "書き抜いて", "読み抜いて",
    "見届けて", "追い越して", "振り返って",
    "取り出して", "吐き出して", "運び出して", "持ち出して", "掘り出して", "追い出して", "貸し出して",
    "差し入れて", "取り入れて", "受け渡して", "引き渡して", "打ち消して", "切り取って", "読み取って",
    "聞き取って", "書き取って", "仕切り直して", "塗り直して", "取り戻して", "乗り換えて", "着替えて",
    "言い換えて", "入れ替えて", "切り替えて", "塗り替えて", "履き替えて", "張り替えて", "作り替えて",
    "投げ込んで", "放り込んで", "突っ込んで", "埋め込んで", "組み込んで", "持ち上げて", "取り上げて",
    "引き上げて", "仕上げて", "思いついて",
    "取り消して", "受け取って", "壊して", "乾かして", "残して", "食べ残して", "振り込んで",
    "届けて", "履いて", "着て", "申し込んで", "思い出して", "やり直して", "見直して",
    "書き直して", "読み直して", "作り直して", "受け入れて", "切り捨てて", "差し出して",
)
OCCURRENCE_COMPOUND_GUARD_SET = frozenset(
    surface
    for stem in (
        "立ち上が", "浮き上が", "舞い上が", "持ち上が", "駆け上が", "這い上が", "積み上が", "組み上が",
        "出来上が", "仕上が", "立ち直", "やり終わ", "読み終わ", "食べ終わ", "飲み終わ", "見終わ",
        # X-上がる cooking/craft completion family (`炊き上がった`/`焼き上がった`): the stem is
        # a verb stem, never the rising subject — the occurrence split `炊きが上がった` is
        # semantic nonsense. the intransitive-registration path owns the truthful echo
        "煮上が", "焼き上が", "干し上が", "揚げ上が", "炒め上が", "蒸し上が", "炊き上が", "沸き上が", "織り上が", "編み上が", "盛り上が",
        # X-当たる realization compounds (`思い当たった`/`心当たった`): the stem is a verb
        # stem, never the hitting subject — the occurrence split `思いが当たった` is nonsense
        "思い当た", "心当た",
        # unregistered X-終わる stems — adjunct-led forms fuse even when bare composite
        # registration owns the bare parse; the occurrence split is always nonsense
        "泳ぎ終わ", "走り終わ", "書き終わ", "聞き終わ", "歌い終わ", "遊び終わ", "働き終わ", "話し終わ",
    )
    for surface in (stem + "った", stem + "りました", stem + "ってない", stem + "っていない")
) | frozenset((
    # 出遅れる (missed the departure timing — high frequency travel verb): the occurrence
    # split `出が遅れた` is nonsense — 出 is the verb stem, never the late subject. ru-verb
    # shape (`遅れた`) does not fit the godan stem+った pattern above — explicit surfaces
    "出遅れた", "出遅れました", "出遅れてない", "出遅れていない",
    "道迷った", "道迷いました", "道迷ってない", "道迷っていない",
))

DROP_WO_COMPOUND_ONLY_SET = (
    frozenset(DROP_WO_COMPOUND_ONLY_POSITIVE)
    | frozenset(DROP_WO_COMPOSITE_FRAME_VERBS)
    | frozenset(te + suffix for te in DROP_WO_COMPOUND_ONLY_TE for suffix in ("ない", "いない"))
)

# hiragana wo-drop actions canonicalize to their kanji forms so a hiragana write
# (`ヨーグルトたべた`) and a kanji query (`ヨーグルト食べた？`) meet at one canonical surface —
# without this the write stored `をたべた` and the kanji query fabricated a denial (lying class).
# `かった` has no entry because it is excluded from the lexicon itself (i-adjective clash).
# `かいた`/`ひいた` stay hiragana: their kanji are ambiguous (書いた/描いた, 引いた/弾いた) and
# normalizing would pick a meaning the user did not write
HIRAGANA_DROP_WO_TO_KANJI = {
    "たべた": "食べた", "たべました": "食べました",
    "のんだ": "飲んだ", "のみました": "飲みました",
    "よんだ": "読んだ", "よみました": "読みました", "よばなかった": "呼ばなかった",
    "みた": "見た", "みました": "見ました",
    "うたった": "歌った", "うたいました": "歌いました",
    "きいた": "聞いた", "ききました": "聞きました",
    "つくった": "作った", "つくりました": "作りました",
    "おろした": "下ろした", "おろしました": "下ろしました",
}


EVENT_MO_WRITE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    # curated action list: an open `...+た` pattern let i-adjectives containing も
    # (`昨日の映画おもしろかった`) split mid-word into garbage topic `の映画お` + action `しろかった`
    + r"(?P<topic>[^をはが？\s、。]{1,15})も(?P<action>" + "|".join(sorted(EVENT_DROP_WO_ACTIONS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)
EVENT_DROP_WO_WRITE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)[、は]?)?"
    # clock never eats a duration prefix: `2時間確認した` is duration quantity + objectless
    # suru, not clock `2時` + topic `間` — same (?!間) lookahead as EVENT_CLOCK_TIME_RE
    r"(?:(?P<clock>(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?!間)(?:半|ごろ|頃|すぎ|過ぎ)?に?))?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?:の)?)?(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<drop_marker>ばっかり|ばかり|ばっか|だけは|だけ|のみ|こそ|すら|さえ|は)?(?:(?P<quantity_late>" + EVENT_QUANTITY_CORE + r")(?:の)?)?(?:(?P<companion_late>" + EVENT_COMPANION_CORE + r")と)?(?P<action>" + "|".join(sorted(EVENT_DROP_WO_ACTIONS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)
# topic -> (casual past, polite past, casual future, polite future, casual negative, casual negative past)
# objectless transitive activity verbs; the omitted object is left unknown rather than invented
OBJECTLESS_ACTIVITY_VERBS = {
    "見": ("見た", "見ました", "見る", "見ます", "見ない", "見なかった"),
    "観": ("観た", "観ました", "観る", "観ます", "観ない", "観なかった"),
    "呑": ("呑んだ", "呑みました", "呑む", "呑みます", "呑まない", "呑まなかった"),
    "吸": ("吸った", "吸いました", "吸う", "吸います", "吸わない", "吸わなかった"),
    "贈": ("贈った", "贈りました", "贈る", "贈ります", "贈らない", "贈らなかった"),
    "読み": ("読んだ", "読みました", "読む", "読みます", "読まない", "読まなかった"),
    "呼び": ("呼んだ", "呼びました", "呼ぶ", "呼びます", "呼ばない", "呼ばなかった"),
    "書き": ("書いた", "書きました", "書く", "書きます", "書かない", "書かなかった"),
    "作り": ("作った", "作りました", "作る", "作ります", "作らない", "作らなかった"),
    "買い": ("買った", "買いました", "買う", "買います", "買わない", "買わなかった"),
    "聞き": ("聞いた", "聞きました", "聞く", "聞きます", "聞かない", "聞かなかった"),
    "使い": ("使った", "使いました", "使う", "使います", "使わない", "使わなかった"),
    "洗い": ("洗った", "洗いました", "洗う", "洗います", "洗わない", "洗わなかった"),
    "送り": ("送った", "送りました", "送る", "送ります", "送らない", "送らなかった"),
    "渡し": ("渡した", "渡しました", "渡す", "渡します", "渡さない", "渡さなかった"),
    "開き": ("開いた", "開きました", "開く", "開きます", "開かない", "開かなかった"),
    "閉め": ("閉めた", "閉めました", "閉める", "閉めます", "閉めない", "閉めなかった"),
    "始め": ("始めた", "始めました", "始める", "始めます", "始めない", "始めなかった"),
    "もらい": ("もらった", "もらいました", "もらう", "もらいます", "もらわない", "もらわなかった"),
    "払い": ("払った", "払いました", "払う", "払います", "払わない", "払わなかった"),
}


EVENT_INTRANSITIVE_ACTION_TOPICS = {
    "疲れた": "疲れ", "疲れました": "疲れ",
    "眠った": "眠り", "眠りました": "眠り", "喜んだ": "喜び", "喜びました": "喜び",
    "二度寝した": "二度寝", "二度寝しました": "二度寝",
    "遅れた": "遅れ", "遅れました": "遅れ", "間に合った": "間に合い", "間に合いました": "間に合い",
    "痩せた": "痩せ", "痩せました": "痩せ", "太った": "太り", "太りました": "太り", "咲いた": "咲き", "咲きました": "咲き",
    "振られた": "振られ", "振られました": "振られ", "怒られた": "怒られ", "怒られました": "怒られ", "褒められた": "褒められ", "褒められました": "褒められ", "叱られた": "叱られ", "叱られました": "叱られ",
    "怒鳴られた": "怒鳴られ", "怒鳴られました": "怒鳴られ", "癒された": "癒され", "癒されました": "癒され", "無視された": "無視され", "無視されました": "無視され",
    "告白された": "告白され", "告白されました": "告白され", "呼ばれた": "呼ばれ", "呼ばれました": "呼ばれ",
    "誘われた": "誘われ", "誘われました": "誘われ", "頼まれた": "頼まれ", "頼まれました": "頼まれ",
    "謝られた": "謝られ", "謝られました": "謝られ", "感謝された": "感謝され", "感謝されました": "感謝され",
    "裏切られた": "裏切られ", "裏切られました": "裏切られ", "騙された": "騙され", "騙されました": "騙され", "だまされた": "だまされ",
    "振り込まれた": "振り込まれ", "振り込まれました": "振り込まれ",
    "配属された": "配属され", "配属されました": "配属され",
    "刺された": "刺され", "刺されました": "刺され", "噛まれた": "噛まれ", "噛まれました": "噛まれ",
    "評価された": "評価され", "評価されました": "評価され",
    "注射された": "注射され", "注射されました": "注射され", "返された": "返され", "返されました": "返され",
    "押された": "押され", "押されました": "押され", "踏まれた": "踏まれ", "踏まれました": "踏まれ",
    "いじめられた": "いじめられ", "いじめられました": "いじめられ",
    "盗まれた": "盗まれ", "盗まれました": "盗まれ", "からかわれた": "からかわれ", "からかわれました": "からかわれ",
    "ばかにされた": "ばかにされ", "ばかにされました": "ばかにされ", "笑われた": "笑われ", "笑われました": "笑われ", "助けられた": "助けられ", "助けられました": "助けられ",
    "注意された": "注意され", "注意されました": "注意され",
    "発売された": "発売され", "発売されました": "発売され",
    "発送された": "発送され", "発送されました": "発送され", "引き落とされた": "引き落とされ", "引き落とされました": "引き落とされ",
    "ネタバレされた": "ネタバレされ", "ネタバレされました": "ネタバレされ",
    "頭痛い": "頭痛", "頭痛かった": "頭痛", "頭が痛い": "頭", "頭が痛かった": "頭",
    "お腹すいた": "お腹", "お腹がすいた": "お腹", "お腹空いた": "お腹", "おなかすいた": "お腹",
    "喉乾いた": "喉", "喉が乾いた": "喉", "喉渇いた": "喉", "のど乾いた": "喉", "のど渇いた": "喉", "のどが渇いた": "喉", "のどが乾いた": "喉", "喉が渇いた": "喉",
    "眠い": "眠", "眠かった": "眠", "眠たい": "眠", "眠たかった": "眠",
    "肩こった": "肩", "肩がこった": "肩", "肩凝った": "肩", "肩が凝った": "肩",
    "足つった": "足", "足がつった": "足", "ふくらはぎつった": "ふくらはぎ", "ふくらはぎがつった": "ふくらはぎ", "手がつった": "手", "手つった": "手",
    "腰痛い": "腰", "腰が痛い": "腰", "腰痛かった": "腰", "腰が痛かった": "腰",
    "歯痛い": "歯", "歯が痛い": "歯", "歯痛かった": "歯", "歯が痛かった": "歯",
    "喉痛い": "喉", "喉が痛い": "喉", "喉痛かった": "喉", "喉が痛かった": "喉",
    "腹痛い": "腹", "腹が痛い": "腹", "腹痛かった": "腹", "腹が痛かった": "腹",
    "胸痛い": "胸", "胸が痛い": "胸", "胸痛かった": "胸", "胸が痛かった": "胸",
    "背中痛い": "背中", "背中が痛い": "背中", "背中痛かった": "背中", "背中が痛かった": "背中",
    "足痛い": "足", "足が痛い": "足", "足痛かった": "足", "足が痛かった": "足",
    "手痛い": "手", "手が痛い": "手", "手痛かった": "手", "手が痛かった": "手",
    "耳痛い": "耳", "耳が痛い": "耳", "耳痛かった": "耳", "耳が痛かった": "耳",
    "酔っ払った": "酔っ払", "酔っ払いました": "酔っ払", "酔った": "酔い", "酔いました": "酔い",
    "目疲れた": "目", "目疲れました": "目", "体疲れた": "体", "体疲れました": "体",
    "肩疲れた": "肩", "肩疲れました": "肩", "首疲れた": "首", "首疲れました": "首",
    "足疲れた": "足", "足疲れました": "足", "目が疲れた": "目", "体が疲れた": "体",
    "肩が疲れた": "肩", "首が疲れた": "首", "足が疲れた": "足",
    "別れた": "別れ", "別れました": "別れ",
    "焦った": "焦り", "焦りました": "焦り", "慌てた": "慌て", "慌てました": "慌て",
    "落ち込んだ": "落ち込み", "落ち込みました": "落ち込み", "凹んだ": "凹み", "凹みました": "凹み",
    "めげた": "めげ", "めげました": "めげ",
    "くじけた": "くじけ", "くじけました": "くじけ", "目覚めた": "目覚め", "目覚めました": "目覚め",
    "むかついた": "むかつき", "むかつきました": "むかつき", "キレた": "キレ", "キレました": "キレ",
    "ほっとした": "ほっと", "ほっとしました": "ほっと", "ホッとした": "ホッと", "ホッとしました": "ホッと",
    "寝違えた": "寝違え", "寝違えました": "寝違え",
    "負けた": "負け", "負けました": "負け", "勝った": "勝ち", "勝ちました": "勝ち",
    "吐いた": "吐き", "吐きました": "吐き",
    "怒った": "怒り", "怒りました": "怒り",
    "寝た": "寝", "寝ました": "寝",
    "起きた": "起き", "起きました": "起き",
    "走った": "走り", "走りました": "走り",
    "走れた": "走り", "走れました": "走り",
    "つまずいた": "つまずき", "つまずきました": "つまずき", "見つかった": "見つかり", "見つかりました": "見つかり", "転んだ": "転び", "転びました": "転び", "滑った": "滑り", "滑りました": "滑り",
    "歩いた": "歩き", "歩きました": "歩き",
    # 待つ is objectless in the dominant self-log usage (`30分待った`/`病院で待った`);
    # the object-transitive `バスを待った` goes through object frames and is unaffected here
    "待った": "待ち", "待ちました": "待ち",
    "泳いだ": "泳ぎ", "泳ぎました": "泳ぎ",
    # short potential positives are episodic achievement readings (`昨日泳げた` = managed to
    # swim), matching #533's existing potential-query normalization. full られる forms stay
    # out here because they are passive-ambiguous
    "見れた": "見", "見れました": "見", "買えた": "買い", "買えました": "買い",
    "食べれた": "食べ", "食べれました": "食べ", "飲めた": "飲み", "飲めました": "飲み",
    "読めた": "読み", "読めました": "読み", "書けた": "書き", "書けました": "書き",
    "作れた": "作り", "作れました": "作り", "聞けた": "聞き", "聞けました": "聞き", "聴けた": "聞き", "聴けました": "聞き",
    "送れた": "送り", "送れました": "送り", "寝れた": "寝", "寝れました": "寝",
    "泳げた": "泳ぎ", "泳げました": "泳ぎ",
    "遊んだ": "遊び", "遊びました": "遊び",
    "遊べた": "遊び", "遊べました": "遊び",
    "泣いた": "泣き", "泣きました": "泣き",
    "笑った": "笑い", "笑いました": "笑い",
    "休んだ": "休み", "休みました": "休み",
    "話した": "話", "話しました": "話",
    "話せた": "話", "話せました": "話",
    "歌った": "歌", "歌いました": "歌",
    "踊った": "踊り", "踊りました": "踊り",
    "困った": "困り", "困りました": "困り",
    "謝った": "謝り", "謝りました": "謝り",
    "濡れた": "濡れ", "濡れました": "濡れ",
    "働いた": "働き", "働きました": "働き",
    "帰った": "帰り", "帰りました": "帰り",
    "出かけた": "出かけ", "出かけました": "出かけ",
    "行った": "行き", "行きました": "行き",
    "食べた": "食べ", "食べました": "食べ",
    "飲んだ": "飲み", "飲みました": "飲み",
}
for activity_topic, activity_forms in OBJECTLESS_ACTIVITY_VERBS.items():
    EVENT_INTRANSITIVE_ACTION_TOPICS[activity_forms[0]] = activity_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[activity_forms[1]] = activity_topic

# progressive past (`寝ていた`/`働いていた`): activity-in-progress memory, same topic as the
# plain past. te-forms are lexicon-dependent (godan euphony), so enumerated not generated
EVENT_INTRANSITIVE_PROGRESSIVE = {
    "疲れていた": "疲れ", "疲れていました": "疲れ",
    "寝ていた": "寝", "寝ていました": "寝",
    "起きていた": "起き", "起きていました": "起き",
    "走っていた": "走り", "走っていました": "走り",
    "歩いていた": "歩き", "歩いていました": "歩き",
    "待っていた": "待ち", "待っていました": "待ち",
    "泳いでいた": "泳ぎ", "泳いでいました": "泳ぎ",
    "遊んでいた": "遊び", "遊んでいました": "遊び",
    "泣いていた": "泣き", "泣いていました": "泣き",
    "笑っていた": "笑い", "笑っていました": "笑い",
    "休んでいた": "休み", "休んでいました": "休み",
    "話していた": "話", "話していました": "話",
    "歌っていた": "歌", "歌っていました": "歌",
    "踊っていた": "踊り", "踊っていました": "踊り",
    "困っていた": "困り", "困っていました": "困り",
    "働いていた": "働き", "働いていました": "働き",
    "帰っていた": "帰り", "帰っていました": "帰り",
    "出かけていた": "出かけ", "出かけていました": "出かけ",
    "食べていた": "食べ", "食べていました": "食べ",
    "飲んでいた": "飲み", "飲んでいました": "飲み",
    "読んでいた": "読み", "読んでいました": "読み", "呼んでいた": "呼び", "呼んでいました": "呼び",
    "書いていた": "書き", "書いていました": "書き",
    "見ていた": "見", "見ていました": "見",
    "買っていた": "買い", "買っていました": "買い",
    "使っていた": "使い", "使っていました": "使い",
    "聞いていた": "聞き", "聞いていました": "聞き",
}
for _prog_form, _prog_stem in list(EVENT_INTRANSITIVE_PROGRESSIVE.items()):
    if "ていた" in _prog_form or "でいた" in _prog_form:
        _casual = _prog_form.replace("ていた", "てた").replace("でいた", "でた")
        EVENT_INTRANSITIVE_PROGRESSIVE.setdefault(_casual, _prog_stem)
        # present progressive (`走ってる`/`泳いでる`) — needed for habitual queries
        # (`毎朝走ってる？`): the intransitive query regex resolves the action through this
        # map, no segmentation oracle involved
        _present = _prog_form.replace("ていた", "てる").replace("でいた", "でる")
        EVENT_INTRANSITIVE_PROGRESSIVE.setdefault(_present, _prog_stem)
        # full-form present progressive (`泳いでいる`/`走っている`): same aspect, uncontracted —
        # without these the full-form query extracted no topic while the contraction answered
        _present_full = _prog_form.replace("ていた", "ている").replace("でいた", "でいる")
        EVENT_INTRANSITIVE_PROGRESSIVE.setdefault(_present_full, _prog_stem)
EVENT_INTRANSITIVE_ACTION_TOPICS.update(EVENT_INTRANSITIVE_PROGRESSIVE)

# negative completion (`まだ寝てない`/`まだ食べていない`): the event did not happen yet.
# te-forms are euphony-dependent, so enumerated like the progressive table. state-reading
# adjectives (`疲れてない` = not tired) are excluded — they are state negation, not completion
EVENT_INTRANSITIVE_TENEGATIVE_TE = {
    "寝": "寝て", "起き": "起きて", "走り": "走って", "歩き": "歩いて", "待ち": "待って", "泳ぎ": "泳いで",
    "遊び": "遊んで", "泣き": "泣いて", "笑い": "笑って", "休み": "休んで", "話": "話して",
    "歌": "歌って", "踊り": "踊って", "困り": "困って", "謝り": "謝って", "働き": "働いて",
    "帰り": "帰って", "出かけ": "出かけて", "行き": "行って", "食べ": "食べて", "飲み": "飲んで", "読み": "読んで",
    "書き": "書いて", "見": "見て", "買い": "買って", "使い": "使って", "聞き": "聞いて",
    "払い": "払って",
}
for _teneg_topic, _teneg_te in EVENT_INTRANSITIVE_TENEGATIVE_TE.items():
    EVENT_INTRANSITIVE_ACTION_TOPICS[_teneg_te + "ない"] = _teneg_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[_teneg_te + "いない"] = _teneg_topic

# excess forms (`寝すぎた`/`食べすぎた`): episodic over-doing, same topic as the plain verb
for excess_topic, excess_stem in (("寝", "寝"), ("食べ", "食べ"), ("飲み", "飲み"), ("働き", "働き"), ("走り", "走り"), ("見", "見"), ("読み", "読み"), ("買い", "買い"), ("使い", "使い"), ("残業し", "残業し")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[excess_stem + "すぎた"] = excess_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[excess_stem + "過ぎた"] = excess_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[excess_stem + "すぎました"] = excess_topic

# completion compounds (`食べ切った`/`飲み切った`): 切った is a registered standalone transitive,
# so unregistered forms stem-split into inverted-event nonsense (`食べ切った` → `食べを切った` —
# claims cutting food). the object of the completion is unstated in these bare uses; the stem
# topic shape is the same design as the excess forms above — echo stays verbatim-truthful
for kiru_topic, kiru_stem in (("食べ", "食べ"), ("飲み", "飲み"), ("読み", "読み"), ("見", "見"), ("書き", "書き"), ("やり", "やり"), ("使い", "使い")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[kiru_stem + "切った"] = kiru_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[kiru_stem + "切りました"] = kiru_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[kiru_stem + "きった"] = kiru_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[kiru_stem + "きりました"] = kiru_topic

# redo/reread compounds (`読み返した`/`やり直した`): same bare-compound shape as the kiru
# forms — the object is unstated, the stem is the truthful topic, echo stays verbatim.
# these were uniform honest-None (guarded, no corruption); registration converts the
# dead zone into coverage
for redo_topic, redo_stem in (("読み", "読み"), ("見", "見"), ("やり", "やり"), ("書き", "書き"), ("聞き", "聞き"), ("言い", "言い"), ("かけ", "かけ"), ("作り", "作り"), ("張り", "張り"), ("結び", "結び"), ("寝", "寝"), ("編み", "編み"), ("織り", "織り"), ("縫い", "縫い"), ("磨き", "磨き"), ("貼り", "貼り"), ("巻き", "巻き"), ("詰め", "詰め"), ("積み", "積み"), ("並べ", "並べ"), ("打ち", "打ち"), ("削り", "削り"), ("折り", "折り"), ("曲げ", "曲げ"), ("伸ばし", "伸ばし"), ("染め", "染め"), ("煮", "煮"), ("焼き", "焼き"), ("育て", "育て"), ("洗い", "洗い"), ("塗り", "塗り"), ("炊き", "炊き")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[redo_stem + "直した"] = redo_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[redo_stem + "直しました"] = redo_topic
# X-上がる completion compounds (`炊き上がった`/`焼き上がった`): the occurrence frame splits
# the bare compound into `Xが上がった` — semantic nonsense (the cooking rose?!) behind an ack.
# the stem is a verb stem, never the rising subject — same register-the-stem design as the
# redo family: echo verbatim is the truthful completion assertion, composition with duration/
# companion/time is free. genuine rising subjects (`煙上がった`) are noun topics and untouched
for agari_topic, agari_stem in (("煮", "煮"), ("焼き", "焼き"), ("干し", "干し"), ("揚げ", "揚げ"), ("炒め", "炒め"), ("蒸し", "蒸し"), ("炊き", "炊き"), ("沸き", "沸き"), ("織り", "織り"), ("編み", "編み"), ("盛り", "盛り")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[agari_stem + "上がった"] = agari_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[agari_stem + "上がりました"] = agari_topic
# X-着く state/arrival compounds (`落ち着いた`/`辿り着いた`): the ni-drop inversion is guarded
# honest-None, but these are high-frequency state changes — the stem topic carries the
# truthful echo (same register-the-stem design as redo/agari). `落ち着き`/`辿り着き` are
# retrieval-natural enough (`落ち着きの経験は？` reads as a state query)
# 片付いた is EXCLUDED: home583 pins bare stem-unmapped occurrence verbs (終わった/散らかった/
# 片付いた/壊れた) as deliberate rejections — subject-unknown state completions whose bare
# storage the suite contracts against. pin lesson: registration-opening changes must grep
# the fixture for the surface first
for tsuku_topic, tsuku_stem in (("落ち着き", "落ち着"), ("辿り着き", "辿り着"), ("たどり着き", "たどり着"), ("行き着き", "行き着"), ("寝つき", "寝つ")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[tsuku_stem + "いた"] = tsuku_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[tsuku_stem + "きました"] = tsuku_topic
for redo_topic, redo_stem in (("読み", "読み"), ("聞き", "聞き")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[redo_stem + "返した"] = redo_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[redo_stem + "返しました"] = redo_topic
# す-verb fragment-key coverage (`昨日過ごした`/`昨日引っ越した`): the suru-capture keys
# non-word fragments `過ご`/`引っ越` (missing the continuative し) — unreachable even by
# `過ごしの経験は？` while acking (write-ack lying, same class as #1247/#1253). time-spending
# 過ごす is very high frequency in objectless use (`家で過ごした`/`母と過ごした` — adjunct
# variants compose free). intransitive registration keys the continuative stem like
# 落ち込み/寝つき — the unstated-object semantics is exactly time/moving itself
for su_topic, su_stem in (("過ごし", "過ご"), ("引っ越し", "引っ越")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[su_stem + "した"] = su_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[su_stem + "しました"] = su_topic
# redo 直し activity stems — the activity-noun guard exemption keys off this registration:
# `泳ぎ直した`/`走り直した` are re-doing compounds (redoing implies doing — truthful echo
# under the activity stem), not activity-noun objects of a fixing verb
for redo_act_stem in ("泳ぎ", "走り", "歩き", "遊び", "働き", "飲み", "歌い", "踊り", "話し"):
    EVENT_INTRANSITIVE_ACTION_TOPICS[redo_act_stem + "直した"] = redo_act_stem
    EVENT_INTRANSITIVE_ACTION_TOPICS[redo_act_stem + "直しました"] = redo_act_stem

# continuation/completion compounds (`読み続けた`/`泳ぎ終えた`): positive-occurrence aspect —
# same bare-compound stem-topic shape, echo verbatim. 忘れ/抜き/通し are excluded: forgetting
# is non-occurrence (polarity design, game838) and 抜き/通し are pinned non-aspectual (game1178)
for tsuzuke_topic, tsuzuke_stem in (("読み", "読み"), ("泳ぎ", "泳ぎ"), ("走り", "走り"), ("食べ", "食べ"), ("飲み", "飲み"), ("書き", "書き"), ("働き", "働き"), ("練習し", "練習し"), ("勉強し", "勉強し")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[tsuzuke_stem + "続けた"] = tsuzuke_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[tsuzuke_stem + "続けました"] = tsuzuke_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[tsuzuke_stem + "終えた"] = tsuzuke_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[tsuzuke_stem + "終えました"] = tsuzuke_topic

# inchoative compounds of objectless intransitives (`泣き始めた`/`走り始めた`/`雨が降り始めた`):
# registering them in the wo-drop frame would canonicalize the subject as an impossible
# object (`雨を降り始めた`) — same topic-as-stem shape as the excess forms above
for hajime_topic, hajime_stem in (("泣き", "泣き"), ("走り", "走り"), ("働き", "働き"), ("降り", "降り")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[hajime_stem + "始めた"] = hajime_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[hajime_stem + "始めました"] = hajime_topic

# outburst compounds (`泣き出した`/`笑い出した`/`雨が降り出した`): 出した is a heavily
# registered simple transitive, so unregistered forms stem-split with word-order inversion
# (`急に泣き出した` -> `泣きを急に出した` nonsense) — same topic-as-stem intransitive shape
for dasu_topic, dasu_stem in (("泣き", "泣き"), ("笑い", "笑い"), ("降り", "降り"), ("怒り", "怒り"), ("吠え", "吠え"), ("動き", "動き"), ("走り", "走り")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[dasu_stem + "出した"] = dasu_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[dasu_stem + "出しました"] = dasu_topic

# たり-listing forms (`泳いだりした`): registered so the query-side segmentation oracle keys
# them onto the activity topic — the write branch resolves the stem through this same lexicon.
# snapshot the plain-past keys only (progressive/excess/compound forms never たり-list)
for tari_form, tari_topic in tuple(EVENT_INTRANSITIVE_ACTION_TOPICS.items()):
    if tari_form.endswith("た") or tari_form.endswith("だ"):
        EVENT_INTRANSITIVE_ACTION_TOPICS[tari_form + "りした"] = tari_topic
    elif tari_form.endswith("ました"):
        EVENT_INTRANSITIVE_ACTION_TOPICS[tari_form + "りしました"] = tari_topic
# bloom/wither inchoatives (`桜が咲き始めた`/`桜咲き始めた` particle-less stole into `桜咲きを始めた`)
for hajime2_topic, hajime2_stem in (("咲き", "咲き"), ("散り", "散り")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[hajime2_stem + "始めた"] = hajime2_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[hajime2_stem + "始めました"] = hajime2_topic


EVENT_INTRANSITIVE_WRITE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<action>" + "|".join(sorted(EVENT_INTRANSITIVE_ACTION_TOPICS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)
EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS = {
    "疲れる": "疲れ", "疲れます": "疲れ",
    "寝る": "寝", "寝ます": "寝",
    "起きる": "起き", "起きます": "起き",
    "走る": "走り", "走ります": "走り",
    "歩く": "歩き", "歩きます": "歩き",
    "泳ぐ": "泳ぎ", "泳ぎます": "泳ぎ",
    # manner/directional te-ki plans (`明日泳いでくる`): exact compound surfaces. plain
    # activity queries stay separate in the yes/no matcher; cancellation can target the
    # compound surface itself
    "走ってくる": "走り", "走ってきます": "走り",
    "歩いてくる": "歩き", "歩いてきます": "歩き",
    "泳いでくる": "泳ぎ", "泳いできます": "泳ぎ",
    "遊ぶ": "遊び", "遊びます": "遊び",
    "泣く": "泣き", "泣きます": "泣き",
    "笑う": "笑い", "笑います": "笑い",
    "休む": "休み", "休みます": "休み",
    "話す": "話", "話します": "話",
    "歌う": "歌", "歌います": "歌",
    "踊る": "踊り", "踊ります": "踊り",
    "困る": "困り", "困ります": "困り",
    "働く": "働き", "働きます": "働き",
    "帰る": "帰り", "帰ります": "帰り",
    "出かける": "出かけ", "出かけます": "出かけ",
    "食べる": "食べ", "食べます": "食べ",
    "飲む": "飲み", "飲みます": "飲み",
}
for activity_topic, activity_forms in OBJECTLESS_ACTIVITY_VERBS.items():
    EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS[activity_forms[2]] = activity_topic
    EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS[activity_forms[3]] = activity_topic


EVENT_INTRANSITIVE_FUTURE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<action>" + "|".join(sorted(EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)
EVENT_INTRANSITIVE_FUTURE_ACTION_KEYS = {
    (action if action.endswith("ます") else action + "予定"): topic
    for action, topic in EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS.items()
}
EVENT_INTRANSITIVE_NEGATIVE_CANCEL_BASE = {
    "疲れない": "疲れ", "寝ない": "寝", "起きない": "起き",
    "走らない": "走り", "歩かない": "歩き", "待たない": "待ち", "泳がない": "泳ぎ",
    "遊ばない": "遊び", "泣かない": "泣き", "笑わない": "笑い",
    "休まない": "休み", "話さない": "話", "歌わない": "歌",
    "踊らない": "踊り", "困らない": "困り", "働かない": "働き", "帰らない": "帰り",
    "食べない": "食べ", "飲まない": "飲み",
}
for activity_topic, activity_forms in OBJECTLESS_ACTIVITY_VERBS.items():
    EVENT_INTRANSITIVE_NEGATIVE_CANCEL_BASE[activity_forms[4]] = activity_topic


EVENT_INTRANSITIVE_NEGATIVE_CANCEL_ACTION_TOPICS = {
    **EVENT_INTRANSITIVE_NEGATIVE_CANCEL_BASE,
    **{action[:-2] + "ません": topic for action, topic in EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS.items() if action.endswith("ます")},
}
EVENT_FUTURE_WRITE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<topic>[^をは？\s、。]{1,15})(?P<objp>[をも])(?P<action>[^。？]{1,30}(?:予定|する|る|う|く|ぐ|す|つ|ぬ|ぶ|む))。?$"
)


# casual wo-drop object futures (`明日牛乳買う`/`明日は仕事休む`): the を-marked frame above
# covers the written register, but casual speech drops を freely and every such plan fell
# to honest-None — the dominant real-world register for shopping/chore plans was invisible.
# scope is deliberately the high-frequency core verb families only: dictionary/masu forms
# of the drop-wo past lexicon, so write/read morphology stays symmetric
EVENT_DROP_WO_FUTURE_ACTIONS = (
    "見ます", "見る", "観ます", "観る", "食べます", "食べる", "飲みます", "飲む", "呑みます", "呑む", "吸います", "吸う", "贈ります", "贈る",
    "読みます", "読む", "書きます", "書く", "作ります", "作る", "買います", "買う",
    "聞きます", "聞く", "使います", "使う", "洗います", "洗う", "送ります", "送る",
    "休みます", "休む", "出します", "出す",
    "連れて行きます", "連れて行く", "連れてきます", "連れてくる", "連れて行ってきます", "連れて行ってくる",
    "持って行きます", "持って行く", "持ってきます", "持ってくる", "持って行ってきます", "持って行ってくる",
)
# exact directional te-ki plans for the core object verbs (`明日パン買ってくる`). unlike
# positive past these stay exact: the plan is the compound errand, while plain `買う` remains
# a separate weaker query. closed to te-stems whose core future pair is registered above
EVENT_DROP_WO_FUTURE_TEKI_TE = (
    "見て", "食べて", "飲んで", "呑んで", "吸って", "贈って", "読んで", "書いて", "作って", "買って",
    "聞いて", "使って", "洗って", "送って", "出して",
)
EVENT_DROP_WO_FUTURE_ACTIONS = EVENT_DROP_WO_FUTURE_ACTIONS + tuple(
    te + suffix for te in EVENT_DROP_WO_FUTURE_TEKI_TE for suffix in ("きます", "くる")
)
EVENT_DROP_WO_FUTURE_WRITE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<drop_marker>ばっかり|ばかり|ばっか)?(?P<action>" + "|".join(sorted(EVENT_DROP_WO_FUTURE_ACTIONS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)
EVENT_DROP_WO_FUTURE_QUERY_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)[、は]?)?"
    + r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<drop_marker>ばっかり|ばかり|ばっか)?(?P<action>" + "|".join(sorted(EVENT_DROP_WO_FUTURE_ACTIONS, key=len, reverse=True)) + r")(?:の)?[?？]$"
)

PURPOSE_MASU_STEMS = tuple(sorted({action[:-2] for action in EVENT_DROP_WO_FUTURE_ACTIONS if action.endswith("ます") and "て" not in action}, key=len, reverse=True))
PURPOSE_LEXICAL_ACTIVITY_NOUNS = {"花見", "お花見", "月見", "お月見", "雪見", "お使い", "見送り", "お見送り", "落書き", "立ち飲み", "立ち食べ", "見聞き"}


def valid_purpose_object_stem(object_topic, stem):
    # time/place-activity compounds (`昼飲み`/`夏休み`) are not object+purpose splits:
    # canonicalizing them as `昼を飲みに行く` asserts nonsense. the bare honorific お is
    # likewise never an object (`お使い`)
    if stem == "休み" or object_topic == "お":
        return False
    if re.fullmatch(r"(?:午前中|午前|午後|昼休み|朝|昼|夜|夕方|晩|深夜|夜中|春|夏|秋|冬)", object_topic):
        return False
    if stem in ("飲み", "呑み") and object_topic in ("家", "宅", "外"):
        return False
    return True


def split_purpose_movement_topic(topic):
    if topic in PURPOSE_LEXICAL_ACTIVITY_NOUNS:
        return None
    for stem in PURPOSE_MASU_STEMS:
        if not topic.endswith(stem):
            continue
        object_topic = topic[:-len(stem)]
        if not object_topic:
            continue
        # one-kanji object+one-mora stem activities (`花見`) are lexical nouns, not object splits
        if len(object_topic) == 1 and len(stem) == 1:
            continue
        if not valid_purpose_object_stem(object_topic, stem):
            continue
        return object_topic, stem
    return None


EVENT_SUBJECT_RE = re.compile(r"^(?:私|僕|俺|わたし|ぼく|おれ)(?:は|が)")
EVENT_THIRD_SUBJECT_RE = re.compile(r"^(?P<subject>" + EVENT_COMPANION_CORE + r")(?:は|が)")
# manner/aspect and quantity/degree adverbs are safe to drop from object identity; short
# additive/frequency adverbs like `も`/`また` are ambiguous with real nouns such as `もも`/`またたび`
EVENT_LEAD_ADVERB_RE = re.compile(r"^(?:(?:もう一度|もう|初めて|はじめて|とりあえず|一応|ちょっと|ちゃんと|やっと|ようやく|無事に?|偶然|たまたま|ちょうど|ついに|遂に|なかなか|一日中|1日中|ずっと|結局|マジで|まじで|ガチで|がちで|まじ(?=[一-龥ァ-ン])|マジ(?=[一-龥ァ-ン])|うっかり|なんとなく|せっかく|わざわざ|確か|まさか|無理やり|無理矢理|急に|突然|いやー|いやぁ|あー|あぁ|てか|ていうか|思わず|なんか|なんだか|いきなり|だんだん|ついつい|思いっきり|しっかり|がっつり|たっぷり|ばっちり|少しずつ|どんどん|超絶|ちょー|一生懸命|精一杯|目一杯|ガンガン|死ぬほど|半端なく|ふらふら|うろうろ|のそのそ|まったり|てくてく|ふらっと|ふらり|久しぶりに|久々に|ひさしぶりに|帰り道に|帰りに|ついでに|つい(?!さっき|に|で)|たった|わずか|また(?!たび|ぎ))(?!の|した)|(?:たくさん|いっぱい|少し|かなり|とても|すごく|めちゃくちゃ|めっちゃ|めちゃ)(?:の)?)[、]?")
EVENT_QUANTITY_LEAD_RE = re.compile(r"^(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?P<attributive_no>の)?[、]?")
EVENT_COUNTER_COMPOUND_RE = re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回(?:戦|目|生)|時間目)")
# 杯 is absent: it joined the quantity core (`コーヒー3杯飲んだ`), whose positions segment
# correctly — the compound-ambiguity rejection stays for the noun-compounding counters
# つ is the generic counter: `資料2つ作った` otherwise fuses the counter into the topic
# (`資料2つ`) — unreachable by either object or count query, the exact lying class the
# rejection exists to prevent. compound ambiguity (`二つ星`) argued for rejection already
EVENT_OBJECT_COUNTER_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十])(?:冊|個|枚|本|曲|つ|種類|匹|羽|頭|台|軒|隻|足|話)")
EVENT_ATTRIBUTIVE_OBJECT_COUNTER_RE = re.compile(r"(?P<count>(?:[0-9]+|[一二三四五六七八九十])(?:冊|個|枚|本|曲|つ|種類|杯|匹|羽|頭|台|軒|隻|足|話))の(?P<object>[^をはがにへ？\s、。の]{1,15})を")
# half-stack suffixes (`9時半ごろ`) are one clock expression — the single-suffix
# alternation missed them and the object frame fused `ごろに` into the topic
EVENT_CLOCK_TIME_RE = re.compile(r"(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?!間)(?:半(?:ごろ|頃)?|ごろ|頃|すぎ|過ぎ|前)?に?")
EVENT_FREQUENCY_LEAD = r"(?:よく|たまに|時々|ときどき|いつも|たいてい)"


def strip_event_lead_adverb(text):
    return EVENT_LEAD_ADVERB_RE.sub("", text, count=1)


def normalize_event_lead_adverb(text):
    quantity_match = EVENT_QUANTITY_LEAD_RE.match(text)
    if not quantity_match:
        return strip_event_lead_adverb(text)
    quantity = quantity_match.group("quantity")
    # numeric quantity + の is attributive object content (`2時間の映画`/`5キロの道`), not
    # event duration/distance: moving it onto the action (`映画を2時間見た`) asserts a
    # different event. keep the noun phrase intact; the write frame indexes its head noun
    if quantity_match.group("attributive_no") and re.fullmatch(EVENT_NUMERIC_QUANTITY_CORE, quantity):
        return text
    rest = strip_event_lead_adverb(text[quantity_match.end():])
    # `とても疲れて寝た` degrees the cause (`very tired`), not the sleeping;
    # moving `とても` onto the action would invert the claim
    if re.match(EVENT_CAUSAL_TE_SURFACE, rest):
        return text
    # the quantity itself can be the causal-te stem (`忙しくて映画を見た`): relocating the
    # く-adverb splits it from て and mangles the surface (`て映画を忙しく見た`) — the
    # quantity+cause is one constituent, never a free quantity
    if quantity.endswith("く") and rest.startswith("て"):
        return text
    object_index = rest.find("を")
    # pre-object quantity is grammatical, but the trained event schema is object-first;
    # keep the meaning by moving it into the action only when the object boundary is explicit
    if 0 < object_index <= 30:
        return rest[:object_index + 1] + quantity + rest[object_index + 1:]
    movement = EVENT_MOVEMENT_RE.fullmatch(rest) or EVENT_MOVEMENT_LATE_COMPANION_RE.fullmatch(rest) or EVENT_MOVEMENT_SOURCE_RE.fullmatch(rest) or EVENT_MOVEMENT_FUTURE_RE.fullmatch(rest) or EVENT_MOVEMENT_LATE_COMPANION_FUTURE_RE.fullmatch(rest) or EVENT_MOVEMENT_SOURCE_FUTURE_RE.fullmatch(rest)
    if movement and not movement.groupdict().get("quantity"):
        return event_adjunct_from_match(movement) + quantity + re.sub(r"(?:とか|だけ)$", "", movement.group("topic")) + movement.group("particle") + movement.group("action")
    intransitive = EVENT_INTRANSITIVE_WRITE_RE.fullmatch(rest) or EVENT_INTRANSITIVE_FUTURE_RE.fullmatch(rest)
    if intransitive and not intransitive.groupdict().get("quantity"):
        return event_adjunct_from_match(intransitive) + quantity + intransitive.group("action")
    drop_wo = EVENT_DROP_WO_WRITE_RE.fullmatch(rest)
    if drop_wo and not drop_wo.groupdict().get("quantity"):
        return event_adjunct_from_match(drop_wo) + quantity + drop_wo.group("topic") + (drop_wo.group("drop_marker") or "") + HIRAGANA_DROP_WO_TO_KANJI.get(drop_wo.group("action"), drop_wo.group("action"))
    suru = EVENT_SURU_WRITE_RE.fullmatch(rest) or EVENT_SURU_FUTURE_RE.fullmatch(rest)
    if suru and not suru.groupdict().get("quantity"):
        return event_adjunct_from_match(suru) + quantity + suru.group("topic") + suru.group("action")

    # future suffixes prevent the normal write regexes from matching before the suffix is
    # stripped in parse_event_write. match the core here so leading quantity is not erased
    punctuation = "。" if rest.endswith("。") else ""
    body = rest[:-1] if punctuation else rest
    for suffix in ("予定です", "予定だ", "予定", "つもりです", "つもりだ", "つもり", "ことにしました", "ことにした"):
        if not body.endswith(suffix):
            continue
        core = body[:-len(suffix)]
        movement = EVENT_MOVEMENT_FUTURE_RE.fullmatch(core) or EVENT_MOVEMENT_LATE_COMPANION_FUTURE_RE.fullmatch(core) or EVENT_MOVEMENT_SOURCE_FUTURE_RE.fullmatch(core)
        if movement and not movement.groupdict().get("quantity"):
            return event_adjunct_from_match(movement) + quantity + re.sub(r"(?:とか|だけ)$", "", movement.group("topic")) + movement.group("particle") + movement.group("action") + suffix + punctuation
        intransitive = EVENT_INTRANSITIVE_FUTURE_RE.fullmatch(core)
        if intransitive and not intransitive.groupdict().get("quantity"):
            return event_adjunct_from_match(intransitive) + quantity + intransitive.group("action") + suffix + punctuation
        suru = EVENT_SURU_FUTURE_RE.fullmatch(core)
        if suru and not suru.groupdict().get("quantity"):
            return event_adjunct_from_match(suru) + quantity + suru.group("topic") + suru.group("action") + suffix + punctuation
    thought_body = body
    for suffix in ("と思っています", "と思っている", "と思います", "と思う"):
        if thought_body.endswith(suffix):
            thought_body = thought_body[:-len(suffix)]
            break
    converted = volitional_dictionary_form(thought_body)
    if converted:
        movement = EVENT_MOVEMENT_FUTURE_RE.fullmatch(converted) or EVENT_MOVEMENT_LATE_COMPANION_FUTURE_RE.fullmatch(converted) or EVENT_MOVEMENT_SOURCE_FUTURE_RE.fullmatch(converted)
        if movement and not movement.groupdict().get("quantity"):
            return event_adjunct_from_match(movement) + quantity + re.sub(r"(?:とか|だけ)$", "", movement.group("topic")) + movement.group("particle") + movement.group("action") + punctuation
        intransitive = EVENT_INTRANSITIVE_FUTURE_RE.fullmatch(converted)
        if intransitive and not intransitive.groupdict().get("quantity"):
            return event_adjunct_from_match(intransitive) + quantity + intransitive.group("action") + punctuation
        suru = EVENT_SURU_FUTURE_RE.fullmatch(converted)
        if suru and not suru.groupdict().get("quantity"):
            return event_adjunct_from_match(suru) + quantity + suru.group("topic") + suru.group("action") + punctuation
    return quantity + rest


SHORT_ADVERB_NOUN_PREFIXES = ("もも", "もち", "もやし", "もんじゃ", "もずく", "もろこし", "もみじ", "もめん", "またたび", "またぎ")
DAYPART_COMPOUND_OBJECTS = ("朝日", "朝顔", "朝食", "朝ご飯", "昼食", "昼ご飯", "夜曲", "夜空", "夜食", "夜ご飯", "夜桜", "夜風", "夜道", "夜光虫", "夜行列車", "昼飯", "朝飯", "夜飯", "夕食", "夕飯", "晩ご飯", "晩飯", "昼寝", "朝風呂", "夜更かし", "夜遊び")
DAYPART_COMPOUND_ACTIVITIES = ("昼寝", "夜更かし", "朝寝坊")


def lexical_daypart_compound(surface):
    # time-noun compounds starting with a daypart morpheme (`昼下がりに`/`夜明け前に`/`朝イチで`) —
    # the leading 朝/昼/夜/夕 is part of the time noun itself, never a strippable daypart prefix
    if surface.startswith(("朝方", "朝イチ", "昼下がり", "夜明け", "夜更け", "昼前", "昼過ぎ", "昼すぎ", "明け方", "夕暮れ", "日暮れ")):
        return True
    for topic in DAYPART_COMPOUND_OBJECTS:
        # any particle after the compound proves noun function (`夜行列車に乗った`) — the strip
        # must not eat the daypart morpheme of a noun that is clearly being used as one
        if any(surface.startswith(topic + marker) for marker in ("を", "は", "も", "が", "に", "で")):
            return True
        drop_negative_actions = tuple(drop_wo_negative_to_positive()) if "drop_wo_negative_to_positive" in globals() else ()
        if any(surface.startswith(topic + action) for action in EVENT_DROP_WO_ACTIONS + drop_negative_actions):
            return True
        # intransitive/occurrence verbs (`朝顔咲いた`/`朝顔が咲いた`/`夜風に当たった`): the compound
        # noun is the subject, not a daypart prefix — without these the strip would mangle the
        # flower into 顔咲いた. the particle between topic and verb is optional in casual speech,
        # so check both directly-concatenated and particle-marked shapes
        for action in tuple(EVENT_INTRANSITIVE_ACTION_TOPICS) + ("咲いた", "咲きました", "受かった", "受かりました", "当たった", "当たりました"):
            if surface.startswith(topic + action):
                return True
            if any(surface.startswith(topic + particle + action) for particle in ("が", "は", "も", "に")):
                return True
    # progressive/incomplete aspects included (`昼寝してた`/`夜更かししている`): without them
    # the daypart strip eats 昼/夜 and the remainder parses as a garbage progressive —
    # corruption, not coverage
    return any(
        surface.startswith(activity + action)
        for activity in DAYPART_COMPOUND_ACTIVITIES
        for action in ("した", "しました", "する", "します", "を", "してた", "していた", "していました", "してる", "している", "しています", "してない", "していない", "しなかった", "しませんでした")
    )


def ambiguous_delimiterless_daypart(normalized):
    match = re.match(r"^(?:" + EVENT_TIME_PATTERN + r")(?P<daypart>午前中|午前|午後|朝|昼|夜|晩|夕方|深夜)", normalized)
    if not match:
        return False
    # `明日午後2時に` is a clock, not a bare daypart: the digits disambiguate it from
    # compound objects like `夜空`
    if re.match(r"(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?!間)", normalized[match.end() - len(match.group("daypart")):] if match.group("daypart") in ("午前", "午後") else ""):
        return False
    surface = match.group("daypart") + normalized[match.end():]
    return not lexical_daypart_compound(surface)


NI_INITIAL_NOUNS = ("にんじん", "にんにく", "にく", "にほん", "にほんご", "にっぽん", "にわとり", "にわ", "にぎり", "にしん", "にら", "におい", "にがうり")


def invalid_ni_initial_topic(topic):
    # hiragana `に` + kanji/katakana after a time word is usually a temporal particle and is
    # stripped before parsing. remaining `に...` is accepted only for a small noun lexicon;
    # otherwise fake topics like `に映画`/`に実家` would become silent corruption
    return topic.startswith("に") and not topic.startswith(NI_INITIAL_NOUNS)


def canonical_event_topic(topic):
    topic = strip_event_lead_adverb(topic)
    if not topic or invalid_ni_initial_topic(topic):
        return None
    # companion-particle fusion (`昨日母とやり直した` → topic `母と` + nonsense surface
    # `母とをやり直した` — write-ack lying): the drop-wo frame captures companion+と as
    # the object topic when a registered compound action follows. a person noun plus a
    # case particle is never an object noun — the companion adjunct extraction owns the
    # truthful parse for frames that support it. plain nouns ending in と/に (こと/もの)
    # are not in the companion lexicon, so they pass untouched
    if len(topic) >= 2 and topic[-1] in "とにでへが" and topic[:-1] in EVENT_COMPANION_WORDS:
        return None
    if len(topic) >= 4 and topic.endswith("さんと"):
        return None
    # adjunct-led compound fusion (`昨日母と読み終わった` → junk key `母と読み` + nonsense
    # surface `母と読みが終わった` — write-ack lying): the occurrence/completion frames split
    # the compound at the adjunct boundary when a companion leads, fusing person+と+stem into
    # one fake object noun. no real object noun opens with person+と — the truthful parse
    # (companion adjunct + compound completion) is beyond the current frames, so honest-None
    # is the strict improvement. simple intransitives (`母と寝た`) never produce this shape
    for companion_word in EVENT_COMPANION_WORDS:
        if topic.startswith(companion_word + "と") and len(topic) > len(companion_word) + 1:
            return None
    # bare day-count `3日`/`五日` as object topic: `3日走った` is duration/date ambiguous
    # (ni-drop), never a countable object — the object frame otherwise stores `3日を走った`
    # under fake topic `3日` and `走りの経験は？` denies the run (write-ack lying).
    # explicit durations (`3日間`) are quantities, not topics, so no legitimate topic is hit
    if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)日", topic):
        return None
    # explicit duration units as object topic: the positive frames extract `3日間`/`2週間`
    # as quantities, but the negative intransitive frame has no quantity slot and falls
    # through to the object frame — `昨日3日間走らなかった` corrupted into `昨日3日間を走らなかった`
    # under fake topic `3日間`, denying the run from `走り` (write-ack lying). honest-None
    # beats corruption; negative long-duration coverage is a unit-list unification backlog
    if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:日間|週間|ヶ月間|か月間)", topic):
        return None
    # clock expressions are never memory topics — they are time modifiers. frames whose topic
    # charset admits digits/particles capture `3時に着いた` as topic `3時` (the movement/occurrence
    # frames have no clock group for these verbs), storing an unreachable, semantically wrong
    # memory (corruption class). honest rejection beats a wrong memory; absorbing clock+bare-
    # arrival properly is a coverage backlog item
    # named clock-times are equally never topics: `正午に着いた` captured topic `正午` the
    # same way digit clocks did — unreachable, semantically wrong memory. 未明/真夜中/夜更け
    # are the remaining common late-night/early-morning clock nouns
    if re.fullmatch(r"(?:(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?|(?:午前中|午前|午後|昼休み|朝|昼|夜|夕方|晩|深夜|夜中|正午|未明|真夜中|夜更け|早朝|明け方)(?:過ぎ|すぎ|ごろ|頃)?)", topic):
        return None
    # bare `も`/`また` usually mean also/again before an object, but the same surface can be
    # a real noun prefix (`もも`/`またたび`). without morphology we cannot separate the two,
    # so outside a small noun-prefix lexicon reject rather than storing a fused topic
    if not topic.startswith(SHORT_ADVERB_NOUN_PREFIXES):
        for adverb in ("も", "また"):
            if topic.startswith(adverb) and len(topic) - len(adverb) >= 2:
                return None
    # daypart-fusion topics (`昨日未明パンを食べた` → junk key `未明パン`): the composite
    # date+daypart is not in the time pattern, so the daypart fuses into the object noun —
    # unreachable by any natural query while the write acks (write-ack lying). these dayparts
    # are never noun prefixes in everyday object vocabulary (早朝便/深夜番組 are marginal
    # compounds, the fusion corruption is systematic). the bare forms are already rejected
    # by the clock regex above; this catches the fused remainder
    for daypart in ("未明", "真夜中", "夜更け", "早朝", "明け方"):
        if topic.startswith(daypart) and len(topic) - len(daypart) >= 2:
            return None
    # pure quantity/degree words are never object nouns: `昨日すこし食べすぎた` split the
    # adverb off as the object and canonicalized the nonsense `すこしを食べすぎた` behind
    # an ack (write-ack lying). the adverbial reading is the only natural one
    if topic in ("すこし", "少し", "たくさん", "いっぱい", "ちょっと", "かなり"):
        return None
    # pure manner adverbs are never object/place nouns either: `ぴったり間に合った` made the
    # ni-drop frame canonicalize `ぴったりに間に合った` indexed under the adverb itself
    # (write-ack lying). honest rejection beats the wrong memory; manner-preserving frames
    # are a design-level coverage item
    if topic in ("ぴったり", "ばっちり", "ギリギリ", "ぎりぎり", "なんとか", "どうにか", "すぐ"):
        return None
    # から-initial topics are never nouns: `昨日から熱があった` fuses the source particle
    # into the symptom topic (`から熱`) — an unreachable non-word index key behind an ack
    # (write-ack lying). genuine continuing-state semantics need a dedicated frame (#918
    # negative result); until then honest-None beats the corrupted memory
    # exception: からあげ/からし/からすみ are real nouns starting with から (fried chicken
    # is a high-frequency food topic — the suite pins it). all other から-initial topics are
    # source-particle fusion
    if topic.startswith("から") and not topic.startswith(("からあげ", "からし", "からすみ", "から揚げ")):
        return None
    # object-first topicalization (`映画昨日見た`) fuses the time word into the topic
    # (`映画昨日` + nonsense `映画昨日を見た` behind an ack — write-ack lying). no japanese
    # noun embeds a core date word; honest rejection beats the corrupted memory
    if any(w in topic for w in ("昨日", "今日", "明日", "おととい", "あさって")):
        return None
    # te-form fragments are never topic material: unregistered chain-lead verbs fragment
    # mid-conjugation and the remainder fuses into the object capture (`昨日転んで膝を怪我した`
    # -> topic `んで膝` + canonical `昨日んで膝を転怪我した` — total nonsense). no japanese noun
    # starts with んで; rejecting converts the write to honest-None instead of corruption
    if topic.startswith("んで"):
        return None
    # quantity/manner words as bare topic are always frame-mismatch corruption (`ゆっくり走らなかった`
    # putting ゆっくり in topic position) — the positive frames capture these in the quantity
    # group, so a bare-topic hit never happens on a correct parse
    if topic in ("たくさん", "いっぱい", "少し", "かなり", "とても", "すごく", "めちゃくちゃ", "めっちゃ", "めちゃ", "早く", "はやく", "速く", "遅く", "おそく", "ゆっくり", "ぐっすり", "そっと", "こっそり", "急いで", "きっちり", "また"):
        return None
    # temporal-period nouns as bare object are always time-adjunct frame-mismatch
    # corruption (`月末払った` -> `月末を払った` impossible object)
    if topic in ("月末", "月初", "年度末", "週明け", "年明け", "年末", "週末"):
        return None
    # comma-less correction openers fuse into the object (`いや映画見た` -> topic `いや映画`):
    # no noun legitimately starts with these interjections, so the topic is always opener fusion.
    # rejecting here lets the correction-prefix fallback strip the opener and parse the bare
    # object instead. `違う` is deliberately NOT guarded — it is a real adjective
    # (`違う映画を見た` = a different movie) whose fused topic is truthful
    if re.match(r"^(?:いや|うそ|うっそ|嘘)", topic) and topic not in ("うそ", "うっそ", "嘘"):
        return None
    # duration+adverb as bare topic (`10分早く着いた` fused into the movement destination,
    # canonicalizing nonsense `10分早くに着いた`): a duration expression is never a place
    if re.fullmatch(r"(?:[0-9]+|[一二三四五六七八九十]{1,2})(?:分|時間)(?:半)?(?:早く|はやく|遅く|おそく)?", topic):
        return None
    # season/first-time attributive fusion (`今年初めての雪が降った`): the occurrence frame
    # indexes under the whole attributive `今年初めての雪` and bare-noun queries (`雪降った？`)
    # deny existing memory — write-ack lying. the attributive is indexing noise: strip it
    # from the topic only; the surface stays verbatim, so the memory remains truthful.
    # mirrors the #869 leading-の strip (index-only, never surface)
    attributive_strip = re.sub(r"^(?:今年|今シーズン|今月|今週)?(?:初めて|最初)の(?=\S)", "", topic)
    if attributive_strip:
        topic = attributive_strip
    # te/de-final topics are te-compound fusion (`猫病院連れて行った` swallowing 連れて into
    # the topic), which canonicalizes to nonsense (`連れてに行った`). japanese nouns do not
    # end in bare て/で, and drop_wo already rejected this shape without any regression —
    # unify the guard across all frames
    if topic.endswith(("て", "で")):
        return None
    return topic


MEETING_ACTION_SURFACE = r"(?:会いませんでした|会わなかった|会いません|会わない|会いました|会った|会います|会う)"


def normalize_meeting_surface(text):
    pos = 0
    time_match = re.match(EVENT_TIME_PATTERN, text)
    if time_match:
        pos = time_match.end()
    subject_match = re.match(EVENT_COMPANION_CORE + r"が", text[pos:])
    if subject_match:
        pos += subject_match.end()
    prefix, body = text[:pos], text[pos:]
    if not body:
        return text
    quantity = r"(?P<quantity>" + EVENT_QUANTITY_CORE + r")?"
    person = r"(?P<person>" + EVENT_COMPANION_CORE + r")"
    action = r"(?P<action>" + MEETING_ACTION_SURFACE + r")"
    suffix = r"(?P<suffix>(?:のを|ことを)(?:やめた|やめる|取りやめた|取りやめる|取り止めた|取り止める|中止した|中止する|キャンセルした|キャンセルする)|(?:よね|よ|ね|の)?。?)"
    place = r"(?P<place>[^をは？\s、。]{1,20}?で)"

    def canonical(match):
        return (
            prefix
            + (match.groupdict().get("place") or "")
            + (match.groupdict().get("quantity") or "")
            + match.group("person")
            + "に"
            + match.group("action")
            + match.group("suffix")
        )

    patterns = (
        re.compile(r"^" + quantity + person + r"と(?:" + place + r")?" + action + suffix + r"$"),
        re.compile(r"^" + quantity + place + person + r"と" + action + suffix + r"$"),
        re.compile(r"^" + quantity + person + r"に" + place + action + suffix + r"$"),
    )
    for pattern in patterns:
        match = pattern.fullmatch(body)
        if match:
            return canonical(match)
    return text


INCOMING_COMMUNICATION_CORE = r"(?:電話|メール|LINE|メッセージ|手紙|連絡|チャット|返事|返信|回答|返答|応答|答え|知らせ|お知らせ|通知|お返事|便り)"
INCOMING_RECEIPT_ACTIONS = {
    "あった": "もらった", "ありました": "もらいました", "来た": "もらった", "来ました": "もらいました",
    "なかった": "もらわなかった", "ありませんでした": "もらいませんでした", "来なかった": "もらわなかった", "来ませんでした": "もらいませんでした",
    "ある": "もらう", "あります": "もらいます", "来る": "もらう", "来ます": "もらいます",
    "ない": "もらわない", "ありません": "もらいません", "来ない": "もらわない", "来ません": "もらいません",
}
INCOMING_ACTION_SURFACE = "(?:" + "|".join(sorted(INCOMING_RECEIPT_ACTIONS, key=len, reverse=True)) + ")"


def normalize_incoming_communication_surface(text):
    pos = 0
    time_match = re.match(EVENT_TIME_PATTERN, text)
    if time_match:
        pos = time_match.end()
    subject_match = re.match(EVENT_COMPANION_CORE + r"が", text[pos:])
    if subject_match:
        pos += subject_match.end()
    prefix, body = text[:pos], text[pos:]
    pattern = re.compile(
        r"^(?P<sender>[^をはが？\s、。]{1,15}から)?(?P<communication>" + INCOMING_COMMUNICATION_CORE + r")が?"
        + r"(?P<action>" + INCOMING_ACTION_SURFACE + r")(?P<suffix>(?:よね|よ|ね|の)?。?)$"
    )
    match = pattern.fullmatch(body)
    if not match:
        return text
    return (
        prefix
        + match.group("communication")
        + "を"
        + (match.group("sender") or "")
        + INCOMING_RECEIPT_ACTIONS[match.group("action")]
        + match.group("suffix")
    )


TRAILING_NOISE_RE = re.compile(r"(?:[!！…~〜]+|(?<=[ただ])ー+|w{1,4}|ｗ{1,4}|\^{1,2}|[(（]笑[)）]|笑|なあ|なぁ|[\U0001F000-\U0001FAFF☀-➿️‍♀-♂〰〽㊗㊙])+$")


def strip_trailing_noise(text):
    # casual trailing noise (`見た!`/`見たwww`/`見た(笑)`) carries no memory content but otherwise
    # blocks the write entirely. anchored at the absolute end so topic/verb content is untouched.
    # question marks are NOT noise: stripping them inverted queries into writes (97-test regression)
    return TRAILING_NOISE_RE.sub("", text)


def normalize_attributive_object_counter(text):
    # `3個のリンゴを食べた` is the attributive form of the already-supported
    # postposed counter (`リンゴを3個食べた`); unlike bare pre-object counters,
    # the explicit の makes the object/count boundary unambiguous
    return EVENT_ATTRIBUTIVE_OBJECT_COUNTER_RE.sub(lambda m: m.group("object") + "を" + m.group("count"), text)


def normalize_payment_money_amount(text):
    # `電気代5000円払った`/`5000円電気代を払った` fuse the amount into the object.
    # payment verbs make the boundary unambiguous; canonicalize to the already-supported
    # object surface `電気代を5000円払った`
    money = r"(?:[0-9]+(?:万|千)?|[一二三四五六七八九十百千万]+)円"
    def trailing_payment_repl(match):
        # digits inside the amount itself must not become a fake purpose (`5000円` → `5を000円`)
        if re.search(r"[0-9一二三四五六七八九十百千万]$", match.group("purpose")):
            return match.group(0)
        # te-form endings are the chain connective, not a payment purpose — `パンを買って100円
        # 払った` inserting を after `買って` produced the garbage surface `買ってを100円払った`
        # (write-ack lying). chained payment semantics is unsupported; leaving the surface
        # untouched falls through to the honest path instead of corrupting it
        if match.group("purpose").endswith(("て", "で")):
            return match.group(0)
        return match.group("purpose") + "を" + match.group("amount") + match.group("action")

    text = re.sub(r"(?P<purpose>[^をはがにへ？\s、。]{1,15}?)(?P<amount>" + money + r")(?P<action>払った|払いました)(?=(?:の)?。?$)", trailing_payment_repl, text)
    text = re.sub(r"(?P<amount>" + money + r")(?P<purpose>[^をはがにへ？\s、。]{1,15}?)を(?P<action>払った|払いました)(?=(?:の)?。?$)", lambda m: m.group("purpose") + "を" + m.group("amount") + m.group("action"), text)
    return text


def normalize_transport_kuru_orthography(text):
    return re.sub(
        r"((?:連れ|持っ)て(?:行って)?)来(ませんでした|なかった|ない|ました|ます|た|る)",
        lambda m: m.group(1) + {
            "ませんでした": "きませんでした",
            "なかった": "こなかった",
            "ない": "こない",
            "ました": "きました",
            "ます": "きます",
            "た": "きた",
            "る": "くる",
        }[m.group(2)],
        text,
    )


def reorder_after_particle_movement_quantity(text):
    # after-particle movement quantity (`測時台に2時間行った`): without reordering the write
    # corrupts — positive/negative forms index under the verb stem `行き` where no canonical
    # query or recall can reach them (write-ack lying; `測時台の経験は？` actively denies).
    # duration/length quantities float freely in japanese, so hoisting the quantity before
    # the topic is meaning-preserving and converges onto the proven pre-particle path.
    # the topic charset excludes companion/particle characters, so the match can never eat
    # adjuncts — `母と測時台に2時間行った` correctly yields `母と2時間測時台に行った`.
    # count (`3回`) is included too: `測時台に3回行った` is unambiguous occurrence count and
    # the canonical pre-position path re-renders it post-position verbatim either way.
    # must run after the time word is stripped — otherwise the greedy topic eats `昨日`
    movement_negative_actions = "|".join(sorted(MOVEMENT_NEGATIVE_TO_POSITIVE, key=len, reverse=True))
    quantity_core = r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分|回|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)"
    verb_lookahead = r"(?=(?:" + MOVEMENT_VERB_PAST + r"|" + MOVEMENT_VERB_FUTURE + r"|" + movement_negative_actions + r"))"
    text = re.sub(
        r"(?P<topic>[^をはがにへでと、。]{1,15})(?P<particle>に|へ)(?P<quantity>" + quantity_core + r")" + verb_lookahead,
        r"\g<quantity>\g<topic>\g<particle>",
        text,
    )
    # ni-drop topic-quantity fusion (`測時台2時間行った`): without the particle the write
    # fuses topic+quantity into a fake destination noun (`測時台2時間に行った` under key
    # `測時台2時間`) that no canonical query or recall can reach — write-ack lying.
    # hoisting the quantity and restoring the particle converges onto the canonical path
    # the topic must not end in a numeral: greedy matching otherwise splits the quantity's
    # own leading digits into the topic (`測時台25メートル` -> topic `測時台2` + `5メートル`)
    return re.sub(
        r"(?P<topic>[^をはがにへでと、。]{1,15})(?<![0-9０-９一二三四五六七八九十百千万])(?P<quantity>" + quantity_core + r")" + verb_lookahead,
        r"\g<quantity>\g<topic>に",
        text,
    )


def reorder_postposed_suru_quantity(text):
    # postposed-quantity wo-drop suru (`確認3回した`): without reordering the write corrupts —
    # digit-splitting objectifies the count (`確認3を回した`) or fuses the quantity into a fake
    # topic (`確認2時間`/`確認25メートル`), neither reachable by any query (write-ack lying).
    # hoisting the quantity before the suru noun converges onto the proven canonical path
    # (`3回確認した`/`2時間確認した`/`25メートル確認した`). the topic must not end in a numeral —
    # same digit-split guard as the ni-drop movement reorder. negatives/futures converge onto
    # the canonical path's own handling (negative count is an honest reject there)
    suru_quantity_core = r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分|回|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)"
    return re.sub(
        r"(?P<topic>[^をはがにへでと、。]{1,15})(?<![0-9０-９一二三四五六七八九十百千万])(?P<quantity>" + suru_quantity_core + r")(?=(?:した|しました|やった|やりました|しなかった|しませんでした|する|します)(?:。|$))",
        r"\g<quantity>\g<topic>",
        text,
    )


def normalize_event_text(content):
    # leading interjections (`そういえば映画を見た`) carry no event content but would otherwise be
    # absorbed into the topic or block the time word; comma-less あの/えっと are ambiguous with
    # demonstratives, so those require a comma or vowel stretch
    text = strip_trailing_noise(content.strip())
    text = re.sub(r"[ 　]+", "", text)
    # te-manner movement particle strip (`歩いて学校に行った` → parse shape `歩いて学校行った`):
    # the に/へ-marked movement frame lacks a manner slot so て-ending manner terms fuse into
    # the topic key (`歩いて計測館` junk compound), while the casual ni-drop frame owns a full
    # manner list and canonicalizes correctly — re-inserting に in the surface, making this
    # strip a meaning-preserving round trip. tight movement-verb lookahead keeps genuine
    # destination chains untouched
    movement_te_actions = MOVEMENT_VERB_PAST + "|" + MOVEMENT_VERB_FUTURE[3:-1] + "|" + "|".join(sorted(MOVEMENT_NEGATIVE_TO_POSITIVE, key=len, reverse=True))
    text = re.sub(r"(歩いて|走って)([^をはがにへ？\s、。]{1,15}?)(?:に|へ)(?=" + movement_te_actions + r")", r"\1\2", text)
    text = normalize_attributive_object_counter(text)
    text = normalize_payment_money_amount(text)
    # composite duration (`1時間45分泳いだ`): the quantity machinery digit-splits the
    # composite into garbage (`45分1時間見た`/`3を2時間泳いだ`) — minute conversion is
    # meaning-preserving arithmetic and composes with correction/count machinery for free.
    # 時間半 is natively handled; minutes are digit-only (kanji-minute composites are rare)
    def _composite_duration_repl(match):
        hours = parse_count_text(match.group(1))
        minutes = parse_count_text(match.group(2))
        if hours is None or minutes is None or minutes >= 60:
            return match.group(0)
        return str(hours * 60 + minutes) + "分"
    text = re.sub(r"([0-9０-９一二三四五六七八九十]{1,3})時間([0-9０-９]{1,2})分", _composite_duration_repl, text)
    # かけて duration (`2時間かけて泳いだ`): duration-use of かける — the time spent is the
    # same duration assertion, and verb-use かけて (眼鏡を) never follows a time quantity
    text = re.sub(r"((?:[0-9０-９]+|[一二三四五六七八九十]{1,3})(?:時間|分|時間半))かけて", r"\1", text)
    # decimal .5 duration (`2.5時間`) is exactly 時間半 — meaning-preserving conversion;
    # other decimals digit-split into garbage the same way, so reject them honestly
    text = re.sub(r"([0-9０-９]+)\.5時間", r"\1時間半", text)
    # continuation interjections strip iteratively: `そうそう、あと犬の散歩をした` stacks them.
    # comma required for あと/そうだ/そうそう: bare あと is a time word (`あとで見る` = later)
    for _ in range(3):
        stripped = re.sub(r"^(?:そういえば|ところで|ちなみに|そして|それから|それで|そのあと|その後|実は|本当は|ほんとは|正直|じゃあ|でも|だって|だからこそ|だから|それなら|おかげで|おかげさまで|せいで|ごめん(?=[、，])|あ[、，]|あの[、ー]|えーっと[、]?|えっと[、]?|えーと[、]?|えー[、]?|うーん[、]?|うん[、，]|ええ[、，])[、]?", "", text)
        # reconsideration/assertion openers (`やっぱり映画を見た`/`確かに映画を見た`): discourse-level,
        # memory-irrelevant — but desire/nakya pins keep them verbatim in the surface (game855),
        # so strip only for non-desire shapes
        if not re.search(r"たい(?:なあ|な)?[。！]?$|なきゃ|なくちゃ", stripped):
            stripped = re.sub(r"^(?:やっぱり|やっぱ|やはり|もちろん|確かに|さすがに|さすが|とにかく|なんとか|案外|意外と|結局のところ|まずは|まず)[、]?", "", stripped)
        # あと strips with optional comma (time reading always carries で/から/は); the others
        # are sentence-initial only with an explicit comma so content uses like `そうだね` survive
        stripped = re.sub(r"^(?:あと(?!で|から|は)|そうそう(?=[、，])|(?:あ)?そうだ(?=[、，])|そういえば(?=[、，])|そういや(?=[、，])|それと(?=[、，]))[、，]?", "", stripped)
        # retrospective frame `昨日のことだけど、昼にラーメン食べた`: the frame restates the time
        # word the event already carries, so stripping it loses nothing. daypart nouns inside the
        # frame (`昼に`) stay untouched because they follow the frame, not the time word
        stripped = re.sub(r"^(" + EVENT_TIME_PATTERN + r")のこと(?:だけど|なんだけど|なんだが|だけれど)[、，]?", r"\1", stripped)
        if stripped == text:
            break
        text = stripped
    # sentence-final emphasis (`見たわ/ぞ/さ`) and explanatory `たんだ/たんです`
    # carry no event content. anchored after た so past verbs like `読んだ` stay untouched.
    # trailing って strips too — but ONLY without an explicit は/が subject: `母は映画を見たって`
    # is hearsay (someone else did it), and stripping flattened the report into a direct memory
    # assertion of the content (truthfulness violation). first-person `映画を見たって` is the
    # emphatic particle and still strips fine
    text = re.sub(r"(?<=た)(?:ん(?:だ|です)|わ|ぞ|さ)$", "", text)
    if not re.search(r"(?:は|が)[^はが？\s、。]{0,20}[ただ]って$", text):
        text = re.sub(r"(?<=[ただ])って$", "", text)
    # negative-completion explanatory `やってないんだ`/`寝ていないんです` — same のだ emphasis
    # class as たんだ; the negative morphology stays behind so polarity is preserved
    text = re.sub(r"(?<=ない)ん(?:だ|です)$", "", text)
    text = re.sub(r"(?<=だ)わ$", "", text)
    # te-shimau completive (`食べてしまった`/`飲んでしまった`) — collapse to the contraction
    # form first so the ちゃった rule below handles it uniformly (same nuance-loss contract)
    text = re.sub(r"てしまった(?=よ?[。]?$)", "ちゃった", text)
    text = re.sub(r"でしまった(?=よ?[。]?$)", "じゃった", text)
    text = re.sub(r"てしまいました(?=よ?[。]?$)", "ちゃいました", text)
    # ちゃった/じゃった contractions (`疲れちゃった`/`食べちゃった`/`飲んじゃった`) — the regret nuance
    # does not matter to day-level memory; collapse to the plain past form
    text = re.sub(r"ちゃった(?=よ?[。]?$)", "た", text)
    text = re.sub(r"んじゃった(?=よ?[。]?$)", "んだ", text)
    # polite contraction `食べちゃいました` — same class as ちゃった
    text = re.sub(r"ちゃいました(?=。|$)", "ました", text)
    # transport orthographic variants (`連れて来た`/`持って来る`): 来 is the same くる auxiliary
    # as the hiragana surfaces, but negative/future stems differ (こなかった/くる) — normalize
    # before the positive te-ki collapse so simple te-come keeps the same core-event contract
    text = normalize_transport_kuru_orthography(text)
    # directional te-iku completion (`パン買ってきた`/`食べてきた`): the come-back nuance is an
    # adjunct; the core event is the purchase/meal itself. same stem trick as ておいた — the
    # て immediately before きた belongs to the main verb's te-form, so てきた→た lands right
    # for godan and ichidan alike. `行ってきた` is excluded: the ni-drop movement frame owns it
    text = re.sub(r"(?<!行っ)てきた(?=。|$)", "た", text)
    # voiced ぐ-te variant (`泳いできた`) is the one casual te-ki sound change the generic
    # てきた rule cannot see (`で`, not `て`) — collapse like んできた
    text = re.sub(r"いできた(?=。|$)", "いだ", text)
    # godan っ-te movement stems do not polite-inflect by simple suffix replacement
    # (`入ってきました` -> `入りました`, not impossible `入っました`)
    text = re.sub(r"入ってきました(?=。|$)", "入りました", text)
    text = re.sub(r"帰ってきました(?=。|$)", "帰りました", text)
    text = re.sub(r"持ってきました(?=。|$)", "持ちました", text)
    # godan sound-change te-ki polite (`買って/読んで/書いて/泳いで/話してきました`) cannot
    # polite-inflect mechanically: the te-form loses the dictionary-final consonant. collapse
    # to the unambiguous casual past instead (`買った/読んだ/書いた/泳いだ/話した`) — same
    # nuance-loss contract as casual てきた. `行ってきました` stays movement-owned round-trip
    text = re.sub(r"(?<!行)ってきました(?=。|$)", "った", text)
    text = re.sub(r"んできました(?=。|$)", "んだ", text)
    text = re.sub(r"いてきました(?=。|$)", "いた", text)
    text = re.sub(r"いできました(?=。|$)", "いだ", text)
    text = re.sub(r"してきました(?=。|$)", "した", text)
    text = re.sub(r"(?<!行っ)てきました(?=。|$)", "ました", text)
    text = re.sub(r"んできた(?=。|$)", "んだ", text)
    # `行くんだった` — remembrance-marked plan recall; the plan itself is the content,
    # same normalization class as んじゃった
    text = re.sub(r"んだった(?=。|$)", "んだ", text)
    # ておいた/といた completion (`買っておいた`/`買っといた`/`食べとく`系の過去形) — the
    # preparatory nuance does not matter to day-level memory; the purchase did happen.
    # っ stays as the godan te-stem remnant so `買っ`+`た`=`買った` and `食べ`+`た`=`食べた` both land right
    text = re.sub(r"ておいた(?=。|$)", "た", text)
    text = re.sub(r"といた(?=。|$)", "た", text)
    # non-past explanatory `行くんだ`/`見るんです` — same のだ on dictionary forms. limited to
    # く/る endings: other stems risk eating genuine word-final morphology
    text = re.sub(r"(?<=く)ん(?:だ|です)(?:よね|よ|ね)?$", "", text)
    text = re.sub(r"(?<=る)ん(?:だ|です)(?:よね|よ|ね)?$", "", text)
    # time-word さ interjection (`今日さ、上司に怒られた`): comma-required, time-anchored
    text = re.sub(r"^(" + EVENT_TIME_PATTERN + r")さ[、，]", r"\g<1>", text)
    # explanatory `予定なんだ/なんです` — the な-form of のだ attached to plan nouns
    text = re.sub(r"(?<=だ)よ$", "", text)
    # sentence-final よ after verb/adjective/polite endings (`疲れたよ`/`忙しいよ`/`痛いよ`/
    # `行きますよ`/`休みですよ`) is pure emphasis. noun-final よ words are rare enough in this
    # domain that the coverage win beats the collision risk
    text = re.sub(r"(?<=(?:た|い))よ$", "", text)
    text = re.sub(r"(?<=(?:です|ます))よ$", "", text)
    # soft emphasis after plan nouns (`行く予定ね/よ`) — よね stays confirmation-seeking and is
    # rejected upstream before normalization, so stripping here cannot invert a question
    text = re.sub(r"(?<=予定)(?:ね|よ)$", "", text)
    text = re.sub(r"(?<=予定)なん(?:だ|です)$", "", text)
    text = re.sub(r"(?<=つもり)なん(?:だ|です)$", "", text)
    # meal-frame `夜ご飯に` is temporal context, not a place adjunct; the event index is
    # day-level, so dropping the frame is truer than canonicalizing it as `夜ご飯に食べた`
    text = re.sub(r"^(?:朝ご飯|朝食|昼ご飯|昼食|夜ご飯|夕食)(?:には|に)[、]?(?=[^。]*(?:食べ|飲))", "", text)
    # explicit daypart after a concrete time word (`昨日の夜`) is deliberately NOT stripped
    # on writes: `昨日の夜空を見た` (夜空 = night sky compound) and `昨日の夜ご飯に` (meal frame)
    # would corrupt. queries strip it safely instead because the 何/ある anchor can't follow a compound
    # object-adjacent emphasis/restriction particles do not change which object happened;
    # normalize them like the wo-drop `だけ` path instead of making them part of the topic
    text = re.sub(r"([^をは？\s、。]{1,15}?)(?:だけ|のみ|こそ|すら|さえ)(?=を)", r"\1", text)
    text = EVENT_SUBJECT_RE.sub("", text, count=1)
    subject = ""
    subject_match = EVENT_THIRD_SUBJECT_RE.match(text)
    if subject_match:
        subject = subject_match.group("subject")
        text = text[subject_match.end():]
    # `は` after a time word is a topic separator except in はやく/はやい where it is part
    # of the word (`明日はやく起きる`) — without the lookahead the strip eats the word-initial は
    time_match = re.match(r"^(" + EVENT_TIME_PATTERN + r")(?:は(?!やく|やい))?[、]?", text)
    if not time_match:
        rest = EVENT_SUBJECT_RE.sub("", text, count=1)
        if not subject:
            subject_match = EVENT_THIRD_SUBJECT_RE.match(rest)
            if subject_match:
                subject = subject_match.group("subject")
                rest = rest[subject_match.end():]
        return normalize_meeting_surface(normalize_incoming_communication_surface((subject + "が" if subject else "") + normalize_event_lead_adverb(reorder_postposed_suru_quantity(reorder_after_particle_movement_quantity(rest)))))
    rest = text[time_match.end():]
    # `来週末に、` is an explicit temporal particle. without a comma, orthography is the
    # only signal: hiragana `に` directly before kanji/katakana is normally a particle
    # (`に映画`/`に実家`), while hiragana-initial nouns like `にんじん` must stay intact
    rest = re.sub(r"^に、(?=.)", "", rest)
    if re.match(r"^に(?=[一-鿿゠-ヿA-Za-z0-9])", rest):
        rest = rest[1:]
    # explicit day-part modifiers (`昨日の夜は/、`) are more precise than the day-level
    # event index. keep the true date and drop only the intra-day modifier; delimiter-less
    # forms are ambiguous with compound objects and are rejected in parse_event_write
    rest = re.sub(r"^の?(?:朝ご飯|朝食|昼ご飯|昼食|夜ご飯|夕食)(?:には|に)[、]?(?=[^。]*(?:食べ|飲))", "", rest)
    # meal copula (`昨日の朝ご飯は納豆だった`): the meal-time noun is the frame, the food is
    # the topic — same strip as the 食べ/飲 form above, keyed on the copula instead
    rest = re.sub(r"^の?(?:朝ご飯|朝食|昼ご飯|昼食|夜ご飯|夕食)は(?=[^。]{1,15}だった)", "", rest)
    # 夜中 must precede 夜 in the alternation: regex alternation is ordered, and `夜` first
    # would eat the 夜 of 夜中 leaving `中に` to corrupt the topic (observed as topic `中に目`)
    rest = re.sub(r"^の?(?:午前中|午前|午後|お昼|昼休み|朝|昼|夜中|夜|晩|夕方|深夜)(?=[は、に])(?:は|に)?[、]?", "", rest)
    rest = EVENT_SUBJECT_RE.sub("", rest, count=1)
    if not subject:
        subject_match = EVENT_THIRD_SUBJECT_RE.match(rest)
        if subject_match:
            subject = subject_match.group("subject")
            rest = rest[subject_match.end():]
    return normalize_meeting_surface(normalize_incoming_communication_surface(time_match.group(1) + (subject + "が" if subject else "") + normalize_event_lead_adverb(reorder_postposed_suru_quantity(reorder_after_particle_movement_quantity(rest)))))


WEEKDAY_INDEX = {"月": 0, "火": 1, "水": 2, "木": 3, "金": 4, "土": 5, "日": 6}
WEEK_COMPOUND_OFFSET = {"先々週": -2, "先週": -1, "今週": 0, "来週": 1, "再来週": 2}


def week_compound_date(time_word, future=False):
    match = re.fullmatch(r"(?:(?P<week>先々週|先週|今週|来週|再来週|今度)(?:の)?)?(?P<weekday>[月火水木金土日])曜日?(?:の(?:午前中|午前|午後|朝|昼|夜|夕方|晩))?(?P<ni>に|は)?", time_word)
    if not match:
        return None
    today = current_date()
    if match.group("week") and match.group("week") != "今度":
        monday = today - timedelta(days=today.weekday())
        target = monday + timedelta(weeks=WEEK_COMPOUND_OFFSET[match.group("week")], days=WEEKDAY_INDEX[match.group("weekday")])
    else:
        # bare weekday is direction-dependent: future actions mean the next occurrence,
        # past actions the most recent. both include today when the weekday matches
        if future:
            delta = (WEEKDAY_INDEX[match.group("weekday")] - today.weekday()) % 7
            target = today + timedelta(days=delta)
        else:
            delta = (today.weekday() - WEEKDAY_INDEX[match.group("weekday")]) % 7
            target = today - timedelta(days=delta)
    return str(target.month) + "月" + str(target.day) + "日"


def week_compound_iso_date(time_word, future=False):
    match = re.fullmatch(r"(?:(?P<week>先々週|先週|今週|来週|再来週|今度)(?:の)?)?(?P<weekday>[月火水木金土日])曜日?(?:の(?:午前中|午前|午後|朝|昼|夜|夕方|晩))?(?P<ni>に|は)?", time_word)
    if not match:
        return None
    today = current_date()
    if match.group("week") and match.group("week") != "今度":
        monday = today - timedelta(days=today.weekday())
        target = monday + timedelta(weeks=WEEK_COMPOUND_OFFSET[match.group("week")], days=WEEKDAY_INDEX[match.group("weekday")])
    else:
        # bare weekday is direction-dependent: a future action means the next occurrence
        # (`土曜日に行く` = this coming Saturday), a past one the most recent (`土曜日に見た` =
        # last Saturday). both include today when the weekday matches
        if future:
            delta = (WEEKDAY_INDEX[match.group("weekday")] - today.weekday()) % 7
            target = today + timedelta(days=delta)
        else:
            delta = (today.weekday() - WEEKDAY_INDEX[match.group("weekday")]) % 7
            target = today - timedelta(days=delta)
    return target.isoformat()


def canonical_time_word(time_word, future=False):
    if not time_word:
        return ""
    compound = week_compound_date(time_word, future=future)
    if compound:
        return compound
    # date-word daypart compounds () canonicalize to the base date word — the
    # daypart is dropped, same as weekday compounds ( -> the date) already do
    daypart_suffix = re.fullmatch(r"(?P<base>.+?)の(?:午前中|午前|午後|朝|昼|夜|夕方|晩)(?:に|は)?", time_word)
    if daypart_suffix:
        return canonical_time_word(daypart_suffix.group("base"), future=future)
    if time_word in ("ついさっき", "今さっき", "先ほど", "さきほど"):
        return "さっき"
    if time_word in ("きのう", "さくじつ"):
        return "昨日"
    if time_word in ("きょう", "ほんじつ"):
        return "今日"
    if time_word == "あした":
        return "明日"
    if time_word == "あさって":
        return "明後日"
    if time_word in ("おととい", "一昨日"):
        return "2日前"
    if time_word == "大晦日":
        return "12月31日"
    if time_word in ("今晩", "今夜", "今から"):
        return "今日"
    if time_word in ("昨晩", "昨夜", "夕べ"):
        return "昨日"
    if time_word == "このあいだ":
        return "この間"
    # bare monthless date (`25日に歯医者行く`): direction-dependent month inference, same
    # contract as bare weekdays — future means the next occurrence (this month when the
    # day is still ahead, next month past it), past the most recent. only に-marked forms
    # reach here in practice: unmarked `3日` is duration-ambiguous and stays out
    bare_monthday = re.fullmatch(r"(?P<day>[0-9]{1,2})日(?:に)?", time_word)
    if bare_monthday and 1 <= int(bare_monthday.group("day")) <= 31:
        today = current_date()
        day = int(bare_monthday.group("day"))
        if future:
            year, month = (today.year, today.month) if day >= today.day else ((today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1))
        else:
            year, month = (today.year, today.month) if day <= today.day else ((today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1))
        try:
            resolved = date(year, month, day)
            return str(resolved.month) + "月" + str(resolved.day) + "日"
        except ValueError:
            return time_word
    relative_day = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])日前", time_word)
    if relative_day:
        return str(parse_count_text(relative_day.group("count"))) + "日前"
    future_day = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])日後", time_word)
    if future_day:
        return str(parse_count_text(future_day.group("count"))) + "日後"
    future_week = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])週間後", time_word)
    if future_week:
        return str(parse_count_text(future_week.group("count"))) + "週間後"
    if re.fullmatch(ABSOLUTE_EVENT_DATE_PATTERN, time_word) and time_word.endswith("に"):
        return time_word[:-1]
    return time_word


def absolute_date_for_time(time_word, future=False):
    match = re.fullmatch(r"(?:(?P<year>[0-9]{4})年)?(?P<month>[0-9]{1,2})月(?P<day>[0-9]{1,2})日(?:に)?", time_word)
    if not match:
        return None
    today = current_date()
    year = int(match.group("year") or today.year)
    try:
        target = date(year, int(match.group("month")), int(match.group("day")))
    except ValueError:
        return None
    if match.group("year") is None:
        if future and target < today:
            try:
                target = date(year + 1, target.month, target.day)
            except ValueError:
                return None
        elif not future and target > today:
            try:
                target = date(year - 1, target.month, target.day)
            except ValueError:
                return None
    return target.isoformat()


def day_offset(time_word):
    time_word = canonical_time_word(time_word)
    # composite daypart forms (`昨日夕方`/`今朝方`): the date lives in the leading day word —
    # the daypart is a within-day modifier. standalone dayparts (`夕方散歩した`) anchor to
    # today for past-tense writes, matching the frames' implicit-today contract
    daypart_split = re.fullmatch(r"(?P<base>昨日|今日|今朝|明日|明後日|あした|あさって|きのう|きょう)?(?P<dp>朝方|夕方|昼過ぎ|昼すぎ|方)", time_word)
    if daypart_split and daypart_split.group("dp"):
        base = daypart_split.group("base")
        if base in ("昨日", "きのう"):
            return 1
        if base in ("明日", "あした"):
            return -1
        if base in ("明後日", "あさって"):
            return -2
        return 0
    if time_word in ("今日", "今朝", "さっき"):
        return 0
    if time_word == "昨日":
        return 1
    if time_word == "明日":
        return -1
    if time_word == "明後日":
        return -2
    relative_day = re.fullmatch(r"([0-9]+)日前", time_word)
    if relative_day:
        return int(relative_day.group(1))
    future_day = re.fullmatch(r"([0-9]+)日後", time_word)
    if future_day:
        return -int(future_day.group(1))
    future_week = re.fullmatch(r"([0-9]+)週間後", time_word)
    if future_week:
        return -7 * int(future_week.group(1))
    return None


def current_date():
    override = os.environ.get("MEMORY_TODAY")
    return date.fromisoformat(override) if override else date.today()


WEEKDAY_QUERY_RE = re.compile(r"^(?P<time>" + EVENT_TIME_PATTERN + r")(?:は)?何曜日(?:ですか)?[?？]?$")
WEEKDAY_DATE_QUERY_RE = re.compile(r"^(?P<week>今週|来週|再来週)(?:の)?(?P<weekday>[月火水木金土日])曜日(?:は)?何日(?:ですか)?[?？]?$")
WEEKEND_DATE_QUERY_RE = re.compile(r"^(?P<time>先週末|今週末|来週末)(?:は)?(?:いつ|何日)(?:ですか)?[?？]?$")
JAPANESE_WEEKDAYS = "月火水木金土日"


def weekend_date_query_answer(content):
    match = WEEKEND_DATE_QUERY_RE.fullmatch(content.strip())
    if not match:
        return None
    date_range = time_range(match.group("time"))
    if not date_range:
        return None
    start = date.fromisoformat(date_range[0])
    end = date.fromisoformat(date_range[1])
    start_text = str(start.year) + "年" + str(start.month) + "月" + str(start.day) + "日"
    if start.year == end.year and start.month == end.month:
        end_text = str(end.day) + "日"
    elif start.year == end.year:
        end_text = str(end.month) + "月" + str(end.day) + "日"
    else:
        end_text = str(end.year) + "年" + str(end.month) + "月" + str(end.day) + "日"
    return match.group("time") + "は" + start_text + "から" + end_text + "です。"


DAYS_UNTIL_QUERY_RE = re.compile(r"^(?:(?P<target>週末|今週末|来週末|(?:[0-9]{4}年)?[0-9]{1,2}月[0-9]{1,2}日)(?:まで)?あと何日|あと何日で(?P<target2>週末|今週末|来週末|(?:[0-9]{4}年)?[0-9]{1,2}月[0-9]{1,2}日))(?:ですか)?[?？]?$")


def days_until_query_answer(content):
    # pure calendar arithmetic: no memory access, so the answer is exact by construction
    match = DAYS_UNTIL_QUERY_RE.fullmatch(content.strip())
    if not match:
        return None
    target_word = match.group("target") or match.group("target2")
    if target_word.endswith("週末"):
        date_range = time_range("今週末" if target_word == "週末" else target_word)
        if not date_range:
            return None
        target = date.fromisoformat(date_range[0])
    else:
        resolved = absolute_date_for_time(target_word, future=True)
        if not resolved:
            return None
        target = date.fromisoformat(resolved)
    days = (target - current_date()).days
    if days < 0:
        return None
    if days == 0:
        return target_word + "は今日です。"
    return target_word + "まであと" + str(days) + "日です。"


def weekday_date_query_answer(content):
    match = WEEKDAY_DATE_QUERY_RE.fullmatch(content.strip())
    if not match:
        return None
    week_offset = {"今週": 0, "来週": 1, "再来週": 2}[match.group("week")]
    today = current_date()
    monday = today - timedelta(days=today.weekday()) + timedelta(weeks=week_offset)
    target = monday + timedelta(days=JAPANESE_WEEKDAYS.index(match.group("weekday")))
    return match.group("week") + "の" + match.group("weekday") + "曜日は" + str(target.year) + "年" + str(target.month) + "月" + str(target.day) + "日です。"


def weekday_query_answer(content):
    match = WEEKDAY_QUERY_RE.fullmatch(content.strip())
    if not match:
        return None
    target = time_target_date(match.group("time"))
    if not target:
        return None
    weekday = JAPANESE_WEEKDAYS[date.fromisoformat(target).weekday()]
    return match.group("time") + "は" + weekday + "曜日です。"


def event_is_future(event):
    rest = event[len(event_time_prefix(event)):]
    # movement events carry に/へ and suru-events no particle at all; the endswith check
    # is boundary-insensitive, so the particle is optional with a non-greedy topic
    # topic is optional-width: single-char adj-states (`12月19日暇` -> rest `暇`) have nothing
    # left for the action group at width 1 and were invisible to every future retrieval
    match = re.match(r"^[^を]{0,15}?(?:を|に|へ)?(?P<action>.+)", rest)
    if not match:
        return False
    action = match.group("action")
    if action.endswith(("予定", "ます", "なきゃ", "なきゃ。")):
        return True
    # existence/copula/adj future frames only store future-directed events (the write consumer
    # rejects non-future times), so their endings are certain future markers. without these the
    # canonicalized surface (`12月15日健康診断がある`) loses every marker and the year inference
    # in event_write_date rolls a future plan into LAST year — a lying-class misdate. tested
    # against `rest` not `action`: the non-greedy topic regex mis-splits particle-less forms
    # (`忙しい` -> topic `忙` + action `しい`), so the action group never carries the ending
    if action.endswith(("ある", "あります")) or rest.endswith(("ある", "ある。")):
        return True
    if rest.rstrip("。").endswith("の予約"):
        return True
    availability_rest = re.sub(r"(?:だ|です)$", "", rest.rstrip("。"))
    if availability_rest.endswith(("忙しい", "暇", "疲れている", "疲れています", "空いてる", "空いている", "空いています", "空いてます", "あいてる", "あいている", "あいています", "あいてます", "空いてない", "空いていない", "あいてない", "あいていない")):
        return True
    # clock-bearing copula plans (`明日9時にミーティング`): the clock adjunct sits between the
    # date prefix and the noun, hiding the whole event from every future-scan retrieval
    copula_rest = re.sub(r"^(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃)?(?:に|から)?", "", rest)
    if re.fullmatch(r"(?:休み|仕事|授業|会議|試験|面接|出張|旅行|検診|歯医者|病院|在宅勤務|在宅|出勤|祝日|祭日|振替休日|休日|打ち合わせ|研修|飲み会|会食|商談|面談|説明会|発表会|ミーティング|セミナー|イベント|ライブ|コンサート|試合|パーティー|パーティ|デート|食事会|合コン)(?:だ|です)?。?", copula_rest):
        return True
    return False


def event_is_negative(event):
    rest = event[len(event_time_prefix(event)):]
    # `てない`/`ていない` are the casual negative-completion forms of the same non-occurrence
    # assertion (`宿題をやってないんだ`) — correction and positive-answer logic must treat them
    # as negative exactly like `やらなかった`, or positive queries deny memories that exist
    # eval-lexicon lemmas ending in なかった are positive-polarity evaluative states, not
    # negated events (`映画つまらなかった` asserts the movie WAS boring) — without the
    # exemption every correction of a negative-content eval is blocked as "already negative"
    if re.search(r"(?:つまらなかった|よくなかった|良くなかった|無事ではなかった)(?:んだ|の)?$", rest):
        return False
    return bool(re.search(r"(?:ませんでした|ません|なかった|てない|ていない|でない|でいない)(?:んだ|の)?$", rest))


def event_write_date(event):
    # canonicalize first: week-compound prefixes (`来週の火曜日に`) resolve to absolute dates here,
    # otherwise the write never gets a date and exact-date queries can never retrieve it
    raw_prefix = event_time_prefix(event)
    # week compounds carry their exact year — resolving through the month/day string would
    # lose it and roll the year by tense heuristics
    compound_iso = week_compound_iso_date(raw_prefix, future=event_is_future(event))
    if compound_iso:
        return compound_iso
    prefix = canonical_time_word(raw_prefix)
    absolute = absolute_date_for_time(prefix, future=event_is_future(event))
    if absolute:
        return absolute
    offset = day_offset(prefix)
    if offset is None:
        return None
    return (current_date() - timedelta(days=offset)).isoformat()


def event_time_prefix(event):
    match = re.match(EVENT_TIME_PATTERN, event)
    return match.group(0) if match else ""


def event_action_from_match(match):
    return event_adjunct_from_match(match) + match.group("action")


def split_event_adjunct(action):
    # polite negative `ませんでした` contains で but it is auxiliary morphology, not a place adjunct
    negative_auxiliary = ""
    # te-negative completion endings (`遊んでない`) are auxiliary morphology too: without this
    # the で of んで is misread as a place adjunct and the bare action collapses to `ない`,
    # which breaks correction/echo matching for every voiced-godan negative
    for negative_ending in ("こなかった", "きませんでした", "ませんでした", "なかった", "ていない", "でいない", "てない", "でない"):
        if action.endswith(negative_ending):
            stem = action[:-len(negative_ending)]
            # `読んでこなかった`/`読んできませんでした`: the compound negative auxiliary
            # must strip together with こ/き, or the te-form itself is misread as a place
            # adjunct. plain godan negatives (`書きませんでした`) do not end in te/で after
            # the strip, so they stay on the ordinary path
            if negative_ending in ("こなかった", "きませんでした") and not stem.endswith(("て", "で")):
                continue
            negative_auxiliary = negative_ending
            action = stem
            break
    match = re.match(r"(?P<adjunct>(?:" + EVENT_CAUSAL_TE_SURFACE + r"|[^をは？\s、。]{1,15}?(?:と一緒に|にて|へ|に|で|から|と|が))+)(?P<rest>.+)", action)
    if match:
        return match.group("adjunct"), match.group("rest") + negative_auxiliary
    return "", action + negative_auxiliary


def split_event_action_quantity(action):
    quantity = ""
    quantity_candidates = ("たくさん", "いっぱい", "少し", "かなり", "とても", "すごく", "めちゃくちゃ", "めっちゃ", "めちゃ", "早く", "遅く", "ゆっくり", "ぐっすり")
    for candidate in quantity_candidates:
        if action.startswith(candidate):
            quantity = candidate
            action = action[len(candidate):]
            break
    # scan-side leniency is broader than the write-side core: money amounts (`3000円`)
    # appear as cost-infix quantities (`会費が3000円かかった`) but are deliberately not
    # write-side extraction targets (spend events have dedicated frames). stripping for
    # the scan is semantic-free matching leniency, not a parse commitment
    count_match = re.match(EVENT_NUMERIC_QUANTITY_CORE, action) or re.match(r"(?:[0-9]+|[一二三四五六七八九十])(?:万)?円", action)
    if count_match and count_match.group(0).endswith("回") and not (count_quantity_value(count_match.group(0)) or 0) > 0:
        count_match = None
    if not quantity and count_match:
        quantity = count_match.group(0)
        action = action[count_match.end():]
    adjunct, bare = split_event_adjunct(action)
    if not quantity:
        for candidate in quantity_candidates:
            if bare.startswith(candidate):
                quantity = candidate
                bare = bare[len(candidate):]
                break
        count_match = re.match(EVENT_NUMERIC_QUANTITY_CORE, bare) or re.match(r"(?:[0-9]+|[一二三四五六七八九十])(?:万)?円", bare)
        if count_match and count_match.group(0).endswith("回") and not (count_quantity_value(count_match.group(0)) or 0) > 0:
            count_match = None
        if not quantity and count_match:
            quantity = count_match.group(0)
            bare = bare[count_match.end():]
    return quantity, adjunct, bare


def split_event_quantity_prefix(prefix):
    quantity, adjunct, bare = split_event_action_quantity(prefix)
    if not adjunct and bare and re.search(r"(?:と一緒に|にて|へ|に|で|から|と|が)$", bare):
        return quantity, bare, ""
    return quantity, adjunct, bare


def quantity_notation_scope_key(quantity):
    length_key = length_quantity_scope_key(quantity)
    if length_key != quantity:
        return length_key
    match = EVENT_QUANTITY_NUMERAL_RE.fullmatch(quantity or "")
    if not match:
        return quantity
    number_text = match.group(1)
    number = parse_count_text(number_text)
    if number or number_text.isdigit():
        unit = quantity[len(number_text):]
        # canonical tenths-of-a-minute: `1時間`/`60分`/`1時間半`/`90分` collapse onto one key —
        # equivalent durations are the same quantity claim, distinct values stay distinct.
        # `時間半` adds 30 minutes, `分半` 30 seconds; integer arithmetic keeps it exact
        duration_scale = {"時間": 600, "時間半": 600, "分間": 10, "分": 10, "分半": 10}
        if unit in duration_scale:
            tenths = number * duration_scale[unit]
            if unit == "時間半":
                tenths += 300
            elif unit == "分半":
                tenths += 5
            return str(tenths) + "dur-dm"
        return str(number) + unit
    return quantity



def normalize_quantity_notation_text(text):
    def replace(match):
        number_text = match.group(1)
        if not wellformed_count_text(number_text):
            return match.group(0)
        return str(parse_count_text(number_text)) + match.group(0)[len(number_text):]
    return EVENT_QUANTITY_NUMERAL_RE.sub(replace, text or "")


def quantity_movement_query_verb(verb):
    quantity = EVENT_QUANTITY_NUMERAL_RE.match(verb or "")
    if not quantity or not wellformed_count_text(quantity.group(1)):
        return False
    rest = (verb or "")[len(quantity.group(0)):]
    return bool(re.fullmatch(r"[^をはがにへ？\s、。]{2,}" + MOVEMENT_VERB_FUTURE, rest))



def movement_quantity_before_topic(topic, event):
    rest = event[len(event_time_prefix(event)):]
    for particle in ("に", "へ"):
        marker = topic + particle
        if marker not in rest:
            continue
        prefix = rest.split(marker, 1)[0]
        for quantity in EVENT_QUANTITY_NUMERAL_RE.finditer(prefix):
            if quantity.end() == len(prefix) and wellformed_count_text(quantity.group(1)):
                return quantity.group(0)
    return ""


def length_quantity_scope_key(quantity):
    match = re.fullmatch(r"((?:[0-9０-９]+|[一二三四五六七八九十百千万]+))(キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)", quantity or "")
    if not match:
        return quantity
    # canonical micrometers: notation AND unit-family variants of one length (`1m`/`100cm`/
    # `1000mm`) collapse onto one key — equivalent values are the same quantity claim, while
    # distinct values stay distinct. integer arithmetic keeps the conversion exact
    scale = {"km": 1000000000, "m": 1000000, "cm": 10000, "mm": 1000}[
        {
            "キロメートル": "km", "キロ": "km", "km": "km",
            "センチメートル": "cm", "センチ": "cm", "cm": "cm",
            "ミリメートル": "mm", "mm": "mm",
            "メートル": "m", "m": "m",
        }[match.group(2)]
    ]
    number_text = match.group(1)
    number = parse_count_text(number_text)
    if number or number_text.isdigit():
        return str(number * scale) + "len-um"
    return number_text + match.group(2)


LENGTH_QUANTITY_FULL_RE = re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)")
TIME_DURATION_QUANTITY_FULL_RE = re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分)")


def wellformed_full_quantity(quantity, pattern):
    number = EVENT_QUANTITY_NUMERAL_RE.fullmatch(quantity or "")
    return bool(pattern.fullmatch(quantity or "") and number and wellformed_count_text(number.group(1)))


def quantity_notation_prefix_match(query_prefix, event_prefix):
    if query_prefix == event_prefix:
        return True
    query_quantity, query_adjunct, query_bare = split_event_action_quantity(query_prefix or "")
    event_quantity, event_adjunct, event_bare = split_event_action_quantity(event_prefix or "")
    return bool(
        query_quantity and event_quantity
        and query_adjunct == event_adjunct and query_bare == event_bare
        and quantity_notation_scope_key(query_quantity) == quantity_notation_scope_key(event_quantity)
    )


def negative_prefix_quantity_scope_match(query_parts, event_parts):
    # a length/duration-quantity negative is narrow: `25メートル泳がなかった` does not deny
    # bare/50m swimming. degree/frequency words are not quantity scope here — they keep the existing
    # adjunct-echo leniency (`とても疲れて見なかった` answers the bare negative query)
    event_quantity = split_event_action_quantity(event_parts[0])[0] or split_event_action_quantity(event_parts[1])[0]
    if not event_quantity or not (LENGTH_QUANTITY_FULL_RE.fullmatch(event_quantity) or TIME_DURATION_QUANTITY_FULL_RE.fullmatch(event_quantity)):
        return True
    query_quantity = split_event_action_quantity(query_parts[0])[0] or split_event_action_quantity(query_parts[1])[0]
    return bool(query_quantity) and quantity_notation_scope_key(query_quantity) == quantity_notation_scope_key(event_quantity)


def length_quantity_intransitive_event_parts(topic, event):
    if not event or event_is_future(event):
        return None
    parts = intransitive_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or not LENGTH_QUANTITY_FULL_RE.fullmatch(quantity) or bare:
        return None
    return parts, quantity, adjunct


def negative_length_quantity_event_parts(topic, event):
    parts = length_quantity_intransitive_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


def duration_quantity_intransitive_event_parts(topic, event):
    if not event or event_is_future(event):
        return None
    parts = intransitive_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity) or bare:
        return None
    return parts, quantity, adjunct


def negative_duration_quantity_event_parts(topic, event):
    parts = duration_quantity_intransitive_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


def positive_duration_quantity_suru_event_parts(topic, event):
    if not event or event_is_future(event) or event_is_negative(event):
        return None
    parts = suru_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity) or bare:
        return None
    return parts, quantity, adjunct


def negative_duration_quantity_suru_event_parts(topic, event):
    if not event or event_is_future(event) or not event_is_negative(event):
        return None
    parts = suru_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity) or bare:
        return None
    return parts, quantity, adjunct


def quantity_object_event_parts(topic, event):
    if not event or event_is_future(event):
        return None
    parts = object_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0] + parts[1])
    if not quantity or not bare:
        return None
    return parts, quantity, adjunct, bare


def duration_quantity_object_event_parts(topic, event):
    parts = quantity_object_event_parts(topic, event)
    if not parts or not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(parts[1]):
        return None
    return parts


def quantity_correction_input_parts(topic, event):
    object_parts = quantity_object_event_parts(topic, event)
    if object_parts:
        return object_parts[1], object_parts[2], object_parts[3]
    parts = intransitive_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, prefix_bare = split_event_action_quantity(parts[0])
    if not quantity or prefix_bare:
        return None
    return quantity, adjunct, parts[1]


def negative_duration_quantity_object_event_parts(topic, event):
    parts = duration_quantity_object_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


def positive_duration_quantity_object_event_parts(topic, event):
    parts = duration_quantity_object_event_parts(topic, event)
    return parts if parts and not event_is_negative(event) else None


def same_quantity_unit_class(left, right):
    return bool(
        (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(left) and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(right))
        or (LENGTH_QUANTITY_FULL_RE.fullmatch(left) and LENGTH_QUANTITY_FULL_RE.fullmatch(right))
    )


def negative_movement_quantity_event_parts(topic, event):
    parts = movement_event_action_parts(topic, event)
    if not parts or not event_is_negative(event):
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or bare or not (LENGTH_QUANTITY_FULL_RE.fullmatch(quantity) or TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity)):
        return None
    return parts, quantity, adjunct


def positive_movement_quantity_event_parts(topic, event):
    parts = movement_event_action_parts(topic, event)
    if not parts or event_is_negative(event):
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or bare or not (LENGTH_QUANTITY_FULL_RE.fullmatch(quantity) or TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity)):
        return None
    return parts, quantity, adjunct


def quantity_corrected_movement_event(old_event, old_adjunct, input_quantity, topic, input_action):
    return event_time_prefix(old_event) + old_adjunct + input_quantity + topic + input_action


def positive_length_quantity_event_parts(topic, event):
    parts = length_quantity_intransitive_event_parts(topic, event)
    return parts if parts and not event_is_negative(event) else None


def positive_duration_quantity_event_parts(topic, event):
    parts = duration_quantity_intransitive_event_parts(topic, event)
    return parts if parts and not event_is_negative(event) else None


def quantity_corrected_intransitive_event(old_event, old_adjunct, input_quantity, input_action):
    return event_time_prefix(old_event) + old_adjunct + input_quantity + input_action


def quantity_corrected_object_event(topic, old_event, old_adjunct, input_quantity, input_action):
    time_word = event_time_prefix(old_event)
    rest = old_event[len(time_word):]
    object_prefix, marker, _old_action = rest.rpartition(topic + "を")
    if not marker:
        return None
    return time_word + object_prefix + topic + "を" + old_adjunct + input_quantity + input_action


def purpose_movement_action_surface(adjunct, bare):
    purpose = re.search(r"(?:" + "|".join(PURPOSE_MASU_STEMS) + r")に$", adjunct or "")
    if purpose and re.fullmatch(MOVEMENT_VERB_FUTURE + r"(?:予定)?", bare or ""):
        return purpose.group(0) + bare
    return None


def purpose_movement_correction_prefix(adjunct, action):
    purpose = re.search(r"(?:" + "|".join(PURPOSE_MASU_STEMS) + r")に$", adjunct or "")
    if purpose and action in MOVEMENT_PAST_ACTIONS + tuple(MOVEMENT_NEGATIVE_TO_POSITIVE):
        return purpose.group(0)
    return ""


def correction_action_with_purpose_prefix(rest, adjunct, event_action):
    purpose = purpose_movement_correction_prefix(adjunct, event_action)
    if not purpose:
        return rest
    _quantity, input_adjunct, _bare = split_event_action_quantity(rest)
    return rest if input_adjunct.endswith(purpose) else purpose + rest


def correction_action_matches_purpose_input(input_action, adjunct, event_action):
    if correction_action_matches(input_action, event_action):
        return True
    purpose = purpose_movement_correction_prefix(adjunct, event_action)
    if not purpose:
        return False
    quantity, input_adjunct, bare = split_event_action_quantity(input_action)
    return bool(input_adjunct.endswith(purpose) and bare and correction_action_matches(quantity + bare, event_action))


def purpose_movement_positive_input(text):
    return bool(re.fullmatch(r"(?:" + "|".join(PURPOSE_MASU_STEMS) + r")に" + MOVEMENT_VERB_PAST, text or ""))


def purpose_movement_negative_input(text):
    negative_actions = "|".join(sorted(MOVEMENT_NEGATIVE_TO_POSITIVE, key=len, reverse=True))
    return bool(re.fullmatch(r"(?:" + "|".join(PURPOSE_MASU_STEMS) + r")に(?:" + negative_actions + r")", text or ""))


def future_object_event_action(topic, event):
    rest = event[len(event_time_prefix(event)):]
    for particle in ("を", "に", "へ"):
        marker = topic + particle
        if marker in rest:
            _quantity, adjunct, bare = split_event_action_quantity(rest.rsplit(marker, 1)[1])
            # voiced te-ki compounds (`読んでくる予定`) split at the で boundary into a fake
            # adjunct + bare くる. the compound auxiliary is one action surface here — rejoin
            # only the closed sound-change endings, never ordinary place/method adjuncts
            if adjunct.endswith(("んで", "いで")) and bare.startswith(("くる", "きます")):
                adjunct, bare = "", adjunct + bare
            return purpose_movement_action_surface(adjunct, bare) or bare
    return None


def correction_input_action(match):
    return (match.groupdict().get("quantity") or "") + match.group("action")


# matcher-local existence polarity supplement — see correction_action_matches comment
EXISTENCE_NEGATIVE_TO_POSITIVE = {"なかった": "あった", "ありませんでした": "ありました"}


def teki_negative_core_positive_forms(action):
    # general object te-ki negatives (`買ってこなかった`) are exact compound claims, not
    # plain core negation: the positive collapse (`買ってきた`→`買った`) must not make the
    # negative look like a contradiction of `買った`. transport te-come is excluded because
    # it is lexicalized separately and keeps its own exact correction contract
    for negative_suffix, positive_suffix in (("こなかった", "きた"), ("きませんでした", "きました")):
        if action.endswith(negative_suffix):
            te = action[:-len(negative_suffix)]
            if te in EVENT_DROP_WO_TENEG_TE:
                return (te + "きた", te + "きました")
    return ()


def correction_action_matches(input_action, event_action):
    # normalize polarity away before splitting: verb-internal particles (`繋がる`/`間に合う`)
    # are absorbed into the splitter "adjunct", and when the whole stem is absorbed the bare
    # first-char comparison mismatches valid negative/positive pairs (`らなかった` vs `った`).
    # polarity is the caller's concern — this match is about verb identity
    # existence polarity pair — matcher-local ONLY: adding なかった to the shared
    # INTRANSITIVE_NEGATIVE_TO_POSITIVE map would reroute negative-existence WRITES through
    # the negative-occurrence surrogate and lose the dedicated frame's も-variant/godan guard
    input_action = INTRANSITIVE_NEGATIVE_TO_POSITIVE.get(input_action, input_action)
    event_action = INTRANSITIVE_NEGATIVE_TO_POSITIVE.get(event_action, event_action)
    input_action = EXISTENCE_NEGATIVE_TO_POSITIVE.get(input_action, input_action)
    event_action = EXISTENCE_NEGATIVE_TO_POSITIVE.get(event_action, event_action)
    input_quantity, input_adjunct, bare_input = split_event_action_quantity(input_action)
    event_quantity, event_adjunct, bare_event = split_event_action_quantity(event_action)
    if input_adjunct and not event_adjunct.endswith(input_adjunct):
        return False
    if input_quantity and input_quantity != event_quantity:
        return False
    return bool(bare_input and bare_event and bare_input[0] == bare_event[0])


def is_future_time_word(time_word):
    canonical_time = canonical_time_word(time_word)
    return canonical_time in ("明日", "明後日", "来週末", "来週", "来月", "再来週", "再来月") or bool(re.fullmatch(r"[0-9]+日後", canonical_time)) or bool(re.fullmatch(r"[0-9]+週間後", canonical_time))


def is_strictly_future_write_time(time_word):
    # past-tense frames must not reject 今日: `今日雨だった` is a coherent past state of today.
    # only times strictly after today are incoherent with past verbs
    if canonical_time_word(time_word) == "今日":
        return False
    # bare weekdays are directionally ambiguous and tense-directed: inside a past-frame guard
    # the write itself supplies the past direction (`土曜日にゲームした` = LAST saturday), so a
    # bare weekday is never STRICTLY future. the future=True year-bump inference otherwise
    # circularly rejects coherent past writes (#678 ni_drop had the same bug pointwise)
    if re.fullmatch(r"[月火水木金土日]曜日?(?:の(?:午前中|午前|午後|朝|昼|夜|夕方|晩))?(?:に|は)?", (time_word or "").strip()):
        return False
    return is_future_write_time(time_word)


def is_future_write_time(time_word):
    if time_word in ("今晩", "今夜"):
        return True
    # 今日 with a non-past verb is a plan/state for later today — the frames that call this
    # only match non-past verb forms, so 今日 here always means the remaining part of today
    if canonical_time_word(time_word) == "今日":
        return True
    canonical_time = canonical_time_word(time_word)
    if is_future_time_word(canonical_time):
        return True
    if canonical_time in ("今週末", "今週", "今月", "来週", "来週末", "来月", "再来週", "再来月"):
        target_range = time_range(canonical_time)
        return target_range is not None and target_range[1] >= current_date().isoformat()
    # explicit-past compounds canonicalize to absolutes whose year inference would otherwise
    # bump them forward ( = 12/4 -> misclassified future). bare weekdays NEED the
    # future=True inference below: their direction is decided by the write's own tense, so the
    # classification must stay future-capable to avoid the circular reject
    if re.search(r"先々週|先週|先月|去年", time_word):
        return False
    target = absolute_date_for_time(canonical_time, future=True)
    return target is not None and target >= current_date().isoformat()


def negative_write_time(match):
    if not match.group("time"):
        return None
    # strict-future must be checked on the RAW time word, not the canonicalized one: a bare
    # weekday is tense-directed — past inside a negative-past write — but canonicalization
    # resolves it to an absolute month-day (`金曜は` → `12月11日`), which the year-inference
    # then treats as possibly-future and circularly rejects the coherent past negative.
    # (positive frames check the raw word the same way — #683 fixed their half of this)
    raw_time = (match.group("time") or "").strip()
    if is_strictly_future_write_time(raw_time):
        return None
    time_word = canonical_time_word(raw_time)
    # standalone negative memory is exact only for day-precision past references.
    # vague ranges and future/habitual negatives need status semantics, not a simple event surface
    if time_target_date(time_word) is None:
        return None
    return time_word


def negative_surrogate(normalized, negative_action, positive_action):
    # negative adjunct/topic structure is identical to positive past structure; only the terminal action differs
    marker = re.search(re.escape(negative_action) + r"(?=(?:よね|よ|ね|の)?。?$)", normalized)
    if not marker:
        return None
    return normalized[:marker.start()] + positive_action + normalized[marker.end():]


def parse_negative_object_event_write(normalized):
    match = EVENT_NEGATIVE_RE.fullmatch(normalized)
    if not match:
        return None
    time_word = negative_write_time(match)
    if time_word is None:
        return None
    action = match.group("action")
    # `見ません` is non-past negative even when a past time word is present; only
    # `なかった`/`ませんでした` are exact episodic past negatives
    if action.endswith("ません") and not action.endswith("ませんでした"):
        return None
    lead_quantity = match.groupdict().get("quantity") or ""
    action_quantity = split_event_action_quantity(action)[0]
    if match.groupdict().get("quantity_no") or (lead_quantity and action_quantity):
        return None
    quantity = lead_quantity or action_quantity
    if quantity and not wellformed_full_quantity(quantity, TIME_DURATION_QUANTITY_FULL_RE):
        return None
    if action_quantity and split_event_action_quantity(split_event_action_quantity(action)[2])[0]:
        return None
    topic = canonical_event_topic(match.group("topic"))
    if topic is None:
        return None
    event = time_word + clock_only_place(match) + topic + "を" + event_adjunct_from_match(match, skip_clock_place=True) + lead_quantity + action
    return topic, event


MOVEMENT_NEGATIVE_TO_POSITIVE = {
    "行ってこなかった": "行ってきた", "行ってきませんでした": "行ってきました",
    "入ってこなかった": "入った", "入ってきませんでした": "入りました",
    "帰ってこなかった": "帰った", "帰ってきませんでした": "帰りました",
    "出てこなかった": "出た", "出てきませんでした": "出ました",
    "行かなかった": "行った", "行きませんでした": "行きました",
    "来なかった": "来た", "来ませんでした": "来ました",
    "帰らなかった": "帰った", "帰りませんでした": "帰りました",
    "食べなかった": "食べた", "食べませんでした": "食べました",
    "飲まなかった": "飲んだ", "飲みませんでした": "飲みました",
    "向かわなかった": "向かった", "向かいませんでした": "向かいました",
    "寄らなかった": "寄った", "寄りませんでした": "寄りました",
    "着かなかった": "着いた", "着きませんでした": "着きました",
    "乗らなかった": "乗った", "乗りませんでした": "乗りました",
    "会わなかった": "会った", "会いませんでした": "会いました",
    "入らなかった": "入った", "入りませんでした": "入りました",
}


def parse_negative_movement_write(normalized):
    for negative_action, positive_action in sorted(MOVEMENT_NEGATIVE_TO_POSITIVE.items(), key=lambda item: len(item[0]), reverse=True):
        surrogate = negative_surrogate(normalized, negative_action, positive_action)
        if not surrogate:
            continue
        movement = EVENT_MOVEMENT_RE.fullmatch(surrogate) or EVENT_MOVEMENT_LATE_COMPANION_RE.fullmatch(surrogate) or EVENT_MOVEMENT_SOURCE_RE.fullmatch(surrogate)
        if not movement:
            continue
        time_word = negative_write_time(movement)
        quantity = movement.groupdict().get("quantity") or ""
        quantity_ok = wellformed_full_quantity(quantity, TIME_DURATION_QUANTITY_FULL_RE) or wellformed_full_quantity(quantity, LENGTH_QUANTITY_FULL_RE)
        if time_word is None or (quantity and not quantity_ok):
            return None
        # trailing focus particles on the destination (`コンビニとか行った`): keeping them
        # yields the ungrammatical canonical `コンビニとかに行った` and breaks query substring
        # scans — write-ack lying. the movement canonical is a normalization target
        # (に insertion, time canonicalization), so dropping them matches the emphasis-adverb
        # contract; とか/だけ never end legitimate place nouns. も excluded (くも/もも are real)
        topic = re.sub(r"(?:とか|だけ)$", "", movement.group("topic"))
        if "と" in topic or "や" in topic or invalid_ni_initial_topic(topic) or re.fullmatch(r"(?:(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?|(?:午前中|午前|午後|昼休み|朝|昼|夜|夕方|晩|深夜|夜中|正午|未明|真夜中|夜更け|早朝|明け方)(?:過ぎ|すぎ|ごろ|頃)?)", topic):
            return None
        purpose_split = split_purpose_movement_topic(topic) if movement.group("particle") == "に" else None
        if purpose_split and quantity:
            return None
        if purpose_split:
            object_topic, purpose_stem = purpose_split
            object_topic = canonical_event_topic(object_topic)
            if object_topic is not None:
                event = time_word + event_adjunct_from_match(movement) + object_topic + "を" + purpose_stem + "に" + negative_action
                return object_topic, event
        event = time_word + event_adjunct_from_match(movement) + quantity + topic + movement.group("particle") + negative_action
        return topic, event
    return None


INTRANSITIVE_NEGATIVE_TO_POSITIVE = {
    "行かなかった": "行った", "行きませんでした": "行きました",
    "寝れなかった": "寝た", "寝れませんでした": "寝ました",
    "疲れなかった": "疲れた", "疲れませんでした": "疲れました",
    "寝なかった": "寝た", "寝ませんでした": "寝ました",
    "寝られなかった": "寝た", "寝られませんでした": "寝ました",
    "眠れなかった": "寝た", "眠れませんでした": "寝ました",
    "起きなかった": "起きた", "起きませんでした": "起きました",
    "走らなかった": "走った", "走りませんでした": "走りました",
    "歩かなかった": "歩いた", "歩きませんでした": "歩きました",
    "待たなかった": "待った", "待ちませんでした": "待ちました",
    "泳がなかった": "泳いだ", "泳ぎませんでした": "泳ぎました",
    # manner/directional te-ki negatives (`泳いでこなかった`): exact compound negative claims.
    # like object te-ki negatives they do NOT entail the plain negative (`泳がなかった`) —
    # the positive side is only the structural surrogate for the write-frame reparse
    "走ってこなかった": "走った", "走ってきませんでした": "走りました",
    "歩いてこなかった": "歩いた", "歩いてきませんでした": "歩きました",
    "泳いでこなかった": "泳いだ", "泳いできませんでした": "泳ぎました",
    "遊ばなかった": "遊んだ", "遊びませんでした": "遊びました",
    "泣かなかった": "泣いた", "泣きませんでした": "泣きました",
    "笑わなかった": "笑った", "笑いませんでした": "笑いました",
    "休まなかった": "休んだ", "休みませんでした": "休みました",
    "話さなかった": "話した", "話しませんでした": "話しました",
    "歌わなかった": "歌った", "歌いませんでした": "歌いました",
    "踊らなかった": "踊った", "踊りませんでした": "踊りました",
    "困らなかった": "困った", "困りませんでした": "困りました",
    "働かなかった": "働いた", "働きませんでした": "働きました",
    "帰らなかった": "帰った", "帰りませんでした": "帰りました",
    "出かけなかった": "出かけた", "出かけませんでした": "出かけました",
    "食べなかった": "食べた", "食べませんでした": "食べました",
    "飲まなかった": "飲んだ", "飲みませんでした": "飲みました",
    "終わらなかった": "終わった", "終わりませんでした": "終わりました",
    "咲かなかった": "咲いた", "咲きませんでした": "咲きました",
    "繋がらなかった": "繋がった", "繋がりませんでした": "繋がりました",
    "受からなかった": "受かった", "受かりませんでした": "受かりました",
    "間に合わなかった": "間に合った", "間に合いませんでした": "間に合いました",
    "壊れなかった": "壊れた", "壊れませんでした": "壊れました",
    "消えなかった": "消えた", "消えませんでした": "消えました",
    "固まらなかった": "固まった", "固まりませんでした": "固まりました",
    "止まらなかった": "止まった", "止まりませんでした": "止まりました",
    "切れなかった": "切れた", "切れませんでした": "切れました",
    "治らなかった": "治った", "治りませんでした": "治りました",
    "生まれなかった": "生まれた", "生まれませんでした": "生まれました",
}


for activity_topic, activity_forms in OBJECTLESS_ACTIVITY_VERBS.items():
    INTRANSITIVE_NEGATIVE_TO_POSITIVE[activity_forms[5]] = activity_forms[0]
    INTRANSITIVE_NEGATIVE_TO_POSITIVE[activity_forms[3][:-2] + "ませんでした"] = activity_forms[1]


CHAIN_INTRANSITIVE_ACTION_TOPICS = dict(EVENT_INTRANSITIVE_ACTION_TOPICS)
for negative_action, positive_action in INTRANSITIVE_NEGATIVE_TO_POSITIVE.items():
    if positive_action in EVENT_INTRANSITIVE_ACTION_TOPICS:
        CHAIN_INTRANSITIVE_ACTION_TOPICS[negative_action] = EVENT_INTRANSITIVE_ACTION_TOPICS[positive_action]
CHAIN_INTRANSITIVE_ACTION_SURFACES = sorted(CHAIN_INTRANSITIVE_ACTION_TOPICS, key=len, reverse=True)
CHAIN_INTRANSITIVE_CONNECTOR_RE = re.compile(r"(?:てから|あとで|後で|あと|後|て|んで|いで)、?(?:" + EVENT_QUANTITY_CORE + r")?$")
CHAIN_INTRANSITIVE_NEGATIVE_LEAD_RE = re.compile(r"ないで|ずに|ことなく")


def chained_intransitive_action_parts(action):
    for surface in CHAIN_INTRANSITIVE_ACTION_SURFACES:
        if not action.endswith(surface):
            continue
        prefix = action[:-len(surface)]
        connected = bool(CHAIN_INTRANSITIVE_CONNECTOR_RE.search(prefix))
        return CHAIN_INTRANSITIVE_ACTION_TOPICS[surface], surface, prefix, connected
    return None


def transport_compound_chain_parts(parts):
    return bool(parts and parts[2] in ("連れて", "持って") and parts[1] in ("行った", "行きました", "行かなかった", "行きませんでした"))


MOVEMENT_TE_ACTIONS = ("向かって", "帰って", "行って", "寄って", "着いて", "乗って", "会って", "来て", "入って")
EVENT_MOVEMENT_INTRANSITIVE_CHAIN_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<topic>[^をは？\s、。]{1,15})(?P<particle>に|へ)(?P<movement_action>" + "|".join(MOVEMENT_TE_ACTIONS) + r")(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<action>" + "|".join(sorted(EVENT_INTRANSITIVE_ACTION_TOPICS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)


EVENT_MOVEMENT_OBJECT_CHAIN_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<topic>[^をは？\s、。]{1,15})(?P<particle>に|へ)(?P<movement_action>" + "|".join(MOVEMENT_TE_ACTIONS) + r")(?P<object>[^をはがにへ？\s、。]{1,15})を(?P<action>[^をはがにへ？\s、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?$"
)


EVENT_NAGARA_CHAIN_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    # main-clause adjunct slot: `走りながら家で音楽を聞いた`/`…母と音楽を聞いた` — without it
    # the object charset (which cannot exclude で/と — list objects and valid nouns need them)
    # fused the adjunct into a fake topic (`家で音楽`/`母と音楽`) behind a write ack. the fused
    # chunk is a particle-terminated adjunct sequence, preserved verbatim after the first を —
    # the canonical adjunct position — so both the surface and the extraction stay truthful
    + r"(?P<bg>[^をはがにへ？\s、。]{1,10})ながら(?P<mainadj>(?:[^をはがにへ？\s、。]{1,10}(?:に|で|と|へ))+)?(?P<object>[^をはがにへ？\s、。]{1,15})を(?P<action>[^をはがにへ？\s、。]{1,15}(?:た|だ|ました|いない|なかった|ませんでした))(?:よね|よ|ね|の)?。?$"
)


def parse_nagara_chain_write(normalized):
    # simultaneous-activity chains (`昨日走りながら音楽を聞いた`): both activities are asserted,
    # so the write must not fall into honest-None while a plain memory write would have been
    # accepted — an ack-less silence for a truthful surface is the coverage-side of write-ack
    # lying. primary key is the main-clause object (`音楽`), the background stem (`走り`) is a
    # compound retrieval key via _event_compound_topics_core
    match = EVENT_NAGARA_CHAIN_RE.fullmatch(normalized)
    if not match:
        return None
    time_word = match.group("time") or ""
    if time_word and is_future_time_word(time_word):
        return None
    bg = match.group("bg")
    # reject a quantity-led background stem (`3回走りながら` — chain-internal quantity semantics
    # is unsupported) and te/de-form fusion inside the stem (never a masu-stem noun)
    if re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間|分間|分)", bg):
        return None
    if "て" in bg or "で" in bg:
        return None
    if re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間|分間|分|個|本|枚|冊|杯)", match.group("object")):
        return None
    event = (
        time_word
        + event_adjunct_from_match(match)
        + bg
        + "ながら"
        + match.group("object")
        + "を"
        + (match.group("mainadj") or "")
        + match.group("action")
    )
    return match.group("object"), event


EVENT_ZUNI_CHAIN_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    # main-clause adjunct slot: `映画を見ずに母と寝た` — the companion belongs to the main
    # clause but sits after ずに, where the regex had no slot — the write fell to honest-None
    # even though the surface is a truthful statement (coverage-side of write-ack lying).
    # the canonical surface keeps the adjunct inside the main clause before the action
    # ないで is the same negated-non-action connective as ずに with the same stem shape
    # (`見ないで`=`見+ないで`/`見ずに`=`見+ずに`) — accepting both and reconstructing with
    # canonical ずに is the polite-normalization precedent (`見ました`→`見た`): the stored
    # surface is a truthful restatement and every downstream frame (indexing, inverse
    # recomposition, object correction) composes for free
    + r"(?P<negobj>[^をはがにへ？\s、。]{1,15})を(?P<stem>[^をはがにへ？\s、。]{1,10})(?:ずに|ないで)(?P<zmainadj>(?:[^をはがにへ？\s、。]{1,10}(?:に|で|と|へ))+)?(?P<action>[^をはがにへ？\s、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?$"
)


def parse_zuni_chain_write(normalized):
    # negative-circumstance chains (`昨日映画を見ずに寝た`): the main clause is intransitive
    # (`寝た` -> topic 寝) and the ずに subordinate asserts the object action did NOT happen.
    # indexing the verbatim surface under the main topic plus the negated object as a compound
    # key is truthful — the echo carries the surface and the negative is visible on it
    match = EVENT_ZUNI_CHAIN_RE.fullmatch(normalized)
    if not match:
        return None
    time_word = match.group("time") or ""
    if time_word and is_future_time_word(time_word):
        return None
    stem = match.group("stem")
    if "て" in stem or "で" in stem:
        return None
    topic = EVENT_INTRANSITIVE_ACTION_TOPICS.get(match.group("action"))
    if not topic:
        return None
    if re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間|分間|分|個|本|枚|冊|杯)", match.group("negobj")):
        return None
    event = (
        time_word
        + event_adjunct_from_match(match)
        + match.group("negobj")
        + "を"
        + stem
        + "ずに"
        + (match.group("zmainadj") or "")
        + match.group("action")
    )
    return topic, event


def parse_movement_object_chain_write(normalized):
    # movement-first object chains (`計測館に行って映画を見た`): two events in one surface —
    # the visit is asserted as strongly as the object action. mirror the movement-intransitive
    # chain: primary key is the destination, the object becomes a compound retrieval key
    match = EVENT_MOVEMENT_OBJECT_CHAIN_RE.fullmatch(normalized)
    if not match:
        return None
    time_word = match.group("time") or ""
    if time_word and is_future_time_word(time_word):
        return None
    topic = match.group("topic")
    if "と" in topic or "や" in topic or invalid_ni_initial_topic(topic):
        return None
    # a quantity leading the second-clause object (`行って3回切符を買った`) is the action's
    # count adjunct, not part of the noun — chain-internal quantity semantics is unsupported,
    # so reject rather than indexing the fused `3回切符` non-word behind a false ack
    if re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間|分間|分|個|本|枚|冊|杯)", match.group("object")):
        return None
    event = (
        time_word
        + event_adjunct_from_match(match)
        + topic
        + match.group("particle")
        + match.group("movement_action")
        + match.group("object")
        + "を"
        + match.group("action")
    )
    return topic, event


def parse_movement_intransitive_chain_write(normalized):
    match = EVENT_MOVEMENT_INTRANSITIVE_CHAIN_RE.fullmatch(normalized)
    if not match:
        return None
    time_word = match.group("time") or ""
    if time_word and is_future_time_word(time_word):
        return None
    topic = match.group("topic")
    if "と" in topic or "や" in topic or invalid_ni_initial_topic(topic) or re.fullmatch(r"(?:(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?|(?:午前中|午前|午後|昼休み|朝|昼|夜|夕方|晩|深夜|夜中|正午|未明|真夜中|夜更け|早朝|明け方)(?:過ぎ|すぎ|ごろ|頃)?)", topic):
        return None
    event = (
        time_word
        + event_adjunct_from_match(match)
        + topic
        + match.group("particle")
        + match.group("movement_action")
        + (match.group("quantity") or "")
        + match.group("action")
    )
    return topic, event


ACTIVITY_TE_ACTIONS = {
    # intransitive activity te-forms chain into intransitive finals (`泳いで寝た`): without
    # these the first-clause activity is silently unindexed — `泳ぎの経験は？` denying the
    # memory is write-ack lying. the chain regex already composes with the intransitive
    # final-action lexicon and the compound extractor keys the final action topic
    "泳いで": ("泳ぎ", "泳いだ"), "走って": ("走り", "走った"), "歩いて": ("歩き", "歩いた"),
    "遊んで": ("遊び", "遊んだ"), "働いて": ("働き", "働いた"), "踊って": ("踊り", "踊った"),
    "歌って": ("歌", "歌った"), "笑って": ("笑い", "笑った"), "泣いて": ("泣き", "泣いた"),
    "起きて": ("起き", "起きた"),
    "食べて": ("食べ", "食べた"), "飲んで": ("飲み", "飲んだ"),
    "見て": ("見", "見た"), "観て": ("観", "観た"), "呑んで": ("呑", "呑んだ"), "吸って": ("吸", "吸った"), "贈って": ("贈", "贈った"),
    "読んで": ("読み", "読んだ"), "書いて": ("書き", "書いた"),
    "作って": ("作り", "作った"), "買って": ("買い", "買った"),
    "聞いて": ("聞き", "聞いた"), "使って": ("使い", "使った"),
    "洗って": ("洗い", "洗った"), "送って": ("送り", "送った"),
    "渡して": ("渡し", "渡した"), "開いて": ("開き", "開いた"),
    "閉めて": ("閉め", "閉めた"), "始めて": ("始め", "始めた"),
    "もらって": ("もらい", "もらった"),
    "切らして": ("切らし", "切らした"),
    # benefactive てもらった verbs: indexed by stem like the rest of the table; the ni-agent
    # companion frame (`母に祝ってもらった`) reuses the same chain machinery
    "祝って": ("祝い", "祝った"), "教えて": ("教え", "教えた"),
    "手伝って": ("手伝い", "手伝った"), "貸して": ("貸し", "貸した"), "診て": ("診", "診た"),
}
ACTIVITY_TE_OBJECT_CHAIN_RE = re.compile(
    r"(?:" + "|".join(sorted((re.escape(action) for action in ACTIVITY_TE_ACTIONS), key=len, reverse=True)) + r")[^をは？\s、。]{0,15}$"
)


EVENT_ACTIVITY_INTRANSITIVE_CHAIN_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<first_quantity>" + EVENT_QUANTITY_CORE + r")?(?P<activity>" + "|".join(ACTIVITY_TE_ACTIONS) + r")(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<action>" + "|".join(sorted(EVENT_INTRANSITIVE_ACTION_TOPICS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)


def parse_activity_intransitive_chain_write(normalized):
    match = EVENT_ACTIVITY_INTRANSITIVE_CHAIN_RE.fullmatch(normalized)
    if not match:
        return None
    time_word = match.group("time") or ""
    if time_word and is_future_time_word(time_word):
        return None
    topic = ACTIVITY_TE_ACTIONS[match.group("activity")][0]
    event = (
        time_word
        + event_adjunct_from_match(match)
        + (match.group("first_quantity") or "")
        + match.group("activity")
        + (match.group("quantity") or "")
        + match.group("action")
    )
    return topic, event


def activity_intransitive_chain_parts(topic, event):
    match = EVENT_ACTIVITY_INTRANSITIVE_CHAIN_RE.fullmatch(event)
    if not match:
        return None
    activity = ACTIVITY_TE_ACTIONS[match.group("activity")]
    if activity[0] != topic:
        return None
    return event_adjunct_from_match(match) + (match.group("first_quantity") or ""), activity[1]


# suru-chains (`買い物して帰った`/`勉強して寝た`): the activity te-form is して and the noun
# carries the meaning — the ACTIVITY frame cannot capture it (its lexicon keys bare te-forms).
# bounded noun lexicon: open-ended noun capture would fuse with ordinary suru writes
SURU_CHAIN_NOUNS = (
    "買い物", "勉強", "仕事", "掃除", "散歩", "運動", "洗濯", "料理", "食事", "休憩",
    "入浴", "水泳", "ドライブ", "旅行", "ジョギング", "読書", "昼寝", "昼食", "夕食", "朝食",
)
EVENT_SURU_INTRANSITIVE_CHAIN_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<first_quantity>" + EVENT_QUANTITY_CORE + r")?(?P<suru_noun>" + "|".join(SURU_CHAIN_NOUNS) + r")して(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<action>" + "|".join(sorted(EVENT_INTRANSITIVE_ACTION_TOPICS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)


def parse_suru_intransitive_chain_write(normalized):
    match = EVENT_SURU_INTRANSITIVE_CHAIN_RE.fullmatch(normalized)
    if not match:
        return None
    time_word = match.group("time") or ""
    if time_word and is_future_time_word(time_word):
        return None
    topic = match.group("suru_noun")
    event = (
        time_word
        + event_adjunct_from_match(match)
        + (match.group("first_quantity") or "")
        + match.group("suru_noun") + "して"
        + (match.group("quantity") or "")
        + match.group("action")
    )
    return topic, event


def suru_intransitive_chain_parts(topic, event):
    match = EVENT_SURU_INTRANSITIVE_CHAIN_RE.fullmatch(event)
    if not match or match.group("suru_noun") != topic:
        return None
    return event_adjunct_from_match(match) + (match.group("first_quantity") or ""), match.group("suru_noun") + "した"


MOVEMENT_TE_TO_PAST = {
    "行って": "行った", "来て": "来た", "帰って": "帰った", "向かって": "向かった",
    "寄って": "寄った", "着いて": "着いた", "乗って": "乗った", "会って": "会った", "入って": "入った",
}


def movement_intransitive_chain_parts(topic, event):
    match = EVENT_MOVEMENT_INTRANSITIVE_CHAIN_RE.fullmatch(event)
    if not match or match.group("topic") != topic:
        return None
    return event_adjunct_from_match(match), match.group("particle") + MOVEMENT_TE_TO_PAST[match.group("movement_action")]


def te_form_past_surface(te_form):
    for ending, past_ending in (("って", "った"), ("んで", "んだ"), ("いて", "いた"), ("いで", "いだ"), ("して", "した")):
        if te_form.endswith(ending):
            return te_form[:-len(ending)] + past_ending
    if te_form.endswith("て"):
        return te_form[:-1] + "た"
    if te_form.endswith("で"):
        return te_form[:-1] + "だ"
    return None


def chained_first_past_surface(action):
    for index, char in enumerate(action):
        if char not in "てで":
            continue
        converted = te_form_past_surface(action[:index + 1])
        if converted:
            return converted
    return None


def parse_negative_intransitive_write(normalized):
    for negative_action, positive_action in sorted(INTRANSITIVE_NEGATIVE_TO_POSITIVE.items(), key=lambda item: len(item[0]), reverse=True):
        surrogate = negative_surrogate(normalized, negative_action, positive_action)
        if not surrogate:
            continue
        intransitive = EVENT_INTRANSITIVE_WRITE_RE.fullmatch(surrogate)
        if not intransitive:
            # ni-drop negative movement (`昨日学校行かなかった`): the surrogate `学校行った`
            # is the casual particle-less shape the positive ni-drop frame owns — same
            # canonicalization with に so retrieval stays uniform
            ni_drop = re.fullmatch(
                r"(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
                r"(?P<companion>" + EVENT_COMPANION_CORE + r"と)?"
                r"(?:(?P<clock>(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?に))?"
                r"(?P<manner>歩いて|走って|泳いで|自転車で|新幹線で|飛行機で|地下鉄で|タクシーで|バイクで|電車で|バスで|徒歩で|車で)?"
                r"(?P<tadj>[^をはがにへ？\s、。]{1,10}(?:上がり|終わり|帰り|あがり|おわり|かえり)に)?"
                r"(?P<topic>[^をはがにへ？\s、。]{1,10}?)(?P<action>行ってきました|行ってきた|行きました|行った)(?:の)?。?",
                surrogate,
            )
            if not ni_drop or re.fullmatch(EVENT_TIME_PATTERN, ni_drop.group("topic")):
                continue
            time_word = negative_write_time(ni_drop)
            if time_word is None:
                return None
            ni_topic_raw = ni_drop.group("topic")
            ni_quantity_prefix = ""
            quantity_lead = re.match(r"^(?P<q>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m))(?P<rest>[^をはがにへ？\s、。]{2,})$", ni_topic_raw)
            if quantity_lead:
                quantity_number = EVENT_QUANTITY_NUMERAL_RE.fullmatch(quantity_lead.group("q"))
                if quantity_number and wellformed_count_text(quantity_number.group(1)):
                    ni_quantity_prefix = quantity_lead.group("q")
                    ni_topic_raw = quantity_lead.group("rest")
                else:
                    continue
            elif re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度|時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)", ni_topic_raw):
                continue
            ni_topic_raw = re.sub(r"(?:とか|だけ)$", "", ni_topic_raw)
            ni_topic = canonical_event_topic(ni_topic_raw)
            if ni_topic is None:
                continue
            # `どこも行かなかった`: negative-polarity indefinites take に BEFORE も —
            # `どこもに` is nonsense, `どこにも` preserves the meaning exactly
            ni_surface_place = "どこにも" if ni_topic == "どこも" else ni_topic + "に"
            event = time_word + (ni_drop.groupdict().get("clock") or "") + (ni_drop.group("companion") or "") + (ni_drop.groupdict().get("manner") or "") + (ni_drop.groupdict().get("tadj") or "") + ni_quantity_prefix + ni_surface_place + negative_action
            return ni_topic, event
        time_word = negative_write_time(intransitive)
        quantity = intransitive.groupdict().get("quantity") or ""
        quantity_ok = wellformed_full_quantity(quantity, LENGTH_QUANTITY_FULL_RE) or wellformed_full_quantity(quantity, TIME_DURATION_QUANTITY_FULL_RE)
        if time_word is None or (quantity and not quantity_ok):
            return None
        topic = EVENT_INTRANSITIVE_ACTION_TOPICS[intransitive.group("action")]
        event = time_word + event_adjunct_from_match(intransitive) + quantity + negative_action
        return topic, event
    return None


def parse_negative_occurrence_write(normalized):
    # negative occurrence (`昨日宿題終わらなかった`/`終電間に合わなかった`): the surrogate
    # mechanism in parse_negative_intransitive_write only knows verb-stem intransitives —
    # noun-topic occurrences canonicalize with a particle like the positive frame so
    # retrieval and yes/no matching stay uniform (`宿題が終わらなかった`)
    for negative_action, positive_action in sorted(INTRANSITIVE_NEGATIVE_TO_POSITIVE.items(), key=lambda item: len(item[0]), reverse=True):
        if positive_action not in OCCURRENCE_SURFACE_ACTIONS:
            continue
        surrogate = negative_surrogate(normalized, negative_action, positive_action)
        if not surrogate:
            continue
        occurrence = re.fullmatch(
            r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<particle>が|に)?" + re.escape(positive_action) + r"(?:の)?。?",
            surrogate,
        )
        if not occurrence:
            continue
        time_word = negative_write_time(occurrence)
        if time_word is None:
            return None
        topic = canonical_event_topic(occurrence.group("topic"))
        if topic is None:
            continue
        particle = "に" if positive_action in OCCURRENCE_ATTAINMENT_ACTIONS else "が"
        return topic, time_word + topic + particle + negative_action
    return None


POLITE_NEGATIVE_GODAN_ENDINGS = {"い": "わ", "き": "か", "ぎ": "が", "ち": "た", "し": "さ", "に": "な", "び": "ば", "み": "ま", "り": "ら"}


DROP_WO_SURU_STYLE_STEMS = {"確認し", "予約し"}
_DROP_WO_NEGATIVE_TO_POSITIVE = None


def drop_wo_negative_to_positive():
    global _DROP_WO_NEGATIVE_TO_POSITIVE
    if _DROP_WO_NEGATIVE_TO_POSITIVE is not None:
        return _DROP_WO_NEGATIVE_TO_POSITIVE
    result = {}
    for polite in EVENT_DROP_WO_ACTIONS:
        if not polite.endswith("ました"):
            continue
        stem = polite[:-len("ました")]
        candidates = []
        direct = stem + "た"
        if direct in EVENT_DROP_WO_ACTIONS:
            candidates.append(direct)
        forms = polite_godan_past_forms(stem)
        if stem.endswith("り"):
            forms = forms + (stem[:-1] + "った",)
        candidates.extend(form for form in forms if form != polite and form in EVENT_DROP_WO_ACTIONS and form not in candidates)
        if len(candidates) != 1:
            continue
        positive_casual = candidates[0]
        # positive short-potential coverage does not settle negative-potential scope: without
        # this gate the polite entries would silently derive `見れなかった` write support as a
        # side effect of the positive lexicon. negative potential has separate polarity semantics
        if positive_casual in POTENTIAL_TO_PLAIN_PAST:
            continue
        if stem.endswith("てき") and positive_casual == direct:
            casual_negative = stem[:-1] + "こなかった"
        elif stem in DROP_WO_SURU_STYLE_STEMS or (positive_casual == direct and not stem.endswith("し")):
            casual_negative = stem + "なかった"
        else:
            negative_ending = POLITE_NEGATIVE_GODAN_ENDINGS.get(stem[-1:] or "")
            if not negative_ending:
                continue
            casual_negative = stem[:-1] + negative_ending + "なかった"
        result[casual_negative] = positive_casual
        result[stem + "ませんでした"] = polite
        # directional te-ki negatives (`買ってこなかった`/`買ってきませんでした`) keep the
        # negative compound surface exactly: unlike the positive collapse, the negative does
        # NOT entail the plain negative (`買わなかった`). the positive side here is only the
        # structural surrogate for the write-frame reparse, so the core validated pair is enough
        if positive_casual == direct:
            teki_te = stem + "て"
        else:
            teki_ending = {"い": "って", "き": "いて", "ぎ": "いで", "し": "して", "ち": "って", "び": "んで", "み": "んで", "に": "んで", "り": "って"}.get(stem[-1:] or "")
            teki_te = stem[:-1] + teki_ending if teki_ending else ""
        if teki_te in EVENT_DROP_WO_TENEG_TE:
            result[teki_te + "こなかった"] = positive_casual
            result[teki_te + "きませんでした"] = polite
    _DROP_WO_NEGATIVE_TO_POSITIVE = result
    return result


MASU_GODAN_DICTIONARY_ENDINGS = {"い": "う", "き": "く", "ぎ": "ぐ", "し": "す", "ち": "つ", "に": "ぬ", "び": "ぶ", "み": "む", "り": "る"}
_POLITE_FUTURE_TO_CASUAL = None


def polite_future_to_casual():
    # like polite_past_to_casual, but for dictionary-form plans: derive only pairs the
    # future/activity lexicons already contain, so unsupported masu-verbs stay honest-None
    global _POLITE_FUTURE_TO_CASUAL
    if _POLITE_FUTURE_TO_CASUAL is not None:
        return _POLITE_FUTURE_TO_CASUAL
    forms = set(EVENT_DROP_WO_FUTURE_ACTIONS)
    forms.update(EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS)
    for activity_forms in OBJECTLESS_ACTIVITY_VERBS.values():
        forms.update(activity_forms[2:4])
    result = dict(MOVEMENT_FUTURE_POLITE_TO_CASUAL)
    for polite in forms:
        if not polite.endswith("ます") or polite in result:
            continue
        stem = polite[:-len("ます")]
        candidates = []
        direct = stem + "る"
        if direct in forms:
            candidates.append(direct)
        godan_ending = MASU_GODAN_DICTIONARY_ENDINGS.get(stem[-1:] or "")
        if godan_ending:
            godan = stem[:-1] + godan_ending
            if godan in forms and godan not in candidates:
                candidates.append(godan)
        if len(candidates) == 1:
            result[polite] = candidates[0]
    _POLITE_FUTURE_TO_CASUAL = result
    return result


def polite_future_casual_forms(action):
    forms = []
    mapped = polite_future_to_casual().get(action)
    if mapped:
        forms.append(mapped)
    if action.endswith("ます") and action not in ("します", "あります", "います", "やります"):
        stem = action[:-len("ます")]
        teki_roundtrip = stem.endswith("き") and stem[:-1].endswith(("て", "で"))
        if teki_roundtrip:
            forms.append(stem[:-1] + "くる")
        if not stem.endswith("し") and not teki_roundtrip:
            forms.append(stem + "る")
        godan_ending = MASU_GODAN_DICTIONARY_ENDINGS.get(stem[-1:] or "")
        if godan_ending and not teki_roundtrip:
            forms.append(stem[:-1] + godan_ending)
        if action.endswith("します"):
            noun = action[:-len("します")]
            if len(noun) >= 2:
                forms.append(noun + "する")
    return tuple(dict.fromkeys(forms))


def casual_suru_future_polite_form(action):
    if action.endswith("する") and len(action) > 2:
        return action[:-len("する")] + "します"
    return None


GODAN_MASU_ENDINGS = {"う": "います", "く": "きます", "ぐ": "ぎます", "す": "します", "つ": "ちます", "ぬ": "にます", "ぶ": "びます", "む": "みます", "る": "ります"}
HONORIFIC_POLITE_FUTURE_FORMS = {"おっしゃる": "おっしゃいます", "いらっしゃる": "いらっしゃいます", "なさる": "なさいます", "くださる": "くださいます", "ござる": "ございます"}


def casual_future_polite_forms(action):
    forms = []
    suru = casual_suru_future_polite_form(action)
    if suru:
        return (suru,)
    honorific = HONORIFIC_POLITE_FUTURE_FORMS.get(action)
    if honorific:
        forms.append(honorific)
    elif action.endswith("来る"):
        forms.append(action[:-len("来る")] + "来ます")
    elif action.endswith("くる"):
        forms.append(action[:-len("くる")] + "きます")
    elif action.endswith("る"):
        stem = action[:-len("る")]
        forms.append(stem + "ます")
        forms.append(stem + "ります")
    else:
        ending = GODAN_MASU_ENDINGS.get(action[-1:] or "")
        if ending:
            forms.append(action[:-1] + ending)
    return tuple(dict.fromkeys(forms))


_POLITE_PAST_TO_CASUAL = None


def polite_past_to_casual():
    # reverse map for polite past queries (`映画を見ましたか`): the action lexicons already pair
    # polite and casual forms — derive candidates exactly like drop_wo_negative_to_positive and
    # keep only unambiguous pairs, so a collapse can never invent a wrong-form verb. verbs with
    # no lexicon-validated pair stay unmapped and the query remains honest-None (never a lie)
    global _POLITE_PAST_TO_CASUAL
    if _POLITE_PAST_TO_CASUAL is not None:
        return _POLITE_PAST_TO_CASUAL
    result = {}
    lexicons = [EVENT_DROP_WO_ACTIONS, MOVEMENT_PAST_ACTIONS]
    for extra in list(globals().values()):
        if isinstance(extra, (tuple, list, set)) and extra and all(isinstance(item, str) for item in extra):
            if any(item.endswith("ました") for item in extra):
                lexicons.append(extra)
    for lexicon in lexicons:
        forms = set(lexicon)
        for polite in forms:
            if not polite.endswith("ました"):
                continue
            stem = polite[:-len("ました")]
            candidates = []
            direct = stem + "た"
            if direct in forms:
                candidates.append(direct)
            godan = polite_godan_past_forms(stem)
            if stem.endswith("り"):
                godan = godan + (stem[:-1] + "った",)
            candidates.extend(form for form in godan if form != polite and form in forms and form not in candidates)
            casual = None
            if len(candidates) == 1:
                casual = candidates[0]
            elif direct in forms:
                casual = direct
            if casual and polite not in result:
                result[polite] = casual
    _POLITE_PAST_TO_CASUAL = result
    return result


def _resplit_tsuke_compound(topic_raw, action):
    # continuative-stem+つける compounds (`財布見つけた`/`見つけなかった`) split at the wrong
    # boundary in the drop-wo frames — topic `財布見`+action `つけた` is nonsense Japanese;
    # the real verb is 見つける. returns (topic, action) with the stem moved back, or None
    # when the remainder is empty (objectless — object unknown, reject honest). legitimate
    # objects never end in these stems
    if action in ("つけた", "つけました") and topic_raw.endswith(("見", "寝")):
        stem = topic_raw[-1]
        rest = topic_raw[:-1]
        if not rest:
            return None
        return rest, stem + action
    return topic_raw, action


def invalid_transport_drop_wo_topic(topic, action):
    # `猫病院連れて行った` compresses 猫を病院に, not transport of a hospital object.
    # keep the explicit を-marked assertion path untouched; this guard is only for wo-drop fusion
    return bool((action.startswith("連れ") or action.startswith("持って")) and topic.endswith("病院"))


def parse_negative_drop_wo_write(normalized):
    for negative_action, positive_action in sorted(drop_wo_negative_to_positive().items(), key=lambda item: len(item[0]), reverse=True):
        surrogate = negative_surrogate(normalized, negative_action, positive_action)
        if not surrogate:
            continue
        drop_wo = EVENT_DROP_WO_WRITE_RE.fullmatch(surrogate)
        if not drop_wo:
            continue
        drop_quantity = drop_wo.group("topic") + (drop_wo.groupdict().get("quantity_late") or "")
        if LENGTH_QUANTITY_FULL_RE.fullmatch(drop_quantity) and positive_action in ("確認した", "確認しました", "予約した", "予約しました", "やった", "やりました"):
            return None
        time_word = negative_write_time(drop_wo)
        if time_word is None and not drop_wo.group("time") and lexical_daypart_compound(normalized):
            # meal compounds (`朝ご飯食べなかった`) carry the meal-time frame in the object
            # itself. keep the parse timeless here so parse_event_write_discourse can bind a
            # salient discourse date first; the wrapper applies the implicit-today anchor only
            # when no discourse frame exists. stripping 朝/夜 collapses distinct meals into the
            # same false canonical
            time_word = ""
        drop_marker = drop_wo.groupdict().get("drop_marker")
        if time_word is None or drop_wo.groupdict().get("quantity") or (drop_marker and drop_marker != "は"):
            return None
        raw_topic = drop_wo.group("topic")
        # lexical み-noun guard: `休みなかった` is the existence negative `休み+なかった`, not
        # object `休` + verb 見なかった — the noun reading dominates whenever topic+み is an
        # established み-noun, and the object parse would echo nonsense canonicals
        if negative_action in ("みなかった", "見なかった", "みませんでした", "見ませんでした") and (raw_topic + "み") in ("休み", "痛み", "望み", "頼み", "恵み", "悩み", "営み", "慈しみ", "憎しみ", "楽しみ", "悲しみ", "苦しみ"):
            return None
        # bare compound-verb steal, negative edition (`読んできませんでした`): surrogate reparsing
        # can steal the first stem char as an object (`読`+`みました`) even though the whole input
        # is objectless te-ki compound morphology. exact concatenation is the established guard —
        # a real object input never makes topic+positive exactly one registered verb surface
        if raw_topic + drop_wo.group("action") in EVENT_DROP_WO_ACTIONS:
            return None
        tsuke_resplit = _resplit_tsuke_compound(raw_topic, positive_action)
        if tsuke_resplit is None:
            continue
        resplit_topic, resplit_positive = tsuke_resplit
        if resplit_positive != positive_action:
            # the stem moves into the negative action too (`鍵見`+`つけなかった` is nonsense;
            # the real verb is 見つける — `鍵を見つけなかった`)
            negative_action = resplit_positive[:-len(positive_action)] + negative_action
            raw_topic = resplit_topic
        # negative scope particles are meaning-bearing. `もも/いも` are lexical endings;
        # other trailing も is conservatively treated as additive scope rather than an object
        if re.fullmatch(EVENT_TIME_PATTERN, raw_topic) or raw_topic in ("も", "で", "と") or raw_topic.endswith(("でも", "とか", "なんか", "しか")):
            return None
        # companion-fragment steal: `母と確認しなかった` is companion `母と` + objectless suru
        # negative, never object `母と` — a bare drop-wo object is a noun and no object noun
        # ends in the companion particle と (hiragana-と endings like こと are not drop-wo
        # objects in grammatical input). deferring lets the suru negative parse absorb the
        # companion as adjunct
        if raw_topic.endswith("と"):
            return None
        if raw_topic.endswith("も") and raw_topic != "もも" and not raw_topic.endswith("いも"):
            return None
        # numeric-quantity steal (`3杯飲まなかった`/`3ページ読まなかった` → nonsense
        # `3杯を飲まなかった`): a bare numeric+unit topic is a quantity, never an object
        # noun — negative counter/measure scope is design-level undefined (strict duration
        # lives in the intransitive/suru paths), so reject rather than corrupt. duration
        # units included: a duration in the object slot is never legitimate either
        if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度|人前|時間半|時間|分間|分半|杯|分|週間|日間|ヶ月間|か月間|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|匹|本|冊|枚|丁|袋|曲|羽|頭|台|軒|隻|足|話|ページ|章|巻|行|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)", raw_topic):
            return None
        topic = canonical_event_topic(raw_topic)
        if topic is None or invalid_transport_drop_wo_topic(topic, positive_action):
            return None
        event = time_word + clock_only_place(drop_wo) + topic + "を" + event_adjunct_from_match(drop_wo, skip_clock_place=True) + negative_action
        return topic, event
    return None


SURU_NEGATIVE_TO_POSITIVE = {"しなかった": "した", "しませんでした": "しました", "していない": "した", "してない": "した"}


def parse_negative_suru_write(normalized):
    # object te-negative hijack guard: `ゴミ出してない` segments as suru topic `ゴミ出`+してない,
    # but when the drop-wo frame matches the input with a te-negative action (`出してない`) the
    # suru parse is a stem-concatenation artifact — the input is the object negative `ゴミを出してない`.
    # deferring here lets the positive drop-wo frame canonicalize it (the negative pipeline runs first)
    drop_probe = EVENT_DROP_WO_WRITE_RE.fullmatch(normalized)
    if drop_probe and re.search(r"(?:てない|ていない)$", drop_probe.group("action")):
        return None
    for negative_action, positive_action in sorted(SURU_NEGATIVE_TO_POSITIVE.items(), key=lambda item: len(item[0]), reverse=True):
        surrogate = negative_surrogate(normalized, negative_action, positive_action)
        if not surrogate:
            continue
        suru = EVENT_SURU_WRITE_RE.fullmatch(surrogate)
        if not suru:
            continue
        time_word = negative_write_time(suru)
        quantity = suru.groupdict().get("quantity") or ""
        # strict duration only: length/counter/count negative suru scope is undefined —
        # honest fallback rather than a quantity memory no query can scope correctly
        if quantity and (not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity) or malformed_quantity_numeral(quantity)):
            return None
        # invalid/vague time rejects, but timeless is fine — object-negative writes accept
        # timeless (`宿題をやってない`) and suru negatives are the same negative-completion shape
        if time_word is None and suru.group("time"):
            return None
        time_word = time_word or ""
        # fullmatch not match: `昼寝`/`朝食` start with a daypart character but are legitimate
        # topics — the prefix match silently rejected every suru-negative for them; genuine
        # time-fusion corruption is caught by the exact-time and daypart-compound guards
        if re.fullmatch(EVENT_TIME_PATTERN + r"(?:過ぎ|すぎ|ごろ|頃)?", suru.group("topic")):
            return None
        topic = suru.group("topic")
        # additive-も fusion (`洗濯もしてない`): the positive suru path strips the particle from
        # the topic, and the negative must match or the index key is unreachable by plain
        # queries. trailing-only strip — topic-internal/initial も is meaningful
        if topic.endswith("も") and len(topic) > 2:
            topic = topic[:-1]
        if topic in ("何も", "どこも", "誰も"):
            return None
        if "と" in topic or "や" in topic or invalid_ni_initial_topic(topic) or re.fullmatch(r"(?:(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?|(?:午前中|午前|午後|昼休み|朝|昼|夜|夕方|晩|深夜|夜中|正午|未明|真夜中|夜更け|早朝|明け方)(?:過ぎ|すぎ|ごろ|頃)?)", topic):
            return None
        event = time_word + event_adjunct_from_match(suru) + quantity + topic + negative_action
        return topic, event
    return None


NEGATIVE_UNSUPPORTED_MODIFIER_RE = re.compile(
    r"たくさん|いっぱい|少し|かなり|とても|すごく|めちゃくちゃ|めっちゃ|めちゃ"
    r"|全然|ぜんぜん|特に|あまり|全く|ほとんど|全部|半分|一部|一度も|二度と|少しも|すこしも"
    r"|もう一度|とりあえず|一応|ちょっと|ちゃんと|やっと|ようやく|無事に"
    r"|よく|たまに|時々|いつも|たいてい"
    # manner adverbs scope-limit the negative (`楽しく泳がなかった` ≠ `泳がなかった`) — same
    # rejection design as degree modifiers, and unlisted ones corrupt via drop-wo steal
    # (`強くを泳がなかった` nonsense) instead of falling honestly
    r"|早く|はやく|速く|遅く|軽く|激しく|強く|弱く|長く|短く|深く|浅く|高く|優しく|厳しく|楽しく|嬉しく|悲しく|寂しく|苦しく|悔しく|怖く|忙しく|寒く|暑く|暖かく|温かく|涼しく|一瞬"
    r"|のんびり|じっくり|ばたばた|ぐったり|きっちり|きっぱり"
    r"|(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間半|時間|分間|分半|分)"
)


PRESENT_NEGATIVE_OCCURRENCE_COMPLETION = {
    "来ない": "来てない", "来ません": "来ていない",
    "届かない": "届いてない", "届きません": "届いていない",
    "終わらない": "終わってない", "終わりません": "終わっていない",
    "始まらない": "始まってない", "始まりません": "始まっていない",
    "できない": "できてない", "できません": "できていない",
    "止まらない": "止まってない", "止まりません": "止まっていない",
    "止まない": "止んでない", "止みません": "止んでいない",
    "下がらない": "下がってない", "下がりません": "下がっていない",
}
PRESENT_NEGATIVE_OCCURRENCE_ACTIONS = "(?:" + "|".join(sorted(PRESENT_NEGATIVE_OCCURRENCE_COMPLETION, key=len, reverse=True)) + ")"


def parse_present_negative_occurrence_completion_write(normalized):
    # `まだ返事来ない` is the simple-present form of a current non-arrival state. leading まだ
    # makes the episodic "not yet" reading explicit; without it the same string can be habitual
    # or future refusal, so the write side stays closed. only が/no particle can canonicalize:
    # an explicit に is a goal/dative complement, not the occurrence subject
    arrival = re.fullmatch(
        r"まだ(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<particle>が|に)?(?P<action>" + PRESENT_NEGATIVE_OCCURRENCE_ACTIONS + r")(?:よね|よ|ね|の)?。?",
        normalized,
    )
    if not arrival or arrival.group("particle") == "に":
        return None
    topic = canonical_event_topic(arrival.group("topic"))
    if topic is None or re.match(EVENT_TIME_PATTERN, topic) or re.search(r"から|まで|より|と|の|で", topic) or topic.endswith("も"):
        return None
    if arrival.group("action") in ("できない", "できません") and not topic.endswith("手続き"):
        # `まだ料理できない` is ability ("cannot yet"), not an uncompleted episode. only
        # procedure nouns make the incomplete-instance reading strong enough to canonicalize
        return None
    return topic, topic + "が" + PRESENT_NEGATIVE_OCCURRENCE_COMPLETION[arrival.group("action")]


def parse_negative_event_write(content, raw_content=None):
    # modifiers change negative scope (`少し疲れなかった` != `疲れなかった`) but the
    # positive-oriented lead-adverb normalizer can drop them before parsing; reject on the raw input
    raw_content = content if raw_content is None else raw_content
    normalized = normalize_event_text(content)
    modifier_probe = re.sub(EVENT_CAUSAL_TE_SURFACE, "", raw_content)
    if NEGATIVE_UNSUPPORTED_MODIFIER_RE.search(modifier_probe):
        quantity_negative = parse_negative_movement_write(normalized) or parse_negative_intransitive_write(normalized) or parse_negative_object_event_write(normalized) or parse_negative_suru_write(normalized)
        if quantity_negative:
            quantity_parts = movement_event_action_parts(quantity_negative[0], quantity_negative[1]) or intransitive_event_action_parts(quantity_negative[0], quantity_negative[1]) or object_event_action_parts(quantity_negative[0], quantity_negative[1]) or suru_event_action_parts(quantity_negative[0], quantity_negative[1])
            negative_quantity = split_event_action_quantity(quantity_parts[0] if quantity_parts else "")[0] or split_event_action_quantity(quantity_parts[1] if quantity_parts else "")[0]
            if negative_quantity and wellformed_full_quantity(negative_quantity, TIME_DURATION_QUANTITY_FULL_RE):
                return quantity_negative
        return None
    present_arrival = parse_present_negative_occurrence_completion_write(normalized)
    if present_arrival:
        return present_arrival
    if not re.search(r"(?:なかった|ませんでした|していない|してない)(?:よね|よ|ね|の)?。?$", normalized):
        return None
    # restriction/exemplifying scope before an object marker changes negative meaning;
    # do not canonicalize it away as a bare object
    if re.search(r"(?:だけは|だけ|のみ|こそ|すら|さえ|しか)(?=を|は)", raw_content):
        return None
    return (
        parse_negative_object_event_write(normalized)
        or parse_negative_movement_write(normalized)
        or parse_negative_intransitive_write(normalized)
        or parse_negative_occurrence_write(normalized)
        or parse_negative_drop_wo_write(normalized)
        or parse_negative_suru_write(normalized)
    )


VOLITIONAL_GODAN_ENDINGS = (
    ("こう", "く"), ("ごう", "ぐ"), ("そう", "す"), ("とう", "つ"),
    ("のう", "ぬ"), ("ぼう", "ぶ"), ("もう", "む"), ("ろう", "る"), ("おう", "う"),
)


def volitional_dictionary_form(text):
    for source, target in (("しよう", "する"), ("来よう", "来る"), ("こよう", "来る")):
        if text.endswith(source):
            return text[:-len(source)] + target
    for source, target in VOLITIONAL_GODAN_ENDINGS:
        if text.endswith(source):
            return text[:-len(source)] + target
    if text.endswith("よう"):
        return text[:-2] + "る"
    return None


def volitional_plan_write_text(normalized):
    punctuation = "。" if normalized.endswith("。") else ""
    core = normalized[:-1] if punctuation else normalized
    for suffix in ("としています", "としている"):
        if core.endswith(suffix):
            return normalized, "aspect"
    for suffix in ("と思いました", "と思った"):
        if core.endswith(suffix):
            return normalized, "past_thought"
    thought = False
    for suffix in ("と思っています", "と思っている", "と思います", "と思う"):
        if core.endswith(suffix):
            core = core[:-len(suffix)]
            thought = True
            break
    converted = volitional_dictionary_form(core)
    if converted:
        return converted + punctuation, "volitional_thought" if thought else "volitional"
    return normalized, "thought" if thought else ""


def future_plan_write_text(normalized):
    text = normalized
    if text.endswith("です"):
        text = text[:-2]
    elif text.endswith("だ"):
        text = text[:-1]
    if text.endswith("予定"):
        return text[:-2]
    for suffix in ("ことにしました", "ことにした", "つもり"):
        if text.endswith(suffix):
            return text[:-len(suffix)]
    return text



def resolve_bare_weekend(content):
    # 何/なに lead: what-queries (`週末何した？`) are the same time-topic use — without them
    # the resolution never fired for the most natural weekend query shape
    match = re.match(r"^週末(?=[にはの何な])", content.strip())
    if not match:
        return content
    past = bool(re.search(r"(?:た|ました|だった|なかった|ませんでした)(?:の|ん)?(?:です|だ)?[。？?]?$", content))
    today = current_date()
    if past:
        compound = "今週末" if today.weekday() in (5, 6) else "先週末"
    else:
        compound = "今週末"
    return compound + content.strip()[len("週末"):]

def resolve_bare_weekday(content):
    # sentence-initial bare weekday without a particle (`土曜実家に帰る`/`土曜映画を見た`):
    # every frame already resolves weekday+に tense-directed, but bare-adjacent forms either
    # fell honest-None (future frames) or fused the weekday into the topic (`土曜実家` — a
    # write-ack corruption no query can reach). inserting に at the normalization layer
    # converges all frames onto the proven path. particle followers (に/は/が/を/も/の) are
    # already-handled shapes and stay untouched; interrogatives are safe because the query
    # frames accept weekday+に identically (`土曜何した？` == `土曜に何した？` verified)
    if re.match(r"^[月火水木金土日]曜(?:日)?[にへはがをも、。の？?]", content.strip()):
        return content
    match = re.match(r"^([月火水木金土日]曜(?:日)?)(?=\S)", content.strip())
    if not match:
        return content
    return match.group(1) + "に" + content.strip()[len(match.group(1)):]


def canonicalize_surface_time(normalized, time_word, future):
    canonical = canonical_time_word(time_word, future=future)
    if canonical == time_word:
        return normalized
    rest = normalized[len(time_word):]
    rest = re.sub(r"^は", "", rest)
    return canonical + rest


# arrangement verbs in past form -> dictionary form, for the arranged-future write frame
# (`来週有給を取った`). bounded: unknown verbs degrade to honest fallback, never guessed morphology
ARRANGED_FUTURE_VERBS = {
    "取った": "取る", "取りました": "取る",
    "決めた": "決める", "決めました": "決める",
    "入れた": "入れる", "入れました": "入れる",
    "買った": "買う", "買いました": "買う",
    "頼んだ": "頼む", "頼みました": "頼む",
    "予約した": "予約する", "予約しました": "予約する",
    "手配した": "手配する", "手配しました": "手配する",
}


class _RefusedPlaceMatch:
    # object-internal particle re-fusion shim: a hiragana "place" adjunct (おに/おで) is a noun
    # fragment, never a location — the trailing segment re-fuses into the topic and the real
    # place chain (if any) survives. overrides only topic/place/time lookups on the wrapped match
    __slots__ = ("_m", "_topic", "_kept_place", "_time")

    def __init__(self, m, topic, kept_place=None, time_word=...):
        self._m, self._topic, self._kept_place, self._time = m, topic, kept_place, time_word

    def group(self, name, *args):
        if name == "topic":
            return self._topic
        if name == "place":
            return self._kept_place
        if name == "time" and self._time is not ...:
            return self._time
        return self._m.group(name, *args)

    def groupdict(self):
        d = self._m.groupdict()
        d["place"] = self._kept_place
        d["topic"] = self._topic
        if self._time is not ...:
            d["time"] = self._time
        return d


def _refuse_trailing_hiragana_place(match):
    if not match or not match.groupdict().get("place") or match.groupdict().get("subject"):
        return match
    # clock expressions (`9時すぎに`/`9時半ごろに`) end in hiragana suffixes the peel was
    # built to fragment — peeling them fuses the suffix into the topic (`すぎに映画`,
    # a corruption-class garbage key). a full clock match is never an object fragment
    if EVENT_CLOCK_TIME_RE.fullmatch(match.group("place")):
        return match
    # temporal-nominal adjuncts (`風呂上がりに`/`仕事終わりに`/`学校の帰りに`): the trailing
    # hiragana segment IS part of the time noun, not a fragmented object noun — peeling it
    # tears the word apart (`がりにビール` garbage topic, corruption class). the unpeeled
    # surface stays truthful (`ビールを風呂上がりに飲んだ` preserves the adjunct verbatim)
    if re.search(r"(?:上がりに|終わりに|帰りに|あがりに|おわりに|かえりに|前に|後に)$", match.group("place")):
        return match
    trailing = re.search(r"((?:(?![でにへ])[ぁ-んー]){1,6}(?:で|に|へ))$", match.group("place"))
    if not trailing:
        return match
    seg = trailing.group(1)
    # long-vowel-only segments are katakana tails, never fragmented objects: `スーパーで…`
    # would otherwise peel `ーで` into the topic (`ーで牛乳` garbage, canonical
    # `ーで牛乳をスーパ買った` nonsense — user-visible corruption). genuine fragments
    # (`おに`/`ぎり`) always contain a true hiragana
    if not re.search(r"[ぁ-ん]", seg[:-1]):
        return match
    # honorifics are hiragana suffixes of the person name itself (`田中さんに`/`花子ちゃんに`) —
    # peeling them inverts the whole event into nonsense (`さんにメールを田中送った`). the
    # おにぎり-type fragments this peel exists for are never honorific-shaped
    if re.fullmatch(r"(?:さん|くん|君|ちゃん|様|さま|先生|氏)(?:で|に|へ)", seg):
        return match
    # collective-manner adjuncts in pure hiragana (`みんなで`/`ひとりで`/`ふたりで`): these are
    # genuine group-participation adjuncts, not fragmented object nouns — peeling them fused
    # `みんなで` into the topic (`みんなで映画` junk key, write-ack lying: `映画の経験は？`
    # denies the memory). the おでん-fragments this peel exists for are never collective words
    if re.fullmatch(r"(?:みんな|ひとり|ふたり|みな)(?:で)", seg):
        return match
    kept = match.group("place")[:-len(seg)] or None
    return _RefusedPlaceMatch(match, seg + match.group("topic"), kept)


# daypart-initial lexicalized compounds (`朝会`/`朝礼`/`朝食`/`夜食`): the bare-daypart time
# strip cannot tell the compound reading from the prefix reading (`朝ジョギング`), so
# `朝会で進捗報告した` canonicalizes to the nonsense `今日会で進捗報告した` — the echo itself
# corrupts the event (user-visible lying). distinguishing prefix from compound needs lexical
# knowledge the regex frames do not have; until then, reject parses that dropped the compound
# — honest-None beats a corrupted memory. coverage cost documented in research-log #708
EVENT_DAYPART_COMPOUNDS_RE = re.compile(r"^(?:朝会|朝礼|朝食|朝刊|朝市|朝夕|朝風呂|昼食|夜食|夜会|夜勤|朝勤)")
EVENT_MONEY_LEAD_RE = re.compile(r"^((?:[0-9]+(?:万|千)?|[一二三四五六七八九十百千万]+)円)(.+)$")
EVENT_MONEY_AMOUNT_RE = re.compile(r"^(?:[0-9]+(?:万|千)?|[一二三四五六七八九十百千万]+)円$")
EVENT_ATTRIBUTIVE_QUANTITY_TOPIC_RE = re.compile(r"^(?P<quantity>" + EVENT_NUMERIC_QUANTITY_CORE + r"|" + EVENT_ATTRIBUTIVE_MEASURE_CORE + r")の(?P<head>.+)$")


def attributive_quantity_index_topic(topic):
    match = EVENT_ATTRIBUTIVE_QUANTITY_TOPIC_RE.fullmatch(topic)
    return match.group("head") if match else topic


def spend_purpose_index_topic(topic, action, place=""):
    if not EVENT_MONEY_AMOUNT_RE.fullmatch(topic):
        return None
    # money is the syntactic object of `500円をコーヒーに使った`, but the purpose/place
    # is the retrieval identity (`コーヒーにいくら使った？`). surface keeps the amount
    purpose = None
    action_purpose = re.search(r"([^をはがにへでと？\s、。]{1,15})(?:に|で)(?=(?:使|払)(?:った|いました)$)", action)
    if action_purpose:
        purpose = action_purpose.group(1)
    elif action in ("使った", "使いました", "払った", "払いました"):
        place_purpose = re.search(r"([^をはがにへでと？\s、。]{1,15})(?:に|で)$", place or "")
        if place_purpose:
            purpose = place_purpose.group(1)
    if not purpose or re.fullmatch(EVENT_TIME_PATTERN, purpose) or EVENT_MONEY_AMOUNT_RE.fullmatch(purpose):
        return None
    return canonical_event_topic(purpose)


def split_event_money_topic(topic):
    match = EVENT_MONEY_LEAD_RE.match(topic)
    if not match or len(match.group(2)) < 2:
        return None
    return match.group(1), match.group(2)


def infer_future_bare_day_time(day_text):
    day_number = parse_count_text(day_text)
    if day_number is None or not 1 <= day_number <= 31:
        return None
    today = current_date()
    year, month = today.year, today.month
    if day_number < today.day:
        month += 1
        if month > 12:
            month = 1
            year += 1
    try:
        date(year, month, day_number)
    except ValueError:
        return None
    return str(month) + "月" + str(day_number) + "日"


def parse_event_write(content):
    # te/de-comma chain punctuation (`映画を見て、本を読んだ`): the comma after a te-form is
    # pure punctuation — the chain semantics are identical with or without it, but the comma
    # broke every frame charset and the whole surface fell to honest-None. strip it at the
    # entry so the chain machinery applies; echo loses the comma (punctuation-only nuance,
    # same contract as the lead-adverb strips)
    content = re.sub(r"([てで])、", r"\1", content)
    # te-continuity corruption guard: frames with lazy topic charsets exclude を/は/が but not
    # て/で, so verb chains (`本読んでて寝落ちした`) can capture a fragment topic (`て寝落ち`) —
    # a non-word the memory indexes under, unreachable by any natural query (lying-class).
    # a topic starting with hiragana て/で followed by kanji is never a real noun — genuine
    # hiragana topics (てがみ) are all-hiragana
    # time-adjacent approximator misuse (`昨日ぐらい泳いだ`): ぐらい/くらい/ほど/ばかり
    # legitimate uses attach to a QUANTITY (`2時間ぐらい`) and the quantity frame strips
    # them; directly after a time word they are not quantity modifiers at all, and the
    # object frame fabricates the approximator into a fake object (`昨日ぐらいを泳いだ` —
    # catastrophic inversion, write-ack lying). unnatural input, but the corruption is
    # systematic — uniform honest-None
    if re.match(r"^(?:" + EVENT_TIME_PATTERN + r")(?:ぐらい|くらい|ほど|ばかり)", content.strip()):
        return None
    # count+しか negative frequency (`昨日3回しか泳がなかった`): しか is the minimizer
    # polarity item and the count frame has no negative support (`3回泳がなかった` is
    # honest-None by design) — but the しか variant bypasses the frames and fabricates a
    # fake topic (`3回しか泳`) unreachable by any natural query while acking (write-ack
    # lying). uniform honest-None aligns with the count-negative design
    if re.search(r"(?:[0-9０-９]+|[一二三四五六七八九十]+)(?:回|度|時間|分|日|個|本|枚|杯|冊)しか[^をは、。]{1,12}(?:なかった|ませんでした)(?:の)?。?$", content.strip()):
        return None
    # epistemic uncertainty markers (`映画見た気がする`): the speaker is unsure the event
    # happened — storing it as an event memory asserts as fact what was offered as a guess
    # (truthfulness violation), and the parse corrupts the index key anyway (`映画見た気`).
    # かも/はず/っぽい already fall through to honest-None; align 気がする with them
    if re.search(r"(?:気がする|きがする)(?:んだけど|んだ|の)?。?$", content.strip()):
        return None
    # sentence-final そうだ after a verb is unambiguously hearsay (`映画を見たそうだ` = "I
    # heard they saw it") — the event is not the speaker's, and storing it as a speaker
    # event memory violates truthfulness the same way the #1181 quotative guard family
    # does. intransitive forms already fall through honest-None; the object frame accepts
    # them verbatim — align. 様態そうだ (`見そうだ`) never carries た/る before it, and the
    # sentence-initial recall opener is stripped upstream before this runs
    if re.search(r"(?:た|だ|る|ない)そう(?:だ|です)[。]?$", content.strip()):
        return None
    # negative-expectation はずがなかった: the はず/かも honest-None design (inference, not
    # event) already covers positive forms, but the negative-expectation variant reaches the
    # object frame — object inputs (`映画を見るはずがなかった`) violate the inference design
    # and intransitive inputs (`泳ぐはずがなかった`) mangle catastrophically (`泳ぐをずが
    # なかった` — stem-split nonsense). uniform honest-None aligns both with the design
    if re.search(r"はずがな", content.strip()):
        return None
    # substitution-clause inversion (`泳ぐかわりに映画を見た`): V-るかわりに + object clause
    # mangles catastrophically — the reorder splits inside both verbs into utter nonsense
    # (`ぐかわりに映画を泳見た` — no meaningful fragment survives). object-first substitution
    # (`映画を見るかわりに泳いだ`) parses correctly because its を precedes the connective;
    # the corruption shape is decisive: る-form directly before the connective, を after it
    if re.search(r"[るぐむぶうつくすぬ](?:かわりに|代わりに)[^を。]*を", content.strip()):
        return None
    # clause-connective inversion family (`泳いだ上に映画を見た`/`泳いだせいで…`/`泳ぐべく…`):
    # two-clause surfaces with an unsupported connective and an object second clause mangle
    # catastrophically — the reorder splits inside both verbs (`いだせいで映画を泳見た`) or
    # scrambles the clause order into broken japanese (`映画を泳いだ上に見た`). connectives
    # with split support (から/のに/時に/たら) are owned upstream and never reach here; the
    # rest share one decisive shape: past/dictionary-form clause end + connective + を later
    if re.search(r"(?:た|だ)(?:上に|うえで|上で|末に|結果|せいで|おかげで)[^を。]*を", content.strip()):
        return None
    if re.search(r"[るぐむぶうつくすぬ](?:べく|なり|上で|上に|うえで|うえに|末に)[^を。]*を", content.strip()) or re.search(r"んばかりに[^を。]*を", content.strip()):
        return None
    # malformed kanji numerals must reject before object/quantity splitting hides the invalid sequence
    if any(not wellformed_count_text(match.group(1)) for match in EVENT_QUANTITY_NUMERAL_RE.finditer(content)):
        return None
    # relative-clause subject inversion (`母が作ったパンを食べた`/`友達に借りた本を読んだ`):
    # the explicit-subject reorder treats the relative-clause が/に as a MAIN-clause subject
    # (`作ったパンを母が食べた` = "mother ate") — complete meaning inversion, the worst
    # write-ack lying class. structurally the が-segment embeds a past verb before noun+を;
    # main-clause subjects (`母がパンを食べた`) have no past verb inside the segment. 私が
    # already drops safely — only third-person inversions corrupt
    if re.search(r"(?<![私僕俺])が[^をはが、。]{1,10}(?:かった|しかった|た|だ)[^をはが、。]{1,10}を", content.strip()) or re.search(r"[にで][^をはがにで、。]{1,10}(?:かった|しかった|た|だ)[^をはが、。]{1,10}を", content.strip()):
        return None
    # place+quantity+companion ordering steal (`計測館で2時間母とパンを食べた`): the object
    # frame adjunct slots segment companion only before the quantity, so this one ordering
    # fuses junk keys (`母とパン`) and misplaces every adjunct — the other six orderings of
    # the same adjuncts canonicalize correctly, and japanese adjunct order is free enough
    # that honest fallback beats marginal coverage of a single permutation
    if re.search(r"[^をはがにへ、。]{1,10}で(?:" + EVENT_QUANTITY_CORE + r")" + EVENT_COMPANION_CORE + r"と[^をはがにへ、。]{1,15}を", content.strip()):
        return None
    # punctuation-less connective chain (`泳いだでも映画を見た`/`泳いだそして映画を見た`):
    # the object frame fuses across the clause boundary into catastrophic mangles
    # (`いだでも映画` key + broken `泳見た` surface) or adjunct-swallowing reorder
    # (`映画を泳いだそれから見た`) — medial chaining is supported only for んだけど/なんだけど
    # (#995 split design) and sentence-initial connectives; guard everything else honest-None
    chain_probe = content.strip()
    if re.search(r"(?:た|だ)(?:それから|そして|でも|しかし)", chain_probe) or (re.search(r"(?:た|だ)けど", chain_probe) and "んだけど" not in chain_probe and "なんだけど" not in chain_probe):
        return None
    # intransitive-first temporal/tari inversion (`走った後泳いだ`/`泳いだり映画を見た`):
    # the clause-final marker fuses into nonsense surfaces (`走った後を泳いだ`) or junk
    # compound keys (`泳いだり映画`) — multi-clause temporal ordering is unsupported
    # design. object-led chains (`映画を見た後泳いだ`) keep their truthful verbatim parse
    # because the を-clause leads; guard only fires when no object clause precedes the marker
    stripped_for_ato = content.strip()
    if re.search(r"(?:た|だ)(?:後|あと|のち)", stripped_for_ato):
        ato_pos = re.search(r"(?:た|だ)(?:後|あと|のち)", stripped_for_ato).start()
        if "を" not in stripped_for_ato[:ato_pos]:
            return None
    # the tari inversion fusion only arises inside object-clause parsing — mimetic
    # adverbs ending in ったり (`まったり泳いだ`, pinned #1205 lead-strip coverage) never
    # carry を, so the を requirement keeps them out of the guard entirely
    if "を" in stripped_for_ato and re.search(r"(?:たり|だり)", stripped_for_ato) and not re.search(r"した|しました", stripped_for_ato) and re.search(r"(?:た|だ)(?:よね|よ|ね)?。?$", stripped_for_ato):
        return None
    # activity+ついで fusion (`買い物ついでに寄った`/`散歩ついでにパンを買った`): the errand
    # noun fuses into junk compound keys (`買い物ついで`) or worse — the object frame drops
    # ついでに and fuses the activity into the verb surface (`パンを散歩買った` nonsense).
    # no frame represents purpose/errand adjuncts — honest-None. bare ついでに (no leading
    # noun) drops cleanly already; time words lead the input so the probe strips them first
    tsuide_probe = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")[、は]?", "", content.strip())
    if re.match(r"[ぁ-ん一-龯ァ-ヶ]{2,10}(?:の)?ついでに", tsuide_probe):
        return None
    # duration+count double quantity (`2時間3回泳いだ`): no frame can host both quantities —
    # intransitive corrupts into a fake count topic key with nonsense を-insertion
    # (`3回を2時間泳いだ`), suru fuses count+stem into junk keys (`3回勉強`), and the object
    # surface reorder loses count-correction machinery. count-first order already rejects
    # honestly — uniform honest-None beats inconsistent marginal coverage
    if re.search(r"(?:[0-9０-９]+|[一二三四五六七八九十]{1,3})(?:時間半|時間|分間|分)(?:[0-9０-９]+|[一二三四五六七八九十]{1,3})(?:回|度)", content.strip()):
        return None
    # counterfactual/past-plan forms (`泳ぐべきだった`/`泳ぐ予定だった`/`映画を見るべきだった`):
    # these assert the event did NOT happen as stated (regret/unrealized plan) — storing them
    # as event occurrences is a truthfulness violation, and the intransitive parse also keys
    # non-word fragments (`泳ぐべき`/`泳ぐ予定`/`走るはず`) no natural query can reach
    if re.search(r"(?:べき|はず|よてい|予定|つもり)だった(?:の)?。?$", content.strip()):
        return None
    # concessive/cause adjunct fusion cluster — write-ack lying shapes with no truthful parse:
    # (a) `にもかかわらず` mangled into `かかわらずを雨に泳いだ` nonsense, (b) bare `のため`
    # object insertion `雨のためを泳いだ`. positive adjunct surfaces stay verbatim-truthful.
    # the negative cause adjunct stem fusion (`疲れて泳` junk key) is root-fixed in the
    # existence-negative guard below — adjunct charset extended と/で → と/で/て/に
    if re.search(r"にも(?:かか|関)わらず", content.strip()):
        return None
    if re.search(r"のため(?!に|の|は)(?=[ぁ-ん一-龯ァ-ヶ]{0,12}(?:た|だ|なかった|ませんでした))", content.strip()):
        return None
    # list-etc insertion (`パンなど食べた` → `パンなどを食べた` / `パン等を食べた`): the
    # etc-particle is list machinery the object frame cannot represent — nonsense insertion
    # behind an ack is write-ack lying. noun+など/等 as object topics reject honestly
    if re.search(r"(?:など|等)(?:を?)[ぁ-ん一-龯ァ-ヶ]{1,8}(?:た|だ)(?:よね|よ|ね)?。?$", content.strip()) and not re.search(r"など(?:の|に|へ)", content.strip()):
        return None
    # until-clause fusion (`泳ぐまでパンを食べた` → `ぐまでパン`/`泳食べた` total nonsense):
    # verb-dict+まで before an object clause has no truthful parse — movement まで
    # (`計測館まで泳いだ`) is noun+まで+intransitive so this shape never matches it
    if re.search(r"[ぁ-ん一-龯](?:う|く|ぐ|す|つ|ぬ|ぶ|む|る)まで[^。]{1,15}を", content.strip()):
        return None
    # tsutsu simultaneity steal (`泳ぎつつ走った` → `泳ぎつつを走った` nonsense insertion)
    if re.search(r"[ぁ-ん]つつ[ぁ-ん一-龯ァ-ヶ]{1,8}(?:た|だ)(?:よね|よ|ね)?。?$", content.strip()):
        return None
    # comparative fusion (`泳ぐより走った` → `泳ぐよりを走った` nonsense insertion): no japanese
    # noun embeds dictionary-form+より before a past verb — honest-None beats corruption
    if re.search(r"[ぁ-ん一-龯]より[ぁ-ん一-龯ァ-ヶ]{1,8}(?:た|だ)(?:よね|よ|ね)?。?$", content.strip()):
        return None
    # count-quantity negative fusion (`一度泳がなかった`/`1度も`): the count+negative frame
    # path fuses quantity+stem into the junk key `一度泳` behind an ack — write-ack lying.
    # 回-count negatives already reject honestly; 一度 is the leak. negative scope design
    # (NEGATIVE_UNSUPPORTED_MODIFIER_RE) rejects rather than stripping
    if re.search(r"(?:一|1)度も?[ぁ-ん一-龯ァ-ヶ]{0,12}(?:なかった|ませんでした)", content.strip()):
        return None
    # positive count-度 fusion (`3度泳いだ` → `3度を泳いだ` nonsense object insertion /
    # `2度映画` junk key — write-ack lying): 度 is unregistered as a count counter
    # (temperature ambiguity) while 回 is supported. honest-None beats corruption;
    # だった/でした are copula (weather `30度だった` legitimate) and 度目 ordinals
    # end in 目 so neither matches this shape
    if re.search(r"(?:[0-9０-９]+|[一二三四五六七八九十]+)度(?:だけ|も)?(?!だった|でした|目)[ぁ-ん一-龯ァ-ヶ]{1,10}[ただ](?:よね|よ|ね|の)?。?$", content.strip()):
        return None
    # non-.5 decimal quantities digit-split into garbage keys/surfaces (`2.3時間` → key `2.`)
    if re.search(r"[0-9０-９]\.(?!5時間)[0-9]+(?:時間|分|キロ|メートル|キロメートル|センチメートル|ミリメートル|リットル|ミリリットル|グラム|キログラム|km|cm|mm|kg|ml|cc|L|m)(?:の)?", content.strip()):
        return None
    # counterfactual regret (`映画を見ればよかった`/`泳げばよかった`): the conditional-past
    # asserts the event did NOT happen — "I should have" is the same truthfulness violation
    # as the べきだった/はずだった class above
    if re.search(r"[ぁ-ん一-龯]ばよかった(?:の)?。?$", content.strip()):
        return None
    # unrealized forms (`泳ぎそうになった`/`泳ぐところだった`): the event never occurred —
    # "almost"/"about to" is the same truthfulness violation as the counterfactuals above,
    # and the intransitive parse keys non-word fragments (`泳ぎそう`/`泳ぐところ`) besides
    if re.search(r"(?:そうになった|そうになりました|ところだった|ところでした)(?:の)?。?$", content.strip()):
        return None
    # clause-nominalized objects (`泳ぐところを見た`): the object is a verb clause nominalized
    # with ところ — the parse keys non-word fragments (`泳ぐところ`/`泳ぐ`/`ころ`) no natural
    # query can reach, and the observation-of-a-clause semantics is beyond the event schema.
    # a hiragana char before ところ is a verb ending; kanji place names pass untouched
    if re.search(r"[ぁ-ん]ところを", content.strip()):
        return None
    # clock-until object fusion (`昨日3時まで映画を見た` → junk key `まで映画`): the object
    # frame has no clock-まで group and fuses the complement into the topic behind a false
    # ack. intransitive/copula complements (`3時まで起きてた`/`3時から5時まで会議だった`) DO
    # parse correctly (game840/960 pins) — the corruption is object-only, so the guard
    # requires a following を-object. deadline までに is a different construction
    if re.search(r"(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半)?まで(?!に)[^を]{1,12}を", content.strip()):
        return None
    # temporal subordinate inversion (`映画を見る前にパンを食べた`/`映画を見ているうちに寝た`):
    # the object frame keys the subordinate clause's object (映画) while the asserted main
    # clause event (パンを食べた/寝た) is left unindexed — write-ack lying, worst for 前に
    # where the subordinate event explicitly has not happened yet. strip the を-subordinate
    # clause so the main clause parses as the event. subordinate-event coverage(`間に`はupstream split管轄で両event記録済み)and dangling
    # adjuncts (`母に手紙を書く前に映画を見た` → `母に`残留) are documented boundaries
    # disjunctive suru compounds (`泳ぐか走るかした`): the memory cannot know which alternative
    # occurred — storing the disjunction as an event asserts what was never asserted, and the
    # suru frame keys the non-word clause `泳ぐか走るか` besides (write-ack lying). single-か
    # suru nouns (参加した) carry only one か and never match
    if re.search(r"か.{1,10}か(?:する|した|します)(?:の)?。?$", content.strip()):
        return None
    # activity-noun compound rewrites (`泳ぎ忘れた`/`泳ぎ直した`/`走り抜いた`/`泳ぎ切った`):
    # the ren'yō frame inserts を (`泳ぎを忘れた`) — but 泳ぎ is the activity noun, never a
    # true object: forgetting-to-swim is not swimming (truthfulness violation) and `を直し
    # た`/"fixed" / `を抜いた`/"extracted" are meaning-changed surfaces (lying class). object
    # compounds (`鍵忘れた`/`映画見忘れた`/`布団干し直した`) keep the compound verb whole on a
    # true object and are correct coverage (game597/838/929/930/841 pins) — the guard anchor
    # restricts the rejection to inputs opening directly with the activity stem
    activity_compound_guard = re.match(r"^(?:" + EVENT_TIME_PATTERN + r")?[、は]?(?P<act_stem>泳ぎ|走り|歩き|遊び|働き|書き|読み|飲み|歌い|踊り|話し|聞き)(?P<act_tail>忘れた|忘れました|直した|直しました|抜いた|抜きました|切った|切りました|きった|きりました)(?:よね|よ|ね|の)?。?$", content.strip())
    # 直し exemption: the pin predates the intransitive registration — redoing implies doing,
    # so the stem-keyed echo is truthful (same as やり直し/見直し precedent). 忘れ/抜き/切り
    # stay rejected: forgetting is non-occurrence (polarity pin) and 抜き/切り are meaning-
    # changing splits. unregistered 直し stems keep the rejection
    if activity_compound_guard and (activity_compound_guard.group("act_stem") + activity_compound_guard.group("act_tail")) not in EVENT_INTRANSITIVE_ACTION_TOPICS:
        return None
    # mid-string sentence punctuation (`映画見た！楽しかった`): this is multi-sentence input —
    # accepting it here fuses the boundary into garbage topics (`映画見た！`) with the memory
    # unreachable by any natural query (write-ack lying). the multi path owns these
    if re.search(r"[！！?？][^。！!？?\s]", content.strip()) or re.search(r"![^\s]", content.strip()):
        return None
    # medial past-causal connectors (`疲れたから寝た`/`本を読んだので寝た`): multi-clause input —
    # the single-write frames silently drop the cause clause and ack the rest, denying the
    # cause from its own topic (write-ack lying). the multi path splits and owns these.
    # `[ただ]から`/`[ただ]ので` only follow past-tense endings — noun-source から and temporal
    # てから cannot collide. explanatory `行くんだから` (present+ん+copula) formally collides
    # with godan past (`読んだから`) but is an imperative/register form virtually absent from
    # self-log narration — coverage of the dominant reading wins
    if re.search(r"(?<=[ぁ-んァ-ヶ一-龥々][ただ])(?<!てた)(?:から|ので)(?=.)", content.strip()):
        return None
    # temporal-subordinate clauses (`映画を見た時にパンを食べた`/`見ている間に寝た`): both
    # clauses are true events but the single-write frames swallow the main clause into a
    # surface keyed only under the subordinate topic — the meal/sleep is unreachable from
    # its own topic (write-ack lying). the multi path owns these like the causal split
    if re.search(r"(?<=[ただ])(?:時|とき)に(?=.)", content.strip()) or re.search(r"[てで]いる間に(?=.)", content.strip()):
        return None
    # うちに/後で share the multi-path split ownership: both clauses are true events there,
    # so single-write frames must not swallow them — same routing as 時に/間に above. the
    # strip below owns only the residual forms the split cannot convert. purpose clauses
    # (`映画を見るために測時台に行った`) invert the same way — the trip is the asserted main
    # event but the purpose object steals the key — strip them with 前に; the purpose itself
    # is intention, not occurrence
    if re.search(r"[てで]いるうちに(?=.)", content.strip()) or re.search(r"(?<=[ただ])(?:後|あと)で(?=.)", content.strip()):
        return None
    content = re.sub(r"((?:" + EVENT_TIME_PATTERN + r")?)[ぁ-ん一-龯ァ-ヶ]{1,15}を[ぁ-ん一-龯ァ-ヶ]{0,10}?(?:前に|うちに|後で|あとで|ために)(?=[ぁ-ん一-龯ァ-ヶ])", r"\1", content)
    # concessive connectors (`疲れたのに泳いだ`/`疲れたが泳いだ`): both clauses are true
    # events (the concession is discourse structure, not negation), so the multi path splits
    # them like the causal/temporal cases. past-tense anchoring keeps the subject particle
    # が (`母が映画を見た`) untouched — it never follows た/だ. the listing し connector is
    # deliberately excluded: adverbs ending in た/だ (`まだしてない`/`またしても`) collide
    # with it indistinguishably by surface regex
    if re.search(r"(?<=[ぁ-んァ-ヶ一-龥々][ただ])(?<!てた)(?:のに|が)(?=.)", content.strip()):
        return None
    # past-sequential たら (`映画を見たら寝た` = after watching, slept — both events true).
    # the remainder must end in past tense: `明日映画を見たら連絡する` is a hypothetical
    # condition and splitting it would fabricate a past watching that never happened
    if re.search(r"(?<=[ぁ-んァ-ヶ一-龥々][ただ])(?<!てた)ら(?=.{1,30}(?:た|だ|ました)。?$)", content.strip()):
        return None
    # quantity-led intransitive chains (`昨日2時間泳いで寝た`): the quantity preprocessing
    # below relocates the leading quantity after the first te-form (`泳いで2時間寝た`) — the
    # surface then asserts a 2-hour SLEEP the user never stated (meaning-changing corruption),
    # and the count-led variant mangles into `3回を泳いで寝た` garbage under a fake `3回`
    # topic. the chain frame parses the verbatim shape correctly — claim these before any
    # quantity rewriting
    early_chain = parse_activity_intransitive_chain_write(content.strip())
    if early_chain:
        return early_chain
    # leading reason clause (`疲れてたから昼寝した`/`暇だったから映画見た`): without a strip the
    # clause fuses into garbage topics (`たから昼寝`) or inverts inside the canonical
    # (`映画を暇だったから見た`) — both write-ack lying. the reason is adjunct explanation;
    # dropping it keeps the core event truthful (same nuance-loss contract as degree adverbs).
    # the から must follow a copula/adjective/past ending so source-movement から
    # (`友達からもらった`/`駅から歩いた`) and extent から are untouched
    # acknowledgment prefix (`うんさっき買った`/`はい昨日見た`): the うん/はい answering a prior
    # question fuses into the topic (`うんさっき`) with a nonsense canonical (`うんさっきを買った`)
    # — write-ack lying. strip only when a time word directly follows: bare `うん買った` stays
    # ambiguous (the purchase confirmation itself) and honest-None. ううん is negative and never
    # stripped
    ack_strip = re.match(r"^(?:うん|ええ|はい|そう)(?=" + EVENT_TIME_PATTERN + r")", content.strip())
    if ack_strip:
        stripped_ack = content.strip()[len(ack_strip.group(0)):]
        ack_parsed = _parse_event_write_impl(stripped_ack) if "_parse_event_write_impl" in globals() else None
        if ack_parsed:
            return ack_parsed
    # bare acknowledgment as object (`うん買った` with no time anchor) fabricates topic うん —
    # nonsense canonical, write-ack lying. the acknowledgment is never a purchasable noun
    if re.match(r"^(?:うん|ええ|はい)(?=を?[か買見食読聞使])", content.strip()):
        return None
    # trailing connective noise (`明日歯医者なんだけどさ`/`歯医者3時だったけど`): trailing
    # けど/んだけど is pure discourse softening — the statement before it is complete. strip
    # and reparse; without this the whole write dead-ends and the plan/event is silently lost
    trailing_kedo = re.search(r"(?:なんだけど|なんですけど|んだけど|んですけど|んだけれど|だけど|けれども|けれど|けど)(?:さ|ね|なあ?|よ)?[。]?$", content.strip())
    if trailing_kedo:
        stripped_kedo = content.strip()[:trailing_kedo.start()]
        if stripped_kedo:
            kedo_parsed = parse_event_write(stripped_kedo)
            if kedo_parsed:
                return kedo_parsed
    causal_strip = re.match(
        r"^(?P<time>" + EVENT_TIME_PATTERN + r")?(?P<reason>[^をがはに、。]{1,25}?(?:だった|でした|かった|てた|た|し))から(?P<rest>[^をがはに、。]{1,20}(?:た|した|てる|ている|ました))$",
        content.strip(),
    )
    if causal_strip and not re.search(r"(?:駅|家|学校|会社|空港|店|町|東京|大阪|日本|ここ|そこ|あそこ)$", causal_strip.group("reason") or ""):
        stripped = (causal_strip.group("time") or "") + causal_strip.group("rest")
        causal_parsed = _parse_event_write_impl(stripped)
        if causal_parsed:
            return causal_parsed
    parsed = _parse_event_write_impl(content)
    if parsed and re.match(r"^[てで][一-龥々]", parsed[0]):
        return None
    # objectless duration+する (`3時間した`) has no retrievable activity topic; the duration
    # itself is not the thing done. correction parsing handles it as contextual input instead
    if parsed and DURATION_QUANTITY_FULL_RE.fullmatch(parsed[0]) and "を" not in parsed[1] and re.search(r"(?:した|しました)(?:の)?。?$", parsed[1]):
        return None
    # objectless count+する (`5回した`) has no retrievable activity topic either; the
    # drop-wo frame otherwise splits it into the nonsense object write `5を回した`
    if parsed and re.fullmatch(r"[0-9０-９一二三四五六七八九十百千万]+", parsed[0]) and re.search(r"を.*回(?:した|しました)(?:の)?。?$", parsed[1]):
        return None
    # intransitive-object corruption guard: 寝る/来る/行く/帰る/起きる never take を — a canonical
    # asserting `Xを寝る` is impossible Japanese and only arises when the future frame misframes
    # an additive-も/person subject as object (`明日私も寝る` → nonsense `明日私を寝る予定`)
    if parsed and re.search(r"を(?:う)?(?:寝る|寝ます|来る|来ます|行ってくる|行ってきます|行く|行きます|帰る|帰ります|起きる|起きます)(?:予定)?。?$", parsed[1]):
        return None
    # no-phrase fusion corruption guard: `歯医者の予約した` splits at 予約 into topic `歯医者の`
    # + nonsense canonical `歯医者のを予約した` — `のを` never occurs in valid canonical Japanese
    if parsed and "のを" in parsed[1]:
        return None
    # symptom-subsidence transitive hijack guard: `痛み引いた`/`熱引いた`/`腫れ引いた` are
    # intransitive subsidence ("the pain/fever/swelling subsided") but the drop-wo frame frames
    # them as transitive `Xを引いた` — impossible Japanese for symptom nouns (`風邪を引いた`
    # stays valid: 風邪 is not in this list). full intransitive subsidence frame is backlog;
    # honest-None beats the corrupted memory
    if parsed and parsed[0] in ("痛み", "熱", "腫れ") and re.search(r"を引(?:いた|きました)(?:の)?。?$", parsed[1]):
        return None
    # potential-fragment corruption guard: `行けなくなった`/`できなくなった` misparses in the
    # disappearance frame as nonsense noun `行け`+が+なくなった — a pure-hiragana topic ending
    # in an え-dan sound is a potential-stem fragment, never a noun that can disappear
    if parsed and re.search(r"がなくなった(?:の)?。?$", parsed[1]) and re.search(r"[けげせぜてねべめれ]$", parsed[0]):
        return None
    # desire-loss fragment corruption guard: `行きたくなくなった` forms misparse in the
    # disappearance frame as nonsense noun `…たく`+が+なくなった — a topic ending in たく is
    # a desire-stem fragment, never a noun that disappears. cancellation handles the forms
    # with a matching memory; this covers the rest (no candidate, bare objectless input)
    if parsed and re.search(r"がなくなった(?:の)?。?$", parsed[1]) and re.search(r"たく$", parsed[0]):
        return None
    # obligation-loss fragment corruption guard: `買わなくなった` forms misparse in the
    # disappearance frame as nonsense noun `…買わ`+が+なくなった — a topic ending in a nakya
    # negative stem is a verb fragment, never a noun that disappears. same coverage role
    # as the たく guard above: cancellation handles forms with a matching memory
    if parsed and re.search(r"がなくなった(?:の)?。?$", parsed[1]) and re.search(r"(?:買わ|行か|書か|読ま|飲ま|帰ら|出さ|泳が|走ら|話さ|作ら|洗わ|送ら|やら|返さ|払わ|取ら|いら)$", parsed[0]):
        return None
    # particle-fusion corruption guard: `もに`/`もを`/`もへ` never occur in valid Japanese
    # canonicals — they arise when additive-も fuses into a movement/object topic
    # (`明日母も来る` → nonsense `母もに来る予定`). もも-ending nouns keep their doubled も
    if parsed and re.search(r"(?<!も)も[にをへ]", parsed[1]):
        return None
    # daypart-compound corruption guard: input opens with a lexicalized daypart compound but
    # the canonical surface lost it — the daypart strip ate the first char and substituted a
    # date word (`朝会で…` → `今日会で…`)
    if parsed:
        compound = EVENT_DAYPART_COMPOUNDS_RE.match(content.strip())
        if compound and compound.group(0) not in parsed[1]:
            return None
    # bare-pronoun topics (`それを食べた`/`そこに行った`/`あれを見た`): the pronoun as index key
    # is unreachable garbage behind a false ack — no natural query can oracle it back, the
    # exact lying class the memory rules forbid. object-position pronouns (`それを食べた`)
    # resolve against the write-adjacent referent: the scan already verified that event exists
    # in memory, so substitution restates what the user meant with the thing they just told us
    # about. place/topic-position pronouns stay honest-None — `そこ`/`それは` reference structure
    # is not object substitution and guessing corrupts
    if parsed and parsed[0] in ("それ", "あれ", "これ", "そこ", "そいつ", "ここ", "あそこ"):
        if parsed[0] in ("それ", "あれ", "これ") and DISCOURSE_WRITE_ADJACENT_EVENT:
            referent = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT)
            if referent and re.search(re.escape(parsed[0]) + r"を", parsed[1]):
                resolved = re.sub(re.escape(parsed[0]) + r"を", referent + "を", parsed[1], count=1)
                return referent, resolved
        return None
    # i-adjective attributive key strip: `新しい靴買った` indexed under `新しい靴` is a
    # write-ack lying class — the yes/no oracle segments queries by index keys and the
    # query (`靴買った？`) never contains the adjective, so the memory was invisible to
    # its own natural query. strip the leading adjective from the topic only; the
    # canonical keeps the full object, same shape as の-phrase head indexing. the
    # canonical-containment check confines this to true attributive use
    if parsed and parsed is not None:
        for adj in ("新しい", "古い", "小さい", "大きい", "美味しい", "おいしい", "可愛い", "かわいい", "赤い", "面白い", "おもしろい", "便利な", "有名な", "好きな", "嫌いな", "大切な", "大事な", "簡単な", "静かな", "元気な", "綺麗な", "きれいな", "新鮮な", "変な", "特別な", "必要な", "立派な", "上手な", "下手な", "すごい", "凄い", "ひどい"):
            if parsed[0].startswith(adj) and len(parsed[0]) > len(adj):
                stripped_topic = parsed[0][len(adj):]
                if adj + stripped_topic in parsed[1]:
                    parsed = (stripped_topic, parsed[1])
                break
    # leading-の topic corruption: `先週の洗濯まだしてない` indexes under `の洗濯` — the
    # attributive linker glued to the object after the time word was consumed, a key no
    # natural query reaches. valid の-leading nouns (のり/のど/のれん) are excepted
    if parsed and parsed[0].startswith("の") and len(parsed[0]) > 1 and parsed[0] in parsed[1] and parsed[0] not in ("のり", "のど", "のれん", "のっぺり"):
        parsed = (parsed[0][1:], parsed[1])
    # trailing-の possessive fragment: `歯医者の予約しなきゃ` indexes under `歯医者の` —
    # the possessive linker stranded at the object tail after stem matching, a key no
    # natural query reaches. no valid topic noun ends in bare の
    if parsed and parsed[0].endswith("の") and len(parsed[0]) > 1 and parsed[0][:-1] in parsed[1]:
        parsed = (parsed[0][:-1], parsed[1])
    tara_prefix = parsed and re.match(r"^[^をはがにへ？\s、。]{2,12}?(?:ったら|たら)(?P<rest>.+)$", parsed[0])
    if tara_prefix and tara_prefix.group("rest") in parsed[1]:
        parsed = (tara_prefix.group("rest"), parsed[1])
    # emphasis/degree intensifiers fused into topics — `めちゃ沖縄行きたい` indexed under
    # `めちゃ沖縄`, mid-position `沖縄マジ行きたい` under `沖縄マジ` (write-ack lying) at
    # every position the frame-internal object strips miss. the established contract is
    # index-strip with verbatim surfaces (degree pins keep `すごく` in canonicals), so this
    # wrapper strip touches only the key, never the surface — same pattern as the
    # i-adjective strip above, effective across all frames at once
    if parsed:
        for adv in ("めちゃくちゃ", "めちゃめちゃ", "めちゃ", "すっごい", "すごく", "ぜひ", "是非", "なんとしても", "ほんとうに", "ほんとに", "ほんと", "本当に", "絶対に", "絶対", "マジで", "マジ", "死ぬほど", "あとで", "今度", "ヤバい", "やばい", "やば", "そういえば", "そういや", "そうだ", "思い出した", "時間あるとき", "暇なとき", "休みの日", "有給で", "有給", "落ち着いたら", "いつかは", "いつか"):
            if parsed[0].startswith(adv) and len(parsed[0]) > len(adv) and parsed[0][len(adv):] in parsed[1]:
                parsed = (parsed[0][len(adv):], parsed[1])
                break
        # trailing suffix-particles fuse the same way: `沖縄なんか行きたい`/`牛乳ばっかり
        #買わなきゃ` indexed under `沖縄なんか`/`牛乳ばっかり` — diminisher/limitative
        # particles are never part of the topic noun. longest first so ばっかり wins over ばっか
        for adv in ("ばっかり", "ばっか", "なんか", "なんて", "くらい", "ぐらい", "こそ", "すら", "さえ", "しか", "など", "ほんと", "マジ", "めちゃ", "すごく", "とか", "だけ"):
            if parsed and parsed[0].endswith(adv) and len(parsed[0]) > len(adv) and parsed[0][:-len(adv)] in parsed[1]:
                parsed = (parsed[0][:-len(adv)], parsed[1])
                break
    if parsed and re.match(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", parsed[0]):
        # freq-prefixed episodic writes (`毎日走った`/`毎日映画を見た`) are past-habitual
        # statements outside the supported habitual frames (progressive てる/している forms
        # only) — the object/intransitive frames fused the frequency word into the topic
        # (`毎日走った` wrote `毎日を走った` keyed under the fake object `毎日`, chain input
        # fused `毎日映画`), a write-ack lying corruption. honest-None until a past-habitual
        # frame exists
        return None
    return parsed


def _parse_event_write_impl(content):
    # intransitive/suru たり-listing writes (`泳いだりした`/`確認したりした`): the generic parse
    # fuses verb+たり into a fake topic (`泳いだり`/`確認したり`) unreachable by any query —
    # write-ack lying. the たり form asserts the activity occurred (non-exhaustive listing),
    # so indexing the verbatim surface under the true activity topic is truthful and matches
    # the object frame's existing たり design (`映画を見たりした` echoes verbatim; plain queries
    # stay honest-None in both frames). chained listings (`泳いだり走ったりした`) are multi-event
    # input and stay honest-None, as do verb stems outside the activity lexicon
    if "を" not in content:
        # the stem must end in た/だ (the verb-past the たり auxiliary attaches to) — without
        # this anchor a plain り-ending suru noun (`荷造りした`) collides with the shape and
        # legitimate writes rejected. non-た/だ stems fall through to the generic parse
        # adjuncts (`母と泳いだりした`/`計測館で泳いだりした`) ride the same slots as the chain
        # frames — the surface asserts the shared activity and the place, both truthful on the
        # verbatim echo; the companion/place compound extraction picks them up for free
        tari = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")?" + EVENT_SUBJECT_PATTERN + EVENT_COMPANION_PATTERN + EVENT_PLACE_PATTERN + EVENT_COMPANION_AFTER_PATTERN + r"(?P<stem>[^をはがにへ？\s、。]{2,15}?[ただ])り(?P<aux>した|しました)(?:よね|よ|ね|の)?。?", content)
        if tari:
            stem = tari.group("stem")
            topic = EVENT_INTRANSITIVE_ACTION_TOPICS.get(stem)
            if not topic and stem.endswith("した") and len(stem) > 2:
                topic = stem[:-2]
            if topic and "たり" not in stem:
                return topic, (tari.group("time") or "") + event_adjunct_from_match(tari) + stem + "り" + tari.group("aux")
            return None
    # nagara simultaneous-activity chains are self-contained: parse them here or reject into
    # honest-None. leaving a chain-parse-rejected nagara surface (quantity-led stems/objects)
    # to the later frames corrupts — the quantity reorder moves the count onto the main verb
    # (meaning change) or the surface fuses into a fake topic, both behind a false ack
    nagara_prefix = content.split("を", 1)[0] if "を" in content else content
    if "ながら" in nagara_prefix:
        return parse_nagara_chain_write(content)
    # ずに is strictly a subordinate negative marker — any surface carrying it that the chain
    # parser rejects (future time, quantity-led object, non-intransitive main clause) would
    # only corrupt in the general frames (`明日映画を見ずに寝る` parsed as a plan with the
    # subordinate fused into the topic). route all of them to honest-None instead
    # the ないで variant gates on the chain SHAPE (object+を+stem+ないで) rather than the
    # literal: bare `ないで` also appears in non-chain positions (progressive negatives,
    # request fragments) that must keep their existing routing, while the chain shape is
    # unambiguous subordinate syntax — and if the parser rejects it (future time,
    # quantity-led object), honest-None is the corruption-preventing design either way
    if "ずに" in content or re.search(r"を[^を、。]{1,10}ないで", content):
        zuni_chain = parse_zuni_chain_write(content)
        if zuni_chain:
            return zuni_chain
        if "ずに" in content or re.search(r"を[^を、。]{1,10}ないで[^を、。]{1,15}(?:た|だ|ました)", content):
            return None
    # 見/観 orthographic variant unification: the variants are semantically identical for
    # viewing events, but memory written in one script and queried in the other mismatches
    # the surface exactly and denies existing memory (lying-class). normalize 観-conjugations
    # to 見 — compounds (観戦/観客/観光) never end in these conjugation endings so they pass
    content = re.sub(r"観(?=た|ました|る|ます|ない|なかった|て)", "見", content)
    # 呑/飲 same unification — godan-mu conjugation endings (`呑んだ`/`呑みました`/`呑んで`)
    content = re.sub(r"呑(?=んだ|みました|んで|む|みます|まない|まなかった|み)", "飲", content)
    # interval-adjunct reorder (`10年ぶりに映画を見た` → `映画を10年ぶりに見た`): pre-object
    # position corrupts — the object frame pulls the duration as a quantity adjacent to the
    # verb and leaves `ぶりに` fused to the object (nonsense canonical `ぶりに映画を10年見た`,
    # write-ack lying). japanese adjuncts reorder freely before the verb, so moving the whole
    # adjunct after the object is meaning-preserving and converges onto the proven
    # object-first path. 久しぶりに previously stripped from the surface entirely (nuance
    # loss) — reordering preserves it
    content = re.sub(
        r"(?P<dur>(?:[0-9０-９一二三四五六七八九十]+(?:年|ヶ月|か月|週間|日|時間)|久し)ぶりに)(?P<obj>[^をはがにへ、。]{1,15}を)",
        r"\g<obj>\g<dur>",
        content,
    )
    # mid-position completion adverbs (`レポートついに書いた`/`カレーやっと食べた`): the lead
    # strip covers string-start only, so mid-string the adverb fused into frame topics —
    # `レポートついに書いた` indexed under the garbage stem-topic `書き` (unreachable memory,
    # user-visible corruption) while object frames fell to honest-None. these adverbs are
    # emphasis, never noun suffixes; dropping them matches the lead strip's truthfulness
    # contract (nuance lost, no semantic inversion). the preceding-char requirement keeps
    # start position for the lead strip
    # obligation/desire sentence-ending normalization: `買わなきゃいけない` is the same
    # obligation morpheme plus the いけない reinforcement — collapsing it keeps every
    # downstream scan (which keys off the surface ending) consistent without propagation.
    # trailing explanatory のだ after desire/obligation endings (`行きたいんだ`/`行きたいんだけど`)
    # and final な after nakya (`買わなきゃな`) are discourse particles, never memory content
    # — nuance loss, never inversion, the documented strip contract
    # sentence-final particles よ/ね/わ/ぞ/ぜ/の are pure discourse. past frames drop them
    # internally, but negative/desire frames keyed on surface endings either missed or
    # corrupted: `まだ映画見てないよ` indexed under topic `まだ映画` (write-ack lying) and
    # `沖縄行きたいね` fell honest-None while `沖縄行きたいよ` worked — inconsistent coverage
    # of one register. stripping globally in normalization makes every downstream frame
    # consistent. repeated so `見たのね` collapses fully. な is NOT stripped globally —
    # `行くな` is a prohibition, not a particle. this must run before the scoped んだ strip
    # so `行きたいんだよ` reduces (`よ` first, then `んだ`)
    prev_content = None
    # `よね` is a confirmation-seeking tag question (`行ったよね` = "you went, right?"),
    # never a declarative write — stripping it would manufacture memories out of questions,
    # the exact inversion class the write-block pins guard. skip stripping entirely for it
    if not re.search(r"よね。?$", content):
        while prev_content != content:
            prev_content = content
            content = re.sub(r"(?:よ|ね|わ|ぞ|ぜ|の)(。?)$", r"\g<1>", content)
    content = re.sub(r"なきゃいけない", "なきゃ", content)
    content = re.sub(r"^いつかは?[、]?", "", content)
    # 中-deadline collapse: `今週中に`/`今日中` are deadline markers — `Xまでに` is the
    # same meaning the frames already handle, so collapsing is meaning-preserving (not
    # mere nuance-loss). without it bare `今週中X` corrupts (topic `中X`) and the に-forms
    # fall honest-None
    content = re.sub(r"(今日|今週|今月|今年|明日)中(?:に)?", r"\g<1>までに", content)
    # te-oku obligation contraction collapse: `買っとかなきゃ`/`掃除しとかなきゃ` are the
    # contracted ておか forms — the core obligation is identical to plain nakya, so
    # collapsing to the plain negative stem is meaning-preserving (the preparatory
    # nuance of ておく is noise for memory purposes). godan contractions are
    # morphologically opaque (no mechanical stem recovery), hence an explicit table;
    # suru compounds collapse generically via しとか→し after the godan table so
    # 話しとか/出しとか resolve to 話さ/出さ rather than the non-stem 話し/出し. scoped
    # to obligation endings to avoid touching nouns like コンビニとか
    for contracted, plain in (
        ("洗濯しとか", "洗濯し"), ("キャンセルしとか", "キャンセルし"), ("勉強しとか", "勉強し"),
        ("予約しとか", "予約し"), ("確認しとか", "確認し"), ("掃除しとか", "掃除し"),
        ("準備しとか", "準備し"), ("連絡しとか", "連絡し"), ("返事しとか", "返事し"),
        ("電話しとか", "電話し"), ("提出しとか", "提出し"),
        ("買っとか", "買わ"), ("行っとか", "行か"), ("書いとか", "書か"), ("読んどか", "読ま"),
        ("飲んどか", "飲ま"), ("帰っとか", "帰ら"), ("出しとか", "出さ"), ("泳いどか", "泳が"),
        ("走っとか", "走ら"), ("話しとか", "話さ"), ("作っとか", "作ら"), ("洗っとか", "洗わ"),
        ("送っとか", "送ら"), ("やっとか", "やら"), ("返しとか", "返さ"), ("払っとか", "払わ"),
        ("取っとか", "取ら"), ("食べとか", "食べ"), ("寝とか", "寝"), ("起きとか", "起き"),
    ):
        content = re.sub(contracted + r"(?=なきゃ|ないと)", plain, content)
    content = re.sub(r"しとか(?=なきゃ|ないと)", "し", content)
    content = re.sub(r"なくっ?ちゃ(。?)$", r"なきゃ\g<1>", content)
    content = re.sub(r"((?:たい|なきゃ|ないと))(?:んだけど|んです|んだ)(。?)$", r"\g<1>\g<2>", content)
    content = re.sub(r"((?:なきゃ|ないと))な(。?)$", r"\g<1>\g<2>", content)
    content = re.sub(r"(.)(?:やっと|ようやく|ついに|遂に|結局)", r"\g<1>", content)
    # mid-position `もう` (`プレゼントもう買った`): same fusion corruption class — topic
    # `プレゼントもう` + nonsense canonical. already-completion aspect; the lead strip covers
    # start position with the same nuance-loss-no-inversion contract. `もう一度` first in the
    # alternation so the longer form wins. requirement: followed by a verb-like tail within
    # a few chars — never inside compounds mid-word. `と`/`かと` are excluded: godan-mu
    # volitionals (`読もうと思います`) carry もう as inflection, not the adverb
    content = re.sub(r"(.)(?:もう一度|もう)(?!か?と)(?=[^をはがにへ？\s、。]{1,4}(?:た|ます|だ|る|った))", r"\g<1>", content)
    # mid-position `ずっと` (`レポートずっと書いてた`): same fusion corruption class —
    # duration nuance is lost but never inverted, the documented lead-strip contract
    content = re.sub(r"(.)ずっと(?=[^をはがにへ？\s、。]{1,4}(?:た|ます|だ|る|った))", r"\g<1>", content)
    # mid-position `すぐ` (`昨日すぐ帰った`): same fusion corruption class — the bare adverb
    # parses as a ni-drop place noun (canonical `すぐに帰った` indexed under `すぐ` itself).
    # grammatical `すぐに` survives: に is in the lookahead's excluded particle class
    # `すぐ(?!り)` — すぐり (gooseberry) is the one common noun starting with すぐ; the
    # leading variant covers string-start (`すぐ帰った`) where no preceding char exists
    content = re.sub(r"(.)すぐ(?!り)に?(?=[^をはがにへ？\s、。]{1,4}(?:た|ます|だ|る|った))", r"\g<1>", content)
    content = re.sub(r"^すぐ(?!り)に?(?=[^をはがにへ？\s、。]{1,4}(?:た|ます|だ|る|った))", "", content)
    # mid-position やっぱり (`昨日やっぱり映画見た`): same fusion corruption class — topic
    # `やっぱり映画` unreachable from `映画見た？` (write-ack lying). the correction/cancel
    # opener use is string-start and untouched here (preceding-char requirement); the
    # desire/obligation frames already strip their own copies. emphasis nuance only
    content = re.sub(r"(.)(?:やっぱり|やっぱ|やはり)(?=[^をはがにへ？\s、。]{1,4}(?:た|ます|だ|る|った))", r"\g<1>", content)
    # ごはん→ご飯 script normalization: the は inside the hiragana form is a topic-charset
    # particle in every frame, so ALL ごはん writes either failed honest-None (`ごはんを食べた`)
    # or corrupted (`昼ごはん食べなかった` → topic `ご` + garbage canonical `今日ごをん…`).
    # semantically identical word, same contract as 観→見; queries re-parse through this
    # same write canonicalization so both sides meet at the kanji surface
    content = content.replace("ごはん", "ご飯")
    # inline correction `昨日じゃなくて一昨日映画見た`/`映画じゃなくてドラマを見た`: the contrastive
    # `AじゃなくてB` asserts B positively — but without intervention the negated clause fuses into
    # the topic/surface (`昨日一昨日映画をじゃなくて見た`) and corrupts the memory. strip the
    # negated clause and parse the positive remainder. supersede of the corrected memory is
    # the documented design-level gap — the old memory is not auto-deleted here
    inline_correction = re.match(r"^[^をは？\s、。]{1,15}?(?:じゃなくて|じゃない|ではなくて|ではなく)[、]?(?P<rest>.+)$", content.strip())
    if inline_correction and inline_correction.group("rest"):
        return parse_event_write(inline_correction.group("rest"))
    # arrangement form (`明日歯医者行くことになった`/`行くことにした`): a decided-plan report —
    # semantically a plan assertion identical to the bare form; strip the formalizer and parse
    # the inner positive plan. negative inner (`行かないことになった`) is a cancellation signal,
    # not a plan — left to the cancellation paths
    arrangement = re.fullmatch(r"(?P<inner>.+)ことに(?:なった|なりました|した|しました)(?:の)?。?", content.strip())
    if arrangement:
        if re.search(r"(?:ない|ません)$", arrangement.group("inner")):
            # negative inner (`行かないことになった`): a cancellation signal, never a storable
            # event — without the rejection it corrupts into nonsense topic `行かないこと`
            return None
        return parse_event_write(arrangement.group("inner"))
    # wo-drop object chains (`ケーキ買って帰った`/`ご飯食べて寝た`): casual speech drops を even
    # in chains — the chain machinery only accepts the explicit-object shape, so the write
    # fell through every frame. the te-forms are phonotactically distinctive enough that a
    # boundary-exact match rarely misfires: rewrite with を and let the chain parse normally.
    # bounded to chains whose first verb is in the curated te-table — open verb capture would
    # fuse ordinary compounds (`見て回った` is not an object chain)
    # lead adverbs (`帰りにケーキ買って帰った`) fuse into the chain topic the same way they do
    # in object frames — strip first; nuance lost, no semantic inversion (same contract as the
    # object-frame lead strip)
    chain_content = strip_event_lead_adverb(content.strip())
    wodrop_chain = re.fullmatch(
        r"(?P<time>" + EVENT_TIME_PATTERN + r")?(?P<agent>[^をはがにへ？\s、。]{1,10}が)?(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<te>" + "|".join(sorted((re.escape(a) for a in ACTIVITY_TE_ACTIONS), key=len, reverse=True)) + r")(?P<tail>" + "|".join(sorted(list(EVENT_INTRANSITIVE_ACTION_TOPICS) + ["くれました", "くれた", "もらいました", "もらった", "あげました", "あげた"], key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?",
        chain_content,
    )
    # companion-fusion guard (`母と泳いで寝た`): a topic ending in と is the companion
    # particle, never a noun — inserting を after it (`母とを泳いで寝た`) is nonsense AND
    # shadowed the intransitive-chain frame that parses the companion shape correctly.
    # falling through here is coverage, not a gap: the chain frames own the input
    if wodrop_chain and "を" not in content and not wodrop_chain.group("topic").endswith("と"):
        rewritten = (wodrop_chain.group("time") or "") + wodrop_chain.group("topic") + "を" + (wodrop_chain.group("agent") or "") + wodrop_chain.group("te") + wodrop_chain.group("tail")
        reparsed = parse_event_write(rewritten)
        if reparsed:
            return reparsed
    # wo-drop progressive (`資料作ってた`/`本読んでた`): casual drops を in progressive the same
    # as in simple past — the progressive frames only accept the explicit-object shape.
    # rewrite with を and re-parse, same pattern as the chain rewrite above. the te-form
    # alternation is the curated table — open capture would fuse compounds (`見てる` alone is
    # not an object progressive). freq-prefixed content is excluded: the habitual frames store
    # wo-drop verbatim (`毎日野菜食べてる`) and rewriting would desync the canonical surface
    if not re.match(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", content.strip()):
        wodrop_prog = re.fullmatch(
            r"(?P<time>" + EVENT_TIME_PATTERN + r")?(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<te>" + "|".join(sorted((re.escape(a) for a in ACTIVITY_TE_ACTIONS), key=len, reverse=True)) + r")(?P<aux>いました|いる|います|ます|た|る)(?:よね|よ|ね|の)?。?",
            content.strip(),
        )
        if wodrop_prog and "を" not in content and not wodrop_prog.group("topic").endswith("と"):
            rewritten = (wodrop_prog.group("time") or "") + wodrop_prog.group("topic") + "を" + wodrop_prog.group("te") + wodrop_prog.group("aux")
            reparsed = parse_event_write(rewritten)
            if reparsed:
                return reparsed
    # timeless meal copula (`朝ご飯は納豆ご飯だった`): the normalize-time strip only runs when
    # a date prefix exists, so the frame noun reaches the frames unfused and nothing parses.
    # rewrite to the bare food copula — the timeless path canonicalizes the date itself
    timeless_meal = re.fullmatch(r"(?:朝ご飯|朝食|昼ご飯|昼食|夜ご飯|夕食)(?:は|には)(?P<food>[^をはがにへ？\s、。]{1,15}?)(?P<cop>だった|でした|だ|です)。?", content.strip())
    if timeless_meal:
        return parse_event_write("今日" + timeless_meal.group("food") + timeless_meal.group("cop"))
    # leading `まだ` on negative-completion writes (`まだ宿題をやってないんだ`) is an aspect
    # adverb, not part of the topic — without stripping it the object frame fuses it into
    # the topic (`まだ宿題`) and every later topic query denies a memory that exists.
    # negative-ending-only: progressive `まだ見てる` keeps its (unsupported) shape
    # `全然`/`全く` are negative-polarity adverbs — they never carry positive meaning, so
    # stripping them loses nothing; leaving them corrupts the topic the same way (`全然宿題`)
    if re.match(r"^(?:まだ|全然|ぜんぜん|全く|まったく)", content.strip()) and re.search(r"(?:てない|ていない|でない|でいない)(?:んだ|の)?。?$", content.strip()):
        content = re.sub(r"^\s*(?:まだ|全然|ぜんぜん|全く|まったく)", "", content.strip())
    # infix aspect adverbs (`宿題はまだやってない`/`宿題を全然やってない`): same corruption class —
    # the object frame swallows the adverb into the action and echo matching then compares
    # the wrong stem. limited to negative-completion sentences where they are unambiguous
    if re.search(r"(?:てない|ていない|でない|でいない)(?:んだ|の)?。?$", content.strip()):
        content = re.sub(r"(?<=[はを])(?:まだ|全然|ぜんぜん|全く|まったく)", "", content.strip())
        # bare-topic infix (`年賀状まだ書いてない`): without a preceding particle the adverb
        # fuses INTO the topic (`年賀状まだ`) and the canonical inserts nonsense `を` —
        # `年賀状まだを書いてない`. same corruption class; nouns never end in these adverbs
        content = re.sub(r"(?<=.)(?:まだ|全然|ぜんぜん|全く|まったく)(?=[^をはがにへ？\s、。]{1,6}(?:てない|ていない|でない|でいない))", "", content.strip())
    # positive leading negative-polarity adverbs (`昨日全然泳いだ`/`昨日あまりパンを食べた`):
    # these words carry no positive-polarity meaning — positive use is emphatic-casual —
    # so stripping never inverts truth, while leaving them corrupts the topic (`全然`/
    # `全然パン` junk keys, nonsense `全然を泳いだ` insertion). negative-ending inputs skip
    # this strip: scoped negative rejection is pinned deliberate design (negative_scope pins)
    if not re.search(r"(?:なかった|ませんでした|てない|ていない|でない|でいない)(?:んだ|の)?。?$", content.strip()):
        content = re.sub(r"^((?:" + EVENT_TIME_PATTERN + r")?)(?:全然|ぜんぜん|全く|まったく|あまり|あんまり)(?=[^をはがにへ？\s、。])", r"\1", content.strip())
    # plain-negative degree/scope adverbs (`昨日あまり泳がなかった`/`昨日少し疲れなかった`):
    # stripping them is NOT meaning-preserving on negatives — `少し疲れなかった` asserts
    # partial tiredness and stripping inverts it, while `全然` totality weakens. the frames
    # fused the adverb into the topic (`あまり泳` — write-ack lying) where they did not
    # already reject. honest rejection beats both corruption and scope-inversion — the
    # negative scope rejection is longstanding deliberate design (negative_scope_rejected)
    if re.search(r"(?:なかった|ませんでした)(?:んだ|の)?。?$", content.strip()):
        if re.search(r"(?<=[はを])(?:まだ|全然|ぜんぜん|全く|まったく|あまり|あんまり|少し|すこし|ちょっと|ほとんど|ちゃんと|いつも|全部|半分|一部)", content.strip()):
            return None
        if re.search(r"(?<=.)(?:まだ|全然|ぜんぜん|全く|まったく|あまり|あんまり|少し|すこし|ちょっと|ほとんど|ちゃんと|いつも|全部|半分|一部)(?=[^をはにへ？\s、。]{1,8}(?:なかった|ませんでした))", content.strip()):
            return None
    content = resolve_bare_weekend(content)
    content = resolve_bare_weekday(content)
    # meal-purpose spending (`昼食に1000円使った`) is not the meal-time frame
    # (`昼食にカレーを食べた`): stripping the meal noun would erase the spending purpose
    meal_spend = re.fullmatch(
        r"(?P<time>" + EVENT_TIME_PATTERN + r")?(?P<meal>朝食|朝ご飯|朝ごはん|昼食|昼飯|昼ご飯|昼ごはん|夕食|夕飯|晩ご飯|晩ごはん)(?:に|は)(?P<amount>(?:[0-9]+(?:万|千)?|[一二三四五六七八九十百千万]+)円)(?:を)?(?P<action>使った|使いました)(?:の)?。?",
        content.strip(),
    )
    if meal_spend and not is_future_time_word(meal_spend.group("time") or ""):
        meal = meal_spend.group("meal")
        event = canonical_time_word(meal_spend.group("time") or "") + meal_spend.group("amount") + "を" + meal + "に" + meal_spend.group("action")
        return meal, event
    # meal noun + は/に is frame-setting ONLY when the remainder is not the meal verb itself:
    # `昼飯は納豆だった`/`昼飯はカレーを食べた` set the meal frame, but `昼飯は食べた` topicalizes
    # the meal as the OBJECT — stripping it there lost the noun entirely and the memory became
    # an unreachable objectless `食べた` (user-visible denial of a written event). particle-drop
    # rewrite keeps the object parse for eat-verbs; everything else keeps the frame strip
    def meal_frame_strip(m):
        remainder = content[m.end():]
        if re.match(r"食べ", remainder):
            return (m.group(1) or "") + m.group(2)
        return m.group(1) or ""
    content = re.sub(r"^(" + EVENT_TIME_PATTERN + r")?(朝食|朝ご飯|朝ごはん|昼食|昼飯|昼ご飯|昼ごはん|夕食|夕飯|晩ご飯|晩ごはん)(?:は|に)", meal_frame_strip, content)
    content = normalize_attributive_object_counter(content)
    content = normalize_payment_money_amount(content)
    # quantity normalization happens inside normalize_event_text, so counter-compound
    # ambiguity must be rejected before that surface movement erases the evidence
    stripped_content = content.strip()
    # `よね` is confirmation-seeking, not a statement: storing `昨日パリに行ったよね` would
    # write a false memory for something the user is merely ASKING about. bare よ/ね stay
    # valid casual emphasis since they carry no question force. でしょ/でしょう/じゃん are
    # the same confirmation class on verb-final forms (`映画見たでしょ`)
    if re.search(r"(?:よね(?:か)?|でしょ(?:う)?|じゃん)[?？]?$", stripped_content):
        return None
    if re.search(r"何を|何が|何回|何時|何人|何個|何本|何枚|何日|何年|何番|(?:^|[、。])(?:いつ|どこ|どう|どんな|なぜ|なんで|どなた|誰(?:が|を|に|と|は)?)", stripped_content):
        return None
    # casual interrogative wo-drop (`昨日の夜は何してたの`/`何食べた？`): bare 何/なに directly
    # followed by a verb stem is a question, not an object — without this the progressive/suru
    # frames write it as an event with garbage topic `何` (the #419 contamination class).
    # `何か`/`何を`/`何が` are excluded: indefinite or already covered above
    if re.search(r"(?<![之])(?:何|なに)(?![かをがにへもん])", stripped_content):
        return None
    if EVENT_COUNTER_COMPOUND_RE.search(stripped_content):
        return None
    # pre-object counters (`2杯コーヒーを`) otherwise fuse into the topic. they are ambiguous
    # with counter compounds (`3本勝負を`), so reject rather than inventing a wrong object.
    # object-first order (`リンゴ3個買った`/`資料2つ作った`) is NOT ambiguous — a counter
    # after the object is always that object's quantity — so the guard fires only when the
    # counter leads the object segment; object-first forms flow into quantity extraction
    # (the same parse the を-marked forms already get) instead of honest-None
    # the ambiguity exists whenever the counter PRECEDES the object — at segment start or
    # right after a leading time word (`昨日3冊本を読んだ`) — so the guard skips an optional
    # time prefix before testing. object-first order (`リンゴ3個`) still extracts
    counter_ambiguous = re.match(
        r"(?:" + EVENT_TIME_PATTERN + r"[、は]?)?" + r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:冊|個|枚|本|曲|つ|種類)",
        stripped_content.split("を", 1)[0],
    )
    if counter_ambiguous:
        return None
    # bare daypart+に (`昼に散歩した`) implies today: without a canonical date the write is
    # accepted but no day query can ever retrieve it — a worse inconsistency than either
    # rejecting or resolving. expand before normalize so the daypart strip runs normally
    # 夜中 included: the late-night daypart produced garbage topics (`夜中に目が覚めた` ->
    # topic `中に目`) because the unexpanded write fell into generic parsing — corruption,
    # not coverage. same today-expansion as the other dayparts
    # quantity approximation (`30分ぐらい走った`/`2時間くらい勉強した`): the approximation
    # particle is adjunct noise — left in place the quantity+particle sequence breaks the
    # frame grammars and the write corrupts (`昨日ぐらいを30分走った` with topic `ぐらい`).
    # stripping after a quantity noun is lossless for episodic memory: the duration stays
    # in the surface, the approximation is pragmatic hedging, not event content
    content = re.sub(r"((?:[0-9０-９]+|[一二三四五六七八九十百千万]{1,4})(?:分|時間|キロ|km|杯|回|個|冊|枚|人|本|度|歩|m|メートル|円|リットル|L|グラム|g|kg))(?:ぐらい|くらい|ばかり|ほど|以上|だけ|未満|程度|弱|近く|も|きっかり|余り|あまり|ぴったり)", lambda m: m.group(1), content)
    # degree-adverb focus (`ちょっとだけ飲んだ`/`少しだけ飲んだ`): the lead-adverb strip
    # consumes ちょっと and leaves だけ floating, which corrupts into a fake object
    # (`昨日だけを飲んだ`). だけ here is redundant emphasis on the degree adverb
    content = re.sub(r"(ちょっと|少し|すこし)だけ", lambda m: m.group(1), content)
    if re.match(r"^(?:(?:午前中|午前|午後|昼休み|朝|昼|夜中|夜|夕方|晩)(?:に|は)|(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?に)", content.strip()):
        content = "今日の" + content.strip()
    normalized = re.sub(r"^(" + EVENT_TIME_PATTERN + r")の?((?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?に)", lambda m: m.group(1) + m.group(2), normalize_event_text(content))
    # particle-less suffixed clock (`昨日9時半ごろ泳いだ`/`昨日9時すぎ泳いだ`): casual speech
    # drops the に — without restoring it the object frame reads the clock suffix as a noun
    # (`ごろ`/`半`) and inserts nonsense を (`昨日9時半ごろを泳いだ`), a verbatim-corrupting
    # write-ack lying class. the suffixes make the clock reading unambiguous (bare `9時`
    # stays honest-None), and に restoration is meaning-preserving — the に-forms already
    # parse through the standard clock frames. duration particles (から/まで) and the
    # attributive の are real particles and must not gain a に
    # the suffix cluster must be atomic: backtracking into a shorter match (`半ごろ` → `半`)
    # inserts the に mid-cluster (`9時半にごろに` nonsense) when the full cluster is already
    # particle-terminated
    normalized = re.sub(r"((?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?>(?:半|ごろ|頃|すぎ|過ぎ|前)+))(?!に|から|まで|の)(?=[^をはがにへ？\s、。])", r"\1に", normalized)
    # bare eval adjective write (`面白かった`/`つまらなかった` standalone): the user is
    # evaluating the write-adjacent event — negative forms otherwise corrupt into self-keyed
    # fake events through the negative frames (`つまらなかった` keyed under itself, reachable
    # by nothing — write-ack lying) while positive forms fell honest-None. attaching the eval
    # to the adjacent event's topic converges both polarities onto the explicit-topic eval
    # memory path (`映画は面白かった`). 疲れた is excluded — it is a first-person experiential
    # state owned by the intransitive frame, not an evaluation of the adjacent event. without
    # adjacency the eval has no referent and stays honest-None
    bare_eval_write = re.fullmatch(r"(?P<adj>" + EVAL_ADJ_WRITE_LEXICON + r")(?:。)?", normalized)
    # exclamation-class evals stay honest-None even with adjacency: bare `よかった` is the
    # relief exclamation, `微妙だった`/`最高だった`/`やばかった` are general outcome reactions —
    # none reliably predicates the adjacent event's content quality (game775/793 pins). the
    # attachment set is the content-eval adjectives only, where object-evaluation is the
    # dominant reading
    bare_eval_exclamations = (
        "よかった", "良かった", "よくなかった", "良くなかった", "微妙だった", "最高だった",
        "最悪だった", "やばかった", "ひどかった", "無事だった", "無事ではなかった",
    )
    if bare_eval_write and bare_eval_write.group("adj") != "疲れた" and bare_eval_write.group("adj") not in bare_eval_exclamations:
        if DISCOURSE_WRITE_ADJACENT_EVENT:
            be_topic = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT)
            if be_topic:
                return be_topic, be_topic + "は" + bare_eval_write.group("adj")
        return None
    # event-topic は before a destination (`2次会はカラオケに行った`): the は is contrastive
    # topic marking, but semantically the event noun is the occasion (`2次会で`). closed party/
    # gathering nouns only — open conversion would rewrite real subjects. without this the write
    # is honest-None even though the で-form is fully supported and query-reachable
    normalized = re.sub(r"^(" + EVENT_TIME_PATTERN + r"の?)?(2次会|二次会|3次会|三次会|飲み会|忘年会|新年会|同窓会|打ち上げ|歓迎会|送別会)は(?=[^をはがにへ？\s、。]{1,15}に)", lambda m: (m.group(1) or "") + m.group(2) + "で", normalized, count=1)
    # date+daypart compounds (`昨日夜11時に寝た`/`昨日朝早く起きた`): this design canonicalizes
    # dayparts away everywhere (`昨夜`→昨日), so stripping a date-word's trailing daypart before
    # a clock or speed adverb is lossless here and lets the ordinary time parse run. 午前/午後
    # are excluded — they are part of the clock itself. verb-final dayparts stay untouched
    # (`昨日の昼寝た` = nap, not a daypart frame)
    normalized = re.sub(
        r"^(" + EVENT_TIME_PATTERN + r")の?(?:朝|昼|夜|夕方|晩|深夜)(?=(?:[0-9]+|[一二三四五六七八九十]{1,2})時|遅く|早く|はやく|おそく)",
        lambda m: m.group(1),
        normalized,
    )
    # bare leading daypart without a delimiter (`夜散歩した`/`朝ジョギングした`): the daypart is
    # a time frame, not part of the topic — without stripping it fuses into a garbage topic
    # (`夜散歩`) or the nonsense object `朝を食べた`. canonical time is 今日 by the same
    # convention as the delimited forms (`昼にラーメン食べた`→今日). lexical compounds
    # (朝食/夜食/夜空) are objects and stay untouched
    # 午前/午後 included: `午後買い物に行った` fused the daypart into the destination
    # (topic `午後買い物`) — unreachable garbage, same class the strip was built for.
    # longer forms first (ordered alternation); clock lookahead guards `午後2時` forms
    bare_daypart = re.match(r"^(?P<dp>午前中|午前|午後|朝|昼|夜中|夜(?!中)|晩|夕方|深夜)(?![に、は]|過ぎ|すぎ|ごろ|頃)(?!(?:[0-9]+|[一二三四五六七八九十]{1,2})時)", normalized)
    if bare_daypart and normalized[bare_daypart.end():].startswith("から"):
        # duration-start source (`朝から掃除してた`) is deliberately rejected as fuzzy-span —
        # the bare daypart strip would consume 朝 and fuse から into the topic (`から掃除`)
        return None
    if bare_daypart and not re.match(EVENT_TIME_PATTERN, normalized) and not lexical_daypart_compound(normalized):
        if normalized[bare_daypart.end():].startswith("まで"):
            # duration-end complement (`朝まで起きてた`/`深夜まで飲んでた`): the daypart belongs
            # to まで, never frame-setting. converting it produced nonsense (`今日まで起きてた`),
            # and the timeless memory it otherwise stored polluted every stem-matching negative
            # query. clock complements (`3時まで`) do parse, but the write frames have no
            # daypart-complement group — honest rejection until they grow one
            return None
        if DISCOURSE_FRAME_ADJACENT or DISCOURSE_TIME_CONNECTIVE_RE.match(content.strip()):
            # discourse frame active (`朝ジョギングもした` in a 昨日-framed exchange): the
            # standalone 今日 default would block discourse binding with the wrong date —
            # strip the daypart instead and let discourse_inherited_time bind the frame date
            normalized = normalized[bare_daypart.end():]
        else:
            normalized = "今日" + normalized[bare_daypart.end():]
    # bare 週末 is excluded: it is deliberately rejected as ambiguous (bare_weekend_rejected)
    # bare holiday/season frames (`連休旅行した`/`正月実家帰った`/`誕生日ケーキ食べた`): the holiday
    # word is a fuzzy time frame, not part of the topic — left alone it fuses into a garbage
    # topic (`連休旅行`) or a fake place (`お盆に帰った`). no exact date is determinable, so the
    # only truthful canonical is a timeless event: strip and store without a time prefix
    bare_holiday = re.match(r"^(?P<hw>ゴールデンウィーク|クリスマス|夏休み|冬休み|春休み|誕生日|正月|連休|年始|年末|お盆|GW)(?![に、は])", normalized)
    if bare_holiday and not re.match(EVENT_TIME_PATTERN, normalized):
        normalized = normalized[bare_holiday.end():]
    # measurement write (`昨日体重59kgだった`): the quantity must stay in the surface — it IS
    # the data — but fusing it into the topic (`体重59kg`) makes the memory unreachable from
    # every `体重` query. index under the measurement noun, keep the value in the event
    measurement = re.fullmatch(
        r"(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?(?P<noun>体重|血圧|体温|身長|スコア|点数|血糖値|心拍数)(?:は|が)?(?P<value>\d+(?:\.\d+)?)(?P<unit>kg|cm|度|点|mmHg|キロ|センチ)?(?P<cop>だった|でした|だ|です)。?",
        normalized,
    )
    if measurement:
        measurement_event = canonical_time_word(measurement.group("time") or "") + measurement.group("noun") + measurement.group("value") + (measurement.group("unit") or "") + measurement.group("cop")
        return measurement.group("noun"), measurement_event
    # arranged-future past form (`来週有給を取った` = arrangement/decision, not a past event):
    # unambiguous future time words never combine with a genuine past reading. bounded lexicon +
    # clean suru derivation; anything else stays honest fallback — no morphology guessing
    arranged = re.fullmatch(
        r"(?P<time>明日|明後日|あした|あさって|来週|来月|来年|今夜|今晩|今週末|来週末)[、は]?"
        r"(?P<topic>[^をは？\s、。]{1,15})(?:を)?(?P<action>[^。？]{1,15}(?:た|ました|んだ))(?:の)?。?",
        normalized,
    )
    if arranged and arranged.group("action") not in ARRANGED_FUTURE_VERBS and not arranged.group("action").endswith(("した",)):
        # woless casual (`来週有給取った`): the greedy topic eats verb characters; resegment at
        # the lexicon verb boundary — the verb is the only reliable anchor without the particle
        woless = re.fullmatch(
            r"(?P<time>明日|明後日|あした|あさって|来週|来月|来年|今夜|今晩|今週末|来週末)[、は]?"
            r"(?P<topic>[^をは？\s、。]{1,15}?)(?P<action>取った|取りました|決めた|決めました|入れた|入れました|買った|買いました|頼んだ|頼みました|予約した|予約しました|手配した|手配しました)(?:の)?。?",
            normalized,
        )
        if woless:
            arranged = woless
    if arranged:
        arranged_action = arranged.group("action")
        arranged_dict = None
        # meta-operation verbs (`変更した`/`延期した`) reschedule existing plans — never an
        # arrangement write; the meta-op write block and postponement parser own those
        if not re.search(r"(?:変えた|変えました|変更した|変更しました|延期した|延期しました|ずらした|ずらしました|やめた|やめました)$", arranged_action):
            arranged_dict = ARRANGED_FUTURE_VERBS.get(arranged_action)
        if arranged_dict:
            arranged_topic = canonical_event_topic(arranged.group("topic"))
            if arranged_topic is not None:
                event = canonical_time_word(arranged.group("time"), future=True) + arranged_topic + "を" + arranged_dict + "予定"
                return arranged_topic, event
    # malformed-input corruption guards: typos must not become garbage memories — honest
    # fallback costs nothing, a wrong surface/index key corrupts retrieval
    # doubled particles (`映画をを見た`), a particle directly after the leading time word
    # (`昨日を映画を見た` — the time word becomes a garbage topic), and exact repetition of the
    # leading time word (`昨日昨日映画を見た` — the second copy fuses into the topic)
    if re.search(r"(をを|はは|がが|にに|へへ)", normalized):
        return None
    time_lead = re.match(EVENT_TIME_PATTERN, normalized)
    if time_lead:
        rest_after_time = normalized[time_lead.end():]
        if rest_after_time.startswith(("を", "が")):
            return None
        if rest_after_time.startswith(time_lead.group(0)):
            return None
    # reduplicated verb ending (`見た見た`/`食べた食べた`): the same 2-5 char past-form block twice
    reduplicated = re.search(r"((?:[^。？]{1,4}?)(?:た|ました))\1(?:の)?。?$", normalized)
    if reduplicated:
        return None
    # delimiter-less `昨日の夜映画を見た` is ambiguous with compound objects like
    # `昨日の夜空を見た`; reject it rather than fusing `の夜` into the topic
    if re.match(r"^(?:" + EVENT_TIME_PATTERN + r")の(?:午前中|午前|午後|朝|昼|夜|晩|夕方|深夜)", normalized):
        return None
    # delimiter-less `昨日夜映画を見た` is usually a time modifier, but `昨日夜曲を聴いた`
    # is a lexical compound object. without morphology the two cannot be separated, so keep
    # only a small compound lexicon and otherwise reject rather than indexing `夜映画`
    if ambiguous_delimiterless_daypart(normalized):
        return None
    # uncertain recollection is not an exact episodic write; otherwise `たぶん`/`たしか`
    # fuses into the object and creates a confidently wrong memory
    # wo-drop writes carry no を (`昨日たぶん風邪ひいた`) and slipped past the original
    # guard into fusion corruption (topic `たぶん風邪` — a confidently wrong memory, worse
    # than honest-None and exactly what this guard exists to prevent). uncertain/frequency
    # leads are never exact episodic writes in any frame, so fire regardless of を
    if re.search(EVENT_UNCERTAIN_LEAD, normalized):
        return None
    # frequency adverbs describe a habit/distribution rather than one exact occurrence
    # よく inside the evaluative よかった/よくなかった is not the frequency adverb — the
    # bare shared lead would swallow the highest-frequency eval shape (game775 regression)
    # the lookahead must admit だ as well as た — godan past endings (`泳いだ`/`遊んだ`/
    # `読んだ`) slip past a た-only gate and fall into frames that insert nonsense `を`
    # (`昨日よくを泳いだ` — verbatim surface corruption) keyed under the adverb itself
    # (`よく`/`時々`), a write-ack lying corruption the guard exists to prevent
    # certainty modals (`必ず`/`きっと`) ride the same guard: a modal past write is an
    # inference report rather than a plain episodic assertion, and the frames corrupt it
    # identically (`必ず` fused topic + nonsense `を`)
    if re.search(r"(?:よく(?!なか?った)(?![かも]?っ[たて])|たまに|時々|ときどき|いつも|たいてい|必ず|きっと)" + r"[、]?(?=[^。]*(?:を|た|だ|ました))", normalized):
        return None
    # bare `週末` is ambiguous between a time frame and compound objects like `週末旅行`;
    # reject the delimiter-less form rather than fusing it into `週末映画`
    if re.match(r"^週末(?![に、は])", normalized):
        return None
    # movement + object chains (`カフェに行ってコーヒーを飲んだ`) now parse as true multi-event
    # writes in parse_movement_object_chain_write — the destination keys primary and the object
    # compound-indexes, so the old reject guard would only shadow coverage
    # contrastive/causal trailing clauses (`見たけどつまらなかった`/`見たので疲れた`) fuse the
    # trailing clause into the stored event surface. clause semantics is unsupported, so reject.
    # `から`/`し` are intentionally not here: causal `疲れたから寝た` chains are supported memory
    if re.search(r"けど|のに|ので", normalized):
        return None
    # a comma surviving normalization is a clause boundary (`見た、面白かった`), not part of the
    # event — legitimate time-prefix commas (`昨日、`) are already stripped. fused evaluation
    # clauses otherwise corrupt the stored surface
    if "、" in normalized or "，" in normalized:
        return None
    # nominalized cessation/cancellation (`行くのをやめた`/`行くのやめた`) is not an occurrence
    # of topic `の`; status semantics are still unsupported, so reject rather than indexing the inverse as an event
    if re.search(r"(?:のを|の|ことを)(?:やめ|取りやめ|取り止め|中止|キャンセル)", normalized):
        return None
    # intention/decision nominals are plan state, not occurrences. future-time forms are handled
    # by the future parser below; past/timeless forms must not fall through to the broad past regex
    if re.search(r"(?:つもり(?:だった|だ|です)?|ことに(?:した|しました))。?$", normalized):
        time_match = re.match(EVENT_TIME_PATTERN, normalized)
        future_intention = time_match and is_future_write_time(time_match.group(0)) and not normalized.endswith("つもりだった")
        if not future_intention:
            return None
    volitional_normalized, volitional_kind = volitional_plan_write_text(normalized)
    if volitional_kind:
        time_match = re.match(EVENT_TIME_PATTERN, normalized)
        if not volitional_kind.startswith("volitional") or not time_match or not is_future_write_time(time_match.group(0)):
            return None
        normalized = volitional_normalized
    if re.search(r"(?:を|に)(?:変えた|変えました|変更した|変更しました|延期した|延期しました|ずらした|ずらしました)(?:の)?。?$", normalized):
        return None
    booking = re.fullmatch(
        r"(?P<time>" + EVENT_TIME_PATTERN + r")(?:の)?(?P<clock>(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?に)?(?:は)?(?P<topic>[^をはがにへ？\s、。]{1,15}?)の予約を(?:入れた|入れました|した|しました|取った|取りました)(?:の)?。?",
        normalized,
    )
    if booking:
        canonical_booking_time = canonical_time_word(booking.group("time"), future=True)
        if not is_future_write_time(booking.group("time")) and canonical_booking_time != "今日":
            return None
        return booking.group("topic"), canonical_booking_time + (booking.group("clock") or "") + booking.group("topic") + "の予約"
    # existence statements (`来週検診がある`/`昨日検診があった`): the surface is stored verbatim
    # and indexed by the time word like any other event. ある-forms require future time
    # (timeless/past ある is a habit or ambiguous); あった-forms require past time
    existence = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)(?P<clock>(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?(?:に|から))?(?P<topic>[^を、。が]{1,15}?)が(?:[0-9０-９一二三四五六七八九十]+(?:つ|件|回|個)も?)?(?P<aru>あった|ありました|ある|あります)(?:の)?。?", normalized)
    if not existence:
        # bare day-of-month existence (`28日は発表がある`): the ある/あった anchor makes the
        # date reading unambiguous here — a duration never takes が+ある. future-directed
        # month inference mirrors the copula-plan frame
        existence_bare = re.fullmatch(r"(?P<day>[0-9]{1,2}|[一二三四五六七八九十]{1,3})日(?:は)?(?P<topic>[^を、。が]{1,15}?)が(?P<aru>ある|あります)(?:の)?。?", normalized)
        if existence_bare:
            day_number = parse_count_text(existence_bare.group("day"))
            if day_number is None or not 1 <= day_number <= 31:
                return None
            today = current_date()
            month = today.month + (1 if day_number < today.day else 0)
            if month > 12:
                month = 1
            inferred = str(month) + "月" + str(day_number) + "日"
            existence_topic_bare = existence_bare.group("topic")
            if existence_topic_bare.endswith("の予約") and len(existence_topic_bare) > 3:
                existence_topic_bare = existence_topic_bare[:-3]
            return existence_topic_bare, inferred + existence_bare.group("topic") + "が" + existence_bare.group("aru")
    if existence:
        future = is_future_write_time(existence.group("time"))
        # bare weekdays are tense-directed: the verb form carries the direction
        # (`金曜飲み会ある` = coming friday, `金曜飲み会あった` = last friday)
        if re.fullmatch(r"[月火水木金土日]曜(?:日)?(?:に)?", existence.group("time")):
            future = existence.group("aru") in ("ある", "あります")
        if existence.group("aru") in ("ある", "あります") and not future:
            return None
        if existence.group("aru") in ("あった", "ありました") and future:
            return None
        existence_topic = existence.group("topic")
        # から-initial topics are source-particle fusion ( -> ),
        # never a noun — same guard as canonical_event_topic, applied locally because this
        # frame does not route through it
        if existence_topic.startswith("から") and not existence_topic.startswith(("からあげ", "からし", "からすみ", "から揚げ")):
            return None
        if existence_topic.endswith("の予約") and len(existence_topic) > 3:
            existence_topic = existence_topic[:-3]
        # leading adjunct fusion — same class the が-drop frame already extracts
        # (`授業で漢字のテストがあった` fused `授業で` into the index key, unreachable
        # by `テストあった？` while the write acked). mirror the drop-frame extraction
        existence_adjunct = ""
        full_adjunct_lead = re.match(r"^(?P<adj>[^を、。が]{1,10}(?:上がり|終わり|帰り)に|[^を、。が]{1,10}で)(?P<rest>[^を、。が]{2,})$", existence_topic)
        if full_adjunct_lead:
            existence_adjunct = full_adjunct_lead.group("adj")
            existence_topic = full_adjunct_lead.group("rest")
        if existence_adjunct:
            existence_surface = existence_adjunct + existence_topic + "が" + existence.group("aru")
            if existence.group("time"):
                existence_surface = canonical_time_word(existence.group("time"), future=future) + existence_surface
            return existence_topic, existence_surface
        return existence_topic, canonicalize_surface_time(normalized, existence.group("time"), future)
    # positive existence が-drop (`昨日会議あった`/`ミーティングあった`): casual drops が the same
    # way as the contraction frames. canonicalize to the identical が-full surface — the
    # existence matcher/query machinery (including the negative-memory echo on positive
    # queries) then applies unchanged, no matcher surgery. timeless accepted like the
    # negative frame: casual past-tense あった is episodic — the habitual reading carries
    # adverbs or ん-form. guards: len>=2 topics only (noise), 合/当-ending topics rejected —
    # `巡り合った`/`思い当たった` are compound verbs (met/realized), not existence
    existence_drop = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)?(?P<topic>[^を、。が]{2,15}?)(?P<aru>あった|ありました|ある|あります)(?:の)?。?", normalized)
    if existence_drop and existence_drop.group("topic").endswith(("合", "当", "出")):
        existence_drop = None
    if existence_drop:
        drop_time = existence_drop.group("time")
        drop_future = bool(drop_time) and is_future_write_time(drop_time)
        if drop_time and re.fullmatch(r"[月火水木金土日]曜(?:日)?(?:に)?", drop_time):
            drop_future = existence_drop.group("aru") in ("ある", "あります")
        if existence_drop.group("aru") in ("あった", "ありました") and drop_future:
            return None
        # present-form が-drop (`来週の金曜に飲み会ある`): only meaningful as a future plan —
        # timeless/past present ある is habitual or state ambiguity, honest-None
        if existence_drop.group("aru") in ("ある", "あります") and not drop_future:
            return None
        existence_drop_topic = existence_drop.group("topic")
        # leading adjunct fusion (`駅で事故あった`/`仕事終わりに飲み会あった`): the topic charset
        # allows で/に, so place/temporal adjuncts fuse into the index key — the echo is
        # truthful but a plain `事故あった？` query can never reach it (unreachable memory,
        # user-visible lying-by-omission). extract the adjunct into the canonical prefix like
        # the occurrence frame's place-lead handling, keeping the index key the bare noun
        existence_drop_adjunct = ""
        adjunct_lead = re.match(r"^(?P<adj>[^を、。が]{1,10}(?:上がり|終わり|帰り)に|[^を、。が]{1,10}で)(?P<rest>[^を、。が]{2,})$", existence_drop_topic)
        if adjunct_lead:
            existence_drop_adjunct = adjunct_lead.group("adj")
            existence_drop_topic = adjunct_lead.group("rest")
        # leading clock fusion (`昨日9時にミーティングあった` indexed under `9時にミーティング`
        # — unreachable by topic query, and clock corrections stranded the stale fused key).
        # the clock is a time adjunct, never part of the noun: move it into the surface prefix
        clock_lead = re.match(r"^(?P<clock>(?:午前|午後)?[0-9０-９]+時(?:半)?(?:頃|ごろ)?(?:に|から|まで)?)(?P<rest>[^を、。が]{2,})$", existence_drop_topic)
        if clock_lead:
            existence_drop_adjunct = clock_lead.group("clock") + existence_drop_adjunct
            existence_drop_topic = clock_lead.group("rest")
        existence_drop_surface = existence_drop_adjunct + existence_drop_topic + "が" + existence_drop.group("aru")
        if drop_time:
            existence_drop_surface = canonical_time_word(drop_time, future=drop_future) + existence_drop_surface
        return existence_drop_topic, existence_drop_surface
    # negative existence (`昨日卵がなかった`/`卵もなかった`): unlike positive あった the negative
    # past is unambiguously episodic even timeless (no habitual reading), so the time word is
    # optional. も is the additive variant of the same statement. present ない is a current
    # state, not an episodic memory — deliberately unsupported
    # casual negative existence often drops が for concrete availability/resource nouns
    # (`在庫なかった`/`時間なかった`). unlike open morphology, this closed noun list cannot
    # collide with godan negative verbs (`行かなかった`)
    existence_negative_drop = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")?(?P<topic>商品|在庫|材料|卵|牛乳|パン|水|お金|時間|人手|席|休み|お休み)(?P<negative>なかった|ありませんでした)(?:の)?。?", normalized)
    if existence_negative_drop and not is_future_time_word(existence_negative_drop.group("time") or ""):
        topic = existence_negative_drop.group("topic")
        event = canonical_time_word(existence_negative_drop.group("time") or "") + topic + "が" + existence_negative_drop.group("negative")
        return topic, event
    existence_negative = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")?(?P<topic>[^を、。がは]{1,15}?)(?:が|も|は)(?P<negative>なかった|ありませんでした)(?:の)?。?", normalized)
    # ぐ-godan negative stems (`泳がなかった` = did not swim) collide with the が-particle
    # reading exactly. they are verb fragments, never existence topics — reject here so the
    # negative-event parser can claim supported forms and unsupported ones fall honestly
    if existence_negative and (
        existence_negative.group("topic") in ("泳", "騒", "脱", "注", "磨", "嗅")
        or re.search(EVENT_QUANTITY_CORE + r"(?:泳|騒|脱|注|磨|嗅)$", existence_negative.group("topic"))
        or (existence_negative.group("topic").endswith(("泳", "騒", "脱", "注", "磨", "嗅")) and re.search(r"[とでてに]", existence_negative.group("topic")))
    ):
        existence_negative = None
    if existence_negative:
        negative_time = existence_negative.group("time")
        if negative_time and is_future_write_time(negative_time):
            return None
        if negative_time:
            return existence_negative.group("topic"), canonicalize_surface_time(normalized, negative_time, False)
        return existence_negative.group("topic"), normalized
    # money-arrival が-drop (`給料入った`/`ボーナス入った`): without the lexicon the movement
    # ni-drop steals these into `給料に入った` — nonsense (salary is not a building). money
    # nouns are never movement destinations, so the lexicon keeps the frame unambiguous
    money_arrival_drop = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>給料|ボーナス|振込|入金|配当|還付金)(?P<verb>入った|入りました)(?:の)?。?", normalized)
    if money_arrival_drop:
        money_time = money_arrival_drop.group("time")
        if money_time and is_strictly_future_write_time(money_time):
            return None
        money_surface = money_arrival_drop.group("topic") + "が" + money_arrival_drop.group("verb")
        if money_time:
            money_surface = canonical_time_word(money_time) + money_surface
        return money_arrival_drop.group("topic"), money_surface
    # release が-drop (`続編出た`/`新刊出た`/`ガチャでレア出た`): `出た` is movement-heavy so a
    # generic frame is unsafe — but release nouns are never movement destinations nor symptom
    # nouns, so the lexicon keeps the frame unambiguous. canonical `Xが出た`
    release_drop = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>続編|新刊|新曲|アルバム|シングル|レア|宿題|成績|結果)(?P<verb>出た|出ました)(?:の)?。?", normalized)
    if release_drop:
        release_time = release_drop.group("time")
        if release_time and is_strictly_future_write_time(release_time):
            return None
        release_surface = release_drop.group("topic") + "が" + release_drop.group("verb")
        if release_time:
            release_surface = canonical_time_word(release_time) + release_surface
        return release_drop.group("topic"), release_surface
    # negative weather/emergence (`昨日雨降らなかった`/`熱が出なかった`): "it did not rain /
    # the fever never came" are episodic negative facts — the positive-only frames above cannot
    # canonicalize them and the generic negative-occurrence machinery cannot host 降った/出た
    # (movement collision), so the noun lexica do the safety work here too. surfaces store the
    # negative verbatim with canonical が; negative yes/no echo is memory-guided surface match
    negative_weather_drop = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>雨|雪|雷|霧|嵐|雹|霜|台風|地震)(?P<particle>が)?(?P<verb>降らなかった|降りませんでした|やまなかった|やみませんでした|積もらなかった|積もりませんでした|鳴らなかった|鳴りませんでした|吹かなかった|吹きませんでした|来なかった|来ませんでした)(?:の)?。?", normalized)
    if negative_weather_drop:
        negative_weather_time = negative_weather_drop.group("time")
        if negative_weather_time is None or is_strictly_future_write_time(negative_weather_time) or is_future_write_time(negative_weather_time):
            return None
        negative_weather_surface = negative_weather_drop.group("topic") + "が" + negative_weather_drop.group("verb")
        return negative_weather_drop.group("topic"), canonical_time_word(negative_weather_time) + negative_weather_surface
    negative_emergence_drop = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>熱|鼻水|咳|せき|汗|痰|湿疹|蕁麻疹|くしゃみ|めまい|アレルギー)(?P<particle>が)?(?P<verb>出なかった|出ませんでした)(?:の)?。?", normalized)
    if negative_emergence_drop:
        negative_emergence_time = negative_emergence_drop.group("time")
        if negative_emergence_time is None or is_strictly_future_write_time(negative_emergence_time) or is_future_write_time(negative_emergence_time):
            return None
        negative_emergence_surface = negative_emergence_drop.group("topic") + "が" + negative_emergence_drop.group("verb")
        return negative_emergence_drop.group("topic"), canonical_time_word(negative_emergence_time) + negative_emergence_surface
    # weather/occurrence が-drop (`雨降った`/`雪やんだ`/`台風来た`): casual Japanese drops が for
    # weather nouns constantly. the noun lexicon keeps this unambiguous (these nouns are never
    # verb stems), and it must run before the ni-drop shortcut or `台風来た` misfiles as
    # movement INTO the typhoon. canonicalized with が so retrieval matches the が-marked writes
    weather_drop = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>雨|雪|雷|霧|嵐|雹|霜|台風|地震|虹|初雪)(?P<verb>降った|降りました|降りた|降ってきた|降ってきました|降ってた|降っていた|やんだ|やみました|やんでた|積もった|積もりました|積もってた|鳴った|鳴りました|鳴ってた|吹いた|吹きました|吹いてた|出た|出ました|来た|来ました|あった|ありました|起きた|起きました)(?:の)?。?", normalized)
    if weather_drop:
        weather_time = weather_drop.group("time")
        if weather_time and is_strictly_future_write_time(weather_time):
            return None
        weather_surface = weather_drop.group("topic") + "が" + weather_drop.group("verb")
        if weather_time:
            weather_surface = canonical_time_word(weather_time) + weather_surface
        return weather_drop.group("topic"), weather_surface
    # symptom-emergence が-drop (`熱出た`/`鼻水出た`/`咳出た`): same casual が-drop as weather,
    # but 出た is also a movement verb (`家を出た`) so the noun lexicon does the safety work —
    # emergence nouns are never places or objects of movement, keeping the frame unambiguous
    emergence_drop = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>熱|鼻水|咳|せき|汗|痰|湿疹|蕁麻疹|くしゃみ|めまい|アレルギー)(?P<verb>出た|出ました)(?:の)?。?", normalized)
    if emergence_drop:
        emergence_time = emergence_drop.group("time")
        if emergence_time and is_strictly_future_write_time(emergence_time):
            return None
        emergence_surface = emergence_drop.group("topic") + "が" + emergence_drop.group("verb")
        if emergence_time:
            emergence_surface = canonical_time_word(emergence_time) + emergence_surface
        return emergence_drop.group("topic"), emergence_surface
    # nominalized-event が-drop (`いいことあった`/`変なことあった`): こと-final nominals are
    # never movement objects, so the suffix alone keeps the frame unambiguous — same safety
    # shape as the weather/emergence lexica. canonicalized with が like the explicit writes
    koto_drop = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>[^をはがにへ？\s、。]{1,10}こと)(?P<verb>あった|ありました)(?:の)?。?", normalized)
    if koto_drop:
        koto_time = koto_drop.group("time")
        if koto_time and is_strictly_future_write_time(koto_time):
            return None
        koto_surface = koto_drop.group("topic") + "が" + koto_drop.group("verb")
        if koto_time:
            koto_surface = canonical_time_word(koto_time) + koto_surface
        return koto_drop.group("topic"), koto_surface
    # composite verbs (`本読み返した`/`メール見直した`/`薬飲み忘れた`): the stem is part of the
    # fixed action string, so the topic boundary is unambiguous — unlike open morphology. this
    # frame must run BEFORE occurrence/wo-drop: those lexica contain the short final verbs
    # (`終わった`/`直した`/`忘れた`) and greedily fuse the stem into the topic (`本読み`+`終わった`),
    # the composite register-miss corruption class. only enumerated composites are supported;
    # unlisted ones still corrupt (honest fix needs a stem lexicon — design-level, see research-log)
    composite = re.fullmatch(
        r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>[^をはが？\s、。]{1,15}?)(?P<verb>こぼしました|こぼした|引き出しました|引き出した|返品しました|返品した|振り込みました|振り込んだ|読み返しました|読み返した|読み終わりました|読み終わった|見直しました|見直した|やり直しました|やり直した|かけ直しました|かけ直した|書き直しました|書き直した|作り直しました|作り直した|聞き返しました|聞き返した|言い直しました|言い直した|飲み忘れました|飲み忘れた|やり忘れました|やり忘れた|見忘れました|見忘れた|聞き忘れました|聞き忘れた|読み忘れました|読み忘れた|持ち忘れました|持ち忘れた|取り忘れました|取り忘れた|食べ過ぎました|食べ過ぎた|飲み過ぎました|飲み過ぎた|歌いすぎました|歌いすぎた|歌い過ぎました|歌い過ぎた|見すぎました|見すぎた|見過ぎました|見過ぎた|食べきりました|食べきった|食べ切りました|食べ切った|飲みきりました|飲みきった|飲み切りました|飲み切った|読みきりました|読みきった|読み切りました|読み切った|見きりました|見きった|見切りました|見切った|書ききりました|書ききった|書き切りました|書き切った|やりきりました|やりきった|やり切りました|やり切った|使いきりました|使いきった|使い切りました|使い切った|読みすぎました|読みすぎた|読み過ぎました|読み過ぎた|聞きすぎました|聞きすぎた|聞き過ぎました|聞き過ぎた|書きすぎました|書きすぎた|書き過ぎました|書き過ぎた|使いすぎました|使いすぎた|使い過ぎました|使い過ぎた|やりすぎました|やりすぎた|やり過ぎました|やり過ぎた|食べすぎました|食べすぎた|飲みすぎました|飲みすぎた|食べ終わりました|食べ終わった|飲み終わりました|飲み終わった|見終わりました|見終わった|買い忘れました|買い忘れた|買い足しました|買い足した|出し忘れました|出し忘れた|炊き忘れました|炊き忘れた|消し忘れました|消し忘れた|閉め忘れました|閉め忘れた|締め忘れました|締め忘れた|かけ忘れました|かけ忘れた|止め忘れました|止め忘れた|入れ忘れました|入れ忘れた|差し忘れました|差し忘れた|切り忘れました|切り忘れた|言い忘れました|言い忘れた|書き忘れました|書き忘れた|送り忘れました|送り忘れた|払い忘れました|払い忘れた|返し忘れました|返し忘れた|置き忘れました|置き忘れた|買い損なました|買い損なった|見損なました|見損なった|聞き損なました|聞き損なった|話し損なました|話し損なった|かけ損なました|かけ損なった|取り損なました|取り損なった|落とし損なました|落とし損なった|乗り損なました|乗り損なった|言い損なました|言い損なった|書き損なました|書き損なった|送り損なました|送り損なった|焼きすぎました|焼きすぎた|焼き過ぎました|焼き過ぎた|沸かしすぎました|沸かしすぎた|沸かし過ぎました|沸かし過ぎた|茹ですぎました|茹ですぎた|茹で過ぎました|茹で過ぎた|見始めました|見始めた|読み始めました|読み始めた|弾き始めました|弾き始めた|書き始めました|書き始めた|食べ始めました|食べ始めた|飲み始めました|飲み始めた|話し始めました|話し始めた|歌い始めました|歌い始めた|作り始めました|作り始めた|使い始めました|使い始めた|言いかけました|言いかけた|やりかけました|やりかけた|食べかけました|食べかけた|読みかけました|読みかけた|書きかけました|書きかけた|飲みかけました|飲みかけた|作りかけました|作りかけた|聞き逃しました|聞き逃した|言い逃しました|言い逃した|干し直しました|干し直した|洗い直しました|洗い直した|買い直しました|買い直した|聞き間違えました|聞き間違えた|見間違えました|見間違えた|書き間違えました|書き間違えた|言い間違えました|言い間違えた|読み間違えました|読み間違えた|飲み間違えました|飲み間違えた|押し間違えました|押し間違えた|送り間違えました|送り間違えた|取り間違えました|取り間違えた|数え間違えました|数え間違えた|乗り間違えました|乗り間違えた|乗り過ごしました|乗り過ごした|寝過ごしました|寝過ごした|乗り換え間違えました|乗り換え間違えた|間違えました|間違えた)(?:の)?。?",
        normalized,
    )
    if composite:
        composite_time = composite.group("time")
        if composite_time and is_strictly_future_write_time(composite_time):
            return None
        # time-as-topic (`昨日食べすぎた` backtracks into time=None/topic=`昨日`): skip the
        # frame rather than hard-rejecting — the objectless compound IS registered in the
        # intransitive frame downstream, and a hard None here killed those legit parses.
        # genuine mismatches end honest-None anyway since no later frame claims them.
        # same pattern as the occurrence frame below (#598 regression ent582)
        if re.fullmatch(EVENT_TIME_PATTERN, composite.group("topic")):
            composite = None
        # bare objectless compound (`見間違えた`/`聞き間違えた`): the lazy topic backtracks into
        # stem+間違えた because the composite alternation also carries the bare tail verb —
        # same exact concatenation test as the drop-wo guard: a real object input never
        # concatenates to a registered verb
        if composite and (composite.group("topic") + composite.group("verb")) in DROP_WO_COMPOUND_GUARD_SET:
            return None
        # leading place adjunct (`ATMでお金引き出した`/`コンビニでお金引き出した`): で is not
        # in the topic charset's exclusion set, so the place fuses into the topic — canonical
        # `ATMでお金を引き出した` is nonsense (ATM-money) indexed under an unreachable key.
        # same extraction as the occurrence frame: canonical keeps the adjunct verbatim
        composite_place = ""
        composite_raw_topic = composite.group("topic") if composite else ""
        # leading extent/manner fusion: `3ページ読み終わった`/`全部読み終わった`/`ゆっくり読み終わった`
        # bind the extent or adverb as the object — junk keys unreachable by any natural
        # query, and the を-insertion surface (`全部を読み終わった`) is nonsense. an extent
        # can never be the object of a completion verb. strip the leading segment: when a
        # real object noun remains it owns the topic; when nothing remains the object is
        # unstated and the write is honest-None rather than a lying ack
        if composite is not None and composite_raw_topic:
            composite_qty_lead = re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度|人前|時間半|時間|分間|分半|杯|分|週間|日間|ヶ月間|か月間|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|匹|本|冊|枚|丁|袋|曲|羽|頭|台|軒|隻|足|話|ページ|章|巻|行|つ|種類|キロ|センチ)|^(?:全部|半分|少し|ちょっと)", composite_raw_topic)
            if composite_qty_lead:
                composite_raw_topic = composite_raw_topic[len(composite_qty_lead.group(0)):]
        if composite is not None and composite_raw_topic:
            for composite_adverb in ("ちゃんと", "しっかり", "ゆっくり", "たくさん", "いっぱい", "早く", "速く", "遅く", "もっと", "ずっと", "よく", "まず", "めっちゃ", "超", "軽く", "激しく", "強く", "弱く", "長く", "短く", "深く", "浅く", "高く", "優しく", "厳しく", "楽しく", "嬉しく", "悲しく", "寂しく", "苦しく", "悔しく", "怖く", "忙しく"):
                if composite_raw_topic.startswith(composite_adverb) and len(composite_raw_topic) > len(composite_adverb):
                    composite_raw_topic = composite_raw_topic[len(composite_adverb):]
                    break
        # trailing count fusion (`漫画3冊読み終わった` → topic `漫画3冊`): the count is real
        # semantic content but the composite frame has no count metadata path — stripping
        # it would drop meaning, keeping it leaves a junk key. honest-None until the count
        # architecture reaches composite frames
        if composite is not None and composite_raw_topic and re.search(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:匹|本|冊|枚|個|杯|曲|羽|頭|台|軒|隻|足|話|ページ|章|巻|行|丁|袋|つ)$", composite_raw_topic):
            return None
        # extent-only topic: stripping left nothing — the object is unstated, honest-None
        if composite is not None and not composite_raw_topic and composite.group("topic"):
            return None
        composite_place_lead = re.match(r"^(?P<place>[^をはがにへで？\s、。]{1,10}?)で(?P<rest>[^で].*)$", composite_raw_topic)
        if composite_place_lead:
            composite_place = composite_place_lead.group("place") + "で"
            composite_raw_topic = composite_place_lead.group("rest")
        composite_topic = canonical_event_topic(composite_raw_topic) if composite else None
        if composite and composite_topic is not None:
            composite_surface = composite_topic + "を" + composite_place + composite.group("verb")
            if composite_time:
                composite_surface = canonical_time_word(composite_time) + composite_surface
            return composite_topic, composite_surface
    # missed-transport compound (`電車乗り遅れた`/`終電乗り遅れた`): 遅れた is in the occurrence
    # verb lexicon, so without this frame the occurrence regex backtracks into topic `電車乗り`
    # and canonicalizes the nonsense `電車乗りが遅れた`. 乗り遅れる is a single compound verb;
    # the vehicle noun is the object of 乗り, canonical particle に. bare `乗り遅れた` indexes
    # under the verb stem like other bare intransitives (`負けた`)
    noriokure = re.fullmatch(
        r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>[^をはがにへ？\s、。]{0,15}?)(?:に)?(?P<verb>乗り遅れた|乗り遅れました|乗り遅れてない|乗り遅れていない)(?:の)?。?",
        normalized,
    )
    if noriokure:
        if noriokure.group("time") and is_strictly_future_write_time(noriokure.group("time")):
            return None
        noriokure_topic = noriokure.group("topic")
        if re.fullmatch(EVENT_TIME_PATTERN, noriokure_topic):
            noriokure_topic = ""
        noriokure_negative = noriokure.group("verb") in ("乗り遅れてない", "乗り遅れていない")
        noriokure_time = noriokure.group("time") or ""
        if not noriokure_topic:
            noriokure_topic = "乗り遅れ"
            return (noriokure_topic, noriokure_time + noriokure.group("verb"))
        canonical_verb = "乗り遅れてない" if noriokure_negative else "乗り遅れた"
        return (noriokure_topic, noriokure_time + noriokure_topic + "に" + canonical_verb)

    # occurrence intransitives (`桜が咲いた`/`宿題終わった`/`風邪治った`/`試験に受かった`): the verb
    # lexicon is strictly intransitive, so the noun is unambiguously the subject — particle
    # optional in casual speech. canonical particle is verb-class dependent: が for
    # occurrence/change, に for attainment (`受かった`/`間に合った`). 落ちた is deliberately
    # excluded: falling-object reading takes が but exam-fail takes に and they cannot be
    # distinguished without semantics
    occurrence = re.fullmatch(
        r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<particle>が|に)?(?P<verb>咲いた|咲きました|終わった|終わりました|終わってない|終わっていない|治った|治りました|生まれた|生まれました|死んだ|死にました|亡くなった|亡くなりました|なくなった|なくなりました|壊れた|壊れました|壊れてた|壊れていた|固まった|固まりました|消えた|消えました|消えてた|消えていた|消えてない|消えていない|間に合ってない|間に合っていない|残ってない|残っていない|止まった|止まりました|止まってた|止まっていた|止まってない|止まっていない|止んだ|止みました|止んでない|止んでいない|片付いてない|片付いていない|売り切れた|売り切れました|売り切れてない|売り切れていない|切れた|切れました|腫れた|腫れました|枯れた|枯れました|乾いた|乾きました|乾いてない|乾いていない|沸いた|沸きました|沸いてない|沸いていない|治ってない|治っていない|効いてない|効いていない|遅れた|遅れました|遅れてた|遅れていた|落ちた|落ちました|詰まった|詰まりました|割れた|割れました|折れた|折れました|効いた|効きました|治まった|治まりました|治まってない|治まっていない|貯まってない|貯まっていない|見つかってない|見つかっていない|決まってない|決まっていない|立ち直ってない|立ち直っていない|立ち直った|立ち直りました|直った|直りました|直ってない|直っていない|届いた|届きました|届いてない|届いていない|発送された|発送されました|盗まれた|盗まれました|引き落とされた|引き落とされました|返金された|返金されました|見つかった|見つかりました|増えた|増えました|減った|減りました|かかった|かかりました|貯まった|貯まりました|始まった|始まりました|始まってない|始まっていない|鳴った|鳴りました|荒れた|荒れました|腐った|腐りました|腐ってた|腐っていた|余った|余りました|残った|残りました|残ってた|残っていた|散らかった|散らかりました|片付いた|片付きました|受かった|受かりました|間に合った|間に合いました|決まった|決まりました|釣れた|釣れました|繋がった|繋がりました|繋がってない|繋がっていない|できた|できました|できてない|できていない|パンクした|パンクしました|故障した|故障しました|迷った|迷いました|集まった|集まりました|来てない|来ていない|混んだ|混みました|混んでた|混んでいた|倒れた|倒れました|泊まった|泊まりました|焦げた|焦げました|炊けた|炊けました|はまった|はまりました|当たった|当たりました|吠えた|吠えました|吐いた|吐きました|鳴いた|鳴きました|漏れた|漏れました|溢れた|溢れました|こぼれた|こぼれました|逃げた|逃げました|勝った|勝ちました|負けた|負けました|下がった|下がりました|下がってない|下がっていない|立ち上がってない|立ち上がっていない|立ち上がった|立ち上がりました|浮き上がった|浮き上がりました|舞い上がった|舞い上がりました|持ち上がった|持ち上がりました|駆け上がった|駆け上がりました|這い上がった|這い上がりました|積み上がった|積み上がりました|組み上がった|組み上がりました|出来上がってない|出来上がっていない|出来上がった|出来上がりました|仕上がってない|仕上がっていない|仕上がった|仕上がりました|上がった|上がりました|上がってない|上がっていない|暮れた|暮れました|昇った|昇りました|解けた|解けました|凍った|凍りました|見えた|見えました)(?:の)?。?",
        normalized,
    )
    if occurrence:
        occurrence_time = occurrence.group("time")
        if occurrence_time and is_strictly_future_write_time(occurrence_time):
            return None
        # bare-verb inputs (`昨日終わった` with no subject noun) backtrack the regex into
        # time-as-topic — `昨日が終わった` fabricates nonsense. skip the occurrence frame
        # rather than rejecting outright: later frames (intransitive verb-stem topics like
        # bare `負けた`) may still parse the input truthfully, and a hard return None here
        # would kill those pre-existing paths (#598 regression ent582)
        if re.fullmatch(EVENT_TIME_PATTERN, occurrence.group("topic")):
            occurrence = None
        # `出来てない` kanji negative — same single-word split as the ni-drop guard: topic
        # 出+が+来てない concatenates the negative of できる, never "out-comes"
        if occurrence and occurrence.group("topic") == "出" and occurrence.group("verb").startswith("来"):
            occurrence = None
        # companion-fusion capture (`母と混んだ` → `母とが混んだ`): a topic ending in a bare
        # case particle is the companion/marked adjunct fused into the subject slot — the
        # canonical が-insertion is ungrammatical (`母とが`). nouns never end in bare と/で/も,
        # so skip the occurrence frame and let the intransitive/adjunct paths own the input
        if occurrence and occurrence.group("topic").endswith(("と", "で", "も", "や")):
            occurrence = None
        # i-adjective false split (`昨日暖かかった` -> topic `暖` + verb `かかった`): the
        # adjective lexicon owns these surface forms (adj_state lists 暖かかった/温かかった),
        # but occurrence runs first and かかった IS in its verb lexicon — the memory indexed
        # under a non-word fragment, unreachable by any natural query. whenever topic+verb
        # concatenated is a lexicon i-adjective past, the adjective frame owns the input
        if occurrence and occurrence.group("verb") in ("かかった", "かかりました") and (occurrence.group("topic") + occurrence.group("verb")) in (
            "暖かかった", "温かかった", "柔らかかった", "滑らかかった", "平らかかった", "穏やかかった",
            "暖かかりました", "温かかりました", "柔らかかりました", "滑らかかりました", "平らかかりました", "穏やかかりました",
        ):
            occurrence = None
    if occurrence:
        # `昨日の試合勝った`: the の links the time word to the noun, it is not part of the
        # topic — keeping it would index under `の試合` and deny the natural `試合勝った？` query
        occurrence_topic = occurrence.group("topic")
        if occurrence.group("time") and occurrence_topic.startswith("の"):
            occurrence_topic = occurrence_topic[1:]
        # mid-position completion adverbs fuse into the topic (`風邪やっと治った` — the lead
        # strip only covers string-start position). the adverb is emphasis, not part of the
        # subject; bare-adverb inputs (`やっと治った` with no subject noun) strip to empty and
        # fall through honestly
        occurrence_topic = re.sub(r"(?:やっと|ようやく|ついに|遂に|結局)$", "", occurrence_topic)
        if not occurrence_topic:
            occurrence = None
        # manner/quantity adverbs are never occurrence subjects — `ゆっくりできた` backtracks
        # into topic `ゆっくり` and canonicalizes the nonsense `ゆっくりができた`
        if canonical_event_topic(occurrence_topic) is None:
            occurrence = None
        # bare compound-verb steal, occurrence edition (`出来上がった` -> topic `出来`+`上がった`
        # nonsense `出来が上がった`; `やり終わった` -> `やりが終わった`): the concatenation test is
        # exact — a real subject input (`仕事仕上がった`) never concatenates to a bare verb
        # particle-marked inputs are explicit user constructions, never the bare-compound
        # split corruption: `道に迷った` (got lost — correct ni-marked) concatenates to the
        # same guard surface as the corrupting bare `道迷った` but is legitimate
        if occurrence and not occurrence.groupdict().get("particle") and (occurrence.group("topic") + occurrence.group("verb")) in OCCURRENCE_COMPOUND_GUARD_SET:
            occurrence = None
        # exam-noun + 落ちた is attainment-failure (`試験落ちた` = failed the exam), not an
        # occurrence — canonicalizing to `試験が落ちた` echoes nonsense japanese. fall through
        if occurrence and occurrence.group("verb") in ("落ちた", "落ちました") and occurrence_topic in ("試験", "検定", "受験", "テスト", "入試"):
            occurrence = None
        # compound-verb fusion guard (`売り切れた`): 売り切れる is one compound verb — when a
        # valid compound segmentation exists the lazy topic already wins it, so a topic still
        # ending in 売り means bare 切れた matched and invented a 売り subject (`売りが切れた`
        # is nonsense). no real noun ending in 売り combines with 切れる
        if occurrence and occurrence.group("verb") in ("切れた", "切れました") and (occurrence_topic.endswith("売り") or occurrence_topic.endswith("品")):
            occurrence = None
        # measure-complement fusion (`ベンチプレス60kg上がった`): the weight/score is a measure
        # complement, never part of the subject — fused into the topic it produces the nonsense
        # canonical `ベンチプレス60kgが上がった` and an index key no query can reach (write-ack
        # corruption). measure complements have no truthful representation in the occurrence
        # frame, so honest-None beats corruption. narrow unit set keeps real noun topics safe
        if occurrence and re.search(r"[0-9０-９]+(?:kg|キロ|キログラム|g|グラム|点|cm|センチ|m|メートル|歳|倍)$", occurrence_topic):
            occurrence = None
        # leading manner-adverb fusion (`強く泳ぎ終わった`/`ゆっくり読み終わった` → topic
        # `強く泳ぎ`/`ゆっくり読み`): the adverb-led completion compound has no object —
        # the stem is the completion's subject — but the fused key is unreachable by any
        # natural query while the write acks. occurrence subjects are nouns and never
        # begin with a ku-form manner adverb, so the lead is decisive; the manner nuance
        # has no representation in this frame — honest-None beats the lying key
        if occurrence:
            for occurrence_adverb in ("ちゃんと", "しっかり", "ゆっくり", "たくさん", "いっぱい", "早く", "速く", "遅く", "もっと", "ずっと", "よく", "めっちゃ", "軽く", "激しく", "強く", "弱く", "長く", "短く", "深く", "浅く", "高く"):
                if occurrence_topic.startswith(occurrence_adverb) and len(occurrence_topic) > len(occurrence_adverb):
                    occurrence = None
                    break
    if occurrence:
        # leading place adjunct (`コンビニで荷物が届いた`): で is not in the topic charset's
        # exclusion set, so the place fuses into the topic and the memory indexes under a key
        # no query can oracle — unreachable memory behind a false ack. extract the place into
        # the canonical adjunct slot instead: the parts machinery keys adjunct-in-action the
        # same way as object events (`お金を友達に貸した`), so echo keeps working
        occurrence_place = ""
        place_lead = re.match(r"^(?P<place>[^をはがにへで？\s、。]{1,10}?)で(?P<rest>[^で].*)$", occurrence_topic)
        if place_lead:
            occurrence_place = place_lead.group("place") + "で"
            occurrence_topic = place_lead.group("rest")
            if canonical_event_topic(occurrence_topic) is None:
                occurrence = None
        # te-chain fusion (`スマホ落として画面割れた`): the first verb's te-form fuses into the
        # occurrence subject — topic `スマホ落として画面` is unreachable by any natural query
        # (the canonical is verbatim-truthful, but the index key is garbage — unreachable
        # memory behind a false ack). same guard as the drop-wo frame; multi-event schema is
        # unsupported, so reject into honest fallback. must run AFTER the place extraction:
        # the で of a legitimate place-infix (`amazonで包みが届いた`) is medial too, and
        # extraction removes it before this check
        if occurrence and re.search(r"[^てで][てで].", occurrence_topic):
            occurrence = None
        # adjunct-led compound fusion, post-extraction edition (`家で読み終わった` /
        # `一人で食べ終わった` → scrambled nonsense surface `読みが家で終わった`): the bare
        # exact-concat guard runs on the RAW topic (`家で読み`) and misses; place extraction
        # strips the adjunct only afterwards. re-apply the concatenation guard on the peeled
        # topic — the stem+verb compound is visible only now. genuine place+occurrence
        # (`コンビニで荷物が届いた`) never concatenates into a registered compound stem
        if occurrence and not occurrence.groupdict().get("particle") and (occurrence_topic + occurrence.group("verb")) in OCCURRENCE_COMPOUND_GUARD_SET:
            occurrence = None
    # quantities are never occurrence subjects — `通勤で1時間かかった` is a duration statement,
    # not an event whose subject is `1時間`; indexing under the quantity is an unreachable
    # garbage topic behind a false ack. must run AFTER the place extraction: pre-extraction
    # the topic still carries the place prefix and the fullmatch never fires
    if occurrence and re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分|日間|日|週間|か月|ヶ月|年|キロメートル|キロ|メートル|回)", occurrence_topic):
        occurrence = None
    if occurrence:
        attainment = occurrence.group("verb") in ("受かった", "受かりました", "間に合った", "間に合いました", "勝った", "勝ちました", "負けた", "負けました")
        # an explicit input particle is part of the meaning — `床に落ちた` (fell onto the
        # floor) canonicalized with forced が inverts the meaning into nonsense `床が落ちた`
        # (the floor fell) — a lying-class corruption. preserve the user's particle; only
        # contractions (no particle written) take the per-verb-class default
        # location-complement verbs (`ホテルに泊まった`/`渋滞にはまった`) also take に: the
        # contraction default が inverts the meaning (`ホテルが泊まった` — the hotel stayed??)
        ni_complement = occurrence.group("verb") in ("泊まった", "泊まりました", "はまった", "はまりました")
        occurrence_particle = occurrence.group("particle") or ("に" if (attainment or ni_complement) else "が")
        # cost-amount fusion (`交通費1000円かかった` -> topic `交通費1000円` — unreachable
        # memory, write-ack lying): the amount is never part of the purpose noun. split it
        # into a pre-verb quantity infix — `交通費が1000円かかった` is grammatical and
        # meaning-preserving. bare `1000円かかった` keeps the legacy amount-as-topic shape
        occurrence_amount = ""
        if occurrence.group("verb") in ("かかった", "かかりました"):
            amount_split = re.match(r"^(?P<purpose>[^0-9一二三四五六七八九十][^をはがにへ？\s、。]{1,}?)(?P<amount>(?:[0-9]+|[一二三四五六七八九十])(?:万)?円)$", occurrence_topic)
            if amount_split:
                occurrence_topic = amount_split.group("purpose")
                occurrence_amount = amount_split.group("amount")
        occurrence_surface = occurrence_topic + occurrence_particle + occurrence_place + occurrence_amount + occurrence.group("verb")
        if occurrence_time:
            occurrence_surface = canonical_time_word(occurrence_time) + occurrence_surface
        return occurrence_topic, occurrence_surface
    # becoming-state (`昨日インフルなった`/`昨日先生になった`): illness/role/status changes are
    # high-frequency self-log entries. `Xなった` is a pure contraction of `Xになった` — なる
    # grammatically requires the に-complement, so the insertion is normalization rather than
    # interpretation. must run AFTER occurrence: 亡くなった/なくなった end in the same suffix
    # and would otherwise fuse (`祖父亡く`+`なった`)
    # bounded attend frame (`授業出た`/`会議に出た`): the attendance 出た takes に, never を —
    # the wo-drop machinery cannot express it, and an open topic capture would steal emergence
    # events (`熱出た`). bounded noun lexicon keeps both truthful
    attend = re.fullmatch(
        r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>授業|講義|会議|ゼミ|部活|練習|打ち合わせ|ミーティング|説明会|セミナー|マラソン|大会|試合)(?P<ni>に)?(?P<verb>出た|出ました)(?:の)?。?",
        normalized,
    )
    if attend:
        attend_time = attend.group("time")
        if attend_time and is_strictly_future_write_time(attend_time):
            return None
        attend_surface = attend.group("topic") + "に" + attend.group("verb")
        if attend_time:
            attend_surface = canonical_time_word(attend_time) + attend_surface
        return attend.group("topic"), attend_surface
    becoming = re.fullmatch(
        r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<ni>に)?(?P<verb>なった|なりました)(?:の)?。?",
        normalized,
    )
    if becoming:
        becoming_time = becoming.group("time")
        if becoming_time and is_strictly_future_write_time(becoming_time):
            return None
        if re.fullmatch(EVENT_TIME_PATTERN, becoming.group("topic")):
            becoming = None
        # compound-verb steal (`買い損なった`/`電車乗り損なった` bare): the lazy topic backtracks
        # into stem+なった even though the compound is a registered action — same exact
        # concatenation test as the drop-wo guard: a real `Xになる` topic never concatenates
        # with なった/なりました into a registered verb
        if becoming and (becoming.group("topic") + becoming.group("verb")) in DROP_WO_COMPOUND_GUARD_SET:
            becoming = None
    if becoming and canonical_event_topic(becoming.group("topic")) is not None:
        # く-final topics already carry the adverbial complement form (`寒くなった` is
        # complete as-is) — inserting に would corrupt to nonsense `寒くになった`
        becoming_comp = becoming.group("ni") or ("" if becoming.group("topic").endswith("く") else "に")
        becoming_surface = becoming.group("topic") + becoming_comp + becoming.group("verb")
        if becoming_time:
            becoming_surface = canonical_time_word(becoming_time) + becoming_surface
        return becoming.group("topic"), becoming_surface
    # negative-polarity indefinite object (`昨日何も食べなかった`): the topic is the FIXED
    # string 何も/なにも, so the action boundary is unambiguous and open capture is safe.
    # stored verbatim — no particle insertion, no semantic rewriting
    nanimo = re.fullmatch(
        r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>何も|なにも)(?P<action>[^をはがにへ？\s、。]{1,12}(?:なかった|ませんでした|ていない|てない|でいない|でない))(?:の)?。?",
        normalized,
    )
    if nanimo:
        nanimo_time = nanimo.group("time")
        if nanimo_time and is_strictly_future_write_time(nanimo_time):
            return None
        nanimo_surface = nanimo.group("topic") + nanimo.group("action")
        if nanimo_time:
            nanimo_surface = canonical_time_word(nanimo_time) + nanimo_surface
        return "何", nanimo_surface
    # habitual progressive (`毎日ジョギングしてる`/`毎朝勉強している`): habit statements are
    # high-frequency self-log entries with no episodic date. the frequency lexicon is closed
    # (毎X only — たまに/よく are degree-ambiguous) and the activity must be a noun-like
    # suru stem, so the boundary is unambiguous. stored verbatim without canonicalization —
    # no inference to specific occurrences is ever made: a habitual memory is evidence of
    # the habit, not of any single event
    habitual = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<place>[^をはがにへ？\s、。]{1,10}?で)?(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<activity>[^をはがにへ？\s、。]{1,10}?)(?P<verb>してる|している|してます|します)(?:の)?。?",
        normalized,
    )
    if habitual and canonical_event_topic(habitual.group("activity")) is not None:
        return habitual.group("activity"), normalized
    # bare-verb habitual (`毎朝走ってる`/`毎日泳いでる`): closed te-form lexicon, verbatim
    # storage, indexed under the verb stem like the intransitive frames. transitive entries
    # (食べて/飲んで) are objectless-habit readings — still verbatim, no object inference
    # object-ful variant (`毎日野菜食べてる`/`毎朝コーヒー飲んでる`): the object is captured
    # verbatim before the te-form — no particle insertion, the whole surface stays as-written.
    # indexed under the OBJECT (retrieval key — `野菜食べてる？` queries the object habit)
    habitual_object = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<place>[^をはがにへ？\s、。]{1,10}?で)?(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<object>[^をはがにへ？\s、。]{1,10}?)(?:を)?(?P<te>食べて|飲んで|読んで|聞いて|見て)る(?:の)?。?",
        normalized,
    )
    if habitual_object and len(habitual_object.group("object")) >= 2 and canonical_event_topic(habitual_object.group("object")) is not None:
        return habitual_object.group("object"), normalized
    # past habitual (`毎日走った`/`毎日映画を見た`): same design as the progressive frames —
    # stored verbatim with no inference to specific occurrences. indexed under the activity
    # stem (intransitive) or the object. negatives are excluded (`毎日走らなかった` is a
    # habit-interruption claim, different semantics); chains are impossible by shape
    past_habitual = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<action>走った|泳いだ|働いた|遊んだ|歩いた|寝た)(?:の)?。?",
        normalized,
    )
    if past_habitual:
        past_habitual_stem = {"走った": "走り", "泳いだ": "泳ぎ", "働いた": "働き", "遊んだ": "遊び", "歩いた": "歩き", "寝た": "寝"}[past_habitual.group("action")]
        return past_habitual_stem, normalized
    past_habitual_object = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<place>[^をはがにへ？\s、。]{1,10}?で)?(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<object>[^をはがにへ？\s、。]{1,10}?)を(?P<action>[^をはがにへ、。]{1,15}(?:た|だ|ました))(?:の)?。?",
        normalized,
    )
    # movement/suru past habitual (`毎日計測館に行った`/`毎日確認した`): same verbatim design —
    # both are core self-log vocabulary and the frames are unambiguous by shape
    past_habitual_movement = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<dest>[^をはがにへ？\s、。]{2,15}?)(?P<particle>に|へ)(?P<action>" + MOVEMENT_VERB_PAST + r")(?:の)?。?",
        normalized,
    )
    if past_habitual_movement:
        return past_habitual_movement.group("dest"), normalized
    past_habitual_suru = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<activity>[^をはがにへ？\s、。]{1,10}?)(?P<verb>した|しました)(?:の)?。?",
        normalized,
    )
    if past_habitual_suru and canonical_event_topic(past_habitual_suru.group("activity")) is not None:
        return past_habitual_suru.group("activity"), normalized
    if (past_habitual_object and len(past_habitual_object.group("object")) >= 2
            and canonical_event_topic(past_habitual_object.group("object")) is not None
            and not re.search(r"(なかった|ませんでした|ずに|ないで)", past_habitual_object.group("action"))):
        # canonicalize adjuncts post-object like the episodic frames (`毎日家で映画を見た` →
        # `毎日映画を家で見た`): meaning-preserving, and the pre-object place false-matches the
        # compound extraction's chain-skip (`でXを` reads as a chain connective), which would
        # silently drop the place index — write-ack lying
        ph_surface = normalized
        ph_place = past_habitual_object.group("place") or ""
        ph_companion = past_habitual_object.group("companion") or ""
        if ph_place or ph_companion:
            ph_surface = (past_habitual_object.group("freq") + past_habitual_object.group("object") + "を"
                          + ph_companion + ph_place + past_habitual_object.group("action"))
        return past_habitual_object.group("object"), ph_surface
    habitual_verb = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<te>走って|泳いで|働いて|通って|遊んで|歩いて|飲んで|食べて|読んで|書いて|聞いて|見て)る(?:の)?。?",
        normalized,
    )
    if habitual_verb:
        habitual_stem = {
            "走って": "走り", "泳いで": "泳ぎ", "働いて": "働き", "通って": "通い",
            "遊んで": "遊び", "歩いて": "歩き", "飲んで": "飲み", "食べて": "食べ",
            "読んで": "読み", "書いて": "書き", "聞いて": "聞き", "見て": "見",
        }[habitual_verb.group("te")]
        return habitual_stem, normalized
    # symptom statements (`昨日頭痛がした`/`昨日歯が痛かった`): episodic health log entries,
    # schedulable arrival (`明日荷物が届く`): deliveries/visits are future-plannable, unlike
    # symptoms. canonicalized with 予定 like the movement-future frame so event_is_future sees it
    arrival = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")(?P<topic>[^を、。が]{1,15}?)が(?P<verb>届く|届きます|来る|来ます)(?P<yotei>予定)?(?:の)?。?", normalized)
    if arrival and is_future_write_time(arrival.group("time")):
        arrival_surface = normalized
        if not arrival.group("yotei"):
            arrival_surface = re.sub(r"(?:の)?。?$", "", arrival_surface) + "予定"
        return arrival.group("topic"), canonicalize_surface_time(arrival_surface, arrival.group("time"), True)
    # surface verbatim like existence. past forms only — present `痛い` is a current state,
    # not an episodic memory
    symptom = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>[^を、。が]{1,15}?)が(?P<verb>した|しました|痛かった|痛くなかった|痛くなった|痛くなりました|痛い|悪い|悪かった|良い|良かった|良くなかった|ひどい|ひどかった|かゆい|かゆかった|する|します|出る|出ます|降った|降りました|遅れた|遅れました|遅れていた|遅れていました|遅れてた|止まった|止まりました|出た|出ました|こった|こりました|疲れた|疲れました|つった|つりました|終わらなかった|終わりませんでした|忙しかった|忙しくなかった|楽しかった|楽しくなかった|届いた|届きました|かかってきた|かかってきました|壊れた|壊れました|切れた|切れました|落ちた|落ちました|来た|来ました|入った|入りました|できた|できました|やんだ|やみました|積もった|積もりました|鳴った|鳴りました|降ってきた|降ってきました|覚めた|覚めました)(?:の)?。?", normalized)
    # person-subject experiencers (`彼が疲れた`): the が-noun is the person who experienced
    # the verb, not the event topic — the intransitive frame indexes these under the verb
    # stem. without the guard the symptom frame hijacks them into person-topic events.
    # arrival verbs (`母が来た`) are the exception: the person IS the event topic there —
    # `誰が来た` is the natural recall key and no other frame parses companion arrivals,
    # so every visit memory (`友達が来た`/`兄が来た`) was honest-None despite the frame
    if symptom and re.fullmatch(EVENT_COMPANION_CORE, symptom.group("topic")) and symptom.group("verb") not in ("来た", "来ました"):
        symptom = None
    # wo-drop object writes whose verb contains が (`鍋焦がした` = object 鍋 + verb 焦がした):
    # the が is inside the transitive verb stem, not a subject particle — the symptom frame's
    # lazy topic swallows the stem (`鍋焦`) and the memory indexes under a non-word, unreachable
    # by any natural query. when the body resegments as object+drop-wo verb, defer to drop-wo
    if symptom and symptom.group("verb") in ("した", "しました"):
        symptom_body = (symptom.group("topic") or "") + "が" + symptom.group("verb")
        for drop_verb in EVENT_DROP_WO_ACTIONS:
            if symptom_body.endswith(drop_verb) and len(symptom_body) > len(drop_verb) and drop_verb.endswith(symptom.group("verb")):
                symptom = None
                break
    if symptom:
        if symptom.group("time") and is_strictly_future_write_time(symptom.group("time")):
            return None
        # season/first-time attributive strip — this frame bypasses canonical_event_topic,
        # so the index-key normalization happens locally (`今年初めての雪が降った` indexed
        # under the whole attributive and bare-noun queries denied existing memory)
        symptom_topic = re.sub(r"^(?:今年|今シーズン|今月|今週)?(?:初めて|最初)の(?=\S)", "", symptom.group("topic"))
        if symptom_topic.startswith("から") and not symptom_topic.startswith(("からあげ", "からし", "からすみ", "から揚げ")):
            return None
        present_verb = symptom.group("verb") in ("痛い", "する", "します", "出る", "出ます")
        if present_verb:
            if symptom.group("time"):
                # present tense is consistent only with today-ish times (`今日頭が痛い`);
                # past times contradict it, future already rejected above
                if symptom.group("time").rstrip("は") in ("今日", "今朝", "今晩", "今夜", "きょう"):
                    return symptom_topic, normalized
                return None
            # topic corruption guard: unrecognized time-ish prefixes (`今`/`さっきから`) fuse
            # into the topic (`今頭が痛い` -> topic `今頭`) — reject rather than write garbage
            if re.match(r"^(?:今|さっき|あとで|もう)", symptom_topic):
                return None
            return symptom_topic, "今日" + normalized
        return symptom_topic, canonicalize_surface_time(normalized, symptom.group("time"), False) if symptom.group("time") else normalized
    passive = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<agent>[^を、。が]{1,15}?)に(?P<verb>怒られた|怒られました|褒められた|褒められました|叱られた|叱られました|呼ばれた|呼ばれました|誘われた|誘われました|頼まれた|頼まれました|濡れた|濡れました|乗り遅れた|乗り遅れました|謝られた|謝られました|感謝された|感謝されました|怒鳴られた|怒鳴られました|癒された|癒されました)(?:の)?。?", normalized)
    if passive:
        if passive.group("time") and is_strictly_future_write_time(passive.group("time")):
            return None
        # index under the stem like the agentless passive frame (`怒鳴られ`) — the full
        # inflected form (`怒鳴られた`) never matches the query-side stem key and every
        # agentful passive memory was denied despite existing (lying-by-omission)
        passive_topic = re.sub(r"(?:ました|た)$", "", passive.group("verb"))
        return passive_topic, canonicalize_surface_time(normalized, passive.group("time"), False) if passive.group("time") else normalized
    # work-shift suru nouns (`早出した`/`遅出した`): 出した is a transitive object verb, so
    # without this frame the object frame backtracks into topic `早`+verb `出した` nonsense
    # `早を出した`. 早出/遅出 are single suru-nouns (early/late shift start) like 残業
    shift_suru = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>早出|遅出)(?P<verb>した|しました)(?:の)?。?", normalized)
    if shift_suru:
        if shift_suru.group("time") and is_strictly_future_write_time(shift_suru.group("time")):
            return None
        return shift_suru.group("topic"), normalized

    suru_progressive = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?:は)?(?P<place>[^をはが？\s、。]{1,15}?で)?(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<topic>[^をはが？\s、。]{1,15}?)して(?:いた|いました|た)(?:の)?。?", normalized)
    if suru_progressive:
        if suru_progressive.group("time") and is_strictly_future_write_time(suru_progressive.group("time")):
            return None
        return suru_progressive.group("topic"), normalized
    copula_state = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")は?(?P<topic>[^を、。が]{1,15}?)だった(?:の)?。?", normalized)
    if copula_state:
        if is_strictly_future_write_time(copula_state.group("time")):
            return None
        copula_topic = copula_state.group("topic")
        # left-on continuative (`テレビつけっぱなしだった`): the state noun is the appliance/
        # thing, but the verb stem+っぱなし fuses into the copula topic making a non-word
        # index key. strip the continuative suffix so the memory indexes under the real noun;
        # canonical stays verbatim (the surface is grammatical as-is)
        ppanashi = re.match(r"^(?P<noun>.+?)(?:つけ|開け|あけ|出し|消し|置き|入れ|挿し|繋ぎ|つなぎ|放し|かけ|閉め|しめ|開け)っぱなし$", copula_topic)
        if ppanashi:
            copula_topic = ppanashi.group("noun")
        # cost-amount suffix (`ランチ1000円だった`): the yen amount is surface content, not
        # topic identity — the fused key is unreachable from any cost or topic query
        cost_split = re.match(r"^(?P<noun>[^を、。が0-9０-９]{1,12}?)(?:[0-9０-９]+万?円)$", copula_topic)
        if cost_split:
            copula_topic = cost_split.group("noun")
        clockrange_split = re.match(r"^(?:(?:午前|午後)?[0-9０-９]+時(?:半)?(?:から(?:(?:午前|午後)?[0-9０-９]+時(?:半)?まで)?))(?P<noun>[^を、。が0-9０-９]{1,12}?)$", copula_topic)
        if clockrange_split:
            copula_topic = clockrange_split.group("noun")
        # na-eval stem re-split: `温泉最高だった` is the eval "the onsen was great", not a
        # copula about the non-word `温泉最高`. stems derive from だった-entries in the eval
        # lexicon; the leftover noun must validate (and a trailing は ep drops with it)
        naeval_split = re.match(r"^(?P<noun>[^を、。が]{1,12}?)(?P<stem>最高|最悪|微妙|静か|綺麗|きれい|無事)$", copula_topic)
        if naeval_split:
            naeval_noun = naeval_split.group("noun")
            if naeval_noun.endswith("は"):
                naeval_noun = naeval_noun[:-1]
            if naeval_noun and canonical_event_topic(naeval_noun) is not None:
                copula_topic = naeval_noun
        # pure quantity topics (`3杯だった`/`3000円だった`/`2時間だった` without a subject) are
        # never standalone events — they surface when a bare count/amount correction misses
        # its target in crowded discourse and falls through to a write, creating a phantom
        # nonsense memory while the user believes the correction landed (false-ack lying)
        if re.fullmatch(r"[0-9０-９一二三四五六七八九十百千万]+(?:杯|個|円|万円|時間|分間|分|回|人|本|枚|匹|頭|羽|曲|食|台|件|歳|才|キロ|グラム|kg|km|m|L|ml|g)(?:だけ|のみ)?", copula_topic):
            return None
        return copula_topic, canonicalize_surface_time(normalized, copula_state.group("time"), False)
    # bare adjective state `昨日は忙しかった` — first-person experiential state, no topic noun.
    # lexicon enumerated; surface verbatim. past forms only (present is a current state)
    # positive forms only: negative forms collide with the negative-scope reject specs
    # (negative type/range must stay rejected), and 疲れた is the intransitive frame's job
    adj_stripped = strip_event_lead_adverb(normalized)
    adj_stripped = re.sub(
        r"^((?:" + EVENT_TIME_PATTERN + r")は?)(?:たくさん|いっぱい|少し|かなり|とても|すごく|めちゃくちゃ|めっちゃ|めちゃ)(?:の)?",
        lambda m: m.group(1),
        adj_stripped,
    )
    adj_stripped = re.sub(
        r"^((?:" + EVENT_TIME_PATTERN + r")は?[^をはが？\s、。]{1,15}?は)(?:たくさん|いっぱい|少し|かなり|とても|すごく|めちゃくちゃ|めっちゃ|めちゃ)(?:の)?",
        lambda m: m.group(1),
        adj_stripped,
    )
    adj_state = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?は?(?P<adj>忙しかった|楽しかった|嬉しかった|悲しかった|つまらなかった|暇だった|暑かった|寒かった|涼しかった|暖かかった|温かかった|だるかった|だるい|眠かった|眠い|忙しすぎた|楽しすぎた|嬉しすぎた|悲しすぎた|暇すぎた|暑すぎた|寒すぎた|疲れすぎた|眠すぎた)(?:の)?。?", adj_stripped)
    if adj_state:
        if adj_state.group("time") and is_strictly_future_write_time(adj_state.group("time")):
            return None
        return adj_state.group("adj"), canonicalize_surface_time(normalized, adj_state.group("time"), False) if adj_state.group("time") else normalized
    # present-day self-state (`忙しい`/`今日は忙しい`/`今暇だ`): bare present adjectives are
    # today's state in conversation. day-level memory stores them canonicalized under 今日
    present_adj = re.fullmatch(r"(?:(?P<time>今日|今))?(?:は)?(?P<degree>かなり|とても|すごく|めちゃくちゃ|めっちゃ|めちゃ|ちょっと|少し)?(?P<adj>忙しい|暇|空いてる|空いている|空いています|空いてます|あいてる|あいている|あいています|あいてます|空いてない|空いていない|あいてない|あいていない)(?P<copula>だ|です)?(?:の)?。?", normalized)
    if present_adj:
        return present_adj.group("adj"), "今日" + (present_adj.group("degree") or "") + present_adj.group("adj") + (present_adj.group("copula") or "")
    present_continuous = re.fullmatch(r"(?:(?P<time>今日|今|最近))?(?:は|なんか)?(?P<degree>かなり|とても|すごく|めちゃくちゃ|めっちゃ|めちゃ|ちょっと|少し)?(?P<stem>疲れ|落ち込ん|落ちこん|凹ん|へこん|イライラし|モヤモヤし|緊張し)(?P<te>てる|ている|ています|てます|でる|でいる|でいます)(?:の)?。?", normalized)
    if present_continuous:
        stem = present_continuous.group("stem")
        return stem, "今日" + (present_continuous.group("degree") or "") + stem + present_continuous.group("te")
    future_adj_state = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")は?(?P<adj>忙しい|暇|疲れている|疲れています|空いてる|空いている|空いています|空いてます|あいてる|あいている|あいています|あいてます|空いてない|空いていない|あいてない|あいていない)(?:だ|です)?(?:の)?。?", normalized)
    if future_adj_state:
        # bare weekdays are tense-directed; this frame matches non-past adjectives only, so a
        # bare weekday reference is the UPCOMING one — future by construction.
        # is_strictly_future_write_time deliberately returns False for bare weekdays (it also
        # serves past-frame guards where the direction is opposite), so whitelist them here
        fut_time = future_adj_state.group("time")
        fut_weekday = re.fullmatch(r"[月火水木金土日]曜日?(?:の(?:午前中|午前|午後|朝|昼|夜|夕方|晩))?(?:に|は)?", (fut_time or "").strip())
        if not fut_weekday and not is_strictly_future_write_time(fut_time):
            return None
        return future_adj_state.group("adj"), canonicalize_surface_time(normalized, fut_time, True)
    # topic evaluation `昨日映画は面白かった` — how the user reports enjoyment. the は is required:
    # without it the topic/adj boundary is ambiguous with the bare self-state frame above.
    # positive lexicon only, same negative-scope reasoning as adj_state
    # が-marked evaluation (`料理がまずかった`) is equally explicit about the boundary — the
    # ambiguity the は-requirement guards against only exists particle-less
    # も-marked evaluation (`映画も面白かった`/`それも美味しかった`): the additive particle is
    # the same explicit boundary — chains of impressions naturally use it (`それも` after `それは`)
    topic_eval = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>[^をはが？\s、。]{1,15}?)(?P<ep>は|が|も)?(?P<adj>" + EVAL_ADJ_WRITE_LEXICON + r")(?:の)?。?", adj_stripped)
    if topic_eval:
        # person experiencers (`母は疲れた`): for a companion-word topic the experiencer
        # reading dominates the evaluation reading — the intransitive frame indexes these
        # under the verb stem (`疲れ`), and capturing them here denied every stem query
        # (`疲れた？`) access to the memory. things being exhausting (`映画は疲れた` =
        # the movie was tiring) stay evaluative — their topics are never companion words
        if re.fullmatch(EVENT_COMPANION_CORE, topic_eval.group("topic")):
            topic_eval = None
        # intensifier-only pseudo-topic (`超美味しかった` captures `超` as the topic): the
        # intensifier is degree noise, never a referent — without a real topic the eval is
        # the ambiguous objectless form and must stay honest-None. multi-sentence compound
        # writes re-attach these to the previous clause's topic instead
        elif re.fullmatch(r"(?:めっちゃ|超|すっごく|すごく|とても|めちゃ)", topic_eval.group("topic")):
            topic_eval = None
        # degree-adverb collision: `とても疲れた` would split as topic=`とて` ep=`も` —
        # とても is a degree adverb, not additive-も on a `とて` topic; fall through
        elif topic_eval.group("ep") == "も" and topic_eval.group("topic").endswith(("とて", "いと", "えら")):
            topic_eval = None
        # particle-less guards: without an explicit particle the boundary is only mechanical,
        # so the topic must validate as a canonical noun (`ちょっと疲れた` adverb fragments do
        # not), and sensation adjectives are excluded — body-part+sensation contractions
        # (`頭痛かった`) and degree-adverb self-states (`昨日ちょっと疲れた`) belong to the
        # intransitive/symptom frames whose readings dominate particle-less surfaces
        elif not topic_eval.group("ep"):
            if canonical_event_topic(topic_eval.group("topic")) is None:
                topic_eval = None
            elif topic_eval.group("adj") in EVAL_SENSATION_WRITE_ADJS:
                topic_eval = None
    if topic_eval:
        if topic_eval.group("time") and is_strictly_future_write_time(topic_eval.group("time")):
            return None
        eval_topic = topic_eval.group("topic")
        if eval_topic in ("それ", "あれ", "これ", "そいつ"):
            # anaphoric evaluation (`それは美味しかった`): indexing under the pronoun is an
            # unreachable garbage key behind a false ack — the lying class the user's anaphora
            # gap is made of. resolve against the discourse-adjacent event: the adjacency
            # requirement keeps the referent unambiguous, and the canonical is rewritten with
            # the resolved topic so the stored surface states exactly what the user meant.
            # without an adjacent referent reject honestly rather than guessing a referent
            # the referent is the write-adjacent event when present — the scan already verified
            # it exists in memory, so resolution restates a fact the user just told us. the
            # query-frame adjacent event is the fallback for answer-then-evaluate chains
            referent_topic = None
            if DISCOURSE_WRITE_ADJACENT_EVENT:
                referent_topic = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT)
            if not referent_topic and DISCOURSE_FRAME_ADJACENT and DISCOURSE_LAST_EVENT:
                referent_topic = topic_for_event(DISCOURSE_LAST_EVENT)
            if not referent_topic:
                return None
            eval_time = topic_eval.group("time")
            resolved_surface = (canonical_time_word(eval_time) if eval_time else "") + referent_topic + (topic_eval.group("ep") or "") + topic_eval.group("adj")
            return referent_topic, resolved_surface
        if eval_topic.startswith("の"):
            eval_topic = eval_topic[1:]
        # leading-place extraction (`スーパーで卵が安かった`): the lazy topic charset admits で,
        # so a leading place adjunct fuses into the eval topic (`スーパーで卵`) and bare-noun
        # queries deny existing memory (write-ack lying). the surface stays verbatim either
        # way, so stripping the adjunct from the index key only widens truthful reachability
        # — mirrors the existence-frame adjunct extraction (#909)
        eval_place_lead = re.match(r"^[^を、。がで]{1,10}で(?P<rest>[^を、。がで]{1,})$", eval_topic)
        if eval_place_lead:
            eval_topic = eval_place_lead.group("rest")
        return eval_topic, normalized
    # desire `沖縄行きたい`/`寿司食べたい` — a stated wish, NOT a plan: surface verbatim keeps the
    # desire reading and it must not enter upcoming-plan listings. retrieval is by topic or the
    # dedicated desire query. timeless is fine: a wish is not date-bound
    desire = re.fullmatch(
        r"(?:(?P<time>" + EVENT_TIME_PATTERN + r")(?:までに|まで)?[、は]?)?"
        r"(?:(?P<object>[^をはがにへ？\s、。]{1,15}?)(?P<particle>を|に|が|へ)?)?"
        r"(?P<stem>行き|食べ|見|入り|寝|飲み|読み|買い|泳ぎ|遊び|話し|聞き|会い|帰り|走り|書き|作り|乗り|泊まり|撮り|歌い|行って|し|勉強し|旅行し)たい(?:なあ|な)?(?:。|$)",
        normalized,
    )
    if desire:
        obj = desire.group("object")
        # leading manner adverb fusion: `早く寝たい` binds `早く` as the object — a non-word
        # index key unreachable by any natural query (`寝たい？`). strip the adverb; when it
        # was the whole object the stem is the topic. keeping it would be strictly worse:
        # a slightly-wrong topic beats an unreachable memory
        if obj is not None:
            for adverb in ("ちゃんと", "しっかり", "ゆっくり", "たくさん", "いっぱい", "早く", "速く", "遅く", "もっと", "ずっと", "よく", "まず", "めっちゃ", "超", "軽く", "激しく", "強く", "弱く", "長く", "短く", "深く", "浅く", "高く", "優しく", "厳しく", "楽しく", "嬉しく", "悲しく", "寂しく", "苦しく", "悔しく", "怖く", "忙しく", "寒く", "暑く", "暖かく", "温かく", "涼しく", "一瞬"):
                if obj.startswith(adverb):
                    obj = obj[len(adverb):] or None
                    break
        # numeric-quantity fusion (`3ページ読みたい`/`2杯飲みたい` → topic `3ページ`): the
        # extent can never be the wish's topic — strip the leading quantity so the stem
        # or remaining object noun derivations own it
        if obj is not None:
            qty_m = re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度|人前|時間半|時間|分間|分半|杯|分|週間|日間|ヶ月間|か月間|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|匹|本|冊|枚|丁|袋|曲|羽|頭|台|軒|隻|足|話|ページ|章|巻|行|つ|種類|キロ|センチ)", obj)
            if qty_m:
                obj = obj[len(qty_m.group(0)):] or None
        # correction/reconsideration openers fuse the same way (`やっぱり温泉行きたい` → topic
        # `やっぱり温泉`): the cancel path strips these upstream but the positive write frame
        # does not, so the restated wish lands under a non-word key — unreachable by its own
        # verbatim query. the surface stays verbatim; only the topic derivation strips
        if obj is not None:
            for opener in ("やっぱり", "やっぱ", "やはり"):
                if obj.startswith(opener):
                    obj = obj[len(opener):] or None
                    break
        # frequency words (`毎朝走りたい` → topic `毎朝`): EVENT_TIME_PATTERN does not cover
        # the frequency lexicon, so the object capture binds it — a time expression can never
        # be the wish's topic and no natural query reaches it
        if obj is not None:
            for freq in ("毎朝", "毎晩", "毎日", "毎週", "毎月"):
                if obj.startswith(freq):
                    obj = obj[len(freq):] or None
                    break
        # companion/attributive fusion — the object capture binds EVERY pre-object adjunct:
        # `友達と沖縄行きたい` → topic `友達と沖縄`, `新しい靴買いたい` → topic `新しい靴`,
        # all unreachable by the natural query while the write acks (write-ack lying class).
        # companions and i-adjective attributives are enumerated (open classes — the highest
        # frequency members cover nearly all self-logging use); nuance stays in the surface
        if obj is not None:
            companion = re.match(r"^(?:友達|家族|みんな|一人|彼氏|彼女|母|父|兄|姉|弟|妹|同僚|先輩|後輩|親友|恋人|夫|妻|子供)(?:と|で)", obj)
            if companion:
                obj = obj[len(companion.group(0)):] or None
        if obj is not None:
            for adj in ("新しい", "古い", "小さい", "大きい", "美味しい", "おいしい", "可愛い", "かわいい", "赤い", "面白い", "おもしろい", "便利な", "有名な", "好きな", "嫌いな", "大切な", "大事な", "簡単な", "静かな", "元気な", "綺麗な", "きれいな", "新鮮な", "変な", "特別な", "必要な", "立派な", "上手な", "下手な", "すごい", "凄い", "ひどい"):
                if obj.startswith(adj) and len(obj) > len(adj):
                    obj = obj[len(adj):] or None
                    break
        # te-kara sequencing adjunct fusion (`スーパー寄ってから帰らなきゃ` → topic
        # `スーパー寄ってから`): the entire captured object is the adjunct clause, never the
        # task's object — dropping it falls back to the stem topic, truthful via the surface
        if obj is not None and re.search(r"(?:て|で)から$", obj):
            obj = None
        # trailing particle fusion (`牛乳とか買いたい`/`牛乳だけ買いたい`/`牛乳も買いたい`):
        # the object charset does not exclude these suffixes, so they fuse into the topic —
        # `牛乳とか` is unreachable by `牛乳買いたい？` while the write acks. nuance lives in
        # the verbatim surface; the topic needs the bare noun
        if obj is not None:
            for suffix in ("とか", "だけ", "も"):
                if len(obj) > len(suffix) and obj.endswith(suffix):
                    obj = obj[:-len(suffix)] or None
                    break
        # place-adjunct fusion (`計測館で泳ぎたい` → topic `計測館で`): a で-ending leading
        # segment is the place particle fused into the capture — same write-ack lying class
        # as the companion fusion above. に is excluded: for movement desires it is the
        # destination particle, part of the wish content itself
        if obj is not None:
            place_strip = re.match(r"^[^をはがにへ？\s、。]{1,10}で(?=.|$)", obj)
            if place_strip:
                obj = obj[place_strip.end():] or None
        # leading quantity fusion (`3時間泳ぎたい` → topic `3時間`): the quantity is the
        # wish's extent, never its topic — the stem noun is the retrievable identity
        if obj is not None:
            qty_strip = re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間|分間|分|回|日間|週間)", obj)
            if qty_strip:
                obj = obj[qty_strip.end():] or None
        if obj is None:
            obj = desire.group("stem")
        return obj, normalized
    # obligation `牛乳買わなきゃ`/`歯医者行かなきゃ`/`宿題しなきゃ` — a stated need to act, the most
    # common everyday pending-task form. negative stems are lexicon-dependent, so enumerated.
    # surface verbatim: the obligation reading stays truthful (we do not claim a settled plan)
    nakya = re.fullmatch(
        r"(?:(?P<time>" + EVENT_TIME_PATTERN + r")(?:までに|まで)?[、は]?)?"
        r"(?:(?P<object>[^をはがにへ？\s、。]{1,15}?)(?P<particle>を|に|へ)?)?"
        r"(?P<stem>買わ|行か|書か|読ま|飲ま|帰ら|出さ|食べ|寝|起き|泳が|走ら|話さ|作ら|洗わ|洗濯し|送ら|キャンセルし|し|勉強し|予約し|確認し|掃除し|準備し|連絡し|返事し|電話し|提出し|やら|返さ|払わ|取ら)(?:なきゃ|ないと|ないといけない)(?:。|$)",
        normalized,
    )
    if nakya:
        stem_topic = {"し": None, "勉強し": "勉強", "予約し": "予約", "確認し": "確認", "掃除し": "掃除", "洗濯し": "洗濯", "準備し": "準備", "食べ": None, "寝": None, "起き": None, "連絡し": "連絡", "返事し": "返事", "電話し": "電話", "提出し": "提出", "キャンセルし": "キャンセル"}
        # communication stems: the object is the target person, not the topic — the past frame
        # indexes `連絡した` under 連絡, so the obligation must too or retrieval splits in two
        if nakya.group("stem") in ("連絡し", "返事し", "電話し"):
            event = normalized
            return stem_topic[nakya.group("stem")], event
        obj = nakya.group("object")
        # emphasis/manner adverb fusion — same class as the desire frame: `絶対牛乳買わなきゃ`
        # binds `絶対牛乳` as the object, an unreachable non-word key while the write acks.
        # stripping first also unblocks the 起き/寝 guard (`早く寝なきゃ` was honest-None only
        # because `早く` would have become the topic; stripped, the verbatim surface is fine)
        if obj is not None:
            for adverb in ("絶対に", "絶対", "本当に", "必ず", "ちゃんと", "しっかり", "ゆっくり", "たくさん", "いっぱい", "早く", "速く", "遅く", "もっと", "ずっと", "よく", "もう", "やっぱり", "やっぱ", "やはり", "まず", "めっちゃ", "超", "軽く", "激しく", "強く", "弱く", "長く", "短く", "深く", "浅く", "高く", "優しく", "厳しく", "楽しく", "嬉しく", "悲しく", "寂しく", "苦しく", "悔しく", "怖く", "忙しく", "寒く", "暑く", "暖かく", "温かく", "涼しく", "一瞬"):
                if obj.startswith(adverb):
                    obj = obj[len(adverb):] or None
                    break

        # numeric-quantity fusion (`3ページ読まなきゃ`/`2杯飲まなきゃ` → topic `3ページ`):
        # the extent can never be the obligation's topic — strip so the stem owns it
        if obj is not None:
            qty_m = re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度|人前|時間半|時間|分間|分半|杯|分|週間|日間|ヶ月間|か月間|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|匹|本|冊|枚|丁|袋|曲|羽|頭|台|軒|隻|足|話|ページ|章|巻|行|つ|種類|キロ|センチ)", obj)
            if qty_m:
                obj = obj[len(qty_m.group(0)):] or None
        # companion/attributive fusion — the object capture binds EVERY pre-object adjunct:
        # `友達と沖縄行きたい` → topic `友達と沖縄`, `新しい靴買いたい` → topic `新しい靴`,
        # all unreachable by the natural query while the write acks (write-ack lying class).
        # companions and i-adjective attributives are enumerated (open classes — the highest
        # frequency members cover nearly all self-logging use); nuance stays in the surface
        if obj is not None:
            companion = re.match(r"^(?:友達|家族|みんな|一人|彼氏|彼女|母|父|兄|姉|弟|妹|同僚|先輩|後輩|親友|恋人|夫|妻|子供)(?:と|で)", obj)
            if companion:
                obj = obj[len(companion.group(0)):] or None
        if obj is not None:
            for adj in ("新しい", "古い", "小さい", "大きい", "美味しい", "おいしい", "可愛い", "かわいい", "赤い", "面白い", "おもしろい", "便利な", "有名な", "好きな", "嫌いな", "大切な", "大事な", "簡単な", "静かな", "元気な", "綺麗な", "きれいな", "新鮮な", "変な", "特別な", "必要な", "立派な", "上手な", "下手な", "すごい", "凄い", "ひどい"):
                if obj.startswith(adj) and len(obj) > len(adj):
                    obj = obj[len(adj):] or None
                    break
        # te-kara sequencing adjunct fusion (`スーパー寄ってから帰らなきゃ` → topic
        # `スーパー寄ってから`): the entire captured object is the adjunct clause, never the
        # task's object — dropping it falls back to the stem topic, truthful via the surface
        if obj is not None and re.search(r"(?:て|で)から$", obj):
            obj = None
        # trailing particle fusion — same class as the desire frame (`牛乳とか買わなきゃ` →
        # topic `牛乳とか`); past-event frames already strip these, the gap was desire/nakya
        if obj is not None:
            for suffix in ("とか", "だけ", "も"):
                if len(obj) > len(suffix) and obj.endswith(suffix):
                    obj = obj[:-len(suffix)] or None
                    break
        # place/quantity fusion — same write-ack lying class as the desire frame (#1166):
        # `計測館で泳がなきゃ` keys `計測館で`, `3時間泳がなきゃ` keys `3時間`, `駅で本買わなきゃ`
        # keys `駅で本` — all unreachable by the natural query while the write acks. stripping
        # before the 起き/寝 guard also frees place-led sleep obligations (`家で寝なきゃ`) —
        # the place nuance stays in the verbatim surface while the stem topic indexes it
        if obj is not None:
            place_strip = re.match(r"^[^をはがにへ？\s、。]{1,10}で(?=.|$)", obj)
            if place_strip:
                obj = obj[place_strip.end():] or None
        if obj is not None:
            qty_strip = re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間|分間|分|回|日間|週間)", obj)
            if qty_strip:
                obj = obj[qty_strip.end():] or None
        # intransitive stems (起き/寝) never take a に/を object: `明日早朝に起きなきゃ` binds
        # the daypart `早朝` as a garbage topic otherwise — a corruption, not an obligation.
        # honest unsupported beats a wrong memory; daypart+obligation coverage is deferred
        if obj is not None and nakya.group("stem") in ("起き", "寝"):
            return None
        if obj is None and stem_topic.get(nakya.group("stem")):
            obj = stem_topic[nakya.group("stem")]
        if obj is None:
            # bare godan obligations (`明日泳がなきゃ`): the negative stem is a non-word —
            # indexing it (`泳が`) leaves the memory unreachable by any natural query while
            # the write acks (write-ack lying). the ren'yō noun is this system's canonical
            # activity topic, identical to what the intransitive frames index the same
            # activity under — retrieval of obligation and completion stays unified
            nakya_stem_topics = {
                "泳が": "泳ぎ", "走ら": "走り", "書か": "書き", "読ま": "読み", "飲ま": "飲み",
                "帰ら": "帰り", "出さ": "出し", "話さ": "話し", "作ら": "作り", "洗わ": "洗い",
                "送ら": "送り", "やら": "やり", "返さ": "返し", "払わ": "払い", "取ら": "取り",
                "買わ": "買い", "行か": "行き",
            }
            obj = nakya_stem_topics.get(nakya.group("stem"), nakya.group("stem"))
        return obj, normalized
    # future copula state `明日は休み(だ)` — a scheduled day-state, like the existence frame.
    # the topic lexicon is enumerated: unrestricted `XはY` matching would swallow general
    # statements that are facts, not episodes
    future_copula = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")(?P<clock>(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃)?(?:に|から)?)?は?(?P<topic>休み|仕事|授業|会議|試験|面接|出張|旅行|検診|歯医者|病院|在宅勤務|在宅|出勤|祝日|祭日|振替休日|休日|打ち合わせ|研修|飲み会|会食|商談|面談|説明会|発表会|ミーティング|セミナー|イベント|ライブ|コンサート|試合|パーティー|パーティ|デート|食事会|合コン)(?:です|だ)?。?", normalized)
    if future_copula:
        # future times are scheduled states; 今日 is the current day-state. both are episodic
        canonical_copula_time = canonical_time_word(future_copula.group("time"), future=True)
        if not is_future_write_time(future_copula.group("time")) and canonical_copula_time != "今日":
            return None
        # canonicalize the time word: bare weekdays (`水曜日は在宅勤務`) stored verbatim are
        # invisible to date-driven listings like `来週の予定を全部教えて` — a lying-class gap
        copula_rest = normalized[len(future_copula.group("time")):]
        copula_rest = re.sub(r"^は", "", copula_rest)
        return future_copula.group("topic"), canonical_copula_time + copula_rest
    # inverted time-copula (`歯医者は明日だ`/`ワクチン来週だ`): casual topic-first schedule
    # statements — same plan semantics as the time-first copula frame. future-time only;
    # topic must not itself be a time word (`明日は明日` noise). canonicalized time-first so
    # date-driven listings see it like any other plan
    inverted_copula = re.fullmatch(r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?:は)?(?P<time>" + EVENT_TIME_PATTERN + r")(?P<copula>です|だ)?。?", normalized)
    # absolute month-day times (`私の誕生日は3月15日`) are deliberately rejected — recurring
    # calendar facts, not episodic plans (game728 pin); relative times (明日/来週/曜日) only
    if inverted_copula and is_future_write_time(inverted_copula.group("time")) and not re.fullmatch(EVENT_TIME_PATTERN + r"は?", inverted_copula.group("topic")) and not re.search(r"月", inverted_copula.group("time")):
        inv_topic = inverted_copula.group("topic")
        inv_time = canonical_time_word(inverted_copula.group("time"), future=True)
        return inv_topic, inv_time + inv_topic + (inverted_copula.group("copula") or "だ")
    # copula plan `金曜は彼女とディナーの予定` — the `の予定` suffix IS the plan discriminator
    # (no unrestricted-fact swallow risk). without this frame the write falls through to the
    # generic fact path and becomes invisible to every event/plan retrieval — write ack'd
    # while listing and availability deny, the unreachable-memory lying class
    # `の日` calendar events included (`明日はゴミの日`/`来週は母の日`): same plan semantics —
    # a dated upcoming occurrence. restricted to の日 forms so evaluative `いい日だった`
    # never collides (no の), and past times still reject below
    future_copula_plan = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")は?(?P<plan>[^をはがにへ？\s、。]{1,20}?)(?:の予定|の予約|の日)(?:です|だ)?。?", normalized)
    bare_day_plan = None
    if not future_copula_plan:
        # bare day-of-month plan (`24日は彼女とディナーの予定`): in the `X日はYの予定` shape
        # the date reading dominates (a duration would be `3日間`), and plans are future —
        # infer the month: later this month, else next month. without this the write falls
        # to the fact path where only `X日は？` can reach it and `X日何する？` denies
        bare_day_plan = re.fullmatch(r"(?P<day>[0-9]{1,2}|[一二三四五六七八九十]{1,3})日は(?P<plan>[^をはがにへ？\s、。]{1,20}?)(?P<plansuf>の予定|の予約)(?:です|だ)?。?", normalized)
    if bare_day_plan:
        inferred_time = infer_future_bare_day_time(bare_day_plan.group("day"))
        if not inferred_time:
            return None
        return bare_day_plan.group("plan"), inferred_time + bare_day_plan.group("plan") + bare_day_plan.group("plansuf")
    # bare day-of-month objectless suru plans (`28日に大掃除やる` / inverted `大掃除は28日にやる`):
    # に marks the date reading (a duration is `3日間`), and やる is the casual suru shape.
    # month inference matches the copula-plan frame; without it these high-frequency schedule
    # statements fell to honest-None even though the query side already understands `28日`
    bare_day_suru_future = re.fullmatch(r"(?P<day>[0-9]{1,2}|[一二三四五六七八九十]{1,3})日に(?P<topic>[^をはがにへ？\s、。]{2,15}?)(?P<action>やります|やる|します|する)。?", normalized)
    bare_day_suru_inverted = None
    if not bare_day_suru_future:
        bare_day_suru_inverted = re.fullmatch(r"(?P<topic>[^をはがにへ？\s、。]{2,15}?)(?:は)?(?P<day>[0-9]{1,2}|[一二三四五六七八九十]{1,3})日に(?P<action>やります|やる|します|する)。?", normalized)
    bare_day_suru = bare_day_suru_future or bare_day_suru_inverted
    if bare_day_suru:
        topic = bare_day_suru.group("topic")
        if re.match(EVENT_TIME_PATTERN, topic) or "と" in topic or "や" in topic or "で" in topic or invalid_ni_initial_topic(topic) or re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間|分間|分|日|週間)", topic):
            return None
        inferred_time = infer_future_bare_day_time(bare_day_suru.group("day"))
        if not inferred_time:
            return None
        action = "する予定" if bare_day_suru.group("action") in ("やります", "やる", "する") else "します"
        quantity = ""
        money_split = split_event_money_topic(topic)
        if money_split:
            quantity, topic = money_split
        return topic, inferred_time + quantity + topic + action
    if future_copula_plan:
        canonical_plan_time = canonical_time_word(future_copula_plan.group("time"), future=True)
        if not is_future_write_time(future_copula_plan.group("time")) and canonical_plan_time != "今日":
            return None
        plan_rest = normalized[len(future_copula_plan.group("time")):]
        plan_rest = re.sub(r"^は", "", plan_rest)
        # index key is the bare plan noun, not `Xの予定`: cancellation lookup
        # (`映画はやめた` -> experience_index.get("映画")) keys on the bare noun — the
        # suffix in the key made every copula-plan invisible to the cancellation machinery
        return future_copula_plan.group("plan"), canonical_plan_time + plan_rest
    first_object_prefix = normalized.split("を", 1)[0] if "を" in normalized else normalized
    # object events canonicalize adjuncts after `Xを`. a POST-object clock stays rejected
    # (`会議を9時にした` = turned it into 9 o'clock), but a PRE-object clock (`明日午後2時に映画を`)
    # is unambiguous event time and the frame regexes already route it into the adjunct slot
    if "を" in normalized and EVENT_CLOCK_TIME_RE.search(normalized.split("を", 1)[1].split("。", 1)[0] if "。" in normalized else normalized.split("を", 1)[1]):
        return None
    clock_match = EVENT_CLOCK_TIME_RE.search(normalized)
    # subordinate clauses before the first object (`仕事が終わってから映画を...`) are not one noun;
    # chained objects still start with a simple first object (`ご飯を食べてから映画を...`) and stay supported
    if re.search(r"(?:てから|次第|ので|のに|けど|けれど)", first_object_prefix):
        return None
    # `昨日から/朝から` is a duration or habit frame, not one exact episodic occurrence;
    # concrete sources like `東京から` remain supported as surface adjuncts
    if re.search(r"(?:" + EVENT_TIME_PATTERN + r"|午前中|午前|午後|朝|昼|夜|晩|夕方|深夜)から", first_object_prefix):
        return None
    if "を" in normalized and ACTIVITY_TE_OBJECT_CHAIN_RE.search(first_object_prefix):
        # `食べて映画を見た` is an activity+object chain, not an object named `食べて映画`;
        # the full chain schema is still unsupported, so reject rather than indexing garbage
        return None
    if "を" in normalized:
        chain_probe = EVENT_WRITE_RE.fullmatch(normalized)
        if chain_probe:
            chain_parts = chained_intransitive_action_parts(chain_probe.group("action"))
            if chain_parts and ((chain_parts[3] and chain_parts[1] in INTRANSITIVE_NEGATIVE_TO_POSITIVE) or CHAIN_INTRANSITIVE_NEGATIVE_LEAD_RE.search(chain_parts[2])):
                # `映画を見て寝なかった` is not a negative movie event, and `見ないで寝た`
                # is not a positive one; mixed-polarity chains need a real multi-event schema.
                # `連れて行かなかった` is the single transport compound 連れて行く instead
                transport_compound_negative = transport_compound_chain_parts(chain_parts)
                if not transport_compound_negative:
                    return None
    activity_intransitive_chain = parse_activity_intransitive_chain_write(normalized)
    if activity_intransitive_chain:
        return activity_intransitive_chain
    suru_intransitive_chain = parse_suru_intransitive_chain_write(normalized)
    if suru_intransitive_chain:
        return suru_intransitive_chain
    movement_intransitive_chain = parse_movement_intransitive_chain_write(normalized)
    if movement_intransitive_chain:
        return movement_intransitive_chain
    movement_object_chain = parse_movement_object_chain_write(normalized)
    if movement_object_chain:
        return movement_object_chain
    negative = parse_negative_event_write(normalized, content)
    if negative:
        return negative
    match = EVENT_WRITE_RE.fullmatch(normalized)
    if match and re.search(r"(?:ませんでした|ません|なかった)$", match.group("action")):
        match = None
    # same te-chain fusion guard as the drop-wo frame (`着替えて洗濯機を回した`): the first
    # verb's te-form fuses into the object noun — multi-event schema is unsupported, so
    # reject into honest fallback instead of indexing a garbage fused topic behind a false ack
    if match and re.search(r"[^てで][てで].", match.group("topic")):
        match = None
    if match and match.groupdict().get("place") and not match.groupdict().get("subject") and re.search(r"(?:(?![でにへ])[ぁ-んー]){1,6}(?:で|に|へ)$", match.group("place")):
        # hiragana-only trailing "place" adjuncts are object-internal particles, never real
        # locations (`おでんを食べた` -> place おで + topic ん without the re-fuse). real pre-object
        # places are proper nouns in kanji/katakana. the peel is segment-exact so a chained real
        # place survives (`コンビニでおにぎり…` keeps コンビニで)
        match = _refuse_trailing_hiragana_place(match)
    if match and not is_future_time_word(match.group("time") or ""):
        quantity = match.groupdict().get("quantity") or ""
        object_topic_text = match.group("topic")
        # reconsideration/assertion opener fusion (`昨日やっぱり映画を見た` → junk key
        # `やっぱり映画`): the sentence-initial strip cannot reach past the time word, so the
        # object capture binds the opener. these are discourse-level markers — memory-irrelevant,
        # same drop philosophy as the desire/nakya frames
        for opener in ("やっぱり", "やっぱ", "やはり", "もちろん", "確かに", "さすがに", "さすが", "とにかく", "なんとか", "案外", "意外と", "結局のところ", "まず", "こそ", "だけ", "さえ", "すら", "再び", "ふたたび"):
            if object_topic_text.startswith(opener) and len(object_topic_text) > len(opener):
                object_topic_text = object_topic_text[len(opener):]
                break
        # recipient-attributive stranding (`昨日母への手紙を書いた`): the place slot captures
        # `母へ` and strands the connector の on the topic — `の手紙を母へ書いた` is broken
        # Japanese. the の belongs to the recipient phrase, so dropping it yields the natural
        # canonical (`手紙を母へ書いた`), same shape as the に-recipient reorder
        if object_topic_text.startswith("の") and (match.groupdict().get("place") or "").endswith(("へ", "に")):
            object_topic_text = object_topic_text[1:]
        if quantity and match.groupdict().get("quantity_no") and re.fullmatch(EVENT_NUMERIC_QUANTITY_CORE, quantity):
            object_topic_text = quantity + "の" + object_topic_text
            quantity = ""
        surface_topic = canonical_event_topic(object_topic_text)
        if surface_topic is None:
            return None
        # attributive numeric quantity is part of the object surface (`2時間の映画`) but
        # the head noun is the retrieval identity; the modifier-aware matcher already
        # accepts the prefix, so index the head while keeping the exact object in canonical
        topic = spend_purpose_index_topic(surface_topic, match.group("action")) or attributive_quantity_index_topic(surface_topic)
        event = canonical_time_word(match.group("time") or "") + clock_only_place(match) + surface_topic + "を" + event_adjunct_from_match(match, skip_clock_place=True) + quantity + match.group("action")
        return topic, event
    if "を" not in normalized:
        # additive object marker: `蕎麦も打った`. stored canonically with を so retrieval/count/
        # correction machinery stays uniform; the additive nuance is not memory-relevant.
        # conservative: mixed を-inputs and adverbial `今日も` forms never reach here
        mo = EVENT_MO_WRITE_RE.fullmatch(normalized)
        # the wo-drop preference guard for `メールもらった` is obsolete: with the curated action
        # list the mo pattern can no longer match the verb-initial も fragment (`らった` is not an
        # action), so a mo match here is always the genuine additive particle
        # `今日も走った` uses adverbial も on the time word; without the guard the time word
        # itself becomes the topic. reject topics that are time words
        if mo and re.fullmatch(EVENT_TIME_PATTERN, mo.group("topic")):
            mo = None
        # `コーヒーでも飲んだ` is not additive `も`; without the guard the topic becomes
        # `コーヒーで` and the canonical memory is malformed (`コーヒーでを飲んだ`)
        if mo and mo.group("topic").endswith(("で", "に", "へ", "と", "が")):
            mo = None
        # `とても疲れた` is a degree adverb, not additive object `...+とて+も`
        if mo and mo.group("topic").endswith("とて"):
            mo = None
        # nouns ending in も create false additive matches: `もも食べた` would otherwise split
        # into topic `も` + particle も instead of wo-drop topic `もも`. a genuine additive on a
        # も-ending noun (`ももも食べた`) is vanishingly rare, so reject any も-ending topic here
        # and let the wo-drop path take the whole noun
        if mo and mo.group("topic").endswith("も"):
            mo = None
        if mo and re.search(r"(?:ませんでした|ません|なかった)$", mo.group("action")):
            mo = None
        # intransitive-action object inversion (`母も泳いだ` → `母を泳いだ`): the additive
        # object canonicalization inserts を, but an intransitive action cannot take the
        # topic as its object — the canonical surface is nonsense (or worse, an inverted
        # claim). speaker-additive `私も泳いだ` is the speaker's own event: strip the
        # additive marker and let the intransitive frame own the truthful activity write;
        # other nouns fall honest-None rather than corrupting
        if mo and mo.group("action") in EVENT_INTRANSITIVE_ACTION_TOPICS and re.fullmatch(EVENT_COMPANION_CORE + r"|私|僕|俺|自分|わたし|ぼく|おれ", mo.group("topic")):
            # a person topic can only be the subject-additive reading: `私も泳いだ` is the
            # speaker's own swim (も is nuance, drop it like emphasis adverbs) and `母も泳いだ`
            # is mom's — the subject-が path already canonicalizes third-person subjects
            # truthfully. object nouns (`パンも食べた`) keep the additive-object design
            reparse_mo = (mo.group("time") or "") + ("" if mo.group("topic") in ("私", "僕", "俺", "自分", "わたし", "ぼく", "おれ") else mo.group("topic") + "が") + mo.group("action")
            mo = None
            intransitive_mo = EVENT_INTRANSITIVE_WRITE_RE.fullmatch(reparse_mo)
            if intransitive_mo and intransitive_mo.group("action") in EVENT_INTRANSITIVE_ACTION_TOPICS:
                topic_mo = EVENT_INTRANSITIVE_ACTION_TOPICS[intransitive_mo.group("action")]
                event_mo = canonical_time_word(intransitive_mo.group("time") or "") + event_adjunct_from_match(intransitive_mo) + (intransitive_mo.groupdict().get("quantity") or "") + intransitive_mo.group("action")
                return topic_mo, event_mo
        if mo and not is_future_time_word(mo.group("time") or ""):
            topic = canonical_event_topic(mo.group("topic"))
            if topic is None:
                return None
            event = canonical_time_word(mo.group("time") or "") + topic + "を" + event_action_from_match(mo)
            return topic, event
    movement = EVENT_MOVEMENT_RE.fullmatch(normalized) or EVENT_MOVEMENT_LATE_COMPANION_RE.fullmatch(normalized) or EVENT_MOVEMENT_SOURCE_RE.fullmatch(normalized)
    if movement and not is_future_time_word(movement.group("time") or ""):
        # movement events have no object: `歯医者に行った`. indexed under the destination,
        # surface preserved; count correction uses the same adjunct canonical order
        # trailing focus particles on the destination (`コンビニとか行った`): keeping them
        # yields the ungrammatical canonical `コンビニとかに行った` and breaks query substring
        # scans — write-ack lying. the movement canonical is a normalization target
        # (に insertion, time canonicalization), so dropping them matches the emphasis-adverb
        # contract; とか/だけ never end legitimate place nouns. も excluded (くも/もも are real)
        topic = re.sub(r"(?:とか|だけ)$", "", movement.group("topic"))
        if "と" in topic or "や" in topic or invalid_ni_initial_topic(topic) or re.fullmatch(r"(?:(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?|(?:午前中|午前|午後|昼休み|朝|昼|夜|夕方|晩|深夜|夜中|正午|未明|真夜中|夜更け|早朝|明け方)(?:過ぎ|すぎ|ごろ|頃)?)", topic):
            return None
        quantity = movement.groupdict().get("quantity") or ""
        purpose_split = split_purpose_movement_topic(topic) if movement.group("particle") == "に" else None
        if purpose_split:
            object_topic, purpose_stem = purpose_split
            object_topic = canonical_event_topic(object_topic)
            if object_topic is not None:
                event = canonical_time_word(movement.group("time") or "") + event_adjunct_from_match(movement) + quantity + object_topic + "を" + purpose_stem + "に" + movement.group("action")
                return object_topic, event
        event = canonical_time_word(movement.group("time") or "") + event_adjunct_from_match(movement) + quantity + topic + movement.group("particle") + movement.group("action")
        return topic, event
    if "を" not in normalized and "へ" not in normalized:
        # manner te-adjunct + bare movement home (`歩いて帰った`): the intransitive frame has no
        # manner group and the chain frames expect an object — without this the write falls
        # through every frame despite being a high-frequency casual shape. surface verbatim
        manner_home = re.fullmatch(
            r"(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?(?P<manner>歩いて|走って|泳いで|自転車で)(?P<action>帰った|帰りました)(?:の)?。?",
            normalized,
        )
        if manner_home and not is_future_time_word(manner_home.group("time") or ""):
            event = canonical_time_word(manner_home.group("time") or "") + manner_home.group("manner") + manner_home.group("action")
            return "帰り", event
        intransitive = EVENT_INTRANSITIVE_WRITE_RE.fullmatch(normalized)
        if intransitive and not is_future_time_word(intransitive.group("time") or ""):
            # objectless intransitive events are indexed under the verb-stem key, but the stored
            # surface stays the natural action sentence (`昨日疲れた` / `昨日母が疲れた`)
            topic = EVENT_INTRANSITIVE_ACTION_TOPICS[intransitive.group("action")]
            quantity = intransitive.groupdict().get("quantity") or ""
            event = canonical_time_word(intransitive.group("time") or "") + event_adjunct_from_match(intransitive) + quantity + intransitive.group("action")
            return topic, event
        movement_future = parse_movement_future_write(normalized)
        if movement_future:
            return movement_future
        intransitive_future = EVENT_INTRANSITIVE_FUTURE_RE.fullmatch(future_plan_write_text(normalized))
        if intransitive_future and is_future_write_time(intransitive_future.group("time") or ""):
            topic = EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS[intransitive_future.group("action")]
            action = intransitive_future.group("action")
            if not action.endswith("ます"):
                action += "予定"
            quantity = intransitive_future.groupdict().get("quantity") or ""
            event = canonical_time_word(intransitive_future.group("time") or "", future=True) + event_adjunct_from_match(intransitive_future) + quantity + action
            return topic, event
        # high-frequency transitive seed lexicon for casual wo-drop: `コーヒー飲んだ`.
        # stored canonically with を so retrieval/count/correction stay uniform; unsupported
        # verbs remain honest unknown rather than risking unconstrained morphology guesses
        drop_wo = EVENT_DROP_WO_WRITE_RE.fullmatch(normalized)
        if drop_wo and re.fullmatch(EVENT_TIME_PATTERN, drop_wo.group("topic")):
            drop_wo = None
        if drop_wo and drop_wo.group("topic") in ("も", "で", "と"):
            drop_wo = None
        # `予約注文した` is the compound activity "preordered", not ordering a reservation;
        # object insertion would invert the claim
        if drop_wo and drop_wo.group("topic") == "予約" and drop_wo.group("action").startswith("注文"):
            drop_wo = None
        # count-first dual suru/light-verb forms (`5回確認した`/`5回やった`): the greedy
        # object frame steals occurrences as an object. dual suru reparse is useful coverage;
        # objectless やった has no retrievable activity topic, so it falls honest-None
        if drop_wo:
            drop_count = drop_wo.group("topic") + (drop_wo.groupdict().get("quantity_late") or "")
            if (re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)回", drop_count) or LENGTH_QUANTITY_FULL_RE.fullmatch(drop_count)) and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました", "やった", "やりました"):
                drop_wo = None
            # duration-first objectless steals (`2時間確認した`/`30分練習した`/`3時間半予約した`):
            # the duration either fuses into the topic whole, digit-splits across topic+quantity_late,
            # or splits across quantity+topic (`3時間`+`半`). no real object consists solely of
            # quantity fragments, so discard regardless of action — suru reparse owns dual stems,
            # other verbs fall honest-None instead of writing `間を確認した`-class corruption
            if drop_wo and DURATION_QUANTITY_FULL_RE.fullmatch((drop_wo.groupdict().get("quantity") or "") + drop_count):
                drop_wo = None
        # uncertain/exemplifying markers (`でも/とか`) do not establish the exact object;
        # reject them instead of storing the marker as part of the topic
        if drop_wo and drop_wo.group("topic").endswith(("でも", "とか", "なんか")):
            drop_wo = None
        # focus-particle/repetition-adverb steal (`昨日こそ泳いだ` → nonsense `こそを泳いだ`):
        # こそ/だけ/さえ/すら/のみ as a whole topic are time/predicate-focus particles and
        # 再び is a repetition adverb — never object nouns. object-focus (`パンこそ食べた`)
        # already lands in the drop_marker group and stays unaffected
        if drop_wo and drop_wo.group("topic") in ("こそ", "だけ", "さえ", "すら", "のみ", "ばっか", "ばかり", "ばっかり", "再び", "ふたたび", "超", "ガチ", "ばり", "再", "再度", "再び"):
            drop_wo = None
        # manner-adverb steal (`強く確認した` → nonsense `強くを確認した`): quantity-core
        # lexicon adverbs as a bare whole topic are manner adjuncts, never object nouns —
        # discard so the suru/intransitive reparse owns the input or it falls honest-None
        if drop_wo and re.fullmatch(r"(?:たくさん|いっぱい|少し|かなり|とても|すごく|めちゃくちゃ|めっちゃ|めちゃ|早く|はやく|速く|遅く|おそく|ゆっくり|ぐっすり|そっと|こっそり|急いで|きっちり|お腹いっぱい|腹いっぱい|のんびり|ばたばた|じっくり|ぐったり|ざっと|さくっと|ちらっと|軽く|激しく|強く|弱く|長く|短く|深く|浅く|高く|優しく|厳しく|楽しく|嬉しく|悲しく|寂しく|苦しく|悔しく|怖く|忙しく|寒く|暑く|暖かく|温かく|涼しく|一瞬|きっぱり|きちんと)", drop_wo.group("topic")):
            drop_wo = None
        # companion-fusion guard (`友達と練習した`): when the companion pattern misses,
        # a topic ending in と is the companion particle fused into the object — inserting
        # を after it (`友達とを練習した`) is nonsense. nouns never end in bare と
        # (`りんごとみかん` compounds end in a noun, so they are unaffected)
        if drop_wo and drop_wo.group("topic").endswith("と"):
            drop_wo = None
        # bare compound-verb steal (`思い出した` -> topic `思い`+`出した` — nonsense `思いを出した`):
        # the whole surface is one compound verb, so there is no object; honest-None beats the
        # corrupted memory. object inputs (`宿題やり直した`) never concatenate to a bare verb
        # 出かける steal (`渋谷出かけた` -> `渋谷出をかけた` nonsense): かけた is a drop-wo object
        # verb, but topic-final 出+かけた is never a real object construction — it is the
        # movement compound 出かける with a destination. reject so the ni-drop movement frame
        # (which runs later) owns the input; `電話かけた` stays — 電話 does not end in 出
        if drop_wo and drop_wo.group("action") in ("かけた", "かけました", "かけてない", "かけていない") and drop_wo.group("topic").endswith("出"):
            drop_wo = None
        if drop_wo and (drop_wo.group("topic") + drop_wo.group("action")) in DROP_WO_COMPOSITE_FRAME_VERBS:
            # composite-compound concatenation is a hard reject: the input IS the bare
            # compound and downstream object frames re-capture stem+tail into meaning-
            # changing nonsense (`食べ切った` → `食べを切った` claims cutting food). plain
            # drop-wo-action concatenation (`提出`+`した` → `提出した`) must NOT reject:
            # objectless suru writes concatenate by design and rely on falling through
            # to the suru frame — game894's cross-topic completion depends on it
            return None
        if drop_wo and (drop_wo.group("topic") + drop_wo.group("action")) in DROP_WO_COMPOUND_GUARD_SET:
            drop_wo = None
        # object+compound-verb suffix split (`子供寝かしつけた` → topic `子供寝かし`+`つけた`):
        # the exact test misses because the object noun leads the concatenation, but the tail
        # still ends inside a registered composite verb — the split surface `子供寝かしをつけた`
        # inverts putting-the-child-to-bed into attaching something. a real `Xをつけた` object
        # input never ends in a compound stem (`寝かし`/`言い` are verb stems, not object-noun
        # tails), so the suffix test keeps the zero-false-positive property. the frame cannot
        # represent compound-verb events, so honest-None is the truthful target.
        # the composite verb must be LONGER than the action: when they are equal the frame
        # captured the whole compound as its action (`アイデア`+`思いついた`) and the parse is
        # legitimate object+compound — game833 pins those (first-version regression, battery-detected)
        if drop_wo:
            drop_wo_concat = drop_wo.group("topic") + drop_wo.group("action")
            if drop_wo_concat not in DROP_WO_COMPOUND_GUARD_SET and any(
                len(verb) < len(drop_wo_concat) and len(verb) > len(drop_wo.group("action")) and drop_wo_concat.endswith(verb) and verb.endswith(drop_wo.group("action"))
                for verb in DROP_WO_COMPOSITE_FRAME_VERBS
            ):
                drop_wo = None
        # manner-led compound steal (`たくさん食べ切った` → topic `たくさん食べ`+`切った` —
        # canonical reorder mangles to nonsense `食べをたくさん切った`, inverting the completion
        # compound into a cutting event): the exact concatenation test above misses because the
        # manner adverb fuses into the topic capture. strip the leading manner/quantity lead
        # from a probe copy — a real object input never concatenates to a registered verb even
        # after the strip, so the test keeps its zero-false-positive property
        if drop_wo:
            drop_wo_probe = drop_wo.group("topic")
            for drop_wo_lead in ("ちゃんと", "しっかり", "ゆっくり", "たくさん", "いっぱい", "早く", "速く", "遅く", "もっと", "ずっと", "よく", "まず", "めっちゃ", "超", "軽く", "激しく", "強く", "弱く", "長く", "短く", "深く", "浅く", "高く", "優しく", "厳しく", "楽しく", "全部", "半分"):
                if drop_wo_probe.startswith(drop_wo_lead) and len(drop_wo_probe) > len(drop_wo_lead):
                    drop_wo_probe = drop_wo_probe[len(drop_wo_lead):]
                    break
            if drop_wo_probe != drop_wo.group("topic") and (drop_wo_probe + drop_wo.group("action")) in DROP_WO_COMPOSITE_FRAME_VERBS:
                return None
        # subject+intransitive-compound steal (`雨降り始めた`/`子供泣き始めた` particle-less): the
        # surface really is subject+始める/すぎ compound, but the drop-wo frame splits inside the
        # compound (topic `雨降り`+`始めた`) and canonicalizes nonsense (`雨降りを始めた`). the
        # intransitive frame only accepts the particle-marked subject, so reject honestly
        if drop_wo:
            drop_surface = drop_wo.group("topic") + drop_wo.group("action")
            for intransitive_action in EVENT_INTRANSITIVE_ACTION_TOPICS:
                if (
                    len(intransitive_action) >= 4
                    and len(drop_surface) > len(intransitive_action)
                    and drop_surface.endswith(intransitive_action)
                    and intransitive_action.endswith(("始めた", "始めました", "すぎた", "すぎました", "過ぎた", "過ぎました", "出した", "出しました"))
                ):
                    drop_wo = None
                    break
        # benefactive/auxiliary constructions (`奢ってもらった`): a te/de-ending "topic" is the
        # te-form of a verb, never a noun object — the benefactive reading is unsupported, so
        # reject instead of storing the nonsense `奢ってをもらった` surface
        if drop_wo and drop_wo.group("topic").endswith(("て", "で")):
            drop_wo = None
        # te-compound fusion (`カレー食べて映画見た`/`起きて顔洗った`): a medial te/de marks the
        # first verb's te-form fused into the "topic" — the real schema is multi-event, so
        # reject instead of storing garbage topics no query can reach truthfully
        if drop_wo and re.search(r"[^てで][てで].", drop_wo.group("topic")):
            drop_wo = None
        # adverb-morphology fusion (`きっぱり泳いだ` → `きっぱりを泳いだ`): mimetics are an
        # open class the manner slot cannot enumerate. the structural signature is narrow:
        # っXり mimetic phonology (`きっぱり`/`すっぱり`) and adjective-derived く-adverbs —
        # bare り-endings are real nouns (`ひまわり` — the renkyu regression), so they are
        # deliberately not covered. converts the fake-object corruption into honest-None
        if drop_wo and re.search(r"(?:っ[ぁ-ん]り|[ぁ-ん]く)$", drop_wo.group("topic")) and re.fullmatch(r"[ぁ-ん]+", drop_wo.group("topic")):
            drop_wo = None
        if drop_wo and invalid_transport_drop_wo_topic(drop_wo.group("topic"), drop_wo.group("action")):
            drop_wo = None
        drop_wo_bare_weekday = drop_wo and re.fullmatch(r"[月火水木金土日]曜(?:日)?", drop_wo.group("time") or "")
        if drop_wo and (drop_wo_bare_weekday or not is_future_time_word(drop_wo.group("time") or "")):
            drop_wo = _refuse_trailing_hiragana_place(drop_wo)
            # time-word swallow (`昨日にんじん買った` -> place `昨日に`): the place chain backtracks
            # over the leading time word when the object starts with a particle char. the time word
            # is never a real place — re-interpret: strip it into the time slot, fuse the remainder
            # fragment back into the topic (`に` + `んじん`)
            if drop_wo.groupdict().get("place") and not drop_wo.group("time"):
                place_tw = re.match(EVENT_TIME_PATTERN, drop_wo.group("place"))
                if place_tw:
                    rest_fragment = drop_wo.group("place")[place_tw.end():]
                    drop_wo = _RefusedPlaceMatch(
                        drop_wo,
                        rest_fragment + drop_wo.group("topic"),
                        None,
                        time_word=place_tw.group(0),
                    )
            drop_topic_raw = drop_wo.group("topic")
            # same dative-additive fusion as the suru frame (`妹にも貸した` -> topic `も貸`):
            # strip only behind a particle-ending place so も-initial nouns stay intact
            if drop_topic_raw.startswith("も") and len(drop_topic_raw) > 2 and (drop_wo.groupdict().get("place") or "").endswith(("に", "へ", "で", "から", "にて", "と一緒に")):
                drop_topic_raw = drop_topic_raw[1:]
            # compound-verb stem fusion (`財布見つけた`): continuative-stem+つける compounds split
            # at the wrong boundary — topic `財布見`+action `つけた` is nonsense Japanese; the
            # real verb is 見つける. move the stem back into the action. empty remainder means
            # the write was objectless (`見つけた` — object unknown): reject honest per the
            # objectless design. legitimate objects never end in these stems
            drop_action = drop_wo.group("action")
            if drop_action in ("つけた", "つけました") and drop_topic_raw.endswith(("見", "寝")):
                drop_topic_raw = drop_topic_raw[:-1]
                drop_action = ("見" if drop_wo.group("topic").endswith("見") else "寝") + drop_action
                if not drop_topic_raw:
                    return None
            topic = canonical_event_topic(drop_topic_raw)
            if topic is None:
                return None
            quantity = drop_wo.groupdict().get("quantity") or drop_wo.groupdict().get("quantity_late") or ""
            event = canonical_time_word(drop_wo.group("time") or "") + (drop_wo.groupdict().get("clock") or "") + clock_only_place(drop_wo) + topic + "を" + event_adjunct_from_match(drop_wo, skip_clock_place=True) + quantity + HIRAGANA_DROP_WO_TO_KANJI.get(drop_action, drop_action)
            index_topic = spend_purpose_index_topic(topic, drop_action, drop_wo.groupdict().get("place") or "") or topic
            return index_topic, event
        # casual ni-drop movement: `コンビニ行った`/`学校行く` — same speech register as the
        # wo-drop above. canonicalized with に so retrieval stays uniform. conservative like
        # suru: unsupported shapes degrade to local noise, never cross-contaminate queries
        ni_drop = re.fullmatch(
            r"(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
            r"(?P<companion>" + EVENT_COMPANION_CORE + r"と)?"
            r"(?:(?P<clock>(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?に))?"
            r"(?P<manner>歩いて|走って|泳いで|自転車で|新幹線で|飛行機で|地下鉄で|タクシーで|バイクで|電車で|バスで|徒歩で|車で)?"
            r"(?P<tadj>[^をはがにへ？\s、。]{1,10}(?:上がり|終わり|帰り|あがり|おわり|かえり)に)?"
            r"(?P<topic>[^をはがにへ？\s、。]{1,10}?)(?P<action>行ってきました|行ってきた|行っていない|行ってない|行きました|行った|来ました|来た|帰っていない|帰ってない|帰りました|帰った|寄りました|寄った|着きました|着いた|出かけました|出かけた|向かいました|向かった|乗りました|乗った|入りました|入った|行ってくる|行ってきます|行く|行きます|帰る|帰ります|来る|来ます|寄る|寄ります|着く|着きます|出かける|出かけます|向かう|向かいます|乗る|乗ります|入る|入ります)(?P<plan>予定)?(?:の)?。?",
            normalized,
        )
        if ni_drop and ni_drop.group("topic") == "出" and ni_drop.group("action").startswith(("来た", "来ました", "来て", "き")):
            # `出来た`/`出来てない` is the single word "completed/came out" — splitting it as
            # destination 出 + 来た canonicalizes the meaningless `出に来た` behind a false ack.
            # the kanji form has no supported frame (hiragana できた is occurrence-owned), so
            # honest-None beats the inversion
            ni_drop = None
        # X-着く/X-行く compound inversion (`落ち着いた` → `落ちに着いた`): the stem is a verb
        # stem, never a destination — splitting inserts に into a single compound verb and
        # canonicalizes nonsense (calmed-down becomes arrived-at-the-falling). same exact
        # concatenation test as the drop-wo guard: a real destination never concatenates
        # with the movement action into a registered verb
        if ni_drop and (ni_drop.group("topic") + ni_drop.group("action")) in DROP_WO_COMPOUND_GUARD_SET:
            ni_drop = None
        if ni_drop and not re.fullmatch(EVENT_TIME_PATTERN, ni_drop.group("topic")):
            ni_topic_raw = ni_drop.group("topic")
            # leading quantity fusion (`3回ジム行った`): the count adjunct fuses into the index
            # key (`3回ジム`) — unreachable memory, and count queries re-quantify the fused
            # surface into nonsense doubling (`3回ジムに3回行った`). extract the quantity into
            # the canonical prefix; the index key is the bare destination
            ni_quantity_prefix = ""
            quantity_lead = re.match(r"^(?P<q>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度|時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m))(?P<rest>[^をはがにへ？\s、。]{2,})$", ni_topic_raw)
            if quantity_lead:
                ni_quantity_prefix = quantity_lead.group("q")
                ni_topic_raw = quantity_lead.group("rest")
            # trailing focus particles (`コンビニとか行った`/`コンビニだけ行った`) — same
            # class as the に-marked movement frame: the canonical inserts に, so the
            # particles must drop or the canonical is ungrammatical and query scans miss
            ni_topic_raw = re.sub(r"(?:とか|だけ)$", "", ni_topic_raw)
            topic = canonical_event_topic(ni_topic_raw)
            if topic is not None:
                future = ni_drop.group("action") in ("行ってくる", "行ってきます", "行く", "行きます", "帰る", "帰ります", "来る", "来ます", "寄る", "寄ります", "着く", "着きます", "出かける", "出かけます", "向かう", "向かいます", "乗る", "乗ります", "入る", "入ります")
                if future and not is_future_write_time(ni_drop.group("time") or ""):
                    pass
                elif not future and is_strictly_future_write_time(ni_drop.group("time") or "") and not (
                    # bare weekdays are tense-directed: `土曜日に行った` means LAST saturday and the
                    # canonical already resolves there. the strict check re-infers with future=True
                    # (year bump) and would circularly reject a coherent past write — re-check
                    # against the past-directed resolution instead
                    absolute_date_for_time(canonical_time_word(ni_drop.group("time") or "", future=False), future=False) is not None
                    and absolute_date_for_time(canonical_time_word(ni_drop.group("time") or "", future=False), future=False) < current_date().isoformat()
                ):
                    pass
                else:
                    action = ni_drop.group("action")
                    if future and not action.endswith("ます"):
                        action += "予定"
                    if action in ("来た", "来ました", "帰った", "帰りました") and re.fullmatch(EVENT_COMPANION_CORE, topic):
                        # person-subject arrival (`母来た` = mom came over): に-insertion would
                        # canonicalize the inverted nonsense `母に来た` — one does not arrive AT
                        # a person. the subject reading is the only viable one for person topics
                        event = canonical_time_word(ni_drop.group("time") or "", future=future) + (ni_drop.groupdict().get("clock") or "") + ni_quantity_prefix + topic + "が" + action
                        return topic, event
                    event = canonical_time_word(ni_drop.group("time") or "", future=future) + (ni_drop.groupdict().get("clock") or "") + (ni_drop.group("companion") or "") + (ni_drop.groupdict().get("manner") or "") + (ni_drop.groupdict().get("tadj") or "") + ni_quantity_prefix + topic + "に" + action
                    return topic, event
        # objectless suru-verbs: `昨日ジョギングした`. the activity noun itself is the topic
        # (`ジョギングの経験は？` is the natural query). stored particle-less; conservative:
        # past only, min 2-char topic avoids godan false positives like `貸した`/`出した`.
        # residual noise risk: unsupported を-drop transitives ending in した (e.g. `蒸した`) store under
        # a garbage fused topic, but that noise is local and never matches real queries
        suru = EVENT_SURU_WRITE_RE.fullmatch(normalized)
        # `昨日貸した` is an objectless transitive, not a suru-verb; without the guard the
        # unconsumed time word fuses into the topic. legit topics never start with time words
        if suru and re.match(EVENT_TIME_PATTERN, suru.group("topic")):
            suru = None
        # negative te-ki fragments (`泳いできませんでした`): the place pattern consumes the
        # te-form (`泳いで`) and the leftover negative auxiliary splits as topic `きませんで`
        # + action `した` — a pure verb fragment, never a suru noun. unsupported compound
        # negatives must fall honest-None instead of writing garbage behind an ack
        if suru and suru.group("action") == "した" and suru.group("topic").endswith("ませんで"):
            suru = None
        # bare masu-form transitives (`読みました`) otherwise split as topic `読みま` + `した`;
        # a real suru noun ending in bare ま is vanishingly rare compared with that corruption
        if suru and suru.group("action") == "した" and suru.group("topic").endswith("ま"):
            suru = None
        # bare compound-verb steal, suru edition (`思い出した` -> suru topic `思い出`): the whole
        # surface is one compound verb (objectless), so the suru parse is a stem-concatenation
        # artifact. same exact-concatenation test as the drop-wo guard — real suru nouns
        # (`練習した`/`掃除した`) are not object-taking drop-wo verbs, so they never collide
        if suru and suru.group("action") in ("した", "しました", "してない", "していない") and (suru.group("topic") + suru.group("action")) in DROP_WO_COMPOUND_ONLY_SET:
            suru = None
        # subject+intransitive-compound steal, suru edition (`雨降り出した` -> suru topic
        # `雨降り出`): same suffix test as the drop-wo guard — the surface really is
        # subject+始める/すぎ/出す intransitive compound, and concatenating the stem into a
        # suru topic indexes garbage (`子供泣き出`) no query can reach
        if suru and suru.group("action") in ("した", "しました"):
            suru_surface = suru.group("topic") + suru.group("action")
            for intransitive_action in EVENT_INTRANSITIVE_ACTION_TOPICS:
                if (
                    len(intransitive_action) >= 4
                    and len(suru_surface) > len(intransitive_action)
                    and suru_surface.endswith(intransitive_action)
                    and intransitive_action.endswith(("始めた", "始めました", "すぎた", "すぎました", "過ぎた", "過ぎました", "出した", "出しました"))
                ):
                    suru = None
                    break
        # unextracted companion/coordination particles in a suru topic mean the optional
        # adjunct patterns failed (`友達や家族と話した`); do not index that fused noun phrase
        if suru and ("と" in suru.group("topic") or "や" in suru.group("topic") or invalid_ni_initial_topic(suru.group("topic"))):
            suru = None
        # te-chain fusion (`起きて歯磨きした`): the first verb's te-form fuses into the suru
        # topic — same guard as the drop-wo frame. chains ending in suru verbs are not the
        # supported chain shape (those end in movement verbs), so reject into honest fallback
        if suru and re.search(r"[^てで][てで].", suru.group("topic")):
            suru = None
        if suru and not is_future_time_word(suru.group("time") or ""):
            topic = suru.group("topic")
            # fullwidth count-first forms (`２回確認した`) are outside the quantity lexicon;
            # without support the count fuses into the activity topic behind a false ack
            if re.match(r"^[０-９]+回", topic):
                return None
            quantity = suru.groupdict().get("quantity") or ""
            if quantity and suru.groupdict().get("quantity_no") and re.fullmatch(EVENT_NUMERIC_QUANTITY_CORE, quantity):
                topic = quantity + "の" + topic
                quantity = ""
            # additive も on suru topics (`掃除もした`): strip like the object frame does;
            # も-ending suru nouns are rare enough that the fused topic is the bigger evil
            if topic.endswith("も") and len(topic) > 2:
                topic = topic[:-1]
            # leading も is the dative-additive fused into the topic after the place pattern
            # consumed the recipient particle (`父にも連絡した` -> place `父に` + topic `も連絡`).
            # the place-ending particle makes the も unambiguous — も-initial nouns (もやし)
            # never follow a particle here
            if topic.startswith("も") and len(topic) > 2 and (suru.groupdict().get("place") or "").endswith(("に", "へ", "で", "から", "にて", "と一緒に")):
                topic = topic[1:]
            # money amount is an argument of the activity (`500円課金した`), not part of
            # the activity noun; fused indexing makes the plain `課金した？` query miss
            money_split = split_event_money_topic(topic)
            if money_split:
                money, topic = money_split
                quantity += money
            index_topic = attributive_quantity_index_topic(topic)
            event = canonical_time_word(suru.group("time") or "") + event_adjunct_from_match(suru) + quantity + topic + suru.group("action")
            return index_topic, event
        suru_future = EVENT_SURU_FUTURE_RE.fullmatch(future_plan_write_text(normalized))
        if suru_future and re.match(EVENT_TIME_PATTERN, suru_future.group("topic")):
            suru_future = None
        if suru_future and ("と" in suru_future.group("topic") or "や" in suru_future.group("topic") or invalid_ni_initial_topic(suru_future.group("topic"))):
            suru_future = None
        if suru_future and is_future_write_time(suru_future.group("time") or ""):
            topic = suru_future.group("topic")
            quantity = suru_future.groupdict().get("quantity") or ""
            if quantity and suru_future.groupdict().get("quantity_no") and re.fullmatch(EVENT_NUMERIC_QUANTITY_CORE, quantity):
                topic = quantity + "の" + topic
                quantity = ""
            if topic.endswith("も") and len(topic) > 2:
                topic = topic[:-1]
            # leading も is the time-additive clitic drifted into the topic (`明日も掃除する`
            # indexed under `も掃除` — unreachable write-ack lying). suru nouns never start
            # with も — strip like the past frame's place-adjacent case
            if topic.startswith("も") and len(topic) > 2:
                topic = topic[1:]
            action = suru_future.group("action")
            if action in ("やります", "やる", "する"):
                action = "する予定"
            money_split = split_event_money_topic(topic)
            if money_split:
                money, topic = money_split
                quantity += money
            index_topic = attributive_quantity_index_topic(topic)
            event = canonical_time_word(suru_future.group("time") or "", future=True) + event_adjunct_from_match(suru_future) + quantity + topic + action
            return index_topic, event
    future_text = future_plan_write_text(normalized)
    drop_future = EVENT_DROP_WO_FUTURE_WRITE_RE.fullmatch(future_text)
    # も-ending topics stay with the を/も-marked frame below: additive-も object futures
    # (`明日映画も見る`) are owned there, and `明日もも食べる` is documented-rejected noun/additive
    # ambiguity — this frame must not swallow either
    if drop_future and drop_future.group("topic") and len(drop_future.group("topic")) >= 2 and not drop_future.group("topic").endswith("も") and not re.match(EVENT_TIME_PATTERN, drop_future.group("topic")):
        if is_future_write_time(drop_future.group("time") or ""):
            df_topic = canonical_event_topic(drop_future.group("topic"))
            if df_topic is not None:
                df_action = drop_future.group("action")
                # mirror the を-marked frame exactly: dictionary forms take 予定, masu forms
                # stay as surface (polite morphology conversion is deliberately avoided there)
                if not df_action.endswith("ます"):
                    df_action += "予定"
                df_event = canonical_time_word(drop_future.group("time") or "", future=True) + clock_only_place(drop_future) + df_topic + "を" + event_adjunct_from_match(drop_future, skip_clock_place=True) + df_action
                return attributive_quantity_index_topic(df_topic), df_event
    future_match = EVENT_FUTURE_WRITE_RE.fullmatch(future_text)
    if not future_match or not is_future_write_time(future_match.group("time") or ""):
        return parse_movement_future_write(future_text)
    action = future_match.group("action")
    # shortcut: polite dictionary-form conversion is morphology-dependent; keep ます form as surface instead of risky conversion
    if not action.endswith("予定") and not action.endswith("ます"):
        action += "予定"
    if future_match.group("objp") == "も":
        raw_topic = future_match.group("topic")
        if (
            re.fullmatch(EVENT_TIME_PATTERN, raw_topic)
            or raw_topic.endswith(("で", "に", "へ", "と", "が", "も", "とて"))
        ):
            return None
    surface_topic = canonical_event_topic(future_match.group("topic"))
    if surface_topic is None:
        return None
    topic = attributive_quantity_index_topic(surface_topic)
    event = canonical_time_word(future_match.group("time") or "", future=True) + clock_only_place(future_match) + surface_topic + "を" + event_adjunct_from_match(future_match, skip_clock_place=True) + action
    return topic, event


def parse_movement_future_write(normalized):
    normalized = future_plan_write_text(normalized)
    match = EVENT_MOVEMENT_FUTURE_RE.fullmatch(normalized) or EVENT_MOVEMENT_LATE_COMPANION_FUTURE_RE.fullmatch(normalized) or EVENT_MOVEMENT_SOURCE_FUTURE_RE.fullmatch(normalized)
    if not match or not is_future_write_time(match.group("time") or ""):
        return None
    action = match.group("action")
    if not action.endswith("ます"):
        action += "予定"
    topic = match.group("topic")
    if "と" in topic or "や" in topic or invalid_ni_initial_topic(topic) or re.fullmatch(r"(?:(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?|(?:午前中|午前|午後|昼休み|朝|昼|夜|夕方|晩|深夜|夜中|正午|未明|真夜中|夜更け|早朝|明け方)(?:過ぎ|すぎ|ごろ|頃)?)", topic):
        return None
    quantity = match.groupdict().get("quantity") or ""
    purpose_split = split_purpose_movement_topic(topic) if match.group("particle") == "に" else None
    if purpose_split:
        object_topic, purpose_stem = purpose_split
        object_topic = canonical_event_topic(object_topic)
        if object_topic is not None:
            event = canonical_time_word(match.group("time") or "", future=True) + event_adjunct_from_match(match) + quantity + object_topic + "を" + purpose_stem + "に" + action
            return object_topic, event
    event = canonical_time_word(match.group("time") or "", future=True) + event_adjunct_from_match(match) + quantity + topic + match.group("particle") + action
    return topic, event


# bare あと carries the time reading when followed by で/から/は (`あとで寄る` = later) —
# stripping it there leaves the particle as a garbage topic prefix (`でスーパー`) behind an
# inherited time frame (`明日でスーパーに寄る予定` — nonsense canonical, user-visible corruption).
# same guard as the iterative interjection strip
DISCOURSE_TIME_CONNECTIVE_RE = re.compile(r"^(?:そして|それから|それで|そのあと|その後|あと(?!で|から|は)|それと)[、]?")


def parse_event_write_multi(content):
    # sentence-split compound writes: `昨日映画を見た。そして本を読んだ`.
    # conservative: every clause must parse as an event write; time inheritance requires a connective
    # medial contrastive connective (`映画見たんだけど面白かった`): the けど chain joins complete
    # clauses — split at the boundary like 。！ so the eval-attachment below can compose the
    # impression clause with the event clause. trailing-only forms produce a single part and
    # fall through to the single-write trailing strip; sentence-initial だけど is a conjunction
    # and its empty leading part is filtered
    split_text = re.sub(r"(?:なんだけど|なんですけど|んだけど|んですけど|だけれども|だけれど|だけど|けれども|けれど|けど)(?=.)", "。", content)
    # past-causal clause split (`昨日疲れたから寝た`/`本を読んだので寝た`): both clauses are
    # true events but the single-write path either dropped the cause clause entirely
    # (`疲れた` unindexed — write-ack lying) or fused the whole surface under junk keys
    # (`読んだ` as a fake topic). `たから`/`たので` match only past-tense causal endings:
    # てから (temporal sequence) follows て, んだから (explanatory) follows だ, and
    # source-movement から follows a noun — none collide
    split_text = re.sub(r"(?<=[ぁ-んァ-ヶ一-龥々][ただ])(?<!てた)(?:から|ので)(?=.)", "。", split_text)
    # temporal-subordinate split: `見た時に`/`見たときに` end the subordinate clause; the
    # progressive 間に form keeps its ている inside the first clause (`見ている` parses as
    # the progressive event, same assertion)
    split_text = re.sub(r"(?<=[ただ])(?:時|とき)に(?=.)", "。", split_text)
    # the progressive subordinate converts to the plain past: `映画を見ている間に寝た` asserts
    # the movie was watched — the progressive nuance is noise for memory (same contract as
    # the completive collapse), and `昨日映画を見ている` is a tense conflict the frames reject
    split_text = re.sub(r"ている間に(?=.)", "た。", split_text)
    split_text = re.sub(r"でいる間に(?=.)", "だ。", split_text)
    # うちに/後で share the both-events-true semantics: `見ているうちに寝た` asserts the
    # watching like 間に, and `見た後で食べた` asserts the watching (it already happened) —
    # both split into two true events. 前に is excluded here: the subordinate event has
    # explicitly NOT happened yet, so the single-write strip owns it instead
    split_text = re.sub(r"ているうちに(?=.)", "た。", split_text)
    split_text = re.sub(r"でいるうちに(?=.)", "だ。", split_text)
    split_text = re.sub(r"(?<=[ただ])(?:後|あと)で(?=.)", "。", split_text)
    split_text = re.sub(r"(?<=[ぁ-んァ-ヶ一-龥々][ただ])(?<!てた)(?:のに|が)(?=.)", "。", split_text)
    split_text = re.sub(r"(?<=[ぁ-んァ-ヶ一-龥々][ただ])(?<!てた)ら(?=.{1,30}(?:た|だ|ました)。?$)", "。", split_text)
    parts = [part.strip() for part in re.split(r"[。！]", split_text) if part.strip()]
    if len(parts) < 2:
        return None
    results = []
    inherited_time = ""
    # clause-connector splits (causal/temporal/concessive/sequential) link their clauses into
    # one sentence about one time frame — `昨日疲れたから寝た` asserts the sleep on the same
    # day, unlike sentence-boundary `。` splits where the scope is genuinely ambiguous. the
    # connector evidence is erased by the substitution above, so capture it here and let
    # those parts inherit time exactly like そして-connective parts
    connector_linked = bool(
        re.search(r"(?<=[ぁ-んァ-ヶ一-龥々][ただ])(?<!てた)(?:から|ので|のに|が)(?=.)", content)
        or re.search(r"(?<=[ただ])(?:時|とき)に(?=.)", content)
        or re.search(r"[てで]いる間に(?=.)", content)
        or re.search(r"[てで]いるうちに(?=.)", content)
        or re.search(r"(?<=[ただ])(?:後|あと)で(?=.)", content)
        or re.search(r"(?<=[ぁ-んァ-ヶ一-龥々][ただ])(?<!てた)ら(?=.{1,30}(?:た|だ|ました)。?$)", content)
    )
    for part in parts:
        connective = DISCOURSE_TIME_CONNECTIVE_RE.match(part)
        if connective:
            part = part[connective.end():]
        parsed = parse_event_write(part)
        if parsed and not valid_quantity_write(parsed[1]):
            parsed = None
        bare_eval = re.fullmatch(r"(?P<intens>めっちゃ|超|すっごく|すごく|とても|めちゃ)?(?P<adj>" + EVAL_ADJ_WRITE_LEXICON + r")(?:の)?", part)
        if not parsed and results and bare_eval:
            part = bare_eval.group("adj")
            # sentence-split evaluation (`映画見た！面白かった！`): the bare eval clause is the
            # impression of the event just written — objectless eval is honestly unparseable
            # alone (ambiguous referent), but in the compound the referent is the previous
            # clause's topic. attach as the は-eval canonical so query/correction reach it
            prev_topic = results[-1][0]
            prev_time = event_time_prefix(results[-1][1])
            eval_composed = (prev_time or "") + prev_topic + "は" + part
            parsed = parse_event_write(eval_composed)
        if not parsed and connective:
            # timeless future forms need a temporal frame before the directional future parser
            # accepts them. later clauses use the clause frame; only a connective at turn start
            # may look back to the previous utterance
            frame_candidates = ([inherited_time] if inherited_time else [])
            if not results:
                frame_candidates.extend(time_word for time_word in discourse_time_candidates() if time_word not in frame_candidates)
            for frame_time in frame_candidates:
                parsed = parse_event_write(frame_time + part)
                if parsed:
                    break
        if not parsed:
            return None
        topic, event = parsed
        # `そして本を読んだ` continues the temporal context of the previous clause or, at the
        # start of a turn, the previous utterance; without a connective the scope is ambiguous
        event_time = event_time_prefix(event)
        if (connective or connector_linked) and not event_time:
            if inherited_time:
                event = inherited_time + event
            elif not results:
                discourse_time = discourse_time_for_event(event)
                if discourse_time:
                    event = discourse_time + event
            event_time = event_time_prefix(event)
        if event_time:
            inherited_time = event_time
        results.append((topic, event))
    return results


def is_event_write_any(content):
    return bool(parse_event_write_discourse(content) or parse_event_write_multi(content))


EVENT_NEGATIVE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    # negative frames topicalize the object with は as often as を: `カレーは作らなかった`.
    # the negative ending keeps this unambiguous with positive fact shapes
    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?P<quantity_no>の)?)?(?P<topic>[^をは？\s、。]{1,15})(?:を|は)(?P<action>[^。？]{1,30}(?:ませんでした|ません|なかった))(?:よね|よ|ね|の)?。?$"
)
EVENT_REPLACEMENT_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?:の)?)?(?P<topic>[^をは？\s、。]{1,15})を(?P<wrong_action>[^。？]{1,30}?)(?:の)?(?:で|では)なく(?P<positive>.+?)。?$"
)
COMPOUND_CORRECTION_RE = re.compile(r"^(?P<negative>[^。]+)。(?P<positive>.+)$")
EVENT_COUNT_CORRECTION_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?:の)?)?(?P<topic>[^をは？\s、。]{1,15})を(?P<action>[^。？]{1,30}?)のは(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回(?:だけ|のみ)?(?:です|だ)?。?$"
)
EVENT_COUNT_REDUCTION_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?:の)?)?(?P<topic>[^をは？\s、。]{1,15})を(?P<action>[^。？]{1,30}?)のは(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回分(?:は)?(?:違う|違います)(?:です|だ)?。?$"
)
EVENT_SURU_COUNT_CORRECTION_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?:の)?)?(?P<topic>[^をはがにへ？\s、。]{2,15}?)(?P<action>しました|した)のは(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回(?:だけ|のみ)?(?:です|だ)?。?$"
)
EVENT_SURU_COUNT_REDUCTION_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?:の)?)?(?P<topic>[^をはがにへ？\s、。]{2,15}?)(?P<action>しました|した)のは(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回分(?:は)?(?:違う|違います)(?:です|だ)?。?$"
)
EVENT_INTRANSITIVE_COUNT_CORRECTION_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?:の)?)?(?P<action>" + "|".join(sorted(EVENT_INTRANSITIVE_ACTION_TOPICS, key=len, reverse=True)) + r")のは(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回(?:だけ|のみ)?(?:です|だ)?。?$"
)
EVENT_INTRANSITIVE_COUNT_REDUCTION_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?:の)?)?(?P<action>" + "|".join(sorted(EVENT_INTRANSITIVE_ACTION_TOPICS, key=len, reverse=True)) + r")のは(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回分(?:は)?(?:違う|違います)(?:です|だ)?。?$"
)
EVENT_MOVEMENT_COUNT_CORRECTION_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<topic>[^をはがにへ？\s、。]{1,15})(?P<particle>から|に|へ)(?P<action>" + MOVEMENT_VERB_PAST + r")のは(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回(?:だけ|のみ)?(?:です|だ)?。?$"
)
EVENT_MOVEMENT_COUNT_REDUCTION_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<topic>[^をはがにへ？\s、。]{1,15})(?P<particle>から|に|へ)(?P<action>" + MOVEMENT_VERB_PAST + r")のは(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回分(?:は)?(?:違う|違います)(?:です|だ)?。?$"
)
EVENT_MOVEMENT_LATE_COUNT_CORRECTION_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_PLACE_PATTERN
    + r"(?P<topic>[^をはがにへ？\s、。]{1,15})(?P<particle>から|に|へ)"
    + r"(?P<companion_after>" + EVENT_COMPANION_CORE + r")と(?P<action>" + MOVEMENT_VERB_PAST + r")のは(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回(?:だけ|のみ)?(?:です|だ)?。?$"
)
EVENT_MOVEMENT_LATE_COUNT_REDUCTION_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_PLACE_PATTERN
    + r"(?P<topic>[^をはがにへ？\s、。]{1,15})(?P<particle>から|に|へ)"
    + r"(?P<companion_after>" + EVENT_COMPANION_CORE + r")と(?P<action>" + MOVEMENT_VERB_PAST + r")のは(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回分(?:は)?(?:違う|違います)(?:です|だ)?。?$"
)
EVENT_TIME_PLAN_CANCEL_RE = re.compile(
    r"^(?P<time>" + EVENT_TIME_PATTERN + r")の予定を(?:キャンセルした|キャンセルする|キャンセルして|キャンセル|中止した|中止する|中止|取りやめた|取りやめる)(?:よね|よ|ね|の)?。?$"
)
EVENT_PLAN_CANCEL_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + r"(?P<topic>[^をは？\s、。]{1,15})を(?:(?P<action>[^。？]{1,30}?)(?:のは|のを|の))?(?:やめた|やめる|取りやめた|取りやめる|中止した|中止する|中止になった|キャンセルした|キャンセルする|キャンセルになった)(?:よね|よ|ね|の)?。?$"
)
EVENT_MOVEMENT_NOMINAL_CANCEL_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + r"(?P<cancel_place>[^をは？\s、。]{1,20}?で)?(?P<topic>[^をは？\s、。]{1,15})(?P<particle>に|へ|から)(?P<action>行く|来る|帰る|向かう|寄る|着く|乗る|会う|入る)(?:のを|の|ことを)(?:やめた|やめる|取りやめた|取りやめる|取り止めた|取り止める|中止した|中止する|キャンセルした|キャンセルする)(?:よね|よ|ね|の)?。?$"
)
EVENT_INTRANSITIVE_NOMINAL_CANCEL_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + r"(?P<action>" + "|".join(sorted((action for action in EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS if not action.endswith("ます")), key=len, reverse=True)) + r")(?:のを|の|ことを)(?:やめた|やめる|取りやめた|取りやめる|取り止めた|取り止める|中止した|中止する|キャンセルした|キャンセルする)(?:よね|よ|ね|の)?。?$"
)
EVENT_DROP_WO_NOMINAL_CANCEL_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<drop_marker>ばっかり|ばかり|ばっか)?(?P<action>" + "|".join(sorted(EVENT_DROP_WO_FUTURE_ACTIONS, key=len, reverse=True)) + r")(?:のは|のを|の)(?:やめた|やめる|取りやめた|取りやめる|取り止めた|取り止める|中止した|中止する|キャンセルした|キャンセルする)(?:よね|よ|ね|の)?。?$"
)
EVENT_SURU_NOMINAL_CANCEL_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + r"(?P<topic>[^をはがにへ？\s、。]{2,15}?)(?P<action>する)(?:のを|ことを)(?:やめた|やめる|取りやめた|取りやめる|取り止めた|取り止める|中止した|中止する|キャンセルした|キャンセルする)(?:よね|よ|ね|の)?。?$"
)
EVENT_NOMINAL_CANCEL_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")(?:は)?[、]?(?:の)?)?"
    + r"(?P<topic>[^をはが？\s、。]{1,15})(?:は|が)?(?:キャンセル|中止)(?:になった|です|だ)?。?$"
)

EVENT_NEGATIVE_CANCEL_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<topic>[^をはが？\s、。]{1,15})(?:を|に|へ|は)(?P<action>[^。？]{1,30}(?:ない|ません))(?:よね|よ|ね|の)?。?$"
)
EVENT_SURU_NEGATIVE_CANCEL_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + r"(?P<topic>[^をはがにへ？\s、。]{2,15}?)(?P<action>しない|しません)(?:よね|よ|ね|の)?。?$"
)

EVENT_INTRANSITIVE_NEGATIVE_CANCEL_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<action>" + "|".join(sorted(EVENT_INTRANSITIVE_NEGATIVE_CANCEL_ACTION_TOPICS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)

BARE_DURATION_CORRECTION_RE = re.compile(
    # volume counters and length units included (`3杯だった`/`50メートルだけ`): same
    # surface-quantity replacement semantics as durations — without them the correction fell
    # through to object-replace or an independent timeless write. 回 stays excluded: occurrence
    # counts use the separate count machinery
    r"^(?P<duration>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m|時間半|時間|分間|分半|分|杯|個|枚|本|冊|匹|口))(?:だけ|のみ|だった|でした|です|だ)(?:です|だ)?。?$"
)
DURATION_QUANTITY_FULL_RE = re.compile(r"(?:(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m|時間半|時間|分間|分半|分|杯|個|枚|本|冊|匹|口))$")
ACTION_QUANTITY_CORRECTION_FULL_RE = re.compile(r"(?:(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m|時間半|時間|分間|分半|分))$")
BARE_COUNT_CORRECTION_RE = re.compile(
    r"^(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回(?:だけ|のみ|だった|でした|です|だ|した|しました|やった|やりました)(?:です|だ)?。?$"
)
BARE_COUNT_REDUCTION_RE = re.compile(
    r"^そのうち(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回(?:分)?(?:は)?(?:違う|違います)(?:です|だ)?。?$"
)
BARE_DELETE_RE = re.compile(
    r"^(?:最後|さっき|直前)の(?:は)?(?:嘘|違う|違います)(?:です|だ)?。?$"
)
DATE_TOPIC_DELETE_RE = re.compile(
    r"^(?P<time>" + EVENT_TIME_PATTERN + r")の(?P<topic>[^をはがにへ？\s、。]{1,15})は(?:嘘|違う|違います)(?:です|だ)?。?$"
)
DATE_DELETE_RE = re.compile(
    r"^(?P<time>" + EVENT_TIME_PATTERN + r")の(?:は)?(?:嘘|違う|違います)(?:です|だ)?。?$"
)
DATE_TOPIC_POLARITY_RE = re.compile(
    r"^(?P<time>" + EVENT_TIME_PATTERN + r")の(?P<topic>[^をはがにへ？\s、。]{1,15})は(?P<action>[^をはがにへで？\s、。]{1,20}(?:なかった|ませんでした|た|んだ|いだ|ました))(?:です|だ)?。?$"
)
DATE_POLARITY_RE = re.compile(
    r"^(?P<time>" + EVENT_TIME_PATTERN + r")(?:の)?は(?P<action>[^をはがにへで？\s、。]{1,20}(?:なかった|ませんでした|た|んだ|いだ|ました))(?:です|だ)?。?$"
)
BARE_MULTI_DELETE_RE = re.compile(
    r"^最後の(?P<count>[0-9]+|[一二三四五六七八九十])件(?:は)?(?:嘘|違う|違います)(?:です|だ)?。?$"
)
BARE_DELETE_ALL_RE = re.compile(
    r"^(?:全部|すべて)(?:の)?(?:は)?(?:嘘|違う|違います)(?:です|だ)?。?$"
)
COUNT_WORDS = {word: index for index, word in enumerate("一二三四五六七八九", 1)}
COUNT_WORDS["十"] = 10


def parse_count_text(count_text):
    if count_text.isdigit():
        return int(count_text)
    if count_text in COUNT_WORDS:
        return COUNT_WORDS[count_text]
    if not count_text or not re.fullmatch(r"[一二三四五六七八九十百千万]+", count_text):
        return 0
    total = 0
    section = 0
    digit = 0
    small_units = {"十": 10, "百": 100, "千": 1000}
    last_unit = 10000
    used_man = False
    for char in count_text:
        if char in COUNT_WORDS and char != "十":
            if digit:
                return 0
            digit = COUNT_WORDS[char]
        elif char in small_units:
            unit = small_units[char]
            if unit >= last_unit:
                return 0
            section += (digit or 1) * unit
            digit = 0
            last_unit = unit
        elif char == "万":
            if used_man:
                return 0
            used_man = True
            section += digit
            total += (section or 1) * 10000
            section = digit = 0
            last_unit = 10000
        else:
            return 0
    return total + section + digit


def wellformed_count_text(count_text):
    return bool(count_text) and (count_text.isdigit() or parse_count_text(count_text) > 0)


EVENT_QUANTITY_UNITS_CORE = r"(?:回|度|人前|時間半|時間|分間|分半|杯|分|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|匹|本|冊|枚|丁|袋|曲|羽|頭|台|軒|隻|足|話|ページ|章|巻|行|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)"
EVENT_QUANTITY_NUMERAL_RE = re.compile(r"(" + EVENT_COUNT_NUMBER_CORE + r")" + EVENT_QUANTITY_UNITS_CORE)


def malformed_quantity_numeral(quantity):
    number = re.match(EVENT_COUNT_NUMBER_CORE, quantity or "")
    return bool(number and not wellformed_count_text(number.group(0)))


def malformed_leading_quantity_numeral(text):
    match = EVENT_QUANTITY_NUMERAL_RE.match(text or "")
    return bool(match and not wellformed_count_text(match.group(1)))


def topic_for_event(event):
    # with compound indexing an event sits under several keys; the FIRST scan hit is not the
    # primary topic — an older unrelated write may have created the compound key earlier in
    # dict order (`68日前電車で会社に行った` creates 電車; a later `電車で実家行った` then scans
    # as 電車-primary and means-corrections rewrite the wrong key). compound topics are
    # derived from the surface itself, so the primary key is the one NOT derived
    compounds = set(event_compound_topics(event)) if event else set()
    primary = next((topic for topic, events in experience_index.items() if not topic.startswith("__") and event in events and topic not in compounds), None)
    if primary:
        return primary
    return next((topic for topic, events in experience_index.items() if not topic.startswith("__") and event in events), None)


def resolve_pronoun_query_topic(topic):
    # query-side anaphora (`それはいつ食べたっけ？` after writing `昨日カレーを食べた`): the
    # pronoun topic has no index entry, so unmodified the query denies memory the user clearly
    # means — misleading-by-literalism. resolve against the same verified referents the write
    # side uses: the write-adjacent event (existence-verified by the scan) first, then the
    # frame-adjacent discourse event. no referent means no resolution — the query stays a
    # literal miss, which is honest
    if topic not in ("それ", "あれ", "これ", "そいつ"):
        return topic
    if DISCOURSE_WRITE_ADJACENT_EVENT:
        referent = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT)
        if referent:
            return referent
    if DISCOURSE_LAST_EVENT:
        referent = topic_for_event(DISCOURSE_LAST_EVENT)
        if referent:
            return referent
    return topic


def bare_multi_delete(count):
    if count <= 0 or len(DISCOURSE_LAST_EVENTS) < count:
        return None
    selected = []
    for event in DISCOURSE_LAST_EVENTS[-count:]:
        topic = topic_for_event(event)
        if not topic:
            return None
        if DISCOURSE_LAST_TIME_WORD:
            target_date = time_target_date(DISCOURSE_LAST_TIME_WORD)
        else:
            dates = sorted(stored_event_dates(event))
            target_date = dates[-1] if dates else None
        if not target_date or target_date not in stored_event_dates(event):
            return None
        selected.append((topic, event, target_date))
    return "delete_events", selected


BARE_FOLLOWUP_QUERY_RE = re.compile(r"^(?P<kind>いつ|誰と|だれと|どこで|どこに|どこへ)(?P<verb>[^？?\s]{1,12}?)(?:の|ん)?(?:っけ)?[?？]?$")


def resolve_bare_followup_query(content):
    # discourse-dependent follow-up (`いつ見たの？`/`誰と見たの？`): the topic comes from the
    # conversation, not the text. resolve against the primed discourse events, requiring the
    # surface-final action to share the query verb stem and exactly one candidate — anything
    # less certain falls through to the honest fallback. 何で/なんで is excluded (why-vs-how)
    # completely verb-less followup (`誰と？`/`どこで？`/`いつ？`/`何時間？`): no verb stem to
    # disambiguate with, so resolution requires exactly ONE primed discourse event — the echo
    # surface carries every adjunct, making it the truthful answer to any of these wh-kinds.
    # multiple primed events are genuinely ambiguous and fall through honestly
    bare_simple = re.fullmatch(r"^(?:いつ|誰と|だれと|どこで|どこに|どこへ|何時間|何分|どのくらい|どれくらい|どのぐらい|どれぐらい)(?:だっけ|っけ)?[?？]$", content.strip())
    if bare_simple:
        primed = list(DISCOURSE_LAST_EVENTS or [])
        if len(primed) == 1:
            return primed[0]
        return None
    match = BARE_FOLLOWUP_QUERY_RE.fullmatch(content.strip())
    if not match or not DISCOURSE_LAST_EVENTS:
        return None
    verb = match.group("verb")
    stem = re.sub(r"(?:ました|ませんでした|ます|んだ|なかった|ない|た|る)$", "", verb)
    if not stem or len(stem) > 6:
        return None
    endings = ("なかった", "ませんでした", "ました", "る予定", "た", "る", "ます", "した")
    candidates = []
    for event in DISCOURSE_LAST_EVENTS:
        rest = event[len(event_time_prefix(event)):]
        if any(rest.endswith(stem + ending) for ending in endings) and event not in candidates:
            candidates.append(event)
    if len(candidates) != 1:
        return None
    return candidates[0]


HOKA_FOLLOWUP_QUERY_RE = re.compile("^(?:他|ほか)(?:には?|は)[?？]$")


def resolve_hoka_followup():
    # `他には？` continues the immediately preceding time-frame listing: same frame, minus the
    # events already shown. direction comes from the time word itself; no frame means no answer
    time_word = DISCOURSE_LAST_TIME_WORD
    if not time_word:
        return None
    future = is_future_time_word(time_word)
    events = events_for_time(time_word, None, future=future)
    return [event for event in events if event not in (DISCOURSE_LAST_EVENTS or [])]


def set_discourse_event_target(event, events=None):
    global DISCOURSE_LAST_EVENT, DISCOURSE_LAST_EVENT_DATE, DISCOURSE_LAST_TIME_WORD, DISCOURSE_LAST_EVENTS
    DISCOURSE_LAST_EVENT = event
    dates = sorted(stored_event_dates(event))
    DISCOURSE_LAST_EVENT_DATE = dates[-1] if dates else None
    DISCOURSE_LAST_TIME_WORD = None
    DISCOURSE_LAST_EVENTS = list(events or [event])


def prime_discourse_from_messages(messages):
    # full-history clients carry the conversation branch explicitly. use the immediately
    # preceding write or one-event answer as request-local evidence so a bare correction
    # does not follow the latest event of an unrelated conversation in this shared process
    user_indices = [index for index, message in enumerate(messages) if message.get("role", "user") == "user"]
    if len(user_indices) < 2:
        return False
    last_user_index = user_indices[-1]
    previous_user_index = user_indices[-2]
    previous_content = message_content(messages[previous_user_index]).strip()
    parsed = parse_event_write(previous_content)
    if not parsed:
        multi = parse_event_write_multi(previous_content)
        if multi and len(multi) == 1:
            parsed = multi[0]
    if parsed:
        topic, event = parsed
        if event in experience_index.get(topic, []):
            set_discourse_event_target(event)
            return True
    assistant = next(
        (message_content(message).strip() for message in reversed(messages[previous_user_index + 1:last_user_index]) if message.get("role") == "assistant"),
        "",
    )
    lines = [line.strip() for line in assistant.splitlines() if line.strip()]
    if len(lines) != 1:
        return False
    target = lines[0].rstrip("。")
    matches = []
    for event in experience_order():
        surfaces = {event, counted_event_text(event)}
        if target in surfaces and event not in matches:
            matches.append(event)
    if len(matches) != 1:
        return False
    set_discourse_event_target(matches[0])
    return True


def bare_uso_delete_target():
    # bare `嘘` ("just kidding") retracts only the user's own discourse-adjacent write;
    # unlike `最後のは嘘` it must not fall back to the memory-order last event, or an
    # unrelated older memory would be deleted by a joke marker
    event = DISCOURSE_LAST_EVENT
    topic = topic_for_event(event) if event else None
    if not (topic and event):
        return None
    dates = sorted(event_date_counts(event))
    target_date = DISCOURSE_LAST_EVENT_DATE or (dates[-1] if dates else None)
    return "delete", topic, event, target_date


def bare_correction_target():
    order = experience_index.get(EVENT_ORDER_KEY, [])
    event = DISCOURSE_LAST_EVENT if topic_for_event(DISCOURSE_LAST_EVENT) else None
    target_date = DISCOURSE_LAST_EVENT_DATE if event else None
    if not event:
        event = order[-1] if order else None
        target_date = None
    topic = topic_for_event(event) if event else None
    if event and not target_date:
        dates = sorted(event_date_counts(event))
        target_date = dates[-1] if dates else None
    return (topic, event, target_date) if topic and event else (None, None, None)


def dated_correction_candidate(topic, time_word):
    target_date = time_target_date(time_word)
    if not topic or not target_date:
        return None, None
    candidates = [event for event in experience_index.get(topic, []) if target_date in stored_event_dates(event)]
    if len(candidates) != 1:
        return None, None
    return candidates[0], target_date


def dated_polarity_correction(topic, time_word, action):
    event, target_date = dated_correction_candidate(topic, time_word)
    if not event:
        return None
    correction_target = (topic, event, target_date)
    return bare_negative_correction(action, correction_target) or bare_positive_correction(action, correction_target)


def event_adjunct_from_match(match, skip_clock_place=False):
    adjunct = ""
    subject = match.groupdict().get("subject")
    if subject:
        adjunct += subject + "が"
    companion = match.groupdict().get("companion") or match.groupdict().get("companion_after") or match.groupdict().get("companion_late")
    if companion:
        adjunct += companion + "と"
    place = match.groupdict().get("place")
    if place and not (skip_clock_place and clock_only_place(match)):
        adjunct += place
    return adjunct


def clock_only_place(match):
    # clock-only place adjuncts go pre-object in canonical object-event surfaces:
    # post-object reordering (`会議を9時にした`) reads as rescheduling, not as event time
    place = match.groupdict().get("place") or ""
    return place if EVENT_CLOCK_TIME_RE.fullmatch(place) else ""


def unique_semantic_event_candidate(topic, candidates):
    representatives = []
    for event in candidates:
        group = semantic_past_event_group(topic, event)
        representative = group[-1] if group else event
        if representative not in representatives:
            representatives.append(representative)
    return representatives[0] if len(representatives) == 1 else None


def semantic_past_event_group(topic, event):
    return [
        candidate for candidate in experience_index.get(topic, [])
        if candidate == event or same_semantic_past_event(topic, candidate, event)
    ]


def semantic_past_event_group_count(topic, event, target_date=None):
    return sum(
        event_count_on_date(candidate, target_date) if target_date else event_count(candidate)
        for candidate in semantic_past_event_group(topic, event)
    )


def collapse_semantic_past_event_group(topic, event):
    for candidate in list(semantic_past_event_group(topic, event)):
        if candidate != event:
            _delete_experience_event_record(topic, candidate)


def movement_count_candidate(topic, time_word, action, adjunct_filter=""):
    canonical_time = canonical_time_word(time_word)
    target_dates = time_target_dates(time_word) if time_word else set()
    input_range = time_range(canonical_time) if time_word and not target_dates else None
    if time_word and not target_dates and not input_range:
        return None
    input_subject = adjunct_subject(split_adjunct_components(adjunct_filter))
    candidates = []
    for event in experience_index.get(topic, []):
        if event_is_negative(event):
            continue
        if target_dates and not target_dates.intersection(event_date_counts(event)):
            continue
        if input_range:
            event_range = experience_index.get(EVENT_RANGE_KEY, {}).get(event)
            if not event_range or tuple(event_range) != tuple(input_range):
                continue
        parts = movement_event_action_parts(topic, event)
        if not parts:
            continue
        adjunct, event_action = parts
        # movement quantity adverbs are degree/frequency claims, not exact countable occurrences
        if any(adjunct.endswith(quantity) for quantity in ("たくさん", "いっぱい", "少し", "かなり", "とても", "すごく", "めちゃくちゃ", "めっちゃ", "めちゃ")):
            continue
        if input_subject != adjunct_subject(split_adjunct_components(adjunct)):
            continue
        if adjunct_filter and adjunct != adjunct_filter:
            continue
        if past_action_surface_match(action, event_action):
            candidates.append(event)
    if len(candidates) == 1:
        return candidates[0]
    return unique_semantic_event_candidate(topic, candidates)


def duration_quantity_text(quantity):
    return quantity if quantity and DURATION_QUANTITY_FULL_RE.fullmatch(quantity) else None


def duration_replaced_event_text(topic, event, duration):
    time_word = event_time_prefix(event)
    rest = event[len(time_word):]
    match = re.fullmatch(r"(?P<topic>[^を]{1,15})を(?P<action>.+)", rest)
    if match:
        quantity, adjunct, bare_action = split_event_action_quantity(match.group("action"))
        if not duration_quantity_text(quantity):
            return None
        return time_word + match.group("topic") + "を" + adjunct + duration + bare_action
    movement = movement_event_action_parts(topic, event)
    if movement:
        prefix, particle_action = movement
        quantity, adjunct, bare_prefix = split_event_action_quantity(prefix)
        if not duration_quantity_text(quantity) or bare_prefix:
            return None
        particle = "から" if particle_action.startswith("から") else particle_action[0]
        action = particle_action[len(particle):]
        return time_word + adjunct + duration + topic + particle + action
    suru = suru_event_action_parts(topic, event)
    if suru:
        prefix, action = suru
        quantity, adjunct, bare_prefix = split_event_action_quantity(prefix)
        if not duration_quantity_text(quantity) or bare_prefix:
            return None
        return time_word + adjunct + duration + topic + action
    intransitive = intransitive_event_action_parts(topic, event)
    if intransitive:
        prefix, action = intransitive
        quantity, adjunct, bare_prefix = split_event_action_quantity(prefix)
        if not duration_quantity_text(quantity) or bare_prefix:
            return None
        return time_word + adjunct + duration + action
    if event_is_future(event):
        for action in ("する予定", "します"):
            if rest.endswith(action):
                stem = rest[:-len(action)]
                if stem.endswith(topic):
                    prefix = stem[:-len(topic)]
                    quantity, adjunct, bare_prefix = split_event_action_quantity(prefix)
                    if duration_quantity_text(quantity) and not bare_prefix:
                        return time_word + adjunct + duration + topic + action
        for particle in ("に", "へ", "から"):
            for action in ("行く予定", "来る予定", "帰る予定", "向かう予定", "行きます", "来ます", "帰ります", "向かいます"):
                suffix = topic + particle + action
                if rest.endswith(suffix):
                    prefix = rest[:-len(suffix)]
                    quantity, adjunct, bare_prefix = split_event_action_quantity(prefix)
                    if duration_quantity_text(quantity) and not bare_prefix:
                        return time_word + adjunct + duration + topic + particle + action
        for action in sorted(EVENT_INTRANSITIVE_FUTURE_ACTION_KEYS, key=len, reverse=True):
            if rest.endswith(action) and EVENT_INTRANSITIVE_FUTURE_ACTION_KEYS[action] == topic:
                prefix = rest[:-len(action)]
                quantity, adjunct, bare_prefix = split_event_action_quantity(prefix)
                if duration_quantity_text(quantity) and not bare_prefix:
                    return time_word + adjunct + duration + action
    return None


def replace_experience_event_surface(topic, event, new_event):
    global DISCOURSE_LAST_EVENT, DISCOURSE_LAST_EVENTS
    events = experience_index.get(topic, [])
    if event not in events or not new_event or event == new_event or new_event in events:
        return False
    # the old surface may be indexed under compound keys (chains, purpose destinations,
    # location adjuncts): drop it everywhere, then index the rewritten surface under ITS
    # compound topics. without both halves a correction either leaks the stale surface under
    # the extra key (`電車の経験は？` echoing the pre-correction means) or the new adjunct
    # becomes unreachable
    for extra_topic in list(experience_index):
        if extra_topic.startswith("__") or extra_topic == topic:
            continue
        extra_events = experience_index[extra_topic]
        if isinstance(extra_events, list) and event in extra_events:
            extra_events.remove(event)
            if not extra_events:
                experience_index.pop(extra_topic, None)
    for extra in event_compound_topics(new_event):
        if extra == topic:
            continue
        extra_events = experience_index.setdefault(extra, [])
        if new_event not in extra_events:
            extra_events.append(new_event)
    events[events.index(event)] = new_event
    counts = experience_index.get(EVENT_COUNT_KEY, {})
    if event in counts:
        counts[new_event] = counts.pop(event)
    dates = experience_index.get(EVENT_DATE_KEY, {})
    if event in dates:
        dates[new_event] = dates.pop(event)
    ranges = experience_index.get(EVENT_RANGE_KEY, {})
    if event in ranges:
        ranges[new_event] = ranges.pop(event)
    order = experience_index.get(EVENT_ORDER_KEY, [])
    if event in order:
        order[order.index(event)] = new_event
    if DISCOURSE_LAST_EVENT == event:
        DISCOURSE_LAST_EVENT = new_event
    DISCOURSE_LAST_EVENTS = [new_event if candidate == event else candidate for candidate in DISCOURSE_LAST_EVENTS]
    save_experience_index(experience_index)
    return True


def occurrence_count_event_parts(topic, event):
    if not topic or not event or event_is_negative(event) or event_is_future(event):
        return None

    def occurrence_split(action):
        quantity, adjunct, bare = split_event_action_quantity(action)
        # action stems in this helper can consist solely of an adjunct (`母と` after the
        # verb/topic is removed). split_event_adjunct requires a trailing verb, so recover
        # that terminal adjunct shape here instead of dropping the count-less target
        if not quantity and not adjunct and re.search(r"(?:と一緒に|にて|から|と|で|に|へ|が)$", bare):
            return quantity, bare, ""
        return quantity, adjunct, bare

    object_parts = object_event_action_parts(topic, event)
    if object_parts:
        quantity, action_adjunct, action = occurrence_split(object_parts[1])
        if action_adjunct or not action or (quantity and count_quantity_value(quantity) is None):
            return None
        count_value = count_quantity_value(quantity) if quantity else None
        if quantity and (count_value is None or count_value <= 0):
            return None
        return "object", count_value or 1, bool(quantity), object_parts[0], action, ""
    intransitive_parts = intransitive_event_action_parts(topic, event)
    if intransitive_parts:
        quantity, adjunct, bare_prefix = occurrence_split(intransitive_parts[0])
        if bare_prefix or (quantity and count_quantity_value(quantity) is None):
            return None
        count_value = count_quantity_value(quantity) if quantity else None
        if quantity and (count_value is None or count_value <= 0):
            return None
        return "intransitive", count_value or 1, bool(quantity), adjunct, intransitive_parts[1], ""
    suru_parts = suru_event_action_parts(topic, event)
    if suru_parts:
        quantity, adjunct, bare_prefix = occurrence_split(suru_parts[0])
        if bare_prefix or (quantity and count_quantity_value(quantity) is None):
            return None
        count_value = count_quantity_value(quantity) if quantity else None
        if quantity and (count_value is None or count_value <= 0):
            return None
        return "suru", count_value or 1, bool(quantity), adjunct, suru_parts[1], ""
    movement_parts = movement_event_action_parts(topic, event)
    if movement_parts:
        quantity, adjunct, bare_prefix = occurrence_split(movement_parts[0])
        particle_action = movement_parts[1]
        particle = "から" if particle_action.startswith("から") else particle_action[:1]
        action = particle_action[len(particle):]
        if bare_prefix or not action or (quantity and count_quantity_value(quantity) is None):
            return None
        count_value = count_quantity_value(quantity) if quantity else None
        if quantity and (count_value is None or count_value <= 0):
            return None
        return "movement", count_value or 1, bool(quantity), adjunct, action, particle
    return None


def objectless_count_parse_result(match, reduction=False, intransitive=False):
    if not wellformed_count_text(match.group("count")):
        return None
    if intransitive:
        topic = EVENT_INTRANSITIVE_ACTION_TOPICS[match.group("action")]
        input_action = (match.groupdict().get("quantity") or "") + match.group("action")
    else:
        topic = match.group("topic")
        if "と" in topic or "や" in topic or invalid_ni_initial_topic(topic) or re.fullmatch(r"(?:(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?|(?:午前中|午前|午後|昼休み|朝|昼|夜|夕方|晩|深夜|夜中|正午|未明|真夜中|夜更け|早朝|明け方)(?:過ぎ|すぎ|ごろ|頃)?)", topic):
            return None
        input_action = (match.groupdict().get("quantity") or "") + topic + match.group("action")
    old_event = correction_candidates(
        topic, match.group("time") or "", input_action, event_adjunct_from_match(match), group_semantic=True
    )
    if not old_event:
        return None
    target_date = time_target_date(match.group("time") or "") if match.group("time") else None
    count = parse_count_text(match.group("count"))
    if reduction:
        count = max(semantic_past_event_group_count(topic, old_event, target_date) - count, 0)
    return "count", topic, old_event, count, target_date


def movement_count_parse_result(match, reduction=False):
    if not wellformed_count_text(match.group("count")):
        return None
    adjunct = event_adjunct_from_match(match)
    action = match.group("particle") + match.group("action")
    old_event = movement_count_candidate(match.group("topic"), match.group("time") or "", action, adjunct)
    if not old_event:
        return None
    target_date = time_target_date(match.group("time") or "") if match.group("time") else None
    count = parse_count_text(match.group("count"))
    if reduction:
        count = max(semantic_past_event_group_count(match.group("topic"), old_event, target_date) - count, 0)
    return "count", match.group("topic"), old_event, count, target_date


def correction_candidates(topic, time_word, action, adjunct_filter=None, group_semantic=False):
    # negative memories are assertions of non-occurrence, not countable positive occurrences;
    # negative/count corrections must not delete or retune them as if they were positive events
    events = [event for event in experience_index.get(topic, []) if not event_is_negative(event)]
    target_dates = time_target_dates(time_word) if time_word else set()
    if target_dates:
        candidates = []
        for event in events:
            if not target_dates.intersection(event_date_counts(event)):
                continue
            rest = event[len(event_time_prefix(event)):]
            prefix = topic + "を"
            event_action = rest[len(prefix):] if rest.startswith(prefix) else rest
            adjunct = split_event_adjunct(event_action)[0]
            if adjunct_filter and adjunct != adjunct_filter:
                continue
            if correction_action_matches(action, event_action):
                candidates.append(event)
        if len(candidates) == 1:
            return candidates[0]
        if group_semantic:
            return unique_semantic_event_candidate(topic, candidates)
        return None
    canonical_time = canonical_time_word(time_word)
    input_range = time_range(canonical_time) if time_word else None
    event_prefix = canonical_time + topic + "を"
    candidates = []
    for event in events:
        if not event.startswith(event_prefix):
            continue
        if input_range:
            event_range = experience_index.get(EVENT_RANGE_KEY, {}).get(event)
            if not event_range or tuple(event_range) != tuple(input_range):
                continue
        adjunct = split_event_adjunct(event[len(event_prefix):])[0]
        if adjunct_filter and adjunct != adjunct_filter:
            continue
        if correction_action_matches(action, event[len(event_prefix):]):
            candidates.append(event)
    if len(candidates) == 1:
        return candidates[0]
    return unique_semantic_event_candidate(topic, candidates) if group_semantic else None


EVENT_ADJUNCT_COMPONENT_RE = re.compile(r"[^をは？\s、。]{1,15}?(?:と一緒に|にて|から|へ|に|で|と|が)")


def split_adjunct_components(adjunct):
    if not adjunct:
        return []
    parts = EVENT_ADJUNCT_COMPONENT_RE.findall(adjunct)
    return parts if "".join(parts) == adjunct else [adjunct]


def adjunct_subject(parts):
    return parts[0] if parts and re.fullmatch(EVENT_COMPANION_CORE + r"が", parts[0]) else ""


def negative_positive_adjunct_strict_match(negative_adjunct, positive_adjunct):
    negative_parts = split_adjunct_components(negative_adjunct)
    positive_parts = split_adjunct_components(positive_adjunct)
    negative_subject = adjunct_subject(negative_parts)
    positive_subject = adjunct_subject(positive_parts)
    # subject-less events use the user as the implicit subject. an explicit third-person
    # subject is a different event, but same-subject companion/place constraints are
    # conjunctive: a negative assertion covers all positive occurrences that include them
    if negative_subject != positive_subject:
        return False
    negative_start = 1 if negative_subject else 0
    positive_start = 1 if positive_subject else 0
    return set(negative_parts[negative_start:]).issubset(set(positive_parts[positive_start:]))


def positive_inverse_adjunct_match(negative_adjunct, positive_adjunct):
    negative_parts = split_adjunct_components(negative_adjunct)
    positive_parts = split_adjunct_components(positive_adjunct)
    negative_subject = adjunct_subject(negative_parts)
    positive_subject = adjunct_subject(positive_parts)
    if negative_subject != positive_subject:
        return False
    negative_start = 1 if negative_subject else 0
    positive_start = 1 if positive_subject else 0
    positive_constraints = set(positive_parts[positive_start:])
    # a correction-prefix positive assertion retracts the negative claim it refers to.
    # without new constraints it may therefore replace a narrower negative; with new
    # constraints it must still describe an occurrence covered by that negative
    if not positive_constraints:
        return True
    return set(negative_parts[negative_start:]).issubset(positive_constraints)


def negative_positive_adjunct_match(negative_adjunct, positive_adjunct, strict=False, inverse_positive=False, ignore_subject=False):
    if strict:
        return negative_positive_adjunct_strict_match(negative_adjunct, positive_adjunct)
    if inverse_positive:
        return positive_inverse_adjunct_match(negative_adjunct, positive_adjunct)
    if ignore_subject:
        return not negative_adjunct or positive_adjunct.endswith(negative_adjunct)
    negative_parts = split_adjunct_components(negative_adjunct)
    positive_parts = split_adjunct_components(positive_adjunct)
    negative_subject = adjunct_subject(negative_parts)
    positive_subject = adjunct_subject(positive_parts)
    # subject-less statements refer to the user, not to a remembered third-person subject
    if negative_subject != positive_subject:
        return False
    if negative_subject:
        return set(negative_parts[1:]).issubset(set(positive_parts[1:]))
    return not negative_adjunct or positive_adjunct.endswith(negative_adjunct)


def suru_frame_action_parts(topic, event):
    object_parts = object_event_action_parts(topic, event)
    if object_parts and object_parts[1] in ("しました", "した", "しませんでした", "しなかった"):
        return object_parts
    return suru_event_action_parts(topic, event)


def strip_aspectual_progressive(action):
    # `食べてない`/`食べてる`/`読んでない`/`読んでる` share the same stem modulo aspect+polarity.
    # a negative-progressive yes/no QUERY against a positive-progressive memory is answered
    # truthfully by contradiction echo, so the query path compares stems with both stripped
    return re.sub(r"(?:てない|ていない|でない|でいない|てる|ている|でる|でいる)$", "", action)


def negative_positive_correction_match(topic, negative_event, positive_event, strict_adjunct=False, inverse_positive=False, ignore_subject=False, allow_progressive=False):
    # negative/positive existence have no action parts, but the canonical surfaces are exact
    # polarity pairs (`在庫がなかった` ↔ `在庫があった`). without this a correction stores the
    # positive beside the negative instead of superseding it
    negative_rest = negative_event[len(event_time_prefix(negative_event)):]
    positive_rest = positive_event[len(event_time_prefix(positive_event)):]
    if negative_rest in (topic + "がなかった", topic + "がありませんでした") and positive_rest in (topic + "があった", topic + "がありました"):
        return True
    # incoming communication has two truthful surface frames: arrival negative completion
    # (`連絡が来てない`) and receipt positive (`連絡をもらった`, normalized from `連絡来た`).
    # they are exact polarity inverses for the implicit recipient; a different explicit subject
    # (`連絡を母がもらった`) is not
    if re.fullmatch(re.escape(topic) + r"が(?:来てない|来ていない)", negative_rest) and re.fullmatch(INCOMING_COMMUNICATION_CORE, topic):
        communication_positive = object_event_action_parts(topic, positive_event)
        if communication_positive and communication_positive[1] in ("もらった", "もらいました"):
            positive_subject = adjunct_subject(split_adjunct_components(communication_positive[0]))
            return not positive_subject or ignore_subject
    negative_object = object_event_action_parts(topic, negative_event)
    if inverse_positive:
        # mixed-polarity chain guard (`映画を見て本を読まなかった` + `いや、映画を見た`):
        # the surface asserts the input's event POSITIVELY in its first clause — nothing is
        # being contradicted. but the fragment arms below match the positive clause's fragment
        # (`映画を見て…` — first-char leniency) and the inverse "correction" then deleted the
        # whole chain: the negative clause's assertion (`本を読まなかった`) vanished with it —
        # data loss behind a restatement (scan 35-C). the negative clause of a chain is its
        # final one, so the inverse can only be truthful when the input object IS the final
        # clause's object — anything else is a restatement or a mismatch
        inverse_negative_rest = negative_event[len(event_time_prefix(negative_event)):]
        if inverse_negative_rest.count("を") >= 2:
            inverse_final_clause = re.search(r"([^をはがにへでとて、。]{1,15})を[^を、。]{1,15}(?:なかった|ませんでした)$", inverse_negative_rest)
            if inverse_final_clause and inverse_final_clause.group(1) != topic:
                return False
        # zuni negative clause (`映画を見ずに寝た`): the surface parses with the zuni clause as
        # an adjunct of the main action, so neither the object comparison nor the fallback
        # fragment arm ever sees the negated verb — a positive inverse correction on the zuni
        # object then fell through to an independent write and both the negated compound and
        # the new positive survived in contradiction. compare the zuni verb head directly —
        # first-char verb identity, the same leniency envelope as the cancellation pairing
        zuni_inverse_rest = negative_event[len(event_time_prefix(negative_event)):]
        zuni_inverse = re.search(re.escape(topic) + r"を([^を、。]{1,10})ずに", zuni_inverse_rest)
        positive_zuni_parts = object_event_action_parts(topic, positive_event)
        if zuni_inverse and positive_zuni_parts and positive_zuni_parts[1]:
            _zq, _za, zuni_pos_bare = split_event_action_quantity(positive_zuni_parts[1])
            if zuni_pos_bare and zuni_inverse.group(1) and zuni_inverse.group(1)[0] == zuni_pos_bare[0]:
                return True
    if not negative_object and inverse_positive:
        # chain/subordinate negative surfaces (`走りながら音楽を聞かなかった`): the nagara
        # prefix breaks the object-frame parse, so a positive inverse correction never
        # retracted the negative memory — both the retraction and the new positive write
        # survived in contradiction (correction-ack without effect). the object clause is
        # contiguous inside the surface — fragment-match it with the same leniency envelope
        # as the cancellation pairing (#1114)
        positive_input_parts = object_event_action_parts(topic, positive_event)
        inverse_negative_rest = negative_event[len(event_time_prefix(negative_event)):]
        if positive_input_parts and positive_input_parts[1] and "を" in inverse_negative_rest:
            inverse_fragment = re.search(re.escape(topic) + r"を([^を、。]{1,15})", inverse_negative_rest)
            if inverse_fragment and correction_action_matches(positive_input_parts[1], inverse_fragment.group(1)):
                return True
    if negative_object:
        # multi-object chain surfaces (`映画を見て母と本を読んだ`) DO parse into an object/event
        # pair — a total misparse (adjunct `見て母と`, action `本を読んだ`) — and the single-event
        # comparison then rejects the match before the chain-fragment fallback is ever reached.
        # plain chains accidentally matched through their own misparse; adjunct chains cannot.
        # two or more を make the surface structurally not a single event — bypass the misparsed
        # comparison entirely and let the clause-fragment machinery below do the pairing
        positive_chain_rest = positive_event[len(event_time_prefix(positive_event)):]
        positive_object = None if positive_chain_rest.count("を") >= 2 else object_event_action_parts(topic, positive_event)
        if positive_object:
            if not negative_positive_adjunct_match(negative_object[0], positive_object[0], strict_adjunct, inverse_positive, ignore_subject):
                return False
            negative_action, positive_action = negative_object[1], positive_object[1]
            if allow_progressive:
                negative_action, positive_action = strip_aspectual_progressive(negative_action), strip_aspectual_progressive(positive_action)
            negative_duration_parts = negative_duration_quantity_object_event_parts(topic, negative_event) if inverse_positive else None
            # correction retraction may omit the duration even though exact query scope cannot
            if negative_duration_parts:
                positive_quantity, positive_action_adjunct, positive_bare = split_event_action_quantity(positive_action)
                if not positive_quantity and not positive_action_adjunct:
                    return correction_action_matches(negative_duration_parts[3], positive_bare)
            return correction_action_matches(negative_action, positive_action)
        # chain-clause cancellation pairing (`いや、本を読まなかった` on `映画を見て本を読んだ`,
        # `いや、音楽を聞かなかった` on `走りながら音楽を聞いた`): non-initial chain clauses and
        # nagara main clauses never parse into one object/action pair, so the cancellation fell
        # to honest-None and the positive memory the user just retracted stayed alive — worse
        # than the under-reporting the initial-clause path accepts. anchor the object+を and
        # compare the clause action fragment through the same lenient matcher: the topic
        # bucket plus the object anchor constrain the match the way the single-event path is
        # constrained, and the retraction semantics stay consistent with the initial clause
        # (the whole surface is superseded by the negative write)
        positive_rest = positive_event[len(event_time_prefix(positive_event)):]
        if not event_is_negative(positive_event) and "を" in positive_rest:
            clause_fragment = re.search(re.escape(topic) + r"を(?:" + r"[^をはがにへでとて、。]{1,10}(?:に|で|と|へ)" + r")*([^を、。]{1,15})", positive_rest)
            if clause_fragment and correction_action_matches(negative_object[1], clause_fragment.group(1)):
                return True
            if clause_fragment:
                # adjunct-carrying chain surfaces (`映画を見て母と本を読んだ`): the fragment
                # charset cannot exclude と/に/へ (valid noun characters), so the capture
                # spills across the clause boundary (`見て母と本`) and the lenient matcher —
                # which expects something close to one verb form — rejects it. the matcher's
                # core is a first-char verb-identity comparison anyway (#1116b), so fall back
                # to it directly on the raw fragment, same leniency envelope
                _cfq, _cfa, cf_neg_bare = split_event_action_quantity(negative_object[1])
                if cf_neg_bare and clause_fragment.group(1) and clause_fragment.group(1)[0] == cf_neg_bare[0]:
                    return True
            # the greedy adjunct skip eats te-form clause actions (`読んで` matches the
            # noun+で slot shape), so a middle-clause cancellation mismatched the fragment
            # tail (`手紙`) instead of the action. test the raw fragment too: genuine adjuncts
            # match through the skip variant above, te-form actions through this one, and the
            # first-char leniency already bounds the over-match risk to the pre-existing design
            raw_fragment = re.search(re.escape(topic) + r"を([^を、。]{1,15})", positive_rest)
            if raw_fragment:
                # correction_action_matches can't chew chain fragments: split_event_action_quantity
                # treats the leading te-form action as an adjunct (`読んで手紙` → bare `手紙`). the
                # matcher's core is a first-char verb-identity comparison anyway — run it on the
                # raw fragment directly, same leniency envelope as the single-event path
                _nq, _na, neg_bare = split_event_action_quantity(negative_object[1])
                if neg_bare and raw_fragment.group(1) and raw_fragment.group(1)[0] == neg_bare[0]:
                    return True
    negative_intransitive = intransitive_event_action_parts(topic, negative_event)
    if negative_intransitive:
        positive_intransitive = intransitive_event_action_parts(topic, positive_event)
        if not positive_intransitive or not negative_positive_adjunct_match(negative_intransitive[0], positive_intransitive[0], strict_adjunct, inverse_positive, ignore_subject):
            return False
        negative_action, positive_action = negative_intransitive[1], positive_intransitive[1]
        if allow_progressive:
            negative_action, positive_action = strip_aspectual_progressive(negative_action), strip_aspectual_progressive(positive_action)
        return correction_action_matches(negative_action, positive_action)
    negative_suru = suru_frame_action_parts(topic, negative_event)
    if negative_suru:
        positive_suru = suru_frame_action_parts(topic, positive_event)
        if not positive_suru:
            return False
        suru_adjunct_ok = negative_positive_adjunct_match(negative_suru[0], positive_suru[0], strict_adjunct, inverse_positive, ignore_subject)
        if inverse_positive and not suru_adjunct_ok:
            # suru quantity lives in the frame prefix (`昨日2時間確認しなかった`), so the raw
            # adjunct compare fails on quantity mismatch even though the positive correction
            # is exactly the inverse claim. compare quantity-stripped adjuncts instead;
            # a positive count/length quantity is not the inverse of a duration negative
            negative_quantity, negative_adjunct, negative_bare = split_event_action_quantity(negative_suru[0])
            positive_quantity, positive_adjunct, positive_bare = split_event_action_quantity(positive_suru[0])
            if negative_quantity and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(negative_quantity):
                if positive_quantity and not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(positive_quantity):
                    return False
                suru_adjunct_ok = negative_positive_adjunct_match(negative_adjunct or negative_bare, positive_adjunct or positive_bare, strict_adjunct, inverse_positive, ignore_subject)
        if not suru_adjunct_ok:
            return False
        if allow_progressive and positive_suru[1] in ("してる", "している"):
            return True
        return positive_suru[1] in ("した", "しました")
    negative_movement = movement_event_action_parts(topic, negative_event)
    if negative_movement:
        positive_movement = movement_event_action_parts(topic, positive_event)
        if not positive_movement:
            return False
        negative_particle = next((particle for particle in ("から", "に", "へ") if negative_movement[1].startswith(particle)), "")
        positive_particle = next((particle for particle in ("から", "に", "へ") if positive_movement[1].startswith(particle)), "")
        if not negative_particle or negative_particle != positive_particle:
            return False
        if not negative_positive_adjunct_match(negative_movement[0], positive_movement[0], strict_adjunct, inverse_positive, ignore_subject):
            return False
        negative_action, positive_action = negative_movement[1][len(negative_particle):], positive_movement[1][len(positive_particle):]
        if allow_progressive:
            negative_action, positive_action = strip_aspectual_progressive(negative_action), strip_aspectual_progressive(positive_action)
        return correction_action_matches(negative_action, positive_action)
    # parts-less occurrence negative completion (`配達物が届いてない`) has the same
    # correction structure as action frames: positive inverse is the same verb stem.
    # particles are canonicalization artifacts here, not adjuncts
    def occurrence_action(surface):
        rest_surface = surface[len(event_time_prefix(surface)):]
        for particle in ("が", "に"):
            prefix = topic + particle
            if rest_surface.startswith(prefix):
                return rest_surface[len(prefix):]
        return None
    negative_action = occurrence_action(negative_event)
    positive_action = occurrence_action(positive_event)
    if negative_action and positive_action and re.search(r"(?:てない|ていない|でない|でいない)$", negative_action) and not event_is_negative(positive_event):
        return correction_action_matches(strip_aspectual_progressive(negative_action), positive_action)
    return False


def semantic_event_adjunct_subject(topic, event):
    parts = semantic_event_action_parts(topic, event)
    if not parts:
        return ""
    return adjunct_subject(split_adjunct_components(parts[0]))


def negative_correction_positive_candidate(topic, negative_event, use_dates=True):
    negative_dates = stored_event_dates(negative_event) if use_dates else set()
    negative_subject = semantic_event_adjunct_subject(topic, negative_event)
    candidates = []
    subject_blockers = []
    for event in experience_index.get(topic, []):
        if event_is_negative(event) or event_is_future(event):
            continue
        if negative_dates and not negative_dates.intersection(stored_event_dates(event)):
            continue
        if negative_positive_correction_match(topic, negative_event, event):
            candidates.append(event)
        elif not negative_subject and negative_positive_correction_match(topic, negative_event, event, ignore_subject=True):
            # a subject-less correction can be the user's event or an underspecified reference to
            # a third-person event. if both readings exist, refuse rather than choosing silently
            subject_blockers.append(event)
    if subject_blockers:
        return None
    if len(candidates) == 1:
        return candidates[0]
    return unique_semantic_event_candidate(topic, candidates)


def timeless_negative_correction(rest):
    if re.match(EVENT_TIME_PATTERN, rest):
        return None
    probe = parse_event_write("昨日" + rest)
    if not probe or not event_is_negative(probe[1]):
        return None
    topic, probe_event = probe
    positive_event = negative_correction_positive_candidate(topic, probe_event, use_dates=False)
    if not positive_event:
        return None
    dates = sorted(stored_event_dates(positive_event))
    if len(dates) != 1:
        # timeless positive existence carries no date metadata; the positive candidate is
        # already unique, so the negative inverse can replace it without inventing a date
        positive_rest = positive_event[len(event_time_prefix(positive_event)):]
        negative_rest = probe_event[len(event_time_prefix(probe_event)):]
        if not dates and positive_rest in (topic + "があった", topic + "がありました") and negative_rest in (topic + "がなかった", topic + "がありませんでした"):
            timeless_negative = parse_event_write(rest)
            if timeless_negative and timeless_negative[0] == topic and event_is_negative(timeless_negative[1]):
                return "delete_negative", topic, positive_event, timeless_negative[1], None
        # repeated occurrences need utterance-level occurrence reference; do not guess a date
        return None
    target_date = dates[0]
    frame = relative_time_for_date(positive_event, target_date)
    framed = parse_event_write(frame + rest)
    if not framed or framed[0] != topic or not event_is_negative(framed[1]):
        return None
    return "delete_negative", topic, positive_event, framed[1], target_date


def bare_negative_correction(rest, correction_target=None):
    bare_suru = rest in ("しなかった", "しませんでした")
    bare_existence = rest in ("なかった", "ありませんでした")
    if not bare_suru and not bare_existence and not purpose_movement_negative_input(rest) and not re.fullmatch(r"[^をはがにへで？\s、。]{1,20}(?:なかった|ませんでした)", rest):
        return None
    topic, positive_event, target_date = correction_target or bare_correction_target()
    if positive_event and not target_date and rest in ("なかった", "ありませんでした") and not event_is_future(positive_event):
        positive_rest = positive_event[len(event_time_prefix(positive_event)):]
        if positive_rest in (topic + "があった", topic + "がありました"):
            negative_event = topic + rest
            parsed_negative = parse_event_write(negative_event)
            if parsed_negative and parsed_negative[0] == topic and event_is_negative(parsed_negative[1]):
                return "delete_negative", topic, positive_event, parsed_negative[1], None
    if not positive_event or not target_date or event_is_negative(positive_event) or event_is_future(positive_event) or _event_compound_topics_core(positive_event):
        return None
    frame = relative_time_for_date(positive_event, target_date)
    if not frame:
        return None

    def inherited_subject(adjunct):
        return adjunct_subject(split_adjunct_components(adjunct))

    candidates = []
    object_parts = object_event_action_parts(topic, positive_event)
    if object_parts and not bare_suru and correction_action_matches_purpose_input(rest, object_parts[0], object_parts[1]):
        inverse_action = correction_action_with_purpose_prefix(rest, object_parts[0], object_parts[1])
        candidates.append(frame + topic + "を" + inherited_subject(object_parts[0]) + inverse_action)
    movement_parts = movement_event_action_parts(topic, positive_event)
    if movement_parts:
        particle = next((particle for particle in ("から", "に", "へ") if movement_parts[1].startswith(particle)), "")
        positive_action = movement_parts[1][len(particle):] if particle else ""
        if particle and rest in MOVEMENT_NEGATIVE_TO_POSITIVE and correction_action_matches(rest, positive_action):
            candidates.append(frame + inherited_subject(movement_parts[0]) + topic + particle + rest)
    intransitive_parts = intransitive_event_action_parts(topic, positive_event)
    if intransitive_parts and rest in INTRANSITIVE_NEGATIVE_TO_POSITIVE and correction_action_matches(rest, intransitive_parts[1]):
        candidates.append(frame + inherited_subject(intransitive_parts[0]) + rest)
    suru_parts = suru_frame_action_parts(topic, positive_event)
    if bare_suru and suru_parts and suru_parts[1] in ("した", "しました"):
        subject = inherited_subject(suru_parts[0])
        object_frame = object_event_action_parts(topic, positive_event) is not None
        if object_frame:
            candidates.append(frame + topic + "を" + subject + rest)
        else:
            candidates.append(frame + subject + topic + rest)
    if len(candidates) != 1:
        return None
    negative_event = candidates[0]
    parsed = parse_event_write(negative_event)
    if not parsed or parsed[0] != topic or parsed[1] != negative_event:
        return None
    return "delete_negative", topic, positive_event, negative_event, target_date


def chain_inverse_recomposition(negative_event, positive_event):
    # inverse correction on a chain negative (`昨日映画を見て本を読まなかった` + `いや、本を読んだ`):
    # replace_negative's delete+write drops the chain's positive clauses with the negative
    # surface — data loss — while keeping the surface contradicts the correction. the truthful
    # effect is polarity-flipping ONLY the negative final clause in place, preserving every
    # other clause assertion. scope: the negative clause is final (te-chain/nagara main-clause
    # negatives); a leading negative clause (`見ないで…`) is unhandled
    negative_rest = negative_event[len(event_time_prefix(negative_event)):]
    positive_rest = positive_event[len(event_time_prefix(positive_event)):]
    positive_parts = object_event_action_parts(positive_rest.split("を", 1)[0], positive_rest) if "を" in positive_rest else None
    if not positive_parts or not positive_parts[1]:
        return None
    topic = positive_rest.split("を", 1)[0]
    zuni_clause = re.search(re.escape(topic) + r"を[^を、。]{1,10}ずに", negative_rest)
    if zuni_clause:
        # zuni inverse (`映画を見ずに寝た` + `いや、映画を見た`): the user asserts the negated
        # non-action DID happen — recompose the zuni clause as a positive te-chain clause.
        # te-form and past share stem+euphonic exactly (#1099), so the positive input action
        # converts mechanically: た→て, だ→で
        zuni_action = positive_parts[1]
        if zuni_action.endswith("た"):
            zuni_te = zuni_action[:-1] + "て"
        elif zuni_action.endswith("だ"):
            zuni_te = zuni_action[:-1] + "で"
        else:
            return None
        return event_time_prefix(negative_event) + negative_rest[:zuni_clause.start()] + topic + "を" + positive_parts[0] + zuni_te + negative_rest[zuni_clause.end():]
    negative_clause = re.search(re.escape(topic) + r"を([^を、。]{1,15})(なかった|ませんでした)$", negative_rest)
    if not negative_clause:
        return None
    head = negative_rest[:negative_clause.start()]
    # chain discrimination by structure, not by the head's trailing character: a place
    # adjunct ends in で too (`家で音楽を聞かなかった` is ONE clause), so a connective
    # test false-positives single-clause adjunct negatives into recomposition. true
    # te-chains carry a second を (the earlier clause's object); nagara surfaces carry
    # the literal marker. everything else is a plain negative for replace_negative
    if "ながら" not in head and negative_rest.count("を") < 2:
        return None
    if not re.search(r"(?:[てで]|ながら)$", head):
        return None
    if not correction_action_matches(positive_parts[1], negative_clause.group(1) + negative_clause.group(2)):
        return None
    return event_time_prefix(negative_event) + head + topic + "を" + positive_parts[0] + positive_parts[1]


def chain_piece_strip_quantity(obj):
    # the clause scan's object capture includes a leading quantity (`3時間本` for the clause
    # `3時間本を読んで`) because digits and counter characters are valid noun characters —
    # comparing it raw against the cancellation topic misses the hit and the recomposition
    # falls back to deleting the whole chain (the data loss the machinery exists to prevent)
    return re.sub(r"^[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|枚|人)", "", obj)


def chain_piece_canonical_quantity(piece):
    # a quantity-leading clause piece (`3時間本を読ん…`) recombines into a non-canonical
    # surface: canonical quantity position is post-object (`本を3時間読ん…`), and everything
    # downstream — write-parse canonicalization, rekey, extraction — assumes it. without the
    # reorder the recomposed remainder keys under the fake topic `3時間本` (write-ack lying
    # produced by the recomposition itself)
    qm = re.match(r"^([0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|枚|人))([^を]{1,15}を)", piece)
    if qm:
        return qm.group(2) + qm.group(1) + piece[qm.end():]
    return piece


def chain_cancel_remaining_surface(topic, event):
    # cancelling one clause of a te-chain (`昨日映画を見て本を読んだ` + `いや、本を読まなかった`):
    # deleting the whole chain surface loses the OTHER clauses' assertions with it — data loss
    # behind a correction ack. the truthful memory effect is the chain minus the cancelled
    # clause: the remaining clauses keep their verbatim text, and when the cancelled clause was
    # final the new last clause closes with the past form — te-form and past share the euphonic
    # stem exactly (#1099), so て→た/で→だ is mechanical
    prefix = event_time_prefix(event)
    rest = event[len(prefix):] if prefix else event
    if "ながら" in rest:
        # nagara main-clause cancellation (`走りながら音楽を聞いた` + `いや、音楽を聞かなかった`):
        # the simultaneous stem activity is asserted independently (#1082 design), so deleting
        # the whole surface loses it — data loss. the truthful remainder is the stem activity
        # as a plain intransitive event (`昨日走った`): the continuative stem reverse-maps to
        # the casual past through the intransitive lexicon, filtered to short plain-past keys
        # because the map also carries tari/compound forms that pollute naive reversal
        nagara_cancel = EVENT_NAGARA_CHAIN_RE.fullmatch(rest)
        if not nagara_cancel or nagara_cancel.group("object") != topic:
            return None
        if nagara_cancel.group("companion") or nagara_cancel.group("place") or nagara_cancel.group("subject") or nagara_cancel.group("mainadj"):
            return None
        stem_reverse = {}
        for action_key, stem_value in EVENT_INTRANSITIVE_ACTION_TOPICS.items():
            if action_key.endswith(("た", "だ")) and len(action_key) <= 5:
                if stem_value not in stem_reverse or len(action_key) < len(stem_reverse[stem_value]):
                    stem_reverse[stem_value] = action_key
        stem_past = stem_reverse.get(nagara_cancel.group("bg"))
        if not stem_past:
            return None
        return prefix + stem_past
    if "たり" in rest or "だり" in rest:
        # tari chain cancellation (`映画を見たり本を読んだりした` + `いや、本を読まなかった`):
        # same data-loss class as te-chains — the whole surface is deleted and the other
        # listings' assertions vanish. drop the cancelled clause; one remaining clause
        # becomes the plain past (`たり`→`た` — mechanically exact), two or more keep the
        # tari listing with its した tail
        tari_tail = re.search(r"(?:した|しました)$", rest)
        if not tari_tail:
            return None
        tari_body = rest[:tari_tail.start()]
        # tari clauses split mechanically at the connective: the object charset cannot
        # exclude た/だ/り (they are valid noun characters), so a charset scan greedily
        # fuses `見たり本` into one object. the connectives are unambiguous instead
        tari_bounds = [tm.end() for tm in re.finditer(r"[ただ]り", tari_body)]
        if len(tari_bounds) < 2 or (tari_bounds and tari_bounds[-1] != len(tari_body)):
            return None
        tari_clauses = []
        prev_end = 0
        for tb in tari_bounds:
            tari_clauses.append(tari_body[prev_end:tb])
            prev_end = tb
        tari_objs = []
        for clause in tari_clauses:
            om = re.match(r"([^をはがにへでとて、。]{1,15})を", clause)
            tari_objs.append(om.group(1) if om else None)
        tari_hit = [i for i, tobj in enumerate(tari_objs) if chain_piece_strip_quantity(tobj or "") == topic]
        if len(tari_hit) != 1:
            return None
        tari_pieces = [chain_piece_canonical_quantity(clause) for i, clause in enumerate(tari_clauses) if i != tari_hit[0] and tari_objs[i]]
        if not tari_pieces:
            return None
        if len(tari_pieces) == 1:
            single = tari_pieces[0]
            if single.endswith("たり"):
                single = single[:-2] + "た"
            elif single.endswith("だり"):
                single = single[:-2] + "だ"
            else:
                return None
            return prefix + single
        return prefix + "".join(tari_pieces) + "した"
    if "ずに" in rest or "ないで" in rest:
        return None
    # starts carry (clause_start, object_start, object_end): a clause opening with an
    # adjunct (`母と本を読んだ`) scans its object after the adjunct-final particle, so the
    # bare object position is neither detected as a clause start (preceded by と/に/へ, not
    # て/で) nor the true piece boundary — the piece would drop the adjunct with the
    # cancelled clause or strand it in the wrong piece. walking back over the adjunct noun
    # is safe only when what precedes it is a connective or the string start: anything else
    # means the particle belongs to a more complex structure the machinery cannot recompose
    # movement-first chain cancellation (`計測館に行って映画を見た` + `いや、映画を見なかった`):
    # the movement clause carries no を, so the object scan below never counts it as a clause —
    # len(starts) < 2 and the whole surface is deleted, losing the movement assertion (same
    # data-loss class). the truthful remainder is the movement clause alone with its te-form
    # closed to past — the same mechanical conversion as the object-chain final clause
    movement_chain = re.match(r"^([^を]{1,20}に[^を]{1,8}?[てで])([^を]{1,15}を.+)$", rest)
    if movement_chain and rest.count("を") == 1:
        tail_object = re.match(r"([^をはがにへでとて、。]{1,15})を", movement_chain.group(2))
        if tail_object and chain_piece_strip_quantity(tail_object.group(1)) == topic:
            movement_head = movement_chain.group(1)
            if movement_head.endswith("て"):
                movement_head = movement_head[:-1] + "た"
            elif movement_head.endswith("で"):
                movement_head = movement_head[:-1] + "だ"
            if re.search(r"(?:た|だ)$", movement_head):
                return prefix + movement_head
        return None
    starts = []
    for m in re.finditer(r"[^をはがにへでとて、。]{1,15}を", rest):
        pos = m.start()
        if pos == 0 or rest[pos - 1] in "てで":
            starts.append((pos, pos, m.end()))
        elif rest[pos - 1] in "とにへ" and pos >= 2:
            walk = pos - 2
            while walk > 0 and rest[walk - 1] not in "をはがにへでとて、。り":
                walk -= 1
            if walk == 0 or rest[walk - 1] in "てでり":
                starts.append((walk, pos, m.end()))
    if len(starts) < 2:
        return None
    spans = []
    for i, (start, obj_start, obj_end) in enumerate(starts):
        # the span reaches up to the next clause's object start, so the te/de connective
        # (one char before it) stays inside the piece — dropping it fuses the neighbours
        # (`映画を見`+`手紙を書いた`) and strips the very connective the final-clause
        # conversion needs
        end = starts[i + 1][0] if i + 1 < len(starts) else len(rest)
        obj = rest[obj_start:obj_end - 1]
        spans.append((start, end, obj))
    hit = [i for i, (_st, _en, obj) in enumerate(spans) if chain_piece_strip_quantity(obj) == topic]
    if len(hit) != 1:
        return None
    idx = hit[0]
    pieces = []
    for i, (start, end, obj) in enumerate(spans):
        if i != idx:
            pieces.append(chain_piece_canonical_quantity(rest[start:end]))
    if not pieces:
        return None
    remaining = "".join(pieces)
    # the dropped final clause leaves the new last clause in te-form — close it with past.
    # only convert when the cancelled clause was final; a leading/middle drop needs none
    if idx == len(spans) - 1 and remaining and remaining[-1] in "てで":
        remaining = remaining[:-1] + ("た" if remaining[-1] == "て" else "だ")
    if not re.search(r"(?:た|だ|ました)$", remaining):
        return None
    return prefix + remaining


def chain_cancel_remaining_objects(topic, event):
    # the clause objects left after the cancellation — the rekey target needs them because
    # replace_experience_event_surface only maintains compound keys: the rewritten surface
    # stays in the cancelled topic's bucket even though the cancelled object no longer
    # appears in it at all (misleading echo behind the old key)
    prefix = event_time_prefix(event)
    rest = event[len(prefix):] if prefix else event
    starts = []
    for m in re.finditer(r"[^をはがにへでとて、。]{1,15}を", rest):
        pos = m.start()
        if pos == 0 or rest[pos - 1] in "てで":
            starts.append((pos, m.end()))
    objects = []
    for start, obj_end in starts:
        obj = chain_piece_strip_quantity(rest[start:obj_end - 1])
        if obj != topic:
            objects.append(obj)
    return objects


def positive_correction_negative_candidate(topic, positive_event, use_dates=True):
    positive_dates = stored_event_dates(positive_event) if use_dates else set()
    candidates = []
    for event in experience_index.get(topic, []):
        # zuni surfaces end in the positive main action (`映画を見ずに寝た` asserts 寝た), so
        # the negative-only filter never enumerates them — yet the zuni clause IS a negated
        # event a positive inverse can correct. the inverse matcher decides; it only matches
        # when the positive input targets the zuni verb itself
        zuni_target = bool(re.search(re.escape(topic) + r"を[^を、。]{1,10}ずに", event[len(event_time_prefix(event)):]))
        if (not event_is_negative(event) and not zuni_target) or event_is_future(event):
            continue
        if positive_dates and not positive_dates.intersection(stored_event_dates(event)):
            continue
        if negative_positive_correction_match(topic, event, positive_event, inverse_positive=True):
            candidates.append(event)
    if len(candidates) == 1:
        return candidates[0]
    return unique_semantic_event_candidate(topic, candidates)


def replace_negative_correction(topic, negative_event, positive_event, target_date):
    return "replace_negative", topic, negative_event, positive_event, target_date


def bare_positive_correction(rest, correction_target=None):
    bare_suru = rest in ("した", "しました")
    if rest.endswith(("なかった", "ませんでした")):
        return None
    # verb-internal が/に in compounds (`仕上がった`/`立ち上がった`/`間に合った`): the charset
    # excludes particles to reject clauses, but these are single verbs — the write side
    # registers them, so a bare correction must be able to reference them. closed list:
    # only compounds whose occurrence registration exists
    particle_internal_verb = rest in (
        "仕上がった", "仕上がりました", "立ち上がった", "立ち上がりました", "浮き上がった", "浮き上がりました",
        "舞い上がった", "舞い上がりました", "持ち上がった", "持ち上がりました", "駆け上がった", "駆け上がりました",
        "這い上がった", "這い上がりました", "積み上がった", "積み上がりました", "組み上がった", "組み上がりました",
        "出来上がった", "出来上がりました", "間に合った", "間に合いました",
    )
    if not bare_suru and not particle_internal_verb and not purpose_movement_positive_input(rest) and rest not in ("できた", "できました") and not re.fullmatch(r"[^をはがにへで？\s、。]{1,20}(?:た|んだ|いだ|ました)", rest):
        return None
    topic, negative_event, target_date = correction_target or bare_correction_target()
    if negative_event and not target_date and rest in ("あった", "ありました") and not event_is_future(negative_event):
        negative_rest = negative_event[len(event_time_prefix(negative_event)):]
        if negative_rest in (topic + "がなかった", topic + "がありませんでした"):
            positive_event = topic + rest
            parsed_positive = parse_event_write(positive_event)
            if parsed_positive and parsed_positive[0] == topic and not event_is_negative(parsed_positive[1]):
                return replace_negative_correction(topic, negative_event, parsed_positive[1], None)
    timeless_te_negative = bool(negative_event and not target_date and re.search(r"(?:てない|ていない|でない|でいない)$", negative_event))
    if not negative_event or (not target_date and not timeless_te_negative) or not event_is_negative(negative_event) or event_is_future(negative_event) or _event_compound_topics_core(negative_event):
        return None
    frame = relative_time_for_date(negative_event, target_date) if target_date else ""
    if target_date and not frame:
        return None

    def inherited_subject(adjunct):
        return adjunct_subject(split_adjunct_components(adjunct))

    candidates = []
    object_parts = object_event_action_parts(topic, negative_event)
    if object_parts and not bare_suru and correction_action_matches_purpose_input(rest, object_parts[0], object_parts[1]):
        inverse_action = correction_action_with_purpose_prefix(rest, object_parts[0], object_parts[1])
        candidates.append(frame + topic + "を" + inherited_subject(object_parts[0]) + inverse_action)
    movement_parts = movement_event_action_parts(topic, negative_event)
    if movement_parts:
        particle = next((particle for particle in ("から", "に", "へ") if movement_parts[1].startswith(particle)), "")
        negative_action = movement_parts[1][len(particle):] if particle else ""
        if particle and rest in MOVEMENT_PAST_ACTIONS and correction_action_matches(rest, negative_action):
            candidates.append(frame + inherited_subject(movement_parts[0]) + topic + particle + rest)
    intransitive_parts = intransitive_event_action_parts(topic, negative_event)
    if intransitive_parts and rest in EVENT_INTRANSITIVE_ACTION_TOPICS and correction_action_matches(rest, intransitive_parts[1]):
        candidates.append(frame + inherited_subject(intransitive_parts[0]) + rest)
    # bare existence inverse (`在庫なかった` → `いや、あった`): the positive write frame accepts
    # the casual wo-drop form and canonicalizes the particle itself
    negative_existence_rest = negative_event[len(event_time_prefix(negative_event)):]
    if rest in ("あった", "ありました") and negative_existence_rest in (topic + "がなかった", topic + "がありませんでした"):
        candidates.append(frame + topic + rest)
    # bare occurrence inverse (`配達物届いてない` → `いや、届いた`): parts-less but the
    # subject/topic and negative-completion verb stem identify the polarity pair
    occurrence_negative = re.fullmatch(re.escape(topic) + r"(?:が|に)(?P<action>.+(?:てない|ていない|でない|でいない))", negative_existence_rest)
    if occurrence_negative and not object_parts and not movement_parts and not intransitive_parts and correction_action_matches(strip_aspectual_progressive(occurrence_negative.group("action")), rest):
        if re.fullmatch(INCOMING_COMMUNICATION_CORE, topic) and rest in ("来た", "来ました"):
            candidates.append(frame + topic + "を" + INCOMING_RECEIPT_ACTIONS[rest])
        else:
            candidates.append(frame + topic + "が" + rest)
    suru_parts = suru_frame_action_parts(topic, negative_event)
    if bare_suru and suru_parts and suru_parts[1] in ("しなかった", "しませんでした", "していない", "してない"):
        subject = inherited_subject(suru_parts[0])
        object_frame = object_event_action_parts(topic, negative_event) is not None
        if object_frame:
            candidates.append(frame + topic + "を" + subject + rest)
        else:
            candidates.append(frame + subject + topic + rest)
    if len(candidates) != 1:
        return None
    positive_event = candidates[0]
    parsed = parse_event_write(positive_event)
    if not parsed or parsed[0] != topic or parsed[1] != positive_event:
        return None
    return replace_negative_correction(topic, negative_event, positive_event, target_date)


def positive_inverse_correction(rest):
    # bare verbs (`いや、行った`) are ambiguous with standalone event writes (`行った` parses
    # as topic `行き`). in correction context the discourse-adjacent negative target is the
    # stronger signal; otherwise an old unrelated `行き/飲み` memory can hijack the correction
    bare_positive = bare_positive_correction(rest)
    if bare_positive:
        return bare_positive
    positive_write = parse_event_write(rest)
    if positive_write and not event_is_negative(positive_write[1]) and not event_is_future(positive_write[1]):
        topic, probe_event = positive_write
        explicit_time = bool(event_time_prefix(probe_event))
        negative_event = positive_correction_negative_candidate(topic, probe_event, use_dates=explicit_time)
        if negative_event:
            recomposed = chain_inverse_recomposition(negative_event, probe_event)
            if recomposed:
                return "event_rewrite", topic, negative_event, recomposed, None
            if explicit_time:
                target_date = time_target_date(event_time_prefix(probe_event))
                if target_date:
                    return replace_negative_correction(topic, negative_event, probe_event, target_date)
            else:
                dates = sorted(stored_event_dates(negative_event))
                if len(dates) == 1:
                    target_date = dates[0]
                    frame = relative_time_for_date(negative_event, target_date)
                    framed = parse_event_write(frame + rest)
                    if framed and framed[0] == topic and not event_is_negative(framed[1]):
                        return replace_negative_correction(topic, negative_event, framed[1], target_date)
                elif not dates:
                    # timeless negative existence/completion carries no date metadata; the candidate
                    # is already unique, so the positive inverse can replace it without inventing a date
                    negative_rest = negative_event[len(event_time_prefix(negative_event)):]
                    positive_rest = probe_event[len(event_time_prefix(probe_event)):]
                    if negative_rest in (topic + "がなかった", topic + "がありませんでした") and positive_rest in (topic + "があった", topic + "がありました"):
                        return replace_negative_correction(topic, negative_event, probe_event, None)
                    if re.search(r"(?:てない|ていない|でない|でいない)$", negative_rest) and negative_positive_correction_match(topic, negative_event, probe_event, inverse_positive=True, allow_progressive=True):
                        return replace_negative_correction(topic, negative_event, probe_event, None)
    return None


def exact_polarity_conflicts(topic, event):
    # only same-date/action-frame contradictions whose adjunct constraints conflict
    # are auto-resolved. quantity/scope/range/compound semantics stay conservative.
    # compound-INDEX topics (purpose destinations, location adjuncts) are retrieval keys,
    # not multi-event markers — a single event keeps its conflict resolution coverage
    if event_is_future(event) or _event_compound_topics_core(event):
        return []
    write_date = event_write_date(event)
    if not write_date:
        return []
    new_negative = event_is_negative(event)
    conflicts = []
    for existing in experience_index.get(topic, []):
        if event_is_future(existing) or event_is_negative(existing) == new_negative:
            continue
        if write_date not in stored_event_dates(existing):
            continue
        negative_event = event if new_negative else existing
        positive_event = existing if new_negative else event
        negative_parts = object_event_action_parts(topic, negative_event)
        positive_parts = object_event_action_parts(topic, positive_event)
        if negative_parts and positive_parts:
            teki_positive_forms = teki_negative_core_positive_forms(negative_parts[1])
            if teki_positive_forms and positive_parts[1] not in teki_positive_forms:
                continue
        negative_intransitive_parts = intransitive_event_action_parts(topic, negative_event)
        if negative_intransitive_parts and negative_intransitive_parts[1] in ("走ってこなかった", "走ってきませんでした", "歩いてこなかった", "歩いてきませんでした", "泳いでこなかった", "泳いできませんでした"):
            continue
        if negative_positive_correction_match(topic, negative_event, positive_event, strict_adjunct=True):
            conflicts.append(existing)
    return conflicts


def cancellation_action_matches(input_action, plan_action):
    _input_quantity, _input_adjunct, bare_input = split_event_action_quantity(input_action)
    _plan_quantity, _plan_adjunct, bare_plan = split_event_action_quantity(plan_action)
    return bool(bare_input and bare_plan and bare_input[0] == bare_plan[0])


# godan sound-change te-forms reverse to the correct negative stem only through the verb
# identity — `帰って` could be 帰る/う/つ. bounded to the movement/action lexicon; ichidan
# and suru need no table because their て-negative drops the stem unchanged
TE_NEGATIVE_GODAN = {
    "行って": "行か", "帰って": "帰ら", "買って": "買わ", "会って": "会わ", "立って": "立た",
    "座って": "座ら", "言って": "言わ", "思って": "思わ", "使って": "使わ", "洗って": "洗わ",
    "送って": "送ら", "待って": "待た", "取って": "取ら", "撮って": "撮ら", "乗って": "乗ら",
    "走って": "走ら", "入って": "入ら", "聞いて": "聞か", "書いて": "書か", "泳いで": "泳が",
    "読んで": "読ま", "飲んで": "飲ま", "遊んで": "遊ば", "呼んで": "呼ば", "頼んで": "頼ま",
}


def normalize_te_negative(text):
    # casual ichidan/suru negative `食べてない`/`してない` in corrections means the event did not happen;
    # rewrite to the canonical past negative the machinery already handles. godan sound-change stems
    # reverse through the identity table first — the bare suffix rewrite would yield the
    # ungrammatical `行かった` and the retraction of a real memory would fail silently
    for te_stem, neg_stem in sorted(TE_NEGATIVE_GODAN.items(), key=lambda kv: -len(kv[0])):
        text = text.replace(te_stem + "ない", neg_stem + "なかった")
    return re.sub(r"てない(?=$|。)", "なかった", text)


CANCEL_STEM_MAP = {"行かない": "行", "行きません": "行", "帰らない": "帰", "帰りません": "帰", "来ない": "来", "来ません": "来", "向かわない": "向か", "寄らない": "寄", "着かない": "着", "乗らない": "乗", "会わない": "会", "入らない": "入", "見ない": "見", "見ません": "見", "読まない": "読", "読みません": "読", "食べない": "食べ", "食べません": "食べ", "飲まない": "飲", "飲みません": "飲", "買わない": "買", "買いません": "買", "書かない": "書", "書きません": "書", "聞かない": "聞", "聞きません": "聞", "聴かない": "聴", "聴きません": "聴", "やらない": "や"}


def bare_stem_cancel_events(action):
    stem = CANCEL_STEM_MAP.get(action or "")
    if not stem:
        return None
    bare_candidates = []
    for candidate_topic, candidate_events in experience_index.items():
        if candidate_topic.startswith("__"):
            continue
        for event in candidate_events:
            if event_is_future(event) and stem in event[len(event_time_prefix(event)):]:
                bare_candidates.append(event)
    # write-adjacency disambiguation: when the immediately preceding message wrote one of
    # the matching future plans, the bare cancel refers to it — same recency principle as
    # the bare-muri path (#913) and bare corrections (#899); the exactly-one-group gate is
    # for ambiguity across disconnected memories, not for ignoring the most salient referent
    if DISCOURSE_WRITE_ADJACENT_EVENT and DISCOURSE_WRITE_ADJACENT_EVENT in bare_candidates:
        adj_events = [e for e in bare_candidates if future_surface_key(e) and future_surface_key(e) == future_surface_key(DISCOURSE_WRITE_ADJACENT_EVENT)]
        if not adj_events:
            adj_events = [DISCOURSE_WRITE_ADJACENT_EVENT]
        adj_topic = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT)
        if adj_topic:
            return adj_topic, adj_events, None
    bare_groups = {}
    for event in bare_candidates:
        bare_groups.setdefault(future_surface_key(event) or ("unique", event), []).append(event)
    if len(bare_groups) == 1:
        bare_events = next(iter(bare_groups.values()))
        return topic_for_event(bare_events[0]) or "", bare_events, None
    return None


def time_scoped_plan_cancel(raw_time_word):
    time_word = canonical_time_word(raw_time_word)
    target_dates = time_target_dates(time_word)
    candidates = []
    for candidate_topic, events in experience_index.items():
        if candidate_topic.startswith("__"):
            continue
        for event in events:
            if event_is_future(event) and target_dates.intersection(stored_event_dates(event)):
                candidates.append(event)
    if not candidates:
        bare_weekday = re.fullmatch(r"([月火水木金土日])曜日?", raw_time_word)
        if bare_weekday:
            wanted = "月火水木金土日".index(bare_weekday.group(1))
            for candidate_topic, events in experience_index.items():
                if candidate_topic.startswith("__"):
                    continue
                for event in events:
                    if not event_is_future(event):
                        continue
                    event_dates = stored_event_dates(event)
                    if not event_dates:
                        prefix = event_time_prefix(event).rstrip("に")
                        resolved = time_target_date(prefix, future=True) if prefix else None
                        event_dates = {resolved} if resolved else set()
                    if any(date.fromisoformat(d).weekday() == wanted for d in event_dates):
                        candidates.append(event)
            if candidates:
                fallback_groups = {}
                for event in candidates:
                    fallback_groups.setdefault(future_surface_key(event) or ("unique", event), []).append(event)
                if len(fallback_groups) != 1:
                    candidates = []
    if not candidates:
        return None
    target_date = time_target_date(time_word, future=True)
    return "", candidates, target_date


def strip_cancel_obj(obj):
    # adjunct particles fused into cancel objects break the substring match against memory
    # surfaces: `牛乳なんかいらなくなった` captures obj `牛乳なんか`, never found inside
    # `牛乳買わなきゃ` — the cancel silently misses and the stale obligation keeps echoing.
    # stripping mirrors the write-side index treatment (the particles are never noun content)
    if obj is None:
        return obj
    for suffix in ("ばっかり", "ばっか", "なんか", "なんて", "くらい", "ぐらい", "こそ", "すら", "さえ", "しか", "など"):
        if obj.endswith(suffix) and len(obj) > len(suffix):
            obj = obj[:-len(suffix)]
            break
    for lead in ("めちゃくちゃ", "めちゃ", "すっごい", "すごく", "ほんとに", "ほんと", "マジで", "マジ"):
        if obj.startswith(lead) and len(obj) > len(lead):
            obj = obj[len(lead):]
            break
    return obj


def parse_event_cancellation(content):
    text = normalize_te_negative(content.strip())
    decision_prefix = DECISION_CANCEL_PREFIX_RE.match(text)
    if decision_prefix:
        text = decision_prefix.group("rest")
    prefix = CORRECTION_PREFIX_RE.match(text)
    if prefix:
        text = prefix.group("rest")
    if not decision_prefix:
        decision_prefix = DECISION_CANCEL_PREFIX_RE.match(text)
        if decision_prefix:
            text = decision_prefix.group("rest")
    normalized = normalize_event_text(text)
    # the topic particle is optional: normalize strips the は after leading time words
    # (`来週の水曜日は無理になった` -> `来週の水曜日無理になった`) before this regex sees it
    muri = re.fullmatch(r"(?:やっぱり|でも|いや[、]?|ごめん[、]?)*+(?:(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?:は|が)?)?(?:無理になった|ダメになった|だめになった|行けなくなった|行けなくなりました|できなくなった|できなくなりました)(?:よ|ね|の)?。?", normalized)
    if muri and muri.group("topic") and (re.fullmatch(EVENT_TIME_PATTERN, muri.group("topic")) or re.fullmatch(r"[月火水木金土日]曜日?", muri.group("topic"))):
        return time_scoped_plan_cancel(muri.group("topic"))
    # pronoun-topic `それは無理になった` — same resolution reasoning as the active-cancel below:
    # write-adjacent referent is scan-verified; exactly-one-future-candidate gate is the safety
    if muri and muri.group("topic") in ("それ", "あれ", "これ", "そいつ") and DISCOURSE_WRITE_ADJACENT_EVENT:
        muri_topic = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT)
        if muri_topic:
            muri_candidates = [e for e in (experience_index.get(muri_topic) or []) if event_is_future(e) or (stored_event_dates(e) and all(d >= current_date().isoformat() for d in stored_event_dates(e)))]
            muri_groups = {}
            for event in muri_candidates:
                muri_groups.setdefault(future_surface_key(event) or ("unique", event), []).append(event)
            if len(muri_groups) == 1:
                return muri_topic, next(iter(muri_groups.values())), None
    # bare-topic muri/potential-negative collapse (`やっぱり行けなくなった`/`無理になった`): no
    # explicit topic — scan all future plans with the exactly-one-group gate, same safety as
    # the wa-cancel path. multi-plan ambiguity stays honest-None rather than guessing
    if muri and not muri.group("topic"):
        bare_muri_candidates = []
        for bm_topic, bm_events in experience_index.items():
            if bm_topic.startswith("__"):
                continue
            for event in bm_events:
                if event_is_future(event) or (stored_event_dates(event) and all(d >= current_date().isoformat() for d in stored_event_dates(event))):
                    bare_muri_candidates.append(event)
        # write-adjacency disambiguation: when the immediately preceding message wrote a future
        # plan, `やっぱり行けなくなった` as the very next utterance refers to it — the multi-plan
        # exactly-one gate is for ambiguity across disconnected memories, not for ignoring the
        # most salient referent in the conversation. same recency principle as #899 bare correction
        if DISCOURSE_WRITE_ADJACENT_EVENT and DISCOURSE_WRITE_ADJACENT_EVENT in bare_muri_candidates:
            adj_events = [e for e in bare_muri_candidates if future_surface_key(e) and future_surface_key(e) == future_surface_key(DISCOURSE_WRITE_ADJACENT_EVENT)]
            if not adj_events:
                adj_events = [DISCOURSE_WRITE_ADJACENT_EVENT]
            adj_topic = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT)
            if adj_topic:
                return adj_topic, adj_events, None
        bare_muri_groups = {}
        for event in bare_muri_candidates:
            bare_muri_groups.setdefault(future_surface_key(event) or ("unique", event), []).append(event)
        if len(bare_muri_groups) == 1:
            bm_events = next(iter(bare_muri_groups.values()))
            bm_topic = topic_for_event(bm_events[0])
            if bm_topic:
                return bm_topic, bm_events, None
        return None
    # direct plan-cancellation forms (`明日会議なくなった`/`明日美容院キャンセルした`) —
    # everyday cancellation vocabulary that fell honest while the stale plan kept echoing
    # (write-ack lying class). なくなった is ambiguous (`お金なくなった` = ran out) so the
    # gate is structural: only fire when future plans exist under the topic — no matching
    # plan means the input was never a cancellation, honest fallthrough. time word is an
    # additional filter when present
    direct_cancel = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?:は|が|の)?(?:なくなった|無くなった|キャンセルした|キャンセルになった)(?:よ|ね|の)?。?", normalized)
    if direct_cancel and direct_cancel.group("topic") not in ("それ", "あれ", "これ"):
        dc_topic = direct_cancel.group("topic")
        dc_time = direct_cancel.group("time")
        dc_events = experience_index.get(dc_topic) or []
        dc_future = [e for e in dc_events if event_is_future(e) or (stored_event_dates(e) and all(d >= current_date().isoformat() for d in stored_event_dates(e)))]
        if dc_time:
            # a mismatched time word means the user is cancelling a different occasion —
            # falling back to the unscoped future list would mis-cancel the wrong plan
            dc_canon_time = canonical_time_word(dc_time)
            dc_future = [e for e in dc_future if event_time_prefix(e).startswith(dc_canon_time) or event_time_prefix(e).startswith(dc_time)]
        if dc_future:
            dc_groups = {}
            for event in dc_future:
                dc_groups.setdefault(future_surface_key(event) or ("unique", event), []).append(event)
            if len(dc_groups) == 1:
                return dc_topic, next(iter(dc_groups.values())), None
    # postponement without a new date (`明日飲み会は延期になった`/`明日飲み会延期した`):
    # the dated plan is void the moment it is uttered — the event will happen some other
    # day, but THIS date is no longer true, and keeping it echoes a stale plan (lying).
    # deleting the dated occurrence is the truthful approximation: a bare time-only redate
    # (`明後日に延期になった`) already covers the known-new-date case upstream. same
    # structural gate as direct cancel — no future plan under the topic means honest
    postpone_cancel = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?:は|が|を)?(?:延期になった|延期しました|延期した|延期された)(?:よ|ね|の)?。?", normalized)
    if postpone_cancel and postpone_cancel.group("topic") not in ("それ", "あれ", "これ"):
        pc_topic = postpone_cancel.group("topic")
        pc_time = postpone_cancel.group("time")
        # pure time words (`明日延期になった` with no real topic) fall through honest —
        # there is no event identity to cancel against
        if not re.fullmatch(EVENT_TIME_PATTERN, pc_topic):
            pc_events = experience_index.get(pc_topic) or []
            pc_future = [e for e in pc_events if event_is_future(e) or (stored_event_dates(e) and all(d >= current_date().isoformat() for d in stored_event_dates(e)))]
            if pc_time:
                pc_canon_time = canonical_time_word(pc_time)
                pc_future = [e for e in pc_future if event_time_prefix(e).startswith(pc_canon_time) or event_time_prefix(e).startswith(pc_time)]
            if pc_future:
                pc_groups = {}
                for event in pc_future:
                    pc_groups.setdefault(future_surface_key(event) or ("unique", event), []).append(event)
                if len(pc_groups) == 1:
                    return pc_topic, next(iter(pc_groups.values())), None
    nominal_negative_cancel = False
    nominal_negative = re.fullmatch(r"(?P<body>.+?)(?:ことになった|ことになりました|ことにした|ことにしました)(?:よね|よ|ね|の)?。?", normalized)
    if nominal_negative and re.search(r"(?:ない|ません)$", nominal_negative.group("body")):
        normalized = nominal_negative.group("body")
        nominal_negative_cancel = True
    time_plan_match = EVENT_TIME_PLAN_CANCEL_RE.fullmatch(normalized)
    if time_plan_match:
        return time_scoped_plan_cancel(time_plan_match.group("time") or "")
    # desire/obligation retraction (`やっぱり沖縄行きたくない`/`やっぱり牛乳いらない`) — the negative
    # wish cancels the pending wish itself. conservative exactly-one-candidate rule, same as the
    # other cancels; stem matching is loose because the negative form reuses the masu-stem
    # desire loss (`沖縄行きたくなくなった`) — explicit loss-of-desire vocabulary: the wish is
    # void the moment it is uttered, so the desire memory is stale. without this the occurrence
    # disappearance frame misparses it as nonsense `沖縄行きたくがなくなった` AND the stale desire
    # keeps echoing — a triple broken path. candidates are desire surfaces only
    loss_cancel = re.fullmatch(r"(?:(?:もう|やっぱり|やっぱ|やはり)[、]?)?(?P<object>[^をはがにへ？\s、。]{1,15}?)(?P<particle>を|に|が)?(?P<stem>行き|食べ|見|入り|寝|飲み|読み|買い|泳ぎ|遊び|話し|聞き|会い|帰り|走り|書き|作り|乗り|泊まり|撮り|歌い|し)たくなくな(?:った|っちゃった)(?:。|$)", normalized)
    if loss_cancel:
        loss_obj = strip_cancel_obj(loss_cancel.group("object"))
        candidates = []
        for candidate_topic, events in experience_index.items():
            if candidate_topic.startswith("__"):
                continue
            for event in events:
                if loss_obj in event and re.search(r"たい(?:なあ|な)?$", event):
                    candidates.append(event)
        if len(candidates) != 1:
            return None
        return topic_for_event(candidates[0]) or loss_obj, candidates, None
    # obligation loss (`牛乳買わなくなった`) — same triple-broken class as desire loss: the
    # disappearance frame misparses it as nonsense `牛乳買わがなくなった`, the cancel never
    # fired, and the stale obligation kept echoing. negative stems mirror the nakya write
    # frame; candidates are obligation surfaces only
    obloss_cancel = re.fullmatch(r"(?:(?:もう|やっぱり|やっぱ|やはり)[、]?)?(?P<object>[^をはがにへ？\s、。]{1,15}?)(?P<particle>を|に|が)?(?P<stem>買わ|行か|書か|読ま|飲ま|帰ら|出さ|食べ|寝|起き|泳が|走ら|話さ|作ら|洗わ|洗濯し|送ら|し|勉強し|予約し|確認し|掃除し|準備し|連絡し|返事し|電話し|提出し|やら|返さ|払わ|取ら)なくな(?:った|っちゃった)(?:。|$)", normalized)
    if obloss_cancel:
        obloss_obj = strip_cancel_obj(obloss_cancel.group("object"))
        candidates = []
        for candidate_topic, events in experience_index.items():
            if candidate_topic.startswith("__"):
                continue
            for event in events:
                if obloss_obj in event and re.search(r"(?:なきゃ|ないといけない|ないと)$", event):
                    candidates.append(event)
        if len(candidates) != 1:
            return None
        return topic_for_event(candidates[0]) or obloss_obj, candidates, None
    # iranai loss (`牛乳いらなくなった`) — "no longer need X" cancels a pending desire or
    # obligation on X. without this the disappearance frame corrupts it into nonsense
    # topic `牛乳いら`+がなくなった (write-ack lying) and the stale wish keeps echoing.
    # いらない is agnostic between wish types, so candidates span both surfaces
    iraloss_cancel = re.fullmatch(r"(?:(?:もう|やっぱり|やっぱ|やはり)[、]?)?(?P<object>[^をはがにへ？\s、。]{1,15}?)いらなくな(?:った|っちゃった)(?:。|$)", normalized)
    if iraloss_cancel:
        iraloss_obj = strip_cancel_obj(iraloss_cancel.group("object"))
        candidates = []
        for candidate_topic, events in experience_index.items():
            if candidate_topic.startswith("__"):
                continue
            for event in events:
                if iraloss_obj in event and re.search(r"(?:たい(?:なあ|な)?|なきゃ|ないといけない|ないと)$", event):
                    candidates.append(event)
        if len(candidates) != 1:
            return None
        return topic_for_event(candidates[0]) or iraloss_obj, candidates, None
    desire_cancel = re.fullmatch(r"(?P<object>[^をはがにへ？\s、。]{1,15}?)(?P<particle>を|に|が)?(?P<stem>行き|食べ|見|入り|寝|飲み|読み|買い|泳ぎ|遊び|話し|聞き|会い|帰り|走り|書き|作り|乗り|泊まり|撮り|歌い|し)たくない(?:。|$)", normalized)
    iranai_cancel = None if desire_cancel else re.fullmatch(r"(?P<object>[^をはがにへ？\s、。]{1,15}?)いらない(?:。|$)", normalized)
    if desire_cancel or iranai_cancel:
        cancel_obj = strip_cancel_obj((desire_cancel or iranai_cancel).group("object"))
        candidates = []
        for candidate_topic, events in experience_index.items():
            if candidate_topic.startswith("__"):
                continue
            for event in events:
                if cancel_obj in event and re.search(r"(?:たい|なきゃ)(?:なあ|な)?。?$", event):
                    candidates.append(event)
        if len(candidates) != 1:
            return None
        return topic_for_event(candidates[0]) or cancel_obj, candidates, None
    # obligation release (`やっぱり牛乳買わなくていい`/`もう歯医者行かなくていい`): explicit
    # release vocabulary — the speaker states the pending task is void, so the obligation
    # memory is stale the moment it is uttered. negative stems mirror the nakya write frame;
    # candidates are obligation surfaces only (a desire is never released this way)
    release_cancel = re.fullmatch(r"(?:(?:もう|やっぱり|やっぱ|やはり)[、]?)?(?P<object>[^をはがにへ？\s、。]{1,15}?)(?P<particle>を|に|が)?(?P<stem>買わ|行か|書か|読ま|飲ま|帰ら|出さ|食べ|寝|起き|泳が|走ら|話さ|作ら|洗わ|洗濯し|送ら|し|勉強し|予約し|確認し|掃除し|準備し|連絡し|返事し|電話し|提出し|やら|返さ|払わ|取ら)なくていい(?:よね|よ|ね)?(?:。|$)", normalized)
    if release_cancel:
        release_obj = strip_cancel_obj(release_cancel.group("object"))
        candidates = []
        for candidate_topic, events in experience_index.items():
            if candidate_topic.startswith("__"):
                continue
            for event in events:
                if release_obj in event and re.search(r"(?:なきゃ|ないといけない|ないと)$", event):
                    candidates.append(event)
        if len(candidates) != 1:
            return None
        return topic_for_event(candidates[0]) or release_obj, candidates, None
    wa_cancel = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、]?)?(?P<topic>[^をはがにへ？\s、。]{1,15}?)は(?:中止になった|中止になりました|キャンセルになった|キャンセルされた|中止だ|中止です)(?:よね|よ|ね|の)?。?", normalized)
    if wa_cancel:
        wa_topic = wa_cancel.group("topic")
        # pronoun-topic passive cancellation (`それはキャンセルになった` right after a plan
        # write): same resolution reasoning as active-cancel — the write-adjacent referent
        # is scan-verified, so resolving it restates what the user just told us. without it
        # the lookup under `それ` finds nothing and the plan survives — stale-plan lying
        if wa_topic in ("それ", "あれ", "これ", "そいつ") and DISCOURSE_WRITE_ADJACENT_EVENT:
            wa_topic = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT) or wa_topic
        wa_candidates = [e for e in (experience_index.get(wa_topic) or []) if event_is_future(e) or (stored_event_dates(e) and all(d >= current_date().isoformat() for d in stored_event_dates(e)))]
        wa_groups = {}
        for event in wa_candidates:
            wa_groups.setdefault(future_surface_key(event) or ("unique", event), []).append(event)
        if len(wa_groups) == 1:
            return wa_topic, next(iter(wa_groups.values())), None
        return None
    # active cessation (`歯医者をキャンセルした`/`やっぱり歯医者をやめた`) — cancellation vocabulary
    # is unambiguous; やめた alone is ambiguous with habit-quitting (`タバコをやめた`) so it needs
    # the decision prefix. same exactly-one-future-candidate gate as the wa-cancel below
    active_cancel = re.fullmatch(r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<ac_part>を|は)?(?:やっぱり?|結局)?(?P<verb>キャンセルした|キャンセルしました|やめた|やめました)(?:よね|よ|ね|の)?。?", normalized)
    # `旅行はやめた` — the は-marked topic with a cancellation verb is the casual cancellation
    # frame; habit-quitting (`タバコをやめた`) stays safe because the exactly-one-future-candidate
    # gate below finds no plan for the habit object and the write path stores it as an event
    # nominalized cessation (`配送センターから帰るのをやめた` — "stopped doing X") is a different
    # cancellation shape owned by the nominal parsers below: a topic ending in の is the
    # nominalizer fused to the verb phrase, never a noun — reject here so the flow falls through
    if active_cancel and active_cancel.group("topic").endswith("の"):
        active_cancel = None
    if active_cancel and (active_cancel.group("verb").startswith("キャンセル") or decision_prefix or prefix or active_cancel.group("ac_part")):
        ac_topic = active_cancel.group("topic")
        # pronoun-topic cancellation (`それはやめた` right after a plan write): without resolution
        # the candidate lookup under `それ` finds nothing, the write path then stores a garbage
        # `Xをやめた` event, and the plan survives — a stale-plan lying. the write-adjacent event
        # is scan-verified, so resolving it restates what the user just told us; habit-quitting
        # (`タバコをやめた`) is untouched because its topic is never a pronoun
        if ac_topic in ("それ", "あれ", "これ", "そいつ") and DISCOURSE_WRITE_ADJACENT_EVENT:
            ac_topic = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT) or ac_topic
        ac_candidates = [e for e in (experience_index.get(ac_topic) or []) if event_is_future(e) or (stored_event_dates(e) and all(d >= current_date().isoformat() for d in stored_event_dates(e)))]
        ac_groups = {}
        for event in ac_candidates:
            ac_groups.setdefault(future_surface_key(event) or ("unique", event), []).append(event)
        if len(ac_groups) == 1:
            return ac_topic, next(iter(ac_groups.values())), None
        return None
    action_match = EVENT_MOVEMENT_NOMINAL_CANCEL_RE.fullmatch(normalized) or EVENT_SURU_NOMINAL_CANCEL_RE.fullmatch(normalized) or EVENT_INTRANSITIVE_NOMINAL_CANCEL_RE.fullmatch(normalized) or EVENT_DROP_WO_NOMINAL_CANCEL_RE.fullmatch(normalized) or EVENT_PLAN_CANCEL_RE.fullmatch(normalized)
    nominal_match = None if action_match else EVENT_NOMINAL_CANCEL_RE.fullmatch(normalized)
    match = action_match or nominal_match
    negative_match = None if match else EVENT_NEGATIVE_CANCEL_RE.fullmatch(normalized)
    if not negative_match and "を" not in normalized and "に" not in normalized and "へ" not in normalized:
        negative_match = EVENT_SURU_NEGATIVE_CANCEL_RE.fullmatch(normalized) or EVENT_INTRANSITIVE_NEGATIVE_CANCEL_RE.fullmatch(normalized)
        # particle-less movement negative `キャンプ行かない` — casual speech drops に freely;
        # the same exactly-one-future-candidate gate downstream keeps this safe
        if not negative_match:
            negative_match = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?(?P<topic>[^をはがにへ？\s、。]{0,15}?)(?P<action>行けなくなった|行けなくなりました|いけなくなった|来られなくなった|来れなくなった|見られなくなった|見れなくなった|会えなくなった|入れなくなった|乗れなくなった|行かない|行きません|帰らない|帰りません|来ない|来ません|向かわない|寄らない|着かない|乗らない|会わない|入らない|見ない|見ません|読まない|読みません|食べない|食べません|飲まない|飲みません|買わない|買いません|書かない|書きません|聞かない|聞きません|聴かない|聴きません|やらない)(?:よね|よ|ね|の)?。?", normalized)
    if negative_match and (negative_match.group("time") or nominal_negative_cancel or decision_prefix or prefix or negative_match.groupdict().get("action", "").endswith(("なくなった", "なくなりました"))):
        # `明日映画を見ない`/`歯医者に行かない` negates the plan itself. conservative:
        # bare negatives need either an explicit time word or a cancellation/decision suffix
        # (`ことになった`/`ことにした`) plus the exactly-one-future-candidate rule below
        match = negative_match
    if not match:
        return None
    topic = match.groupdict().get("topic")
    if not topic and match.re is EVENT_INTRANSITIVE_NEGATIVE_CANCEL_RE:
        topic = EVENT_INTRANSITIVE_NEGATIVE_CANCEL_ACTION_TOPICS[match.group("action")]
    if not topic and match.re is EVENT_INTRANSITIVE_NOMINAL_CANCEL_RE:
        topic = EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS[match.group("action")]
    if not topic and negative_match and (prefix or decision_prefix):
        # bare `やっぱり行かない` — no topic at all: resolve against every future plan whose
        # surface shares the verb stem; the exactly-one-candidate gate is the safety
        bare_result = bare_stem_cancel_events(negative_match.groupdict().get("action"))
        if bare_result:
            return bare_result
        return None
    if not topic:
        return None
    time_word = canonical_time_word(match.group("time") or "")
    target_dates = time_target_dates(time_word) if time_word else set()
    candidates = []
    for event in experience_index.get(topic, []):
        if not event_is_future(event):
            continue
        if target_dates and not target_dates.intersection(stored_event_dates(event)):
            continue
        if action_match:
            rest = event[len(event_time_prefix(event)):]
            particle = action_match.groupdict().get("particle") or ""
            if particle and topic + particle not in rest:
                continue
            event_action = rest
            if particle:
                topic_index = rest.rfind(topic + particle)
                if topic_index >= 0:
                    event_action = rest[topic_index + len(topic + particle):]
            else:
                event_prefix = topic + "を"
                if rest.startswith(event_prefix):
                    event_action = rest[len(event_prefix):]
            input_action = action_match.group("action")
            if action_match.re is EVENT_SURU_NOMINAL_CANCEL_RE and input_action:
                input_action = topic + input_action
            if input_action and not cancellation_action_matches(input_action, event_action):
                continue
        candidates.append(event)
    if not candidates and negative_match and (prefix or decision_prefix) and match.re is EVENT_INTRANSITIVE_NEGATIVE_CANCEL_RE:
        bare_result = bare_stem_cancel_events(negative_match.groupdict().get("action"))
        if bare_result:
            return bare_result
    groups = {}
    for event in candidates:
        groups.setdefault(future_surface_key(event) or ("unique", event), []).append(event)
    if len(groups) != 1:
        return None
    candidates = next(iter(groups.values()))
    if nominal_negative_cancel and not time_word:
        # ambiguous only when candidates disagree about their dates: a single 来週末 plan
        # spanning Sat-Sun is still one unambiguous deletion target even though the union
        # has two dates
        date_sets = {frozenset(stored_event_dates(event)) for event in candidates}
        if len(date_sets) != 1:
            return None
    target_date = time_target_date(time_word, future=True) if time_word else None
    return topic, candidates, target_date


def replacement_correction(negative_match, positive_text):
    positive_match = EVENT_WRITE_RE.fullmatch(normalize_event_text(positive_text))
    if not positive_match:
        return None
    positive_time = canonical_time_word(positive_match.group("time") or negative_match.group("time") or "")
    positive_topic = positive_match.group("topic")
    positive_event = positive_time + positive_topic + "を" + event_action_from_match(positive_match)
    wrong_action = negative_match.groupdict().get("wrong_action") or correction_input_action(negative_match)
    old_event = correction_candidates(
        negative_match.group("topic"), negative_match.group("time") or "", wrong_action, event_adjunct_from_match(negative_match), group_semantic=True
    )
    target_date = time_target_date(negative_match.group("time") or "") if negative_match.group("time") else None
    return "replace", negative_match.group("topic"), old_event, positive_topic, positive_event, target_date


MEMORY_INVENTORY_QUERY_RE = re.compile(r"^(?:(?:何を|なにを)(?:覚えて|おぼえて)(?:る|いる|います)(?:か)?[？?]?|覚えていることを教えて[。]?|記憶を全部教えて[。]?|何を記憶してる[？?]?)$")


def memory_inventory_answer():
    fact_lines = []
    for key, aspects in knowledge_index.items():
        if not aspects:
            continue
        label = ("好きな" + key[len("user:"):]) if key.startswith("user:") else key
        fact_lines.append(label + "は" + "と".join(aspects) + "です")
    event_topics = [topic for topic in experience_index if not topic.startswith("__") and experience_index.get(topic)]
    if not fact_lines and not event_topics:
        return "まだ何も覚えていません。"
    lines = [str(len(fact_lines)) + "件のfactと" + str(len(event_topics)) + "件の経験を覚えています。"]
    lines.extend(fact_lines[:3])
    if event_topics:
        lines.append("経験: " + "・".join(event_topics[:5]))
    return chr(10).join(lines)


FACT_RETRACTION_RE = re.compile(r"^(?P<name>[^は？\s、。]{1,15})は(?P<value>[^。？、]{1,30}?)(?P<neg>じゃありません|ではありません|じゃない|ではない|くない|くありません)[。]?$")


FACT_REPLACEMENT_RE = re.compile(r"^(?P<old>[^。？、]{1,30}?)(?:じゃなくて|ではなくて|じゃなく|ではなく)(?P<new>[^。？、]{1,30}?)(?:です|だ)?[。]?$")


def parse_fact_replacement(content):
    # `いや、りんごじゃなくてみかん` — aspect replacement. conservative: only when exactly one
    # knowledge key holds the old aspect; ambiguity stays honest fallback rather than guessing
    # correction prefix required: bare `東京じゃなくて大阪に行った` is a legitimate event statement,
    # not a correction — without the prefix requirement it would be hijacked into fact mutation
    prefix = CORRECTION_PREFIX_RE.match(content.strip())
    if not prefix:
        return None
    rest = prefix.group("rest").strip()
    match = FACT_REPLACEMENT_RE.fullmatch(rest)
    if not match:
        return None
    old_value = match.group("old").strip()
    new_value = match.group("new").strip()
    if not old_value or not new_value or old_value == new_value:
        return None
    holders = [key for key, aspects in knowledge_index.items() if old_value in aspects]
    if len(holders) != 1:
        return None
    return holders[0], old_value, new_value


def parse_bare_favorite_correction(content):
    # bare aspect replacement keyed by discourse (`いや、緑だった` after `好きな色は青`)
    if not DISCOURSE_LAST_FAVORITE_KEY:
        return None
    correction_input = re.sub(r"^(?:(?:あれ|あら|あのー?|えーっと|えっと|えーと|うーん|んー|やっぱり|やっぱ|あ|ああ)[、])+", "", strip_trailing_noise(content.strip()))
    correction_input = re.sub(r"([、。])(?:あれ|あら|あ|ああ|嘘|うそ)[、]", lambda m: m.group(1), correction_input)
    prefix = CORRECTION_PREFIX_RE.match(correction_input)
    if not prefix:
        return None
    bare = re.fullmatch(r"(?P<value>[^をはがにへ？\s、。]{1,10}?)(?:だった|だ|です|だよ|なんだ|なの)[。]?", prefix.group("rest").strip())
    if not bare:
        return None
    value = bare.group("value")
    if value in ("何", "なに", "なん", "誰", "どこ", "いつ", "どれ") or re.search(EVENT_TIME_PATTERN, value):
        return None
    return DISCOURSE_LAST_FAVORITE_KEY, value


def parse_fact_retraction(content):
    # `いや、東京は日本の首都じゃない` retracts one exact aspect. conservative: only fires when
    # the aspect is actually stored, so a wrong/unknown retraction stays an honest fallback
    prefix = CORRECTION_PREFIX_RE.match(content.strip())
    if not prefix:
        return None
    match = FACT_RETRACTION_RE.fullmatch(prefix.group("rest").strip())
    if not match:
        return None
    name = match.group("name")
    value = match.group("value")
    if match.group("neg") in ("くない", "くありません"):
        # i-adjective negative surface is stem+くない; the stored aspect is stem+い
        value = value + "い"
    key = user_fact_key(name[len("好きな"):]) if name.startswith("好きな") else name
    if value in knowledge_index.get(key, []):
        return key, value
    return None


def split_compound_aspect(value):
    # くて/し are unambiguous chain boundaries even when a piece internally has が (`頭がいい`);
    # verb chains use て/で/いて, never くて, so the restoration cannot hit verbs
    if len(value) > 20:
        return [value]
    text = re.sub(r"(?<=[ぁ-ん])くて(?=.)", "い、", value)
    text = re.sub(r"(?<=い)し(?=[^い])", "、", text)
    parts = [part for part in text.split("、") if len(part) >= 2]
    return parts or [value]


ADJUNCT_ADD_CORRECTION_RE = re.compile(
    r"^(?:(?P<companion>[^をはがにへ？\s、。]{1,12}?)と)?(?:(?P<place>[^をはがにへ？\s、。]{1,12}?)で)?(?P<action>[^？。]{1,15}?)(?:よ|ね)?[。]?$"
)

DATE_ONLY_CORRECTION_RE = re.compile(
    r"^(?:(?P<oldtime>" + EVENT_TIME_PATTERN + r")(?:じゃなくて|ではなくて|じゃなく|ではなく)[、]?)?(?P<newtime>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜日?)(?:に変更(?:になった|になったよ|です|だ)|になった(?:よ)?|だ|だった|です|だよ)?[。]?$"
)


def weekend_range_dates(time_word):
    weekend = re.fullmatch(r"(先々週|先週|今週|来週|再来週)末", time_word)
    if not weekend:
        return set()
    sat = week_compound_iso_date(weekend.group(1) + "の土曜日")
    if not sat:
        return set()
    return {sat, (date.fromisoformat(sat) + timedelta(days=1)).isoformat()}


def parse_postponement(content):
    # leading conversational interjections (`あ、でも...`) — noise-strip does not own these,
    # and scoping the strip to postponement keeps reaction `あ、` elsewhere safe
    content = re.sub(r"^(?:(?:あ|うーん|えっと|えーっと|あの|でも|うん)[、。]?\s*)+", "", content.strip())
    # postponement `歯医者は来週の火曜日に延期になった` / bare `明後日に延期になった` —
    # a redate of a FUTURE plan. exactly-one-candidate gate, day-resolvable new times only
    # (`来週に` alone is a range, not a date — rejected rather than guessed)
    # raw text, not normalized: normalize_event_text strips the time-word に the pattern needs
    text = content.strip()
    text = re.sub(r"^(?:じゃあ|それじゃ|なら|だったら|やっぱり|それは?)[、]?", "", text)
    # leading scoped-time prefix (`明日の会議は4時に変わった`): the day is a scope filter,
    # not part of the topic — without the strip the topic group cannot match across の and
    # the dominant explicit form of clock/place changes falls honest with the stale plan
    # echoing. resolved dates narrow the candidate scan when the plan exists on multiple days
    scope_dates = set()
    scope_match = re.match(r"^(?P<stime>" + EVENT_TIME_PATTERN + r")の", text)
    if scope_match:
        scope_time = canonical_time_word(scope_match.group("stime"), future=True)
        scope_singular = time_target_date(scope_time, future=True)
        if scope_singular:
            scope_dates = {scope_singular}
        else:
            scope_dates = weekend_range_dates(scope_time) or set()
        text = text[scope_match.end():]
    postpone = re.fullmatch(r"(?:(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?:は|が|を|(?=やっぱ)))?(?:やっぱり?|結局)?[、]?(?:(?P<newtime>" + EVENT_TIME_PATTERN + r")|(?P<newclock>(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃)?))(?:に)?(?:延期になった|延期になりました|延期にした|延期にしました|延期した|延期します|延期する|変更になった|変更になりました|変更にした|変更にしました|変更した|変更します|変更する|変えた|変えました|変える|変えます|変わった|変わりました|ずらした|ずらしました|した|しました)(?:よ|ね|の)?。?", text)
    if not postpone:
        return None
    p_topic = postpone.group("topic")
    if p_topic in ("それ", "それは"):
        p_topic = None
    p_newclock = postpone.group("newclock")
    if p_newclock:
        # clock-only change (`それ10時に変わった`): the date is untouched — skip date
        # resolution entirely; the candidate scan below is identical to redate's
        p_newtime = None
        p_date = None
    else:
        # trailing に strip: the time pattern captures the particle (`明後日に`), and while
        # weekday forms resolve through it, relative-day words do not — time_target_date
        # (`明後日に`) is None and the whole redate falls honest-None even though the candidate
        # scan is fine. the particle is never part of the canonical surface anyway
        p_newtime = canonical_time_word(re.sub(r"に$", "", postpone.group("newtime")), future=True)
        p_dates = weekend_range_dates(p_newtime)
        if not p_dates:
            singular = time_target_date(p_newtime, future=True)
            p_dates = {singular} if singular else set()
        p_date = sorted(p_dates)[0] if p_dates else None
        if not p_date:
            return None
        # bare-weekday redate past-collapse (`来週火曜の予定` → `やっぱり水曜に変わった`):
        # forward weekday resolution is this-week inclusive, so on wednesday `水曜` resolves
        # to TODAY and the corrected plan silently moves into the past — the echo then
        # reports a nonsense date and both the old and new day listings go empty
        # (write-ack lying + wrong-date corruption). a redate of a future plan is only
        # coherent as a future date, and `今日に変わった` is how users say today — bump
        # bare weekdays weekly until future. explicit dates are deliberate, untouched
        if re.fullmatch(r"[月火水木金土日]曜(?:日)?(?:に)?", postpone.group("newtime")) and p_date <= current_date().isoformat():
            bumped_date = date.fromisoformat(p_date)
            while p_date <= current_date().isoformat():
                bumped_date += timedelta(days=7)
                p_date = bumped_date.isoformat()
            p_newtime = str(bumped_date.month) + "月" + str(bumped_date.day) + "日"
    def postponable(event):
        # past-tense surfaces are occurrences, not plans — `今朝ジョギングした` happening today
        # otherwise passes the date test (today >= today) and pollutes the candidate set,
        # breaking bare-topic supersede ambiguity detection in any real conversation
        if re.search(r"(?:た|ました)(?:の)?$", event):
            return False
        dates = stored_event_dates(event)
        if dates:
            return all(d >= current_date().isoformat() for d in dates)
        prefix = event_time_prefix(event).rstrip("に")
        return bool(prefix) and is_future_write_time(prefix)
    p_candidates = []
    if p_topic:
        p_candidates = [e for e in (experience_index.get(p_topic) or []) if postponable(e)]
    else:
        for candidate_topic, candidate_events in experience_index.items():
            if candidate_topic.startswith("__"):
                continue
            for event in candidate_events:
                if postponable(event):
                    p_candidates.append(event)
    if scope_dates:
        # scoped-time prefix (`明日の会議は…`): the user named the day — candidates on other
        # days are a different occasion. no match on the named day means the input referred
        # to a plan that does not exist — honest empty, never a wrong-day rewrite
        p_candidates = [e for e in p_candidates if scope_dates.intersection(stored_event_dates(e) or set()) or any(event_time_prefix(e).startswith(d[5:].lstrip("0") + "月") for d in scope_dates)]
    # recency disambiguation: a bare correction in conversation almost always targets the
    # plan the user just wrote. when several future plans compete and the write-adjacent
    # event is among the candidates, it wins — the alternative is an ambiguity denial for
    # an anaphora the user can see plain as day (the same bridge #892 built for cancel/eval)
    if not p_topic and len({future_surface_key(e) or ("unique", e) for e in p_candidates}) > 1 and DISCOURSE_WRITE_ADJACENT_EVENT in p_candidates:
        p_candidates = [DISCOURSE_WRITE_ADJACENT_EVENT]
    p_groups = {}
    for event in p_candidates:
        p_groups.setdefault(future_surface_key(event) or ("unique", event), []).append(event)
    if len(p_groups) != 1 or not p_groups:
        return None
    p_events = next(iter(p_groups.values()))
    p_event_dates = stored_event_dates(p_events[0])
    if len(p_events) != 1 or (p_event_dates and len(p_event_dates) != 1):
        return None
    if p_newclock:
        return "clockchange", topic_for_event(p_events[0]) or p_topic or "", p_events[0], p_newclock, None
    if event_time_prefix(p_events[0]).rstrip("に") == p_newtime.rstrip("に"):
        return None
    return "redate", topic_for_event(p_events[0]) or p_topic or "", p_events[0], p_newtime, p_date


def parse_event_correction(content):
    # 1-char companions are the most frequent family members (母/父/妻/夫) — the 2-char minimum
    # silently dropped exactly the answers users give most. adjacency-gated so collision cost is low
    bare_adjunct = re.fullmatch(r"(?:(?P<companion>[^をはがにへ、。?？]{1,10}?)と|(?P<place>[^をはがにへ、。?？]{2,10}?)で)[。]?$", strip_trailing_noise(content.strip()))
    if bare_adjunct and bare_adjunct.group(0).rstrip("。") in ("まじで", "マジで", "なんで", "そうで", "いやで", "ほんとで", "ほんまにで"):
        bare_adjunct = None
    if bare_adjunct and DISCOURSE_WRITE_ADJACENT_EVENT:
        old_event = DISCOURSE_WRITE_ADJACENT_EVENT
        topic = topic_for_event(old_event)
        dates = sorted(event_date_counts(old_event))
        target_date = dates[-1] if dates else None
        if topic and old_event and "を" in old_event:
            rest_surface = old_event[len(event_time_prefix(old_event)):]
            action_part = rest_surface.rsplit("を", 1)[-1]
            no_existing_adjunct = not re.search(r"[とでにへ]", action_part)
            if no_existing_adjunct:
                insertion = (bare_adjunct.group("companion") + "と" if bare_adjunct.group("companion") else "") + (bare_adjunct.group("place") + "で" if bare_adjunct.group("place") else "")
                if insertion:
                    return "adjunct_add", topic, old_event, insertion, target_date
    # `いや、嘘、おとといだった`/`あ、違う、やっぱり昨日だった` — 嘘/あ/ああ are filler inside
    # the correction prefix; comma-required so content-initial uses stay untouched
    correction_input = re.sub(r"^(?:(?:あれ|あら|あのー?|えーっと|えっと|えーと|うーん|んー|やっぱり|やっぱ|あ|ああ)[、])+", "", strip_trailing_noise(content.strip()))
    correction_input = re.sub(r"([、。])(?:あれ|あら|あ|ああ|嘘|うそ)[、]", lambda m: m.group(1), correction_input)
    prefix = CORRECTION_PREFIX_RE.match(correction_input)
    if not prefix:
        if re.fullmatch(r"(?:嘘|うそ)(?:だ|です)?。?", correction_input):
            uso_delete = bare_uso_delete_target()
            if uso_delete:
                return uso_delete
        # prefix-less delete shapes (`最後のは嘘`/`昨日のは嘘`): the same delete semantics as
        # their prefixed forms — without this they returned None here and fell through to the
        # fact-write path, storing `最後の=嘘` garbage while the retracted memory survived
        if BARE_DELETE_RE.fullmatch(correction_input):
            topic, old_event, target_date = bare_correction_target()
            if old_event:
                return "delete", topic, old_event, target_date
            return None
        date_topic_delete_direct = DATE_TOPIC_DELETE_RE.fullmatch(correction_input)
        if date_topic_delete_direct:
            old_event, target_date = dated_correction_candidate(date_topic_delete_direct.group("topic"), date_topic_delete_direct.group("time"))
            if old_event:
                return "delete", date_topic_delete_direct.group("topic"), old_event, target_date
            return None
        date_delete_direct = DATE_DELETE_RE.fullmatch(correction_input)
        if date_delete_direct:
            topic, _reference_event, _reference_date = bare_correction_target()
            old_event, target_date = dated_correction_candidate(topic, date_delete_direct.group("time"))
            if old_event:
                return "delete", topic, old_event, target_date
            return None
        return None
    raw_rest = normalize_te_negative(prefix.group("rest").strip())
    # `そうじゃなくてX` — the そう points at the prior statement; it is not the negative object.
    # stripping exposes the bare correction (`パスタだった`) — otherwise the replacement shape
    # consumes `そう` as an object and acks without effect
    raw_rest = re.sub(r"^そう(?:なん|ん)?じゃなくて[、]?", "", raw_rest)
    # freq correction (`いや、毎朝走った` after `毎日走った`): the frequency word sits in the
    # time-like leading slot of a habitual surface, so a correction carrying a different
    # freq with an identical body is a freq substitution — without this the input fell
    # through to an independent write and the retracted freq claim survived beside it
    # (correction-ack without effect). adjacency-gated like the other bare corrections
    freq_correction = re.fullmatch(r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<body>[^、。]{2,30}?)(?:の)?。?", raw_rest)
    if freq_correction and DISCOURSE_WRITE_ADJACENT_EVENT:
        freq_adjacent = DISCOURSE_WRITE_ADJACENT_EVENT
        freq_prefix = re.match(r"^(?P<freq>毎日|毎朝|毎晩|毎週|毎月)", freq_adjacent)
        if freq_prefix and freq_prefix.group("freq") != freq_correction.group("freq"):
            freq_target_body = freq_adjacent[len(freq_prefix.group("freq")):]
            if freq_target_body == freq_correction.group("body"):
                freq_topic = topic_for_event(freq_adjacent)
                if freq_topic:
                    return "event_rewrite", freq_topic, freq_adjacent, freq_correction.group("freq") + freq_target_body, None
    # subject/clock contrastive correction (`母じゃなくて父だった`/`7時じゃなくて8時だった`):
    # the object machinery below owns object-position replacements — this fires only for
    # subject-position (negated+が in the event) or clock-shaped tokens, everything else
    # falls through unchanged. exactly-one candidate across the whole index, write-adjacent
    # event preferred (the correction almost always targets the just-written memory).
    # date-shaped negated tokens (`15日`) are excluded: surface replacement would carry
    # stale date metadata — that redate is the documented gap
    subject_clock_correction = re.fullmatch(r"(?P<negated>[^をはがにへ？\s、。]{1,15}?)(?:じゃなくて|ではなくて)(?P<repl>[^をはがにへ？\s、。]{1,15}?)(?:だった|だ|です)(?:よ|ね)?。?", raw_rest)
    if subject_clock_correction:
        sc_negated = subject_clock_correction.group("negated")
        sc_repl = subject_clock_correction.group("repl")
        sc_is_clock = bool(re.fullmatch(r"(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半)?", sc_negated))
        sc_is_date = bool(re.search(r"(?:日|曜日?)$", sc_negated))
        if sc_negated != sc_repl and not sc_is_date:
            sc_candidates = []
            def sc_matches(event):
                if sc_is_clock:
                    return sc_negated in event
                return sc_negated + "が" in event
            if DISCOURSE_WRITE_ADJACENT_EVENT and sc_matches(DISCOURSE_WRITE_ADJACENT_EVENT):
                sc_candidates = [DISCOURSE_WRITE_ADJACENT_EVENT]
            else:
                for sc_topic_key, sc_events in experience_index.items():
                    if sc_topic_key.startswith("__"):
                        continue
                    for sc_event in sc_events:
                        if sc_matches(sc_event) and sc_event not in sc_candidates:
                            sc_candidates.append(sc_event)
            if len(sc_candidates) == 1:
                sc_old = sc_candidates[0]
                sc_new = sc_old.replace(sc_negated, sc_repl, 1)
                if sc_new != sc_old:
                    sc_dates = sorted(event_date_counts(sc_old))
                    return "token_rewrite", topic_for_event(sc_old) or "", sc_old, sc_new, sc_dates[-1] if sc_dates else None, sc_repl if not sc_is_clock else None
    # verb-suffixed companion contrastive (`母じゃなくて父と見た`): the negated noun is the
    # discarded companion, the と+verb tail disambiguates the slot. without this the shape
    # fell into the write path as a phantom fragment event (`父と見た` under the stem key `見`)
    # while the stale companion memory survived — silent double corruption. conservative:
    # exactly one candidate carrying negated+と, write-adjacent preferred
    companion_contrastive = re.fullmatch(r"(?P<negated>[^をはがにへと？\s、。]{1,15}?)(?:じゃなくて|ではなくて)(?P<repl>[^をはがにへと？\s、。]{1,15}?)と(?P<verb>[^をはがにへと？\s、。]{1,10}?)(?:。|$)", raw_rest)
    if companion_contrastive:
        cc_negated = companion_contrastive.group("negated")
        cc_repl = companion_contrastive.group("repl")
        cc_verb = companion_contrastive.group("verb")
        cc_stem = re.sub(r"(?:ました|ます|た|て|ない|なかった|る)$", "", cc_verb)
        if cc_negated != cc_repl and cc_stem:
            cc_candidates = []
            def cc_matches(event):
                return cc_negated + "と" in event and cc_stem in event
            if DISCOURSE_WRITE_ADJACENT_EVENT and cc_matches(DISCOURSE_WRITE_ADJACENT_EVENT):
                cc_candidates = [DISCOURSE_WRITE_ADJACENT_EVENT]
            else:
                for cc_topic_key, cc_events in experience_index.items():
                    if cc_topic_key.startswith("__"):
                        continue
                    for cc_event in cc_events:
                        if isinstance(cc_event, str) and cc_matches(cc_event) and cc_event not in cc_candidates:
                            cc_candidates.append(cc_event)
            if len(cc_candidates) == 1:
                cc_old = cc_candidates[0]
                cc_new = cc_old.replace(cc_negated + "と", cc_repl + "と", 1)
                if cc_new != cc_old:
                    cc_dates = sorted(event_date_counts(cc_old))
                    return "token_rewrite", topic_for_event(cc_old) or "", cc_old, cc_new, cc_dates[-1] if cc_dates else None, cc_repl
    # contrastive correction clause (`焼き肉じゃなくてしゃぶしゃぶだった`): the negated object
    # is the user's discarded claim — same strip as the inline-write path (#622), exposing
    # the replacement `しゃぶしゃぶだった` for the bare-object machinery. without it the whole
    # clause is one over-long noun, nothing matches, and the stale object keeps being reported
    # capture the negated object before stripping: it is a truthful verification key — an
    # object-replace correction without write adjacency (single-message clients) is only safe
    # when the resolution target's object actually IS the negated noun
    negated_object = None
    contrastive_strip = re.match(r"^(?P<negated>[^をはがにへ？\s、。]{1,15}?)(?:じゃなくて|じゃない|ではなくて|ではなく)[、]?", raw_rest)
    if contrastive_strip:
        negated_object = contrastive_strip.group("negated")
        raw_rest = raw_rest[contrastive_strip.end():]
    rest = normalize_event_text(raw_rest)
    movement_count_matches = (
        (EVENT_MOVEMENT_COUNT_CORRECTION_RE.fullmatch(rest), False),
        (EVENT_MOVEMENT_LATE_COUNT_CORRECTION_RE.fullmatch(rest), False),
        (EVENT_MOVEMENT_COUNT_REDUCTION_RE.fullmatch(rest), True),
        (EVENT_MOVEMENT_LATE_COUNT_REDUCTION_RE.fullmatch(rest), True),
    )
    for movement_count_match, movement_count_reduction in movement_count_matches:
        if movement_count_match:
            return movement_count_parse_result(movement_count_match, movement_count_reduction)
    objectless_count_matches = (
        (EVENT_INTRANSITIVE_COUNT_CORRECTION_RE.fullmatch(rest), False, True),
        (EVENT_INTRANSITIVE_COUNT_REDUCTION_RE.fullmatch(rest), True, True),
        (EVENT_SURU_COUNT_CORRECTION_RE.fullmatch(rest), False, False),
        (EVENT_SURU_COUNT_REDUCTION_RE.fullmatch(rest), True, False),
    )
    for objectless_count_match, objectless_count_reduction, objectless_intransitive in objectless_count_matches:
        if objectless_count_match:
            return objectless_count_parse_result(objectless_count_match, objectless_count_reduction, objectless_intransitive)
    count_correction = EVENT_COUNT_CORRECTION_RE.fullmatch(rest)
    if count_correction:
        if not wellformed_count_text(count_correction.group("count")):
            return None
        old_event = correction_candidates(
            count_correction.group("topic"), count_correction.group("time") or "", correction_input_action(count_correction), event_adjunct_from_match(count_correction), group_semantic=True
        )
        if not old_event and not event_adjunct_from_match(count_correction):
            # chain count correction scan (`いや、5回映画を見た` when the count lives inside a
            # chain clause `昨日映画を3回見て本を読んだ`): plain correction_candidates never
            # matches a chain surface, so the input fell through to an independent write and
            # the count query echoed both surfaces contradictorily (scan 30-A). the chain
            # write already records EVENT_COUNT_KEY metadata keyed by the whole surface and
            # count queries re-render it — routing is the only gap. exactly one chain surface
            # carrying the object's count clause with a matching action stem is unambiguous.
            chain_count_topic = count_correction.group("topic")
            chain_count_input = correction_input_action(count_correction) or ""
            chain_count_stem = re.sub(r"(?:ました|た|だ)$", "", chain_count_input)
            chain_count_time = count_correction.group("time") or ""
            chain_count_hits = []
            seen_chain_count = set()
            if chain_count_stem:
                for chain_count_bucket_topic, chain_count_bucket in experience_index.items():
                    if chain_count_bucket_topic.startswith("__") or not isinstance(chain_count_bucket, list):
                        continue
                    for chain_count_candidate in chain_count_bucket:
                        if chain_count_candidate in seen_chain_count or event_is_negative(chain_count_candidate) or event_is_future(chain_count_candidate):
                            continue
                        seen_chain_count.add(chain_count_candidate)
                        chain_count_cand_rest = chain_count_candidate[len(event_time_prefix(chain_count_candidate)):]
                        if chain_count_cand_rest.count("を") < 2:
                            continue
                        if chain_count_time and event_time_prefix(chain_count_candidate) != canonical_time_word(chain_count_time):
                            continue
                        if re.search(re.escape(chain_count_topic) + r"を[0-9０-９一二三四五六七八九十]+回" + re.escape(chain_count_stem), chain_count_cand_rest):
                            chain_count_hits.append(chain_count_candidate)
            if len(chain_count_hits) == 1:
                old_event = chain_count_hits[0]
        if not old_event:
            return None
        target_date = time_target_date(count_correction.group("time") or "") if count_correction.group("time") else None
        return "count", count_correction.group("topic"), old_event, parse_count_text(count_correction.group("count")), target_date
    count_reduction = EVENT_COUNT_REDUCTION_RE.fullmatch(rest)
    if count_reduction:
        if not wellformed_count_text(count_reduction.group("count")):
            return None
        old_event = correction_candidates(
            count_reduction.group("topic"), count_reduction.group("time") or "", correction_input_action(count_reduction), event_adjunct_from_match(count_reduction), group_semantic=True
        )
        if not old_event:
            return None
        target_date = time_target_date(count_reduction.group("time") or "") if count_reduction.group("time") else None
        base_count = semantic_past_event_group_count(count_reduction.group("topic"), old_event, target_date)
        reduced_count = max(base_count - parse_count_text(count_reduction.group("count")), 0)
        return "count", count_reduction.group("topic"), old_event, reduced_count, target_date
    full_count_write = parse_event_write(raw_rest)
    if full_count_write and not event_is_negative(full_count_write[1]) and not event_is_future(full_count_write[1]) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
        fc_topic, fc_event = full_count_write
        input_count_parts = occurrence_count_event_parts(fc_topic, fc_event)
        topic, old_event, target_date = bare_correction_target()
        target_count_parts = occurrence_count_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
        if input_count_parts and input_count_parts[2] and old_event:
            # chain count correction (`いや、映画を5回見た` when the target is a chain surface
            # `昨日映画を3回見て本を読んだ`): occurrence_count_event_parts misparses the chain
            # into a garbage fused action (`見て本を読んだ` — the same leniency class as #1129),
            # so the plain comparison never matches and the input fell through to an
            # independent write — the count query then echoed both surfaces contradictorily
            # (scan 30-A). the chain write already records EVENT_COUNT_KEY metadata keyed by
            # the whole surface and count queries re-render it — routing is the only gap. an
            # embedded count clause matching the input object+action stem is the target.
            input_kind, input_count, _input_had_c, input_adjunct, input_action, _input_p = input_count_parts
            chain_cand_rest = old_event[len(event_time_prefix(old_event)):]
            chain_input_stem = re.sub(r"(?:ました|た|だ)$", "", input_action)
            input_time = event_time_prefix(fc_event)
            chain_same_time = not input_time or input_time == event_time_prefix(old_event)
            if (input_kind == "object" and not input_adjunct and chain_same_time and chain_input_stem
                    and chain_cand_rest.count("を") >= 2
                    and re.search(re.escape(fc_topic) + r"を[0-9０-９一二三四五六七八九十]+回" + re.escape(chain_input_stem), chain_cand_rest)):
                return "count", fc_topic, old_event, input_count, target_date
        if input_count_parts and input_count_parts[2] and target_count_parts:
            input_kind, input_count, _input_had_count, input_adjunct, input_action, _input_particle = input_count_parts
            target_kind, _target_count, _target_had_count, target_adjunct, target_action, target_particle = target_count_parts
            input_time = event_time_prefix(fc_event)
            same_time = not input_time or input_time == event_time_prefix(old_event)
            same_action = past_action_surface_match(input_action, target_action)
            if input_kind == "object":
                topic_ok = fc_topic == topic
            elif input_kind == "movement":
                # a movement input names its destination explicitly — without this check
                # `いや、5回観察小屋に行った` retuned the count of the 計測館 memory
                topic_ok = fc_topic == topic
            elif target_kind in ("intransitive", "suru") and input_kind == target_kind:
                topic_ok = fc_topic == topic
            else:
                topic_ok = True
            if target_kind == "movement":
                destination_adjunct = topic + target_particle
                adjunct_ok = not input_adjunct or input_adjunct in (target_adjunct, destination_adjunct)
            else:
                adjunct_ok = not input_adjunct or input_adjunct == target_adjunct
            if topic_ok and same_time and same_action and adjunct_ok:
                return "count", topic, old_event, input_count, target_date
        if input_count_parts and input_count_parts[2] and target_count_parts and old_event:
            # count+adjunct/time simultaneous correction (`いや、5回母と走った` /
            # `いや、おととい5回走った` after `昨日3回走った`): the plain count arm requires
            # adjunct+time equality, so a correction carrying a NEW adjunct or a different
            # time fell through to an independent write and the retracted memory survived
            # with its stale count — the count query then echoed both contradictorily.
            # the correction input is a complete replacement statement: retract the target
            # and write the input through the normal write machinery (canonical adjunct/
            # quantity position and count metadata come free). timeless inputs inherit the
            # target's time prefix, same as the other correction paths.
            input_kind, _input_count2, _input_had2, input_adjunct2, input_action2, _input_p2 = input_count_parts
            target_kind2, _target_count2, _target_had2, target_adjunct2, target_action2, _target_p2 = target_count_parts
            input_time2 = event_time_prefix(fc_event)
            target_time2 = event_time_prefix(old_event)
            same_action2 = past_action_surface_match(input_action2, target_action2)
            if input_kind in ("object", "movement"):
                topic_ok2 = fc_topic == topic
            elif target_kind2 in ("intransitive", "suru") and input_kind == target_kind2:
                topic_ok2 = fc_topic == topic
            else:
                topic_ok2 = False
            adjunct_differs2 = bool(input_adjunct2) and input_adjunct2 != target_adjunct2
            time_differs2 = bool(input_time2) and input_time2 != target_time2
            chain_free2 = old_event[len(target_time2):].count("を") < 2
            # count inputs only: occurrence_count_event_parts flags ANY quantity as present,
            # and without this gate a duration+adjunct input slipping past the quantity
            # machinery would retract its target through the wrong frame
            count_input2 = bool(re.search(r"[0-9０-９一二三四五六七八九十]+回", fc_event))
            if topic_ok2 and same_action2 and chain_free2 and count_input2 and (adjunct_differs2 or time_differs2):
                new_event2 = fc_event if input_time2 else target_time2 + fc_event
                return "replace", topic, old_event, fc_topic, new_event2, target_date
        if input_count_parts and not input_count_parts[2] and old_event:
            # chain count removal (`いや、映画を見た` when the target is a counted chain
            # `昨日映画を3回見て本を読んだ`): the plain removal arm compares against the
            # misparsed fused action (`見て本を読んだ`) and never matches, so the bare
            # restatement fell through to a timeless duplicate write beside the counted
            # chain. same justified broadening as the plain arm — the restatement retracts
            # the clause's occurrence count to a single bare occurrence
            input_kind_r, _input_count_r, _input_had_r, input_adjunct_r, input_action_r, _input_p_r = input_count_parts
            chain_rest_r = old_event[len(event_time_prefix(old_event)):]
            chain_stem_r = re.sub(r"(?:ました|た|だ)$", "", input_action_r)
            input_time_r = event_time_prefix(fc_event)
            chain_same_time_r = not input_time_r or input_time_r == event_time_prefix(old_event)
            if (input_kind_r == "object" and not input_adjunct_r and chain_same_time_r and chain_stem_r
                    and chain_rest_r.count("を") >= 2
                    and re.search(re.escape(fc_topic) + r"を[0-9０-９一二三四五六七八九十]+回" + re.escape(chain_stem_r), chain_rest_r)):
                return "count", fc_topic, old_event, 1, target_date
        if input_count_parts and not input_count_parts[2] and target_count_parts and target_count_parts[2]:
            # count removal correction (`いや、走った` after `昨日3回走った`): the bare
            # restatement under a correction prefix retracts the occurrence count — the
            # target broadens to a single bare occurrence, same justified broadening as
            # duration quantity removal. without this branch the input fell through and
            # wrote a timeless junk duplicate (`走った`) beside the counted memory
            input_kind, _input_count, _input_had, input_adjunct, input_action, _input_particle = input_count_parts
            target_kind, _target_count, _target_had, target_adjunct, target_action, target_particle = target_count_parts
            input_time = event_time_prefix(fc_event)
            same_time = not input_time or input_time == event_time_prefix(old_event)
            same_action = past_action_surface_match(input_action, target_action)
            if input_kind in ("object", "movement"):
                topic_ok = fc_topic == topic
            elif target_kind in ("intransitive", "suru") and input_kind == target_kind:
                topic_ok = fc_topic == topic
            else:
                topic_ok = True
            if target_kind == "movement":
                destination_adjunct = topic + target_particle
                adjunct_ok = not input_adjunct or input_adjunct in (target_adjunct, destination_adjunct)
            else:
                adjunct_ok = not input_adjunct or input_adjunct == target_adjunct
            if topic_ok and same_time and same_action and adjunct_ok:
                return "count", topic, old_event, 1, target_date
    # object-quantity count correction (`いや、2本だった`/`いや、2本買った` after
    # `牛乳を買った`): counters are never objects (the quantity_object guard below), but
    # rejecting them outright left the shopping-log lifecycle dead — the write side already
    # stores counted canonicals (`牛乳を2本買った`), so the correction converges onto the
    # identical surface: insert the count after を, or replace the infix count already
    # there. verb-form corrections are accepted only when the verb is the event's own
    # action suffix — a mismatched verb is a different event, honest-None
    def object_count_rewrite(event, count_token):
        oc_prefix = event_time_prefix(event)
        oc_rest = event[len(oc_prefix):]
        if "を" not in oc_rest:
            return None
        oc_object, oc_action = oc_rest.rsplit("を", 1)
        oc_count_re = r"^[0-9０-９一二三四五六七八九十百千万]+(?:グラム|ミリリットル|リットル|パック|種類|個|本|冊|枚|丁|袋|曲|つ|杯|キロ|kg|ml|g|L)"
        oc_existing = re.match(oc_count_re, oc_action)
        if oc_existing:
            oc_action = count_token + oc_action[len(oc_existing.group(0)):]
        else:
            oc_action = count_token + oc_action
        return oc_prefix + oc_object + "を" + oc_action
    oc_units = r"(?:グラム|ミリリットル|リットル|パック|種類|個|本|冊|枚|丁|袋|曲|つ|杯|キロ|kg|ml|g|L)"
    if DISCOURSE_WRITE_ADJACENT_EVENT:
        copula_count = re.fullmatch(r"(?P<count>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+))(?P<unit>" + oc_units + r")(?:だけ|のみ)?(?:だった|だ|です)。?", raw_rest)
        if copula_count:
            if not wellformed_count_text(copula_count.group("count")):
                return None
            cc_event = DISCOURSE_WRITE_ADJACENT_EVENT
            if "を" in cc_event and not event_is_negative(cc_event):
                cc_token = copula_count.group("count") + copula_count.group("unit")
                cc_new = object_count_rewrite(cc_event, cc_token)
                if cc_new and cc_new != cc_event:
                    cc_dates = sorted(event_date_counts(cc_event))
                    return "event_rewrite", topic_for_event(cc_event) or "", cc_event, cc_new, cc_dates[-1] if cc_dates else None
        verb_count = re.fullmatch(r"(?P<count>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+))(?P<unit>" + oc_units + r")(?:だけ|のみ)?(?P<verb>[^をはがにへ、。]{1,8}(?:た|ました))。?", raw_rest)
        if verb_count:
            if not wellformed_count_text(verb_count.group("count")):
                return None
            vc_event = DISCOURSE_WRITE_ADJACENT_EVENT
            vc_verb = verb_count.group("verb")
            if "を" in vc_event and vc_event.endswith(vc_verb) and not event_is_negative(vc_event):
                vc_token = verb_count.group("count") + verb_count.group("unit")
                vc_new = object_count_rewrite(vc_event, vc_token)
                if vc_new and vc_new != vc_event:
                    vc_dates = sorted(event_date_counts(vc_event))
                    return "event_rewrite", topic_for_event(vc_event) or "", vc_event, vc_new, vc_dates[-1] if vc_dates else None
    # bare measure correction (`いや、58kgだった`): quantity-only correction targeting a
    # measurement event. verification: the resolution target must BE a measurement event
    # whose unit matches — replacing digits in a non-measurement memory corrupts dates/counts
    bare_measure = re.fullmatch(r"(?P<value>\d+(?:\.\d+)?)(?P<unit>kg|cm|度|点|mmHg|キロ|センチ)(?:だった|だ|です)(?:の)?。?", rest)
    if bare_measure:
        _mt, _me, _md = bare_correction_target()
        if _me and not event_is_negative(_me):
            measure_in_event = re.search(r"(?P<noun>体重|血圧|体温|身長|スコア|点数|血糖値|心拍数)(?P<value>\d+(?:\.\d+)?)(?P<unit>kg|cm|度|点|mmHg|キロ|センチ)?", _me)
            if measure_in_event and (measure_in_event.group("unit") or "") == bare_measure.group("unit"):
                dates = sorted(event_date_counts(_me))
                target_date = dates[-1] if dates else None
                new_event = _me[:measure_in_event.start("value")] + bare_measure.group("value") + _me[measure_in_event.end("value"):]
                return "event_rewrite", topic_for_event(_me), _me, new_event, target_date
    bare_duration = BARE_DURATION_CORRECTION_RE.fullmatch(raw_rest)
    if bare_duration:
        # like bare counts, a duration-only correction needs one unambiguous live target
        if not DISCOURSE_LAST_EVENT or not topic_for_event(DISCOURSE_LAST_EVENT) or len(DISCOURSE_LAST_EVENTS) != 1 or DISCOURSE_LAST_EVENTS[0] != DISCOURSE_LAST_EVENT:
            return None
        topic, old_event, target_date = bare_correction_target()
        if not old_event or len(event_date_counts(old_event)) > 1:
            return None
        duration = bare_duration.group("duration")
        if malformed_quantity_numeral(duration):
            return None
        if event_is_negative(old_event):
            negative_parts = negative_length_quantity_event_parts(topic, old_event) or negative_duration_quantity_event_parts(topic, old_event) or negative_duration_quantity_object_event_parts(topic, old_event) or negative_duration_quantity_suru_event_parts(topic, old_event)
            if not negative_parts or not same_quantity_unit_class(duration, negative_parts[1]):
                return None
            new_event = duration_replaced_event_text(topic, old_event, duration)
            if not new_event or new_event == old_event:
                return None
            return "event_rewrite", topic, old_event, new_event, target_date
        if not duration_replaced_event_text(topic, old_event, duration):
            return None
        return "duration", topic, old_event, duration, target_date
    objectless_count_time = event_time_prefix(rest)
    objectless_count_quantity, objectless_count_adjunct, objectless_count_action = split_event_action_quantity(rest[len(objectless_count_time):])
    if objectless_count_quantity and not malformed_quantity_numeral(objectless_count_quantity) and count_quantity_value(objectless_count_quantity) is not None and objectless_count_action in ("した", "しました", "やった", "やりました"):
        # time/adjunct-bearing objectless count correction (`いや、昨日5回した` /
        # `いや、母と5回やった`): the light verb itself still carries no topic, so the
        # extra evidence may only confirm the one live target, never select a new event
        if not DISCOURSE_LAST_EVENT or not topic_for_event(DISCOURSE_LAST_EVENT) or len(DISCOURSE_LAST_EVENTS) != 1 or DISCOURSE_LAST_EVENTS[0] != DISCOURSE_LAST_EVENT:
            return None
        topic, old_event, target_date = bare_correction_target()
        if not old_event or event_is_negative(old_event) or event_is_future(old_event) or len(event_date_counts(old_event)) > 1:
            return None
        if objectless_count_time and objectless_count_time != event_time_prefix(old_event):
            return None
        if objectless_count_adjunct:
            target_count_parts = occurrence_count_event_parts(topic, old_event)
            if not target_count_parts or objectless_count_adjunct != target_count_parts[3]:
                return None
        return "count", topic, old_event, count_quantity_value(objectless_count_quantity), target_date
    bare_count = BARE_COUNT_CORRECTION_RE.fullmatch(raw_rest)
    if bare_count:
        if not wellformed_count_text(bare_count.group("count")):
            return None
        # a bare count has no topic/action evidence, so unlike `そのうち...` it needs the
        # live discourse target rather than the latest-index fallback
        if not DISCOURSE_LAST_EVENT or not topic_for_event(DISCOURSE_LAST_EVENT) or len(DISCOURSE_LAST_EVENTS) != 1 or DISCOURSE_LAST_EVENTS[0] != DISCOURSE_LAST_EVENT:
            return None
        topic, old_event, target_date = bare_correction_target()
        if not old_event or event_is_negative(old_event) or event_is_future(old_event):
            return None
        return "count", topic, old_event, parse_count_text(bare_count.group("count")), target_date
    bare_reduction = BARE_COUNT_REDUCTION_RE.fullmatch(rest)
    if bare_reduction:
        if not wellformed_count_text(bare_reduction.group("count")):
            return None
        topic, old_event, target_date = bare_correction_target()
        if not old_event:
            return None
        base_count = event_count_on_date(old_event, target_date) if target_date else event_count(old_event)
        reduced_count = max(base_count - parse_count_text(bare_reduction.group("count")), 0)
        return "count", topic, old_event, reduced_count, target_date
    # topic-inclusive adjunct correction `いや、映画は母と見た` — same logic as the bare
    # form but the topic identifies the event instead of the discourse target
    topic_adjunct = re.fullmatch(r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)は(?:(?P<companion>[^をはがにへ、。]{1,10})と)?(?:(?P<place>[^をはがにへ、。]{1,10})で)?(?P<action>[^を、。]{1,12}(?:た|ました|んだ))[。]?$", raw_rest)
    if topic_adjunct and (topic_adjunct.group("companion") or topic_adjunct.group("place")):
        topic = topic_adjunct.group("topic")
        candidates = experience_index.get(topic) or []
        if len(candidates) == 1 and "を" in candidates[0]:
            old_event = candidates[0]
            dates = sorted(event_date_counts(old_event))
            target_date = dates[-1] if dates else None
            rest_surface = old_event[len(event_time_prefix(old_event)):]
            action_part = rest_surface.rsplit("を", 1)[-1]
            input_stem = re.sub(r"(?:ました|んだ|た)$", "", topic_adjunct.group("action"))
            stem = re.sub(r"(?:ました|んだ|た)$", "", action_part)
            no_existing_adjunct = not re.search(r"[とでにへ]", action_part)
            if input_stem and stem.startswith(input_stem) and no_existing_adjunct:
                insertion = (topic_adjunct.group("companion") + "と" if topic_adjunct.group("companion") else "") + (topic_adjunct.group("place") + "で" if topic_adjunct.group("place") else "")
                if insertion:
                    return "adjunct_add", topic, old_event, insertion, target_date
    adjunct_add = ADJUNCT_ADD_CORRECTION_RE.fullmatch(raw_rest)
    if adjunct_add and (adjunct_add.group("companion") or adjunct_add.group("place")):
        # adjunct-adding correction (`いや、母と見た`): the action must stem-match the target
        # event, and the event must not already carry adjuncts — merging into an existing
        # adjunct chain without morphology risks scrambling the surface
        if DISCOURSE_LAST_EVENT and topic_for_event(DISCOURSE_LAST_EVENT) and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
            topic, old_event, target_date = bare_correction_target()
            if old_event and "を" in old_event:
                rest_surface = old_event[len(event_time_prefix(old_event)):]
                action_part = rest_surface.rsplit("を", 1)[-1]
                input_stem = re.sub(r"(?:ました|んだ|た)$", "", adjunct_add.group("action"))
                stem = re.sub(r"(?:ました|んだ|た)$", "", action_part)
                # adjuncts always carry a particle (と/で/に/へ), so a particle-free action part
                # means the event has no adjuncts and the insertion point is unambiguous
                no_existing_adjunct = not re.search(r"[とでにへ]", action_part)
                if input_stem and stem.startswith(input_stem) and no_existing_adjunct:
                    insertion = (adjunct_add.group("companion") + "と" if adjunct_add.group("companion") else "") + (adjunct_add.group("place") + "で" if adjunct_add.group("place") else "")
                    if insertion:
                        return "adjunct_add", topic, old_event, insertion, target_date
    # topic-inclusive date correction `いや、映画は一昨日だった` — the topic identifies the
    # event, so no discourse target is needed. same day-resolvable/single-date restrictions
    topic_date = re.fullmatch(r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)は(?P<newtime>" + EVENT_TIME_PATTERN + r")(?:だった|だ|です|だよ)[。]?$", raw_rest)
    if topic_date:
        topic = topic_date.group("topic")
        candidates = experience_index.get(topic) or []
        if len(candidates) == 1:
            old_event = candidates[0]
            new_time = canonical_time_word(topic_date.group("newtime"), future=event_is_future(old_event))
            current_prefix = event_time_prefix(old_event).rstrip("に")
            if new_time.rstrip("に") != current_prefix and time_target_date(new_time) and len(stored_event_dates(old_event)) == 1:
                dates = sorted(event_date_counts(old_event))
                if dates:
                    return "redate", topic, old_event, new_time, dates[-1]
    # object-quantity correction (`いや、卵は2パックだった`): the topic plus the counter
    # identifies the event — distinct from repetition-count correction (`のは2回`) which
    # re-quantifies occurrences. conservative exactly-one gate: fires only when precisely
    # one indexed event carries that counter, so counter-less or ambiguous memory falls
    # through honestly. counter ordering longest-first so グラム/リットル/ml win suffixes
    topic_quantity = re.fullmatch(r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)は(?P<count>[0-9]+|[一二三四五六七八九十])(?P<counter>グラム|ミリリットル|リットル|パック|種類|人前|個|本|冊|枚|丁|袋|曲|つ|杯|キロ|kg|ml|g|L)(?:だけ|のみ)?(?:だった|だ|です)(?:。|$)", raw_rest)
    if topic_quantity:
        q_topic = topic_quantity.group("topic")
        q_counter = topic_quantity.group("counter")
        q_candidates = [
            candidate for candidate in (experience_index.get(q_topic) or [])
            if re.search(r"(?:[0-9]+|[一二三四五六七八九十])" + re.escape(q_counter), candidate)
        ]
        if len(q_candidates) == 1:
            q_event = q_candidates[0]
            new_event = re.sub(
                r"(?:[0-9]+|[一二三四五六七八九十])" + re.escape(q_counter),
                topic_quantity.group("count") + q_counter,
                q_event,
                count=1,
            )
            if new_event != q_event:
                q_dates = sorted(event_date_counts(q_event))
                return "event_rewrite", q_topic, q_event, new_event, q_dates[-1] if q_dates else None
    # bare quantity correction (`いや、3パックだった` right after `卵1パック買った`): the
    # counter in the write-adjacent event is the verification — exactly one occurrence of
    # that counter must exist before any rewrite. without this the shape fell through to
    # object-replace and rewrote the event object into the quantity phrase itself
    # (`3パックを1パック買った` — a corruption), which is strictly worse than falling back
    bare_quantity = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])(?P<counter>グラム|ミリリットル|リットル|パック|種類|人前|個|本|冊|枚|丁|袋|曲|つ|杯|キロ|kg|ml|g|L)(?:だけ|のみ)?(?:だった|だ|です)(?:。|$)", raw_rest)
    if bare_quantity and DISCOURSE_WRITE_ADJACENT_EVENT:
        bq_event = DISCOURSE_WRITE_ADJACENT_EVENT
        bq_counter = bare_quantity.group("counter")
        if len(re.findall(r"(?:[0-9]+|[一二三四五六七八九十])" + re.escape(bq_counter), bq_event)) == 1:
            bq_new = re.sub(
                r"(?:[0-9]+|[一二三四五六七八九十])" + re.escape(bq_counter),
                bare_quantity.group("count") + bq_counter,
                bq_event,
                count=1,
            )
            if bq_new != bq_event:
                bq_topic = topic_for_event(bq_event)
                if bq_topic:
                    bq_dates = sorted(event_date_counts(bq_event))
                    return "event_rewrite", bq_topic, bq_event, bq_new, bq_dates[-1] if bq_dates else None
    # bare amount correction (`いや、3000円だった` after `ガス代払った`): a yen amount is
    # never the object of the event — letting it fall through to object-replace rewrites
    # `ガス代を払った` into `3000円を払った` (meaning-inversion corruption, the payment memory
    # itself vanishes). the truthful semantics: rewrite an existing amount in place, or
    # insert the amount into cost-bearing events (`Xを3000円払った`, the write canonical)
    bare_amount = re.fullmatch(r"(?P<count>[0-9]+)(?P<unit>万円|円)(?:だけ|のみ)?(?:だった|だ|です)(?:。|$)", raw_rest)
    if bare_amount and DISCOURSE_WRITE_ADJACENT_EVENT:
        ba_event = DISCOURSE_WRITE_ADJACENT_EVENT
        if not event_is_negative(ba_event):
            ba_amount = bare_amount.group("count") + bare_amount.group("unit")
            ba_amount_re = r"[0-9]+(?:万)?円"
            ba_existing = re.findall(ba_amount_re, ba_event)
            ba_new = None
            if len(ba_existing) == 1:
                ba_new = re.sub(ba_amount_re, ba_amount, ba_event, count=1)
            elif not ba_existing and "を" in ba_event and re.search(r"(?:払った|払いました|買った|買いました|かかった|かかりました)$", ba_event):
                ba_new = ba_event.replace("を", "を" + ba_amount, 1)
            if ba_new and ba_new != ba_event:
                ba_topic = topic_for_event(ba_event)
                if ba_topic:
                    ba_dates = sorted(event_date_counts(ba_event))
                    return "event_rewrite", ba_topic, ba_event, ba_new, ba_dates[-1] if ba_dates else None
    # bare adjective correction (`いや、つまらなかった` after `昨日映画面白かった`): eval
    # memories are everyday self-log content but correcting them fell honest while the stale
    # eval kept echoing. exactly one eval adjective in the write-adjacent event gets rewritten
    # — same slot-rewrite shape as the bare clock/amount corrections. identical adjective is
    # a no-op, non-eval events fall through
    bare_adj = re.fullmatch(r"(?P<adj>" + EVAL_ADJ_CORRECTION_LEXICON + r")(?:。|$)", raw_rest)
    if bare_adj and DISCOURSE_WRITE_ADJACENT_EVENT:
        bj_event = DISCOURSE_WRITE_ADJACENT_EVENT
        bj_new_adj = bare_adj.group("adj")
        bj_existing = re.findall(EVAL_ADJ_WRITE_LEXICON, bj_event)
        if len(bj_existing) == 1 and bj_existing[0] != bj_new_adj:
            # the negativity guard must not count the eval adjective itself: negative-form
            # evals (`面白くなかった`/`つまらなかった`) end in なかった but are polarity
            # attributes of the eval, not negative events — correcting them back to positive
            # is the flip-flop chain. strip the adjective before the negativity test
            bj_stripped = bj_event.replace(bj_existing[0], "", 1)
            if not event_is_negative(bj_stripped):
                bj_new = bj_event.replace(bj_existing[0], bj_new_adj, 1)
                if bj_new != bj_event:
                    bj_topic = topic_for_event(bj_event)
                    if bj_topic:
                        bj_dates = sorted(event_date_counts(bj_event))
                        return "event_rewrite", bj_topic, bj_event, bj_new, bj_dates[-1] if bj_dates else None
    # bare clock correction (`いや、4時だった` after `昨日3時に退社した`): same shape as the
    # bare amount correction — exactly one clock in the write-adjacent event gets rewritten
    bare_clock = re.fullmatch(r"(?P<clock>[0-9０-９]+時(?:半)?)(?:だった|だ|です)(?:。|$)", raw_rest)
    if bare_clock and DISCOURSE_WRITE_ADJACENT_EVENT:
        bc_event = DISCOURSE_WRITE_ADJACENT_EVENT
        if not event_is_negative(bc_event):
            bc_clock = bare_clock.group("clock")
            bc_clock_re = r"[0-9０-９]+時(?:半)?"
            bc_existing = re.findall(bc_clock_re, bc_event)
            if len(bc_existing) == 1:
                bc_new = re.sub(bc_clock_re, bc_clock, bc_event, count=1)
                if bc_new != bc_event:
                    bc_topic = topic_for_event(bc_event)
                    if bc_topic:
                        bc_dates = sorted(event_date_counts(bc_event))
                        return "event_rewrite", bc_topic, bc_event, bc_new, bc_dates[-1] if bc_dates else None
    postpone_result = parse_postponement(raw_rest)
    if postpone_result:
        return postpone_result
    date_only = DATE_ONLY_CORRECTION_RE.fullmatch(rest) or DATE_ONLY_CORRECTION_RE.fullmatch(raw_rest)
    if date_only:
        # date-only correction (`いや、一昨日だった`): like bare counts it has no topic evidence,
        # so it needs the live discourse target. an explicit old time must match the event's
        # current prefix, otherwise the user is correcting some other event
        if not DISCOURSE_LAST_EVENT or not topic_for_event(DISCOURSE_LAST_EVENT) or len(DISCOURSE_LAST_EVENTS) != 1 or DISCOURSE_LAST_EVENTS[0] != DISCOURSE_LAST_EVENT:
            return None
        topic, old_event, target_date = bare_correction_target()
        if not old_event:
            return None
        new_time = canonical_time_word(date_only.group("newtime"), future=event_is_future(old_event))
        old_time_input = date_only.group("oldtime")
        current_prefix = event_time_prefix(old_event).rstrip("に")
        if old_time_input and canonical_time_word(old_time_input).rstrip("に") != current_prefix:
            return None
        if new_time.rstrip("に") == current_prefix:
            return None
        # range words and multi-date events make the target date ambiguous; restrict to
        # day-resolvable times and single-date events rather than guessing
        if not time_target_date(new_time):
            return None
        if len(stored_event_dates(old_event)) != 1:
            return None
        return "redate", topic, old_event, new_time, target_date
    date_topic_polarity = DATE_TOPIC_POLARITY_RE.fullmatch(raw_rest)
    if date_topic_polarity:
        return dated_polarity_correction(date_topic_polarity.group("topic"), date_topic_polarity.group("time"), date_topic_polarity.group("action"))
    date_polarity = DATE_POLARITY_RE.fullmatch(raw_rest)
    if date_polarity:
        topic, _reference_event, _reference_date = bare_correction_target()
        return dated_polarity_correction(topic, date_polarity.group("time"), date_polarity.group("action"))
    date_topic_delete = DATE_TOPIC_DELETE_RE.fullmatch(rest)
    if date_topic_delete:
        old_event, target_date = dated_correction_candidate(date_topic_delete.group("topic"), date_topic_delete.group("time"))
        if old_event:
            return "delete", date_topic_delete.group("topic"), old_event, target_date
        return None
    date_delete = DATE_DELETE_RE.fullmatch(rest)
    if date_delete:
        topic, _reference_event, _reference_date = bare_correction_target()
        old_event, target_date = dated_correction_candidate(topic, date_delete.group("time"))
        if old_event:
            return "delete", topic, old_event, target_date
        return None
    bare_multi = BARE_MULTI_DELETE_RE.fullmatch(rest)
    if bare_multi:
        return bare_multi_delete(parse_count_text(bare_multi.group("count")))
    bare_delete_all = BARE_DELETE_ALL_RE.fullmatch(rest)
    if bare_delete_all and DISCOURSE_LAST_TIME_WORD:
        return "delete_time", DISCOURSE_LAST_TIME_WORD
    if re.fullmatch(r"(?:嘘|うそ)(?:だ|です)?。?", rest):
        uso_delete = bare_uso_delete_target()
        if uso_delete:
            return uso_delete
    bare_delete = BARE_DELETE_RE.fullmatch(rest)
    if bare_delete:
        topic, old_event, target_date = bare_correction_target()
        if not old_event:
            return None
        return "delete", topic, old_event, target_date
    # pure time correction candidate scan (`いや、おととい映画を見た`): the redate arms below
    # are adjacency-gated, but after a cancellation sequence the discourse target is the
    # negative write — corrections on the surviving positive remainder then fell through to
    # an independent write and the retracted date assertion survived beside it (scan 28-A/F,
    # correction-ack without effect). the input fully specifies object+action though: a
    # rest-string equality match modulo the time prefix inside the topic bucket is already
    # unambiguous evidence, and the exactly-one-candidate gate keeps it conservative. covers
    # both object and intransitive frames, subsuming the adjacent arms when they apply
    scan_write = parse_event_write(raw_rest)
    if scan_write and not event_is_negative(scan_write[1]):
        scan_topic, scan_input_event = scan_write
        scan_time = event_time_prefix(scan_input_event)
        if scan_time and time_target_date(scan_time):
            scan_rest = scan_input_event[len(scan_time):]
            scan_hits = []
            for scan_candidate in experience_index.get(scan_topic, []):
                scan_cand_prefix = event_time_prefix(scan_candidate)
                if scan_cand_prefix and scan_cand_prefix != scan_time and scan_candidate[len(scan_cand_prefix):] == scan_rest and not event_is_negative(scan_candidate):
                    scan_hits.append(scan_candidate)
            if len(scan_hits) == 1 and len(stored_event_dates(scan_hits[0])) == 1:
                scan_dates = sorted(event_date_counts(scan_hits[0]))
                return "redate", scan_topic, scan_hits[0], scan_time, scan_dates[-1] if scan_dates else None
        if not scan_time and "を" in scan_input_event:
            # object correction candidate scan (`いや、雑誌を見た` after a cancellation sequence):
            # object substitution is adjacency-gated like the redate was, so corrections on a
            # surviving remainder fell to independent writes — the retracted event alive beside
            # a timeless duplicate (scan 32-D). the input specifies the action completely, and
            # exactly-one positive object event carrying the same bare action with a DIFFERENT
            # object is the same unambiguous evidence as the object-correction arm's adjacency.
            # memory is scanned across topics — correction frequency is low and the buckets are
            # small, so the flat scan costs less than the write it prevents
            if re.fullmatch(INCOMING_COMMUNICATION_CORE, scan_topic):
                scan_input_parts = None
            else:
                scan_input_parts = object_event_action_parts(scan_topic, scan_input_event)
            # tight input shape: no adjunct and no quantity — quantified/adjuncted inputs belong
            # to the quantity/adjunct correction machinery, and letting the scan fire on them
            # steals their corrections (game1054 regression). candidates likewise exclude
            # multi-を chains — the chain correction arms own those (game1097/1098/1115) — and
            # communication-shaped events whose correction semantics are frame-specific
            if scan_input_parts and scan_input_parts[1]:
                _sq, _sa, scan_bare = split_event_action_quantity(scan_input_parts[1])
                scan_obj_hits = []
                seen_events = set()
                scan_obj_input_ok = not scan_input_parts[0] and not _sq
                for scan_bucket_topic, scan_bucket in experience_index.items():
                    if scan_bucket_topic.startswith("__") or not isinstance(scan_bucket, list):
                        continue
                    for scan_candidate in scan_bucket:
                        if scan_candidate in seen_events or scan_candidate == scan_input_event or event_is_negative(scan_candidate) or event_is_future(scan_candidate) or scan_candidate in scan_obj_hits:
                            continue
                        seen_events.add(scan_candidate)
                        cand_rest = scan_candidate[len(event_time_prefix(scan_candidate)):]
                        if "を" not in cand_rest or cand_rest.count("を") >= 2 or "ながら" in cand_rest or "ずに" in cand_rest or "ないで" in cand_rest:
                            continue
                        cand_obj = cand_rest.split("を", 1)[0]
                        # movement/transfer chain surfaces (`計測館に行って映画を見た`) carry a
                        # single を, so the chain-count guard misses them — but their object
                        # segment fuses the first clause (`計測館に行って映画`), and replacing the
                        # "object" would destroy the chain. a clean object is a bare noun: any
                        # particle or connective inside the segment means the surface belongs to
                        # the chain correction arms (game1097). communication events likewise
                        # have frame-specific correction semantics (game823/824)
                        if re.search(r"[でにへをがは、。とて]", cand_obj) or re.fullmatch(INCOMING_COMMUNICATION_CORE, cand_obj):
                            continue
                        cand_parts = object_event_action_parts(cand_obj, scan_candidate)
                        if not cand_parts or not cand_parts[1] or cand_obj == scan_topic:
                            continue
                        _cq, _ca, cand_bare = split_event_action_quantity(cand_parts[1])
                        if cand_bare and scan_bare and cand_bare == scan_bare:
                            scan_obj_hits.append((scan_candidate, cand_obj))
                if not scan_obj_input_ok:
                    scan_obj_hits = []
                # bare inputs only: a quantified or adjuncted input is never a pure restatement —
                # the quantity/adjunct correction machinery owns those, and the stem-prefix match
                # otherwise noop-steals their corrections (game1132/1133/1113/1054 regression)
                if not scan_obj_hits and scan_bare and not scan_input_parts[0] and not split_event_action_quantity(scan_input_parts[1])[0]:
                    # positive clause restatement (`いや、映画を見た` when memory already asserts
                    # the event — bare or embedded in a chain): the independent-write fallthrough
                    # stores a timeless duplicate of something memory already knows (scan 35-C
                    # after the pairing guard). the input restates, it does not correct — noop.
                    # negative-ended fragments (`見なかった`) and zuni clauses are not positive
                    # assertions, so they can never count as restatement evidence
                    restate_stem = re.sub(r"(?:ました|た|だ)$", "", scan_bare)
                    for scan_bucket_topic, scan_bucket in experience_index.items():
                        if scan_bucket_topic.startswith("__") or not isinstance(scan_bucket, list):
                            continue
                        for scan_candidate in scan_bucket:
                            if event_is_negative(scan_candidate) and "を" not in scan_candidate:
                                continue
                            cand_rest = scan_candidate[len(event_time_prefix(scan_candidate)):]
                            restate_fragment = re.search(re.escape(scan_topic) + r"を([^を、。]{1,15})", cand_rest)
                            if restate_fragment:
                                frag = restate_fragment.group(1)
                                if restate_stem and frag.startswith(restate_stem) and not re.search(r"(なかった|ませんでした|ずに|ないで)", frag):
                                    return "noop", None, None, None, None
                if len(scan_obj_hits) == 1:
                    scan_obj_event, scan_obj_topic = scan_obj_hits[0]
                    scan_obj_dates = sorted(event_date_counts(scan_obj_event))
                    return "object_replace", scan_obj_topic, scan_obj_event, scan_topic, scan_obj_dates[-1] if scan_obj_dates else None
                scan_input_qty = split_event_action_quantity(scan_input_parts[1])[0]
                if not scan_obj_hits and not scan_input_parts[0] and scan_input_qty and "回" not in scan_input_qty:
                    # quantity correction candidate scan (`いや、2時間映画を見た` after a
                    # cancellation sequence): same adjacency gap (scan 33-C). same object + same
                    # bare action + a DIFFERENT embedded quantity is unambiguous — rewrite the
                    # quantity inside the candidate's action segment. counts are excluded: their
                    # metadata lives in EVENT_COUNT_KEY and belongs to the count machinery
                    qty_scan_re = r"^((?:[0-9０-９一二三四五六七八九十]+(?:時間|分|メートル|センチ|m|cm))+)"
                    scan_qty_hits = []
                    seen_qty_events = set()
                    for scan_bucket_topic, scan_bucket in experience_index.items():
                        if scan_bucket_topic.startswith("__") or not isinstance(scan_bucket, list):
                            continue
                        for scan_candidate in scan_bucket:
                            if scan_candidate in seen_qty_events or event_is_negative(scan_candidate) or event_is_future(scan_candidate):
                                continue
                            seen_qty_events.add(scan_candidate)
                            cand_rest = scan_candidate[len(event_time_prefix(scan_candidate)):]
                            if cand_rest.count("を") != 1:
                                continue
                            cand_obj = cand_rest.split("を", 1)[0]
                            if re.search(r"[でにへをがは、。とて]", cand_obj) or cand_obj != scan_topic:
                                continue
                            cand_parts = object_event_action_parts(cand_obj, scan_candidate)
                            if not cand_parts or not cand_parts[1] or cand_parts[0]:
                                continue
                            cand_qty_parts = split_event_action_quantity(cand_parts[1])
                            if not cand_qty_parts[0] or "回" in cand_qty_parts[0]:
                                continue
                            if cand_qty_parts[2] and scan_bare and cand_qty_parts[2] == scan_bare and cand_qty_parts[0] != scan_input_qty:
                                scan_qty_hits.append((scan_candidate, cand_parts[1], cand_qty_parts[0]))
                    if len(scan_qty_hits) == 1:
                        scan_qty_event, scan_qty_action, scan_qty_old = scan_qty_hits[0]
                        scan_qty_new_rest = scan_qty_event[len(event_time_prefix(scan_qty_event)):].replace(scan_qty_old, scan_input_qty, 1)
                        scan_qty_new = event_time_prefix(scan_qty_event) + scan_qty_new_rest
                        scan_qty_dates = sorted(event_date_counts(scan_qty_event))
                        return "event_rewrite", scan_topic, scan_qty_event, scan_qty_new, scan_qty_dates[-1] if scan_qty_dates else None, None
                if not scan_obj_hits and scan_input_parts[0] and not split_event_action_quantity(scan_input_parts[1])[0]:
                    # adjunct correction candidate scan (`いや、父と映画を見た` after a cancellation
                    # sequence): same adjacency gap as the object scan — the input fully specifies
                    # object+action+adjunct, so exactly-one positive event with same object + same
                    # bare action + a DIFFERENT adjunct is unambiguous substitution evidence
                    scan_adj_hits = []
                    seen_adj_events = set()
                    for scan_bucket_topic, scan_bucket in experience_index.items():
                        if scan_bucket_topic.startswith("__") or not isinstance(scan_bucket, list):
                            continue
                        for scan_candidate in scan_bucket:
                            if scan_candidate in seen_adj_events or event_is_negative(scan_candidate) or event_is_future(scan_candidate):
                                continue
                            seen_adj_events.add(scan_candidate)
                            cand_rest = scan_candidate[len(event_time_prefix(scan_candidate)):]
                            if cand_rest.count("を") != 1:
                                continue
                            cand_obj = cand_rest.split("を", 1)[0]
                            if re.search(r"[でにへをがは、。とて]", cand_obj) or cand_obj != scan_topic:
                                continue
                            cand_parts = object_event_action_parts(cand_obj, scan_candidate)
                            if not cand_parts or not cand_parts[1]:
                                continue
                            _cq2, _ca2, cand_bare2 = split_event_action_quantity(cand_parts[1])
                            if cand_bare2 and scan_bare and cand_bare2 == scan_bare and cand_parts[0] != scan_input_parts[0]:
                                scan_adj_hits.append(scan_candidate)
                    if len(scan_adj_hits) == 1:
                        scan_adj_event = scan_adj_hits[0]
                        scan_adj_dates = sorted(event_date_counts(scan_adj_event))
                        return "adjunct_replace", scan_topic, scan_adj_event, scan_input_parts[0], scan_adj_dates[-1] if scan_adj_dates else None, event_time_prefix(scan_input_event)
    if DISCOURSE_WRITE_ADJACENT_EVENT:
        verb_object_write = parse_event_write(raw_rest)
        if verb_object_write and "を" not in verb_object_write[1] and not event_is_negative(verb_object_write[1]):
            # intransitive pure time correction (`昨日走った` → `いや、おととい走った`): the
            # object-frame redate arm below is gated on `を` in both surfaces, so intransitive
            # restatements fell through to an independent write — the retracted date assertion
            # (`昨日`) survives beside the corrected one (correction-ack without effect, and
            # this time the duplicate even shares the bucket). rest-string equality modulo the
            # time prefix is frame-independent, mirroring the object arm exactly
            it_topic, it_event = verb_object_write
            it_adjacent = DISCOURSE_WRITE_ADJACENT_EVENT
            it_vo_time = event_time_prefix(it_event)
            if it_vo_time:
                it_adj_time = event_time_prefix(it_adjacent)
                if it_event[len(it_vo_time):] == it_adjacent[len(it_adj_time):] and it_vo_time != it_adj_time and len(stored_event_dates(it_adjacent)) == 1 and time_target_date(it_vo_time):
                    it_dates = sorted(event_date_counts(it_adjacent))
                    return "redate", topic_for_event(it_adjacent) or it_topic, it_adjacent, it_vo_time, it_dates[-1] if it_dates else None
            # intransitive verb-change correction (`昨日泳いだ` → `いや、走った`): the input
            # indexes under its own stem topic (走り) where no candidate exists, while the
            # retracted assertion lives under the original stem (泳ぎ) — correction-ack
            # without effect AND the input even loses the date (double corruption, the
            # largest documented correction backlog). the いや prefix is replacement intent
            # by definition; narrowest safe scope: bare intransitive past on both sides
            # (rest is exactly stem+ending — no adjunct/quantity to re-attach), timeless
            # input, single-dated adjacent. rekey moves the index to the new stem topic
            if not it_vo_time:
                it_input_parts = intransitive_event_action_parts(it_topic, it_event)
                it_adj_parts = intransitive_event_action_parts(topic_for_event(it_adjacent) or "", it_adjacent)
                if it_input_parts and it_adj_parts and not it_input_parts[0] and not it_adj_parts[0]:
                    it_input_rest = it_event[len(event_time_prefix(it_event)):]
                    it_adj_time2 = event_time_prefix(it_adjacent)
                    it_adj_rest = it_adjacent[len(it_adj_time2):]
                    it_bare_input = re.fullmatch(r"[^をはがにへでとて、。]{1,10}(?:た|だ|ました)", it_input_rest)
                    it_bare_adj = re.fullmatch(r"[^をはがにへでとて、。]{1,10}(?:た|だ|ました)", it_adj_rest)
                    if it_bare_input and it_bare_adj and it_input_rest != it_adj_rest and len(stored_event_dates(it_adjacent)) == 1:
                        it_vc_dates = sorted(event_date_counts(it_adjacent))
                        it_vc_new = it_adj_time2 + it_input_rest
                        return "event_rewrite", topic_for_event(it_adjacent) or it_topic, it_adjacent, it_vc_new, it_vc_dates[-1] if it_vc_dates else None, it_topic
        if verb_object_write and "を" in verb_object_write[1] and not event_is_negative(verb_object_write[1]):
            vo_topic, vo_event = verb_object_write
            adjacent = DISCOURSE_WRITE_ADJACENT_EVENT
            # chain adjunct correction must run BEFORE the topic split: the input object can
            # be any clause's object, and second-clause objects never equal the chain primary
            chain_pre_rest = adjacent[len(event_time_prefix(adjacent)):] if "を" in adjacent else ""
            if chain_pre_rest.count("を") >= 2 or "ながら" in chain_pre_rest:
                vo_parts_pre = object_event_action_parts(vo_topic, vo_event)
                if vo_parts_pre and vo_parts_pre[0] and vo_parts_pre[1] and not event_time_prefix(vo_event) and not event_is_negative(adjacent) and not event_is_negative(vo_event) and "ずに" not in chain_pre_rest:
                    qty_check = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    cstem_adj = re.sub(r"(?:ました|た|だ)$", "", vo_parts_pre[1])
                    adjslot_re = r"(?:[^をはがにへでとて、。]{1,10}(?:に|で|と|へ))"
                    cl_adj_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り|ながら)(" + re.escape(vo_topic) + r")を((?:" + adjslot_re + r")+)" + re.escape(cstem_adj) + r"(?=[てでただ])", chain_pre_rest))
                    cl_adj_matches = [m for m in cl_adj_matches if m.group(2) != vo_parts_pre[0]]
                    pre_adj_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り|ながら)((?:" + adjslot_re + r")+)(" + re.escape(vo_topic) + r")を" + re.escape(cstem_adj) + r"(?=[てでただ])", chain_pre_rest))
                    pre_adj_matches = [m for m in pre_adj_matches if m.group(1) != vo_parts_pre[0]]
                    if not re.search(qty_check, vo_parts_pre[0]):
                        if len(cl_adj_matches) == 1 and not re.search(qty_check, cl_adj_matches[0].group(2)):
                            cam = cl_adj_matches[0]
                            chain_adj_new_rest = chain_pre_rest[:cam.start(2)] + vo_parts_pre[0] + chain_pre_rest[cam.end(2):]
                            chain_adj_new = event_time_prefix(adjacent) + chain_adj_new_rest
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            rekey_adj = vo_topic if cam.start(1) == 0 else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_adj_new, target_date, rekey_adj
                        if len(pre_adj_matches) == 1 and not re.search(qty_check, pre_adj_matches[0].group(1)):
                            pam = pre_adj_matches[0]
                            chain_adj_new_rest = chain_pre_rest[:pam.start(1)] + vo_parts_pre[0] + chain_pre_rest[pam.end(1):]
                            chain_adj_new = event_time_prefix(adjacent) + chain_adj_new_rest
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_adj_new, target_date, None
            if "を" in adjacent and vo_topic != topic_for_event(adjacent):
                adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                vo_parts = object_event_action_parts(vo_topic, vo_event)
                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1]:
                    dates = sorted(event_date_counts(adjacent))
                    target_date = dates[-1] if dates else None
                    return "object_replace", topic_for_event(adjacent), adjacent, vo_topic, target_date
                # chain object correction (`昨日映画を見て本を読んだ` → `いや、雑誌を読んだ`):
                # the standard path never fires — the chain surface doesn't parse into one
                # object/action pair, so the correction falls to an independent write while the
                # retracted clause lives on (correction-ack without effect). when exactly one
                # clause in the chain carries the correction's action, substituting the object
                # inside that clause is unambiguous and the rewrite stays verbatim-truthful
                if vo_parts and vo_parts[1] and not event_is_negative(adjacent) and not event_is_negative(vo_event) and not event_time_prefix(vo_event):
                    chain_rest = adjacent[len(event_time_prefix(adjacent)):]
                    action_esc = re.escape(vo_parts[1])
                    # subordinate-marker surfaces (`ながら`/`ずに`) are not te-chains: the marker
                    # contains particles the clause charset excludes (`ながら`→`が`), so the object
                    # match starts inside the marker and the substitution eats it
                    # (`走りながら音楽を` → object `ら音楽` → `ながラジオを`). out of scope by design
                    # ながら is a clause boundary for the main-clause object: the anchored
                    # capture can no longer eat the marker the way the unanchored charset
                    # match did (#1098), so nagara object correction is truthful substitution
                    if "ずに" in chain_rest:
                        clause_matches = []
                    else:
                        # the object capture must start at a clause boundary (string start or
                        # right after a te/de/たり connective): without the anchor the greedy
                        # capture crosses the connective in tari chains (`見たり本` captured as
                        # the object) and the substitution deletes the first clause while
                        # doubling the を (`映画を雑誌を読んだりした`) — semantic corruption
                        # te/past stem sharing: the correction input is past-form (`読んだ`) but
                        # non-final chain clauses are te-form (`読んで`) — the full-action match
                        # only ever reached the final clause, so corrections targeting first/
                        # middle clauses fell to independent writes with the retracted clause
                        # alive (correction-ack without effect). te-form and past share the
                        # euphonic stem exactly (`読ん+で`/`読ん+だ`), so matching the stem with
                        # an inflection-boundary lookahead covers every clause position. the
                        # object substitution itself is position-independent, and uniqueness
                        # still guards homophone stems across clauses
                        clause_stem = re.sub(r"(?:ました|た|だ)$", "", vo_parts[1])
                        stem_esc = re.escape(clause_stem) if clause_stem else action_esc
                        clause_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り|ながら)([^をはがにへでとて、。]{1,15})を" + stem_esc + r"(?=[てでただ])", chain_rest))
                    # chain quantity correction (`昨日映画を見て3時間本を読んだ` → `いや、2時間本を読んだ`):
                    # the object is unchanged so the object-correction arm never fires, and the
                    # input fell to an independent write beside the surviving chain — ack without
                    # effect (scan 29-A), the last correction-integrity gap in the chain space.
                    # same-object + same-stem + exactly-one-clause + a differing quantity is an
                    # unambiguous substitution: rewrite the quantity inside the clause, canonical
                    # post-object position regardless of where the chain carried it
                    vo_qparts = split_event_action_quantity(vo_parts[1])
                    if vo_qparts and vo_qparts[0] and vo_qparts[2] and not event_time_prefix(vo_event):
                        vo_qty_in, vo_bare_in = vo_qparts[0], vo_qparts[2]
                        qty_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|メートル|m|cm|センチ|個|枚|人)"
                        qstem = re.sub(r"(?:ました|た|だ)$", "", vo_bare_in)
                        qstem_esc = re.escape(qstem) if qstem else re.escape(vo_bare_in)
                        qty_clause_re = r"(?:^|[てで]|[ただ]り)(" + qty_re + r")?(" + re.escape(vo_topic) + r")を((?:" + qty_re + r")?)" + qstem_esc + r"(?=[てでただ])"
                        qty_matches = list(re.finditer(qty_clause_re, chain_rest))
                        qty_same = [qm for qm in qty_matches if (qm.group(1) or qm.group(3) or "") == vo_qty_in]
                        qty_matches = [qm for qm in qty_matches if (qm.group(1) or qm.group(3) or "") != vo_qty_in]
                        if len(qty_same) == 1 and not qty_matches:
                            # same-quantity restatement — nothing is being corrected; the
                            # fallthrough would store a timeless duplicate of the clause
                            return "noop", None, None, None, None
                        qty_bare_clause = [qm for qm in qty_matches if not qm.group(1) and not qm.group(3)]
                        if len(qty_bare_clause) == 1 and len(qty_matches) == 1:
                            # chain quantity addition (`映画を見て本を読んだ` → `いや、3時間本を読んだ`):
                            # the bare clause gains the quantity — same unambiguous single-clause
                            # evidence as the substitution, inserted at the canonical post-object
                            # position. the fallthrough stored a timeless independent write while
                            # the unquantified chain assertion survived (scan 30-D)
                            qm = qty_bare_clause[0]
                            qty_span_start = qm.start(2)
                            qty_new_clause = vo_topic + "を" + vo_qty_in + qstem
                            chain_new_rest = chain_rest[:qty_span_start] + qty_new_clause + chain_rest[qm.end():]
                            chain_new = event_time_prefix(adjacent) + chain_new_rest
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_new, target_date, None
                        if len(qty_matches) == 1 and (qty_matches[0].group(1) or qty_matches[0].group(3)):
                            qm = qty_matches[0]
                            qty_span_start = qm.start(1) if qm.group(1) else qm.start(2)
                            qty_new_clause = vo_topic + "を" + vo_qty_in + qstem
                            chain_new_rest = chain_rest[:qty_span_start] + qty_new_clause + chain_rest[qm.end():]
                            chain_new = event_time_prefix(adjacent) + chain_new_rest
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_new, target_date, None
                    if len(clause_matches) == 1 and clause_matches[0].group(1) != vo_topic:
                        cm = clause_matches[0]
                        chain_new_rest = chain_rest[:cm.start(1)] + vo_topic + chain_rest[cm.end(1):]
                        chain_new = event_time_prefix(adjacent) + chain_new_rest
                        dates = sorted(event_date_counts(adjacent))
                        target_date = dates[-1] if dates else None
                        # first-clause substitution changes the surface's PRIMARY object —
                        # replace_experience_event_surface only maintains compound keys, so
                        # without a rekey the corrected memory stays filed under the retracted
                        # object and every query on the new object denies it (write-ack lying
                        # from a correction). same extra-element pattern as token_rewrite
                        rekey = vo_topic if cm.start(1) == 0 or "ながら" in chain_rest else None
                        return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_new, target_date, rekey
            elif "を" in adjacent and vo_topic == topic_for_event(adjacent):
                # adjunct substitution correction (`昨日母に手紙を送った` → `いや、父に手紙を送った`):
                # same object+action but a different adjunct restates the event with the adjunct
                # replaced — falling through to an independent write would leave the corrected
                # memory alive (correction-ack without effect). both adjuncts must be explicit
                # and quantity-free: an empty or quantified side makes the rewrite a meaning
                # change rather than a substitution
                adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                vo_parts = object_event_action_parts(vo_topic, vo_event)
                # pure time correction restatement (`いや、おととい映画を見た` after
                # `昨日映画を見た`): surfaces identical modulo the time prefix — the fallthrough
                # stored the duplicate beside the contradicted original across EVERY frame
                # (correction-ack without effect). rest-string equality needs no parts parse,
                # so chain surfaces (`おととい映画を見て本を読んだ`) are covered by the same arm
                vo_time = event_time_prefix(vo_event)
                if vo_time:
                    vo_rest_surface = vo_event[len(vo_time):]
                    adj_time_prefix = event_time_prefix(adjacent)
                    adj_rest_surface = adjacent[len(adj_time_prefix):]
                    if vo_rest_surface == adj_rest_surface and vo_time != adj_time_prefix and len(stored_event_dates(adjacent)) == 1 and time_target_date(vo_time):
                        dates = sorted(event_date_counts(adjacent))
                        target_date = dates[-1] if dates else None
                        return "redate", topic_for_event(adjacent), adjacent, vo_time, target_date
                # zuni object correction (`昨日映画を見ずに寝た` → `いや、雑誌を見ずに寝た`):
                # both surfaces index under the main-clause topic 寝 with the zuni clause as
                # an adjunct, so every arm in this branch treats the input as a restatement
                # and the negated-object memory survives the correction (correction-ack
                # without effect). same zuni verb + same main-clause tail + a different zuni
                # object is an unambiguous substitution — rewrite in place. the zuni object
                # is a compound key, so the extraction reindex swaps the keys by itself
                if not event_time_prefix(vo_event):
                    zz_adj_rest = adjacent[len(event_time_prefix(adjacent)):]
                    zz_target = re.match(r"([^をはがにへでと、。]{1,15})を([^を、。]{1,10})ずに", zz_adj_rest)
                    zz_input = re.match(r"([^をはがにへでと、。]{1,15})を([^を、。]{1,10})ずに", vo_event)
                    if zz_target and zz_input and zz_target.group(2) == zz_input.group(2) and zz_target.group(1) == zz_input.group(1) and zz_adj_rest[zz_target.end():] == vo_event[zz_input.end():]:
                        # exact zuni restatement — nothing is being corrected; the fallthrough
                        # would store a timeless duplicate beside the dated original
                        return "noop", None, None, None, None
                    if zz_target and zz_input and zz_target.group(2) == zz_input.group(2) and zz_target.group(1) != zz_input.group(1):
                        if zz_adj_rest[zz_target.end():] == vo_event[zz_input.end():]:
                            zz_new_rest = zz_input.group(1) + zz_adj_rest[len(zz_target.group(1)):]
                            zz_new = event_time_prefix(adjacent) + zz_new_rest
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, zz_new, target_date, None
                    # zuni adjunct correction (`昨日映画を見ずに寝た` → `いや、母と映画を見ずに寝た`):
                    # the companion-first input does not reorder into zmainadj (two canonical
                    # shapes exist), so the simple object-anchored regexes above miss it and the
                    # input fell to an independent write with the retracted memory alive. reparse
                    # both surfaces with the zuni frame itself: same negated object+verb+action
                    # with any adjunct-slot difference is an unambiguous substitution, and the
                    # input's canonical surface IS the truthful corrected arrangement
                    zz_adj_full = EVENT_ZUNI_CHAIN_RE.fullmatch(zz_adj_rest)
                    zz_in_full = EVENT_ZUNI_CHAIN_RE.fullmatch(vo_event)
                    if zz_adj_full and zz_in_full:
                        zz_same_core = zz_adj_full.group("negobj") == zz_in_full.group("negobj") and zz_adj_full.group("stem") == zz_in_full.group("stem") and zz_adj_full.group("action") == zz_in_full.group("action")
                        zz_adjuncts_differ = any((zz_adj_full.group(slot) or "") != (zz_in_full.group(slot) or "") for slot in ("companion", "place", "companion_after", "zmainadj"))
                        if zz_same_core and zz_adjuncts_differ:
                            zz_new = event_time_prefix(adjacent) + vo_event
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, zz_new, target_date, None
                        # zuni verb-change correction (`昨日映画を見ずに寝た` → `いや、雑誌を
                        # 読まずに寝た`): the whole negated subordinate clause is substituted —
                        # same main-clause action with a different negated stem is unambiguous
                        # in correction context, and the object/substitution arms above can
                        # never fire (their stem equality is exactly what changed). the input's
                        # canonical surface replaces the arrangement wholesale — partial rewrite
                        # would leave a stem/object hybrid the user never said
                        zz_same_action = zz_adj_full.group("action") == zz_in_full.group("action")
                        zz_stem_differs = zz_adj_full.group("stem") != zz_in_full.group("stem")
                        if zz_same_action and zz_stem_differs:
                            zz_new = event_time_prefix(adjacent) + vo_event
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, zz_new, target_date, None
                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] == vo_parts[0] and not event_time_prefix(vo_event):
                    # exact restatement correction (`いや、母に手紙を送った` after the same event):
                    # nothing is being corrected — the independent-write fallthrough stores a
                    # timeless duplicate of the same claim beside the dated original
                    return "noop", None, None, None, None
                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] != vo_parts[0]:
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    if adj_parts[0] and vo_parts[0] and not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, vo_parts[0]):
                        dates = sorted(event_date_counts(adjacent))
                        target_date = dates[-1] if dates else None
                        # a correction input carrying its own time prefix (`いや、おととい父に…`)
                        # restates the date too — the rewrite honors it and rebuilds the date
                        # metadata exactly like a redate correction
                        return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0], target_date, event_time_prefix(vo_event)
                # quantity+adjunct simultaneous correction (`いや、3時間家で映画を見た`): the
                # canonical surface carries the quantity inside the action segment, so the
                # plain action comparison never matches. compare base actions modulo a leading
                # duration/length quantity and rewrite adjunct+quantity+base together.
                # counts (回) are excluded — their metadata lives in EVENT_COUNT_KEY and a
                # surface rewrite would leave it stale
                if adj_parts and vo_parts and adj_parts[1] and vo_parts[1] and adj_parts[0] != vo_parts[0]:
                    qty_action_re = r"^((?:[0-9０-９一二三四五六七八九十]+(?:時間|分|メートル|センチ|m|cm))+)"
                    adj_qty_m = re.match(qty_action_re, adj_parts[1])
                    vo_qty_m = re.match(qty_action_re, vo_parts[1])
                    adj_qty = adj_qty_m.group(1) if adj_qty_m else ""
                    vo_qty = vo_qty_m.group(1) if vo_qty_m else ""
                    adj_base = adj_parts[1][len(adj_qty):]
                    vo_base = vo_parts[1][len(vo_qty):]
                    if adj_base and adj_base == vo_base and adj_qty != vo_qty or (adj_base and adj_base == vo_base and adj_parts[0] != vo_parts[0]):
                        if "回" not in adj_qty + vo_qty and vo_parts[0]:
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0] + vo_qty, target_date, event_time_prefix(vo_event)
        if "を" not in raw_rest:
            # objectless adjunct correction (`いや、家で見た` after `昨日計測館で映画を見た`):
            # the fragment drops the object entirely — as a standalone write it would be a
            # mangled objectless event keyed under a fake stem topic, and the correction
            # target would survive. the fragment is adjunct+action; when the action matches
            # the adjacent event's, the object (and time) is inherited from the target
            adjacent = DISCOURSE_WRITE_ADJACENT_EVENT
            fragment = re.fullmatch(r"(?P<adjunct>(?:[^をはがにへと、。]{1,10}(?:に|で|と|へ))+)(?P<action>[^をはがにへでと、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?", raw_rest)
            # negative corrections (`いや、しませんでした`) fragment-match as `しませんで`+`した` —
            # they belong to the negative machinery, never to adjunct substitution
            if fragment and re.search(r"(?:ません|ない)で$|ず$", fragment.group("adjunct")):
                fragment = None
            if fragment and "を" in adjacent and not event_is_negative(adjacent):
                frag_time = event_time_prefix(fragment.group("adjunct") + fragment.group("action"))
                if not frag_time:
                    adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    if adj_parts and adj_parts[1] and adj_parts[1] == fragment.group("action") and adj_parts[0] != fragment.group("adjunct"):
                        if not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, fragment.group("adjunct")):
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "adjunct_replace", topic_for_event(adjacent), adjacent, fragment.group("adjunct"), target_date, ""
            intr_fragment = fragment
            intr_frag_time = ""
            if "を" not in adjacent:
                # time+adjunct simultaneous input (`いや、おととい父と泳いだ`): the time prefix
                # breaks the fragment shape (`おととい` itself contains と, which the adjunct
                # charset excludes) — strip it first exactly like the object arm honors input
                # time (#1092), then match adjunct+action on the remainder
                intr_frag_time = event_time_prefix(raw_rest)
                intr_body = raw_rest[len(intr_frag_time):] if intr_frag_time else raw_rest
                intr_fragment = re.fullmatch(r"(?P<adjunct>(?:[^をはがにへと、。]{1,10}(?:に|で|と|へ))+)(?P<action>[^をはがにへでと、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?", intr_body)
                if intr_fragment and re.search(r"(?:ません|ない)で$|ず$", intr_fragment.group("adjunct")):
                    intr_fragment = None
            if intr_fragment and "を" not in adjacent and not event_is_negative(adjacent):
                # intransitive adjunct substitution (`昨日母と泳いだ` → `いや、父と泳いだ`):
                # the object-shaped arms never fire — no を anywhere — and the input fell to
                # an independent write with the retracted companion memory alive beside it
                # (correction-ack without effect). a positive intransitive target whose rest
                # is exactly adjunct+same-action is unambiguous substitution evidence; the
                # strict adjunct-shape gate keeps bare stem corrections (`いや、泳いだ`) and
                # chain surfaces (action is never the surface-final verb) out
                frag_time = intr_frag_time
                frag_adjunct = intr_fragment.group("adjunct")
                fragment = intr_fragment
                if frag_adjunct:
                    intr_prefix = event_time_prefix(adjacent)
                    intr_rest = adjacent[len(intr_prefix):]
                    intr_action = fragment.group("action")
                    if intr_rest.endswith(intr_action) and intr_rest != intr_action:
                        intr_old_adjunct = intr_rest[:-len(intr_action)]
                        adjunct_shape = r"(?:[^をはがにへ、。]{1,10}(?:に|で|と|へ))+"
                        quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                        if (
                            intr_old_adjunct != frag_adjunct
                            and re.fullmatch(adjunct_shape, intr_old_adjunct)
                            and re.fullmatch(adjunct_shape, frag_adjunct)
                            and not re.search(quantity_re, intr_old_adjunct)
                            and not re.search(quantity_re, frag_adjunct)
                        ):
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            intr_new = (frag_time or intr_prefix) + frag_adjunct + intr_action
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, intr_new, target_date, None
    bare_object = re.fullmatch(r"(?P<object>[^をはがにへ？\s、。]{1,10}?)(?:だった|だ|です)(?:の)?。?", rest)
    if bare_object and re.search(r"(?<!な)(?<!に)(?<!する)(?<!きた)(?<!くる)だ(?:の)?。?$", rest) and not re.search(r"(?:だった|です)(?:の)?。?$", rest):
        # bare `Xだ` is ambiguous with godan verb plain-past (`読んだ`/`泳いだ`/`遊んだ` end in
        # だ): the "object" of `いや、家で読んだ` is the phantom `家で読ん`, and object-replace
        # then rewrites the target into `家で読んを…` garbage. verb-euphonic endings (ん/い/び/ぎ)
        # on the bare-だ shape are verbs, not copula nouns — `だった`/`です` are unambiguous
        # and keep full noun coverage (casual `パンだ` is the documented casualty)
        if re.search(r"(?:ん|い|び|ぎ)だ(?:の)?。?$", rest) and not re.search(r"(?:さん|くん|君|ちゃん)だ(?:の)?。?$", rest):
            # person-honorific nouns also end in ん (`伊藤さんだ`): the pipeline normalizes
            # だった→だ before this point, so without the exclusion every bare recipient/
            # companion correction by name is rejected as a phantom verb
            bare_object = None
    if not bare_object and negated_object:
        # verb-less correction (`いや、マフィンじゃなくてスコーン`): casual drops even the copula —
        # the negated clause carries the correction intent, and the downstream verification
        # (negated object must match the target's object) makes the bare noun unambiguous
        bare_object = re.fullmatch(r"(?P<object>[^をはがにへ？\s、。]{1,10}?)(?:の)?。?", rest)
    bare_object_event = DISCOURSE_WRITE_ADJACENT_EVENT
    if bare_object_event and event_is_negative(bare_object_event):
        # negative targets flip the dominant reading of bare `Xだ` corrections to
        # positive-inverse (`いや、飲んだ` = "no, I DID drink it"), never object replacement —
        # the recency path below always enforced this; the adjacency path must too, or
        # `いや、飲んだ` after `まだ飲んでない` rewrites the object into the verb stem
        bare_object_event = None
    if bare_object and not bare_object_event:
        # single-message clients have no write adjacency — fall back to recency resolution.
        # corrections are inherently intentional (`いや、野球だった` targets what the user just
        # logged); when a negated clause is present it must confirm the target's object or the
        # replace is rejected — unverified guesses corrupt memory
        _bt, _be, _bd = bare_correction_target()
        if _be and "を" in _be:
            # canonical object surfaces move place/adjuncts after を, so the pre-を surface
            # minus the time prefix is the object itself
            target_object = _be[len(event_time_prefix(_be)):].rsplit("を", 1)[0]
            # a negative target flips the dominant reading of bare `Xだ` corrections to
            # positive-inverse (`いや、読んだ` = "no, I DID read it"), never object replacement
            if (not negated_object or target_object == negated_object) and not event_is_negative(_be):
                bare_object_event = _be
    if bare_object and bare_object_event:
        new_object = bare_object.group("object")
        ocop = re.fullmatch(r"(?P<count>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+))(?P<unit>" + oc_units + r")(?:だけ|のみ)?", new_object)
        if ocop and "を" in bare_object_event and not event_is_negative(bare_object_event):
            ocop_token = ocop.group("count") + ocop.group("unit")
            ocop_new = object_count_rewrite(bare_object_event, ocop_token)
            if ocop_new and ocop_new != bare_object_event:
                ocop_dates = sorted(event_date_counts(bare_object_event))
                return "event_rewrite", topic_for_event(bare_object_event) or "", bare_object_event, ocop_new, ocop_dates[-1] if ocop_dates else None
        # negated-object verification applies to the adjacency path too: `いや、ドーナツじゃなくて
        # スコーン` correcting a マフィン memory is not an object correction — the user is talking
        # about a different event; blindly swapping corrupts memory (the fallback path already
        # enforced this; the adjacency path did not)
        if negated_object and "を" in bare_object_event:
            _target_object = bare_object_event[len(event_time_prefix(bare_object_event)):].rsplit("を", 1)[0]
            if _target_object != negated_object:
                bare_object_event = None
        # yen amounts join the counter guard: `いや、3000円だった` states a cost, never an
        # object — without this the object-replace path rewrote `映画を見た` into
        # `3000円を見た` (meaning-inversion corruption) whenever the cost-insert gate above
        # declined. honest fallback beats corruption
        # person-count correction (`いや、一人だった` after `友達と映画を見た`): the count is a
        # companion claim, never an object — rewrite the companion adjunct `Xと` to `X人で`.
        # without this the object-replace path below rewrote `映画` into `一人` — total
        # meaning-inversion corruption that left the memory unreachable by every query.
        # conservative: only when a companion adjunct exists to rewrite; otherwise the
        # counter guard below rejects the replacement and the correction falls honest-None
        person_count = re.fullmatch(r"(?:[0-9]+|[一二三四五六七八九十]{1,2})人(?:だけ|のみ)?", new_object)
        if person_count and bare_object_event:
            pc_companion = re.search(r"[^をはがにへ、。]{1,10}と", bare_object_event[len(event_time_prefix(bare_object_event)):])
            if pc_companion:
                pc_prefix = event_time_prefix(bare_object_event)
                pc_rest = bare_object_event[len(pc_prefix):]
                pc_new_rest, pc_subs = re.subn(r"[^をはがにへ、。]{1,10}と", new_object.replace("だけ", "").replace("のみ", "") + "で", pc_rest, count=1)
                if pc_subs:
                    pc_dates = sorted(event_date_counts(bare_object_event))
                    return "event_rewrite", topic_for_event(bare_object_event) or "", bare_object_event, pc_prefix + pc_new_rest, pc_dates[-1] if pc_dates else None
        quantity_object = re.fullmatch(r"(?:[0-9]+|[一二三四五六七八九十])(?:グラム|ミリリットル|リットル|パック|種類|人|人前|個|本|冊|枚|丁|袋|曲|つ|杯|キロ|kg|ml|g|L|万?円)", new_object)
        if new_object not in ("何", "なに", "なん", "誰", "どこ", "いつ", "どれ") and not re.match(EVENT_TIME_PATTERN, new_object) and not quantity_object:
            old_event = bare_object_event
            topic = topic_for_event(old_event)
            # bare place correction (`いや、新宿だった` after `渋谷で映画を見た`): when the target
            # carries a で-place adjunct and the correction noun is place-like, the dominant
            # reading is the place — object-replace would produce nonsense (`新宿を渋谷で見た`,
            # semantic-inversion corruption). suffix heuristic + major-place lexicon; unknown
            # place nouns fall through to object-replace (documented residual)
            if old_event:
                # companion correction (`いや、父だった` after `母と映画を見た`): object-replace
                # produced nonsense `父を母と見た` — the companion slot (`Xと`) is the dominant
                # reading for person nouns. honorific-suffixed names match EVENT_COMPANION_CORE
                comp_words = EVENT_COMPANION_WORDS
                comp_like = new_object in comp_words or re.fullmatch(r"[^をはがにへと、。\s]{1,10}(?:さん|くん|君|ちゃん)", new_object)
                if comp_like:
                    comp_rest = old_event[len(event_time_prefix(old_event)):]
                    comp_match = re.search(EVENT_COMPANION_CORE + r"と", comp_rest)
                    if comp_match:
                        comp_dates = sorted(event_date_counts(old_event))
                        comp_new = old_event[:len(event_time_prefix(old_event))] + re.sub(EVENT_COMPANION_CORE + r"と", new_object + "と", comp_rest, count=1)
                        return "event_rewrite", topic_for_event(old_event) or "", old_event, comp_new, comp_dates[-1] if comp_dates else None
                # recipient correction (`いや、佐藤さんだった` after `田中さんにメール送った`):
                # object-replace inverted into nonsense `佐藤さんを田中さんに送った`. person
                # nouns on transfer/communication events rewrite the recipient に-slot
                recip_like = new_object in EVENT_COMPANION_WORDS or re.fullmatch(r"[^をはがにへと、。\s]{1,10}(?:さん|くん|君|ちゃん)", new_object)
                if recip_like:
                    recip_rest = old_event[len(event_time_prefix(old_event)):]
                    recip_match = re.search(r"[^をはがにへ、。]{1,10}に(?=(?:メール|LINE|電話|手紙|荷物|プレゼント|お金|資料|連絡|報告)[^をはがにへ、。]{0,6}(?:送った|送りました)|送った|送りました|あげた|あげました|渡した|渡しました|電話した|電話しました|伝えた|伝えました|返した|返しました|教えた|教えました|配った|配りました)", recip_rest)
                    if recip_match:
                        recip_dates = sorted(event_date_counts(old_event))
                        recip_new = old_event[:len(event_time_prefix(old_event))] + re.sub(r"[^をはがにへ、。]{1,10}に(?=(?:メール|LINE|電話|手紙|荷物|プレゼント|お金|資料|連絡|報告)[^をはがにへ、。]{0,6}(?:送った|送りました)|送った|送りました|あげた|あげました|渡した|渡しました|電話した|電話しました|伝えた|伝えました|返した|返しました|教えた|教えました|配った|配りました)", new_object + "に", recip_rest, count=1)
                        return "event_rewrite", topic_for_event(old_event) or "", old_event, recip_new, recip_dates[-1] if recip_dates else None
                # means correction (`いや、バスだった` after `電車で行った`): transport nouns in
                # a で-adjunct slot — object-replace never applies (no object) and the bare
                # write fallthrough stored phantom `バスだった` fragments instead
                means_like = new_object in ("電車", "バス", "タクシー", "自転車", "徒歩", "車", "新幹線", "飛行機", "地下鉄", "バイク", "徒歩で", "電車で")
                if means_like:
                    means_rest = old_event[len(event_time_prefix(old_event)):]
                    means_match = re.search(r"(?:電車|バス|タクシー|自転車|徒歩|車|新幹線|飛行機|地下鉄|バイク)で", means_rest)
                    if means_match:
                        means_dates = sorted(event_date_counts(old_event))
                        means_new = old_event[:len(event_time_prefix(old_event))] + re.sub(r"(?:電車|バス|タクシー|自転車|徒歩|車|新幹線|飛行機|地下鉄|バイク)で", new_object.rstrip("で") + "で", means_rest, count=1)
                        return "event_rewrite", topic_for_event(old_event) or "", old_event, means_new, means_dates[-1] if means_dates else None
                # destination correction (`いや、新宿だった` after `渋谷行った`): movement events
                # lack objects entirely — the same phantom-write fallthrough stored `新宿だった`
                dest_like = new_object.endswith(("駅", "区", "市", "町", "村", "県", "島", "港", "空港", "海岸", "公園")) or new_object in (
                    "新宿", "渋谷", "池袋", "品川", "東京", "大阪", "京都", "横浜", "名古屋", "神戸", "札幌", "仙台", "福岡", "広島",
                    "千葉", "さいたま", "秋葉原", "上野", "銀座", "六本木", "恵比寿", "中野", "高田馬場", "吉祥寺", "立川", "町田",
                    "川崎", "千代田", "新橋", "有楽町", "原宿", "表参道", "青山", "赤坂", "日本橋", "浅草", "両国", "錦糸町",
                )
                if dest_like:
                    dest_rest = old_event[len(event_time_prefix(old_event)):]
                    dest_match = re.search(r"[^をはがにへ、。]{1,10}(?:に|へ)(?=行った|行きました|来た|来ました|帰った|帰りました|向かった|向かいました)", dest_rest)
                    if dest_match:
                        dest_dates = sorted(event_date_counts(old_event))
                        dest_new = old_event[:len(event_time_prefix(old_event))] + re.sub(r"[^をはがにへ、。]{1,10}(?:に|へ)(?=行った|行きました|来た|来ました|帰った|帰りました|向かった|向かいました)", new_object + "に", dest_rest, count=1)
                        # movement topics ARE the destination — the rewrite vacates the index
                        # key, so route through token_rewrite's rekeying with the explicit
                        # new key (the correction noun), mirroring subject corrections
                        return "token_rewrite", topic_for_event(old_event) or "", old_event, dest_new, dest_dates[-1] if dest_dates else None, new_object
            if old_event:
                pl_like = new_object.endswith(("駅", "区", "市", "町", "村", "県", "島", "港", "空港", "海岸", "公園")) or new_object in (
                    "新宿", "渋谷", "池袋", "品川", "東京", "大阪", "京都", "横浜", "名古屋", "神戸", "札幌", "仙台", "福岡", "広島",
                    "千葉", "さいたま", "秋葉原", "上野", "銀座", "六本木", "恵比寿", "中野", "高田馬場", "吉祥寺", "立川", "町田",
                    "川崎", "千代田", "新橋", "有楽町", "原宿", "表参道", "青山", "赤坂", "日本橋", "浅草", "両国", "錦糸町",
                )
                if pl_like:
                    pl_rest = old_event[len(event_time_prefix(old_event)):]
                    pl_match = re.search(r"[^をはがにへ、。]{1,10}で", pl_rest)
                    if pl_match:
                        pl_dates = sorted(event_date_counts(old_event))
                        pl_new = old_event[:len(event_time_prefix(old_event))] + re.sub(r"[^をはがにへ、。]{1,10}で", new_object + "で", pl_rest, count=1)
                        return "event_rewrite", topic_for_event(old_event) or "", old_event, pl_new, pl_dates[-1] if pl_dates else None
            if topic and "を" in old_event and new_object != topic:
                dates = sorted(event_date_counts(old_event))
                target_date = dates[-1] if dates else None
                return "object_replace", topic, old_event, new_object, target_date
    # companion correction (`いや、母じゃなくて父だった`): negated-verified companion swap.
    # companion events often lack を so object-replace never reaches them; verification is
    # the negated companion actually appearing in the target's companion slot (`母と`)
    if bare_object and negated_object:
        new_companion = bare_object.group("object")
        if new_companion != negated_object:
            _ct, _ce, _cd = bare_correction_target()
            companion_event = _ce or DISCOURSE_WRITE_ADJACENT_EVENT
            if companion_event and negated_object + "と" in companion_event:
                dates = sorted(event_date_counts(companion_event))
                target_date = dates[-1] if dates else None
                new_event = companion_event.replace(negated_object + "と", new_companion + "と", 1)
                return "event_rewrite", topic_for_event(companion_event), companion_event, new_event, target_date
            # place correction (`いや、カフェじゃなくて図書館だった`): same verification shape —
            # the negated place must occupy the target's place slot (`カフェで`) before any swap
            if companion_event and negated_object + "で" in companion_event:
                dates = sorted(event_date_counts(companion_event))
                target_date = dates[-1] if dates else None
                new_event = companion_event.replace(negated_object + "で", new_companion + "で", 1)
                return "event_rewrite", topic_for_event(companion_event), companion_event, new_event, target_date
    # implicit clock correction (`いや、10時に退社した`): correction opener + write-shaped rest
    # carrying an explicit clock. unrecognized it fell through to a phantom NEW write with
    # implicit-today binding — the old memory stayed AND a wrong-date duplicate appeared
    # (double corruption, write-ack lying). when exactly one same-topic same-verb different-
    # clock event exists the intent is unambiguous: rewrite the clock token in place
    clock_correction_write = parse_event_write(raw_rest)
    if clock_correction_write and not event_is_negative(clock_correction_write[1]):
        cw_topic, cw_event = clock_correction_write
        clock_token_re = r"(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃)?に"
        cw_clock = re.match(clock_token_re, cw_event[len(event_time_prefix(cw_event)):])
        if cw_clock:
            def strip_clock_compare(ev):
                rest_part = ev[len(event_time_prefix(ev)):]
                return re.sub(r"^(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃)?に?", "", rest_part)
            cw_compare = strip_clock_compare(cw_event)
            cw_matches = []
            for existing in list(experience_index.get(cw_topic, [])):
                ex_rest = existing[len(event_time_prefix(existing)):]
                if re.match(clock_token_re, ex_rest) and strip_clock_compare(existing) == cw_compare and not existing.startswith(cw_clock.group(0), len(event_time_prefix(existing))):
                    cw_matches.append(existing)
            if len(cw_matches) == 1:
                cw_target = cw_matches[0]
                dates = sorted(event_date_counts(cw_target))
                target_date = dates[-1] if dates else None
                ex_prefix = event_time_prefix(cw_target)
                new_event = ex_prefix + cw_clock.group(0) + cw_target[len(ex_prefix) + len(re.match(clock_token_re, cw_target[len(ex_prefix):]).group(0)):]
                return "token_rewrite", topic_for_event(cw_target) or cw_topic, cw_target, new_event, target_date
    negative_quantity_write = parse_event_write(raw_rest)
    if negative_quantity_write and not valid_quantity_write(negative_quantity_write[1]):
        negative_quantity_write = None
    negative_input_has_time = bool(re.match(EVENT_TIME_PATTERN, raw_rest))
    if not negative_quantity_write and not negative_input_has_time:
        # correction context inherits the target date; timeless negative writes themselves stay closed
        negative_quantity_write = parse_event_write("昨日" + raw_rest)
        if negative_quantity_write and not valid_quantity_write(negative_quantity_write[1]):
            negative_quantity_write = None
    if negative_quantity_write and event_is_negative(negative_quantity_write[1]) and not event_is_future(negative_quantity_write[1]):
        qc_topic, qc_event = negative_quantity_write
        qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
        qc_movement_parts = movement_event_action_parts(qc_topic, qc_event)
        qc_object_duration_parts = negative_duration_quantity_object_event_parts(qc_topic, qc_event)
        qc_suru_parts = suru_event_action_parts(qc_topic, qc_event)
        if (qc_parts or qc_movement_parts or qc_object_duration_parts or qc_suru_parts) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
            topic, old_event, target_date = bare_correction_target()
            old_negative_parts = (negative_length_quantity_event_parts(topic, old_event) or negative_duration_quantity_event_parts(topic, old_event)) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_negative_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and input_quantity != old_quantity
                    and not input_bare
                    and same_quantity_unit_class(input_quantity, old_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_negative_object_parts = negative_duration_quantity_object_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_object_parts:
                _old_object_parts, old_quantity, old_adjunct, old_bare = old_negative_object_parts
                input_quantity = input_adjunct = input_bare = input_prefix_bare = ""
                topic_ok = False
                if qc_object_duration_parts:
                    _qc_object_parts, input_quantity, input_adjunct, input_bare = qc_object_duration_parts
                    topic_ok = topic == qc_topic
                elif qc_parts:
                    input_quantity, input_adjunct, input_prefix_bare = split_event_action_quantity(qc_parts[0])
                    input_bare = qc_parts[1]
                    topic_ok = True
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(input_bare, old_bare)
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    topic_ok and same_time and same_action and adjunct_ok
                    and input_quantity and input_quantity != old_quantity
                    and not input_prefix_bare
                    and same_quantity_unit_class(input_quantity, old_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_negative_movement_parts = negative_movement_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_movement_parts and qc_movement_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_negative_movement_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_movement_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_movement_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                same_quantity_class = (
                    (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(old_quantity))
                    or (LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity) and LENGTH_QUANTITY_FULL_RE.fullmatch(old_quantity))
                )
                if (
                    same_time and same_action and adjunct_ok and same_quantity_class
                    and input_quantity and input_quantity != old_quantity and not input_bare
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_negative_suru_parts = negative_duration_quantity_suru_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_suru_parts and qc_suru_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_negative_suru_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_suru_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_suru_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and input_quantity != old_quantity
                    and not input_bare
                    and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            # negative quantity addition (`昨日確認しなかった`→`いや、3時間確認しなかった`):
            # bare negative target refined by a quantity-carrying negative correction, mirroring
            # positive addition (#1053-#1055). object quantity sits inside the action frame,
            # intransitive/movement/suru in the prefix — constructors differ per frame
            # object input may be objectless (`いや、3時間見なかった`): the object target supplies
            # the topic, so equality is required only for prefix frames that carry their own topic
            if topic and old_event and event_is_negative(old_event) and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1:
                addition_new = None
                if not addition_new and qc_parts and topic == qc_topic:
                    target_parts = intransitive_event_action_parts(topic, old_event)
                    if target_parts:
                        target_quantity, target_adjunct, target_bare = split_event_action_quantity(target_parts[0])
                        input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                        input_time = event_time_prefix(qc_event)
                        same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                        combined_adjunct = target_adjunct + target_bare
                        if (
                            same_time and past_action_surface_match(qc_parts[1], target_parts[1])
                            and not target_quantity
                            and input_quantity and not input_bare
                            and (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) or LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity))
                            and (not input_adjunct or input_adjunct == combined_adjunct)
                        ):
                            addition_new = quantity_corrected_intransitive_event(old_event, combined_adjunct, input_quantity, qc_parts[1])
                if not addition_new and qc_movement_parts and topic == qc_topic:
                    target_parts = movement_event_action_parts(topic, old_event)
                    if target_parts:
                        target_quantity, target_adjunct, target_bare = split_event_action_quantity(target_parts[0])
                        input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_movement_parts[0])
                        input_time = event_time_prefix(qc_event)
                        same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                        combined_adjunct = target_adjunct + target_bare
                        if (
                            same_time and past_action_surface_match(qc_movement_parts[1], target_parts[1])
                            and not target_quantity
                            and input_quantity and not input_bare
                            and (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) or LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity))
                            and (not input_adjunct or input_adjunct == combined_adjunct)
                        ):
                            addition_new = quantity_corrected_movement_event(old_event, combined_adjunct, input_quantity, topic, qc_movement_parts[1])
                if not addition_new and qc_suru_parts and topic == qc_topic:
                    target_parts = suru_event_action_parts(topic, old_event)
                    if target_parts:
                        target_quantity, target_adjunct, target_bare = split_event_action_quantity(target_parts[0])
                        input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_suru_parts[0])
                        input_time = event_time_prefix(qc_event)
                        same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                        combined_adjunct = target_adjunct + target_bare
                        if (
                            same_time and past_action_surface_match(qc_suru_parts[1], target_parts[1])
                            and not target_quantity
                            and input_quantity and not input_bare
                            and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity)
                            and (not input_adjunct or input_adjunct == combined_adjunct)
                        ):
                            addition_new = quantity_corrected_movement_event(old_event, combined_adjunct, input_quantity, topic, qc_suru_parts[1])
                if not addition_new:
                    target_object_parts = object_event_action_parts(topic, old_event)
                    if target_object_parts:
                        target_quantity, target_action_adjunct, target_bare = split_event_action_quantity(target_object_parts[1])
                        input_quantity = input_adjunct = input_bare = input_prefix_bare = ""
                        input_topic_ok = False
                        if qc_object_duration_parts:
                            _qc_object_parts, input_quantity, input_adjunct, input_bare = qc_object_duration_parts
                            input_topic_ok = True
                        elif qc_parts:
                            input_quantity, input_adjunct, input_prefix_bare = split_event_action_quantity(qc_parts[0])
                            input_bare = qc_parts[1]
                            input_topic_ok = not input_prefix_bare
                        input_time = event_time_prefix(qc_event)
                        same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                        if (
                            input_topic_ok and same_time and past_action_surface_match(input_bare, target_bare)
                            and not target_quantity and not target_action_adjunct
                            and input_quantity
                            and (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) or LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity))
                            and (not input_adjunct or input_adjunct == target_object_parts[0])
                        ):
                            addition_new = quantity_corrected_object_event(topic, old_event, target_object_parts[0], input_quantity, input_bare)
                if addition_new and addition_new != old_event:
                    return "event_rewrite", topic, old_event, addition_new, target_date
            # positive-target polarity+quantity addition (`昨日確認した`→`いや、3時間確認しなかった`):
            # bare positive target retracted by a quantity-carrying negative correction. the negative
            # quantity scopes the negation itself — the retraction alone already flips polarity
            # (`いや、確認しなかった` is established), so the quantity is refinement of the same claim
            if topic and old_event and not event_is_negative(old_event) and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1:
                polarity_addition_new = None
                if not polarity_addition_new and qc_parts and topic == qc_topic:
                    target_parts = intransitive_event_action_parts(topic, old_event)
                    if target_parts:
                        target_quantity, target_adjunct, target_bare = split_event_action_quantity(target_parts[0])
                        input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                        input_time = event_time_prefix(qc_event)
                        same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                        combined_adjunct = target_adjunct + target_bare
                        if (
                            same_time and correction_action_matches(qc_parts[1], target_parts[1])
                            and not target_quantity
                            and input_quantity and not input_bare
                            and (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) or LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity))
                            and (not input_adjunct or input_adjunct == combined_adjunct)
                        ):
                            polarity_addition_new = quantity_corrected_intransitive_event(old_event, combined_adjunct, input_quantity, qc_parts[1])
                if not polarity_addition_new and qc_movement_parts and topic == qc_topic:
                    target_parts = movement_event_action_parts(topic, old_event)
                    if target_parts:
                        target_quantity, target_adjunct, target_bare = split_event_action_quantity(target_parts[0])
                        input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_movement_parts[0])
                        input_time = event_time_prefix(qc_event)
                        same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                        combined_adjunct = target_adjunct + target_bare
                        if (
                            same_time and correction_action_matches(qc_movement_parts[1], target_parts[1])
                            and not target_quantity
                            and input_quantity and not input_bare
                            and (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) or LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity))
                            and (not input_adjunct or input_adjunct == combined_adjunct)
                        ):
                            polarity_addition_new = quantity_corrected_movement_event(old_event, combined_adjunct, input_quantity, topic, qc_movement_parts[1])
                if not polarity_addition_new and qc_suru_parts and topic == qc_topic:
                    target_parts = suru_event_action_parts(topic, old_event)
                    if target_parts:
                        target_quantity, target_adjunct, target_bare = split_event_action_quantity(target_parts[0])
                        input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_suru_parts[0])
                        input_time = event_time_prefix(qc_event)
                        same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                        combined_adjunct = target_adjunct + target_bare
                        if (
                            same_time and correction_action_matches(qc_suru_parts[1], target_parts[1])
                            and not target_quantity
                            and input_quantity and not input_bare
                            and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity)
                            and (not input_adjunct or input_adjunct == combined_adjunct)
                        ):
                            polarity_addition_new = quantity_corrected_movement_event(old_event, combined_adjunct, input_quantity, topic, qc_suru_parts[1])
                if not polarity_addition_new:
                    target_object_parts = object_event_action_parts(topic, old_event)
                    if target_object_parts:
                        target_quantity, target_action_adjunct, target_bare = split_event_action_quantity(target_object_parts[1])
                        input_quantity = input_adjunct = input_bare = input_prefix_bare = ""
                        input_topic_ok = False
                        if qc_object_duration_parts:
                            _qc_object_parts, input_quantity, input_adjunct, input_bare = qc_object_duration_parts
                            input_topic_ok = True
                        elif qc_parts:
                            input_quantity, input_adjunct, input_prefix_bare = split_event_action_quantity(qc_parts[0])
                            input_bare = qc_parts[1]
                            input_topic_ok = not input_prefix_bare
                        input_time = event_time_prefix(qc_event)
                        same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                        if (
                            input_topic_ok and same_time and correction_action_matches(input_bare, target_bare)
                            and not target_quantity and not target_action_adjunct
                            and input_quantity
                            and (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) or LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity))
                            and (not input_adjunct or input_adjunct == target_object_parts[0])
                        ):
                            polarity_addition_new = quantity_corrected_object_event(topic, old_event, target_object_parts[0], input_quantity, input_bare)
                if polarity_addition_new and polarity_addition_new != old_event:
                    return "event_rewrite", topic, old_event, polarity_addition_new, target_date
            old_positive_movement_parts = positive_movement_quantity_event_parts(topic, old_event) if topic and old_event and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1 else None
            if old_positive_movement_parts and qc_movement_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_positive_movement_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_movement_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = correction_action_matches(qc_movement_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                same_quantity_class = (
                    (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(old_quantity))
                    or (LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity) and LENGTH_QUANTITY_FULL_RE.fullmatch(old_quantity))
                )
                if (
                    same_time and same_action and adjunct_ok and same_quantity_class
                    and input_quantity and input_quantity != old_quantity and not input_bare
                ):
                    new_event = quantity_corrected_movement_event(old_event, old_adjunct, input_quantity, topic, qc_movement_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_positive_object_parts = positive_duration_quantity_object_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_positive_object_parts:
                _old_object_parts, old_quantity, old_adjunct, old_bare = old_positive_object_parts
                input_quantity = input_adjunct = input_bare = input_prefix_bare = ""
                topic_ok = False
                if qc_object_duration_parts:
                    _qc_object_parts, input_quantity, input_adjunct, input_bare = qc_object_duration_parts
                    topic_ok = topic == qc_topic
                elif qc_parts:
                    input_quantity, input_adjunct, input_prefix_bare = split_event_action_quantity(qc_parts[0])
                    input_bare = qc_parts[1]
                    topic_ok = True
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = correction_action_matches(input_bare, old_bare)
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    topic_ok and same_time and same_action and adjunct_ok
                    and input_quantity and input_quantity != old_quantity
                    and not input_prefix_bare
                    and same_quantity_unit_class(input_quantity, old_quantity)
                ):
                    new_event = quantity_corrected_object_event(topic, old_event, old_adjunct, input_quantity, input_bare)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_positive_parts = (positive_length_quantity_event_parts(topic, old_event) or positive_duration_quantity_event_parts(topic, old_event)) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_positive_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_positive_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = correction_action_matches(qc_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and not input_bare
                    and same_quantity_unit_class(input_quantity, old_quantity)
                ):
                    new_event = quantity_corrected_intransitive_event(old_event, old_adjunct, input_quantity, qc_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_positive_suru_parts = positive_duration_quantity_suru_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_positive_suru_parts and qc_suru_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_positive_suru_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_suru_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = correction_action_matches(qc_suru_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and input_quantity != old_quantity
                    and not input_bare
                    and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity)
                ):
                    # suru shape mirrors the movement constructor: time+adjunct+quantity+topic+action
                    new_event = quantity_corrected_movement_event(old_event, old_adjunct, input_quantity, topic, qc_suru_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
    quantity_correction_write = parse_event_write(raw_rest)
    if quantity_correction_write and not valid_quantity_write(quantity_correction_write[1]):
        quantity_correction_write = None
    qc_suru_time = event_time_prefix(raw_rest)
    qc_suru_quantity, qc_suru_adjunct, qc_suru_action = split_event_action_quantity(raw_rest[len(qc_suru_time):])
    if not qc_suru_quantity or qc_suru_action not in ("した", "しました") or malformed_quantity_numeral(qc_suru_quantity):
        qc_suru_quantity = ""
    quantity_correction_positive = quantity_correction_write and not event_is_negative(quantity_correction_write[1]) and not event_is_future(quantity_correction_write[1])
    if quantity_correction_positive or qc_suru_quantity:
        if quantity_correction_positive:
            qc_topic, qc_event = quantity_correction_write
            qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
            qc_object_parts = object_event_action_parts(qc_topic, qc_event)
            qc_suru_parts = suru_event_action_parts(qc_topic, qc_event)
            qc_movement_parts = movement_event_action_parts(qc_topic, qc_event)
        else:
            qc_topic, qc_event = None, raw_rest
            qc_parts = qc_object_parts = qc_suru_parts = qc_movement_parts = None
        if (qc_parts or qc_object_parts or qc_suru_parts or qc_movement_parts or qc_suru_quantity) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
            topic, old_event, target_date = bare_correction_target()
            old_object_parts = object_event_action_parts(topic, old_event) if topic and old_event and not event_is_negative(old_event) and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1 else None
            if old_object_parts:
                target_quantity, target_action_adjunct, target_action = split_event_action_quantity(old_object_parts[1])
                if qc_object_parts:
                    input_quantity, input_action_adjunct, input_bare = split_event_action_quantity(qc_object_parts[1])
                    input_adjunct = qc_object_parts[0]
                    input_action = input_bare
                    input_prefix_bare = ""
                    topic_ok = qc_topic == topic
                elif qc_parts:
                    input_quantity, input_adjunct, input_prefix_bare = split_event_quantity_prefix(qc_parts[0])
                    input_action = qc_parts[1]
                    input_action_adjunct = ""
                    topic_ok = True
                elif qc_suru_quantity:
                    input_quantity, input_adjunct, input_action = qc_suru_quantity, qc_suru_adjunct, qc_suru_action
                    input_action_adjunct = input_prefix_bare = ""
                    topic_ok = True
                else:
                    input_quantity = input_adjunct = input_action = input_action_adjunct = input_prefix_bare = ""
                    topic_ok = False
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(input_action, target_action)
                adjunct_ok = not input_adjunct or input_adjunct == old_object_parts[0]
                if topic_ok and same_time and same_action and adjunct_ok and not input_prefix_bare and not input_action_adjunct and not target_action_adjunct:
                    new_event = None
                    if (
                        input_quantity and target_quantity and input_quantity != target_quantity
                        and DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity)
                        and DURATION_QUANTITY_FULL_RE.fullmatch(target_quantity)
                    ):
                        new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    elif input_quantity and not target_quantity and DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity):
                        new_event = quantity_corrected_object_event(topic, old_event, old_object_parts[0], input_quantity, input_action)
                    elif target_quantity and not input_quantity and DURATION_QUANTITY_FULL_RE.fullmatch(target_quantity):
                        new_event = quantity_corrected_object_event(topic, old_event, old_object_parts[0], "", input_action)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_parts = intransitive_event_action_parts(topic, old_event) if topic and old_event and not event_is_negative(old_event) and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1 else None
            old_negative_object_parts = negative_duration_quantity_object_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_object_parts:
                _old_object_parts, old_quantity, old_adjunct, old_bare = old_negative_object_parts
                qc_input_object_parts = duration_quantity_object_event_parts(qc_topic, qc_event) if qc_object_parts else None
                input_quantity = input_adjunct = input_action = input_prefix_bare = ""
                topic_ok = False
                if qc_input_object_parts:
                    _qc_input_parts, input_quantity, input_adjunct, input_action = qc_input_object_parts
                    topic_ok = topic == qc_topic
                elif qc_parts:
                    input_quantity, input_adjunct, input_prefix_bare = split_event_action_quantity(qc_parts[0])
                    input_action = qc_parts[1]
                    topic_ok = True
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = correction_action_matches(input_action, old_bare)
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    topic_ok and same_time and same_action and adjunct_ok
                    and input_quantity and not input_prefix_bare
                    and same_quantity_unit_class(input_quantity, old_quantity)
                ):
                    new_event = quantity_corrected_object_event(topic, old_event, old_adjunct, input_quantity, input_action)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_negative_parts = negative_length_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_parts and topic == qc_topic:
                old_parts, _old_quantity, old_adjunct = old_negative_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = correction_action_matches(qc_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and not input_bare
                    and LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity)
                ):
                    new_event = quantity_corrected_intransitive_event(old_event, old_adjunct, input_quantity, qc_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            if old_parts and topic == qc_topic:
                input_quantity, input_adjunct, input_bare = split_event_quantity_prefix(qc_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_quantity_prefix(old_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if same_time and same_action and adjunct_ok and not input_bare and not old_bare:
                    new_event = None
                    if (
                        input_quantity and old_quantity and input_quantity != old_quantity
                        and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(input_quantity)
                        and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(old_quantity)
                    ):
                        new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    elif input_quantity and not old_quantity and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(input_quantity):
                        new_event = quantity_corrected_intransitive_event(old_event, old_adjunct, input_quantity, qc_parts[1])
                    elif old_quantity and not input_quantity and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(old_quantity):
                        new_event = quantity_corrected_intransitive_event(old_event, old_adjunct, "", qc_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_suru_parts = suru_event_action_parts(topic, old_event) if topic and old_event and not event_is_negative(old_event) and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1 else None
            if old_suru_parts and qc_suru_parts and topic == qc_topic:
                input_quantity, input_adjunct, input_bare = split_event_quantity_prefix(qc_suru_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_quantity_prefix(old_suru_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_suru_parts[1], old_suru_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if same_time and same_action and adjunct_ok and not input_bare and not old_bare:
                    new_event = None
                    if (
                        input_quantity and old_quantity and input_quantity != old_quantity
                        and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(input_quantity)
                        and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(old_quantity)
                    ):
                        new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    elif input_quantity and not old_quantity and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(input_quantity):
                        new_event = quantity_corrected_movement_event(old_event, old_adjunct, input_quantity, topic, qc_suru_parts[1])
                    elif old_quantity and not input_quantity and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(old_quantity):
                        new_event = quantity_corrected_movement_event(old_event, old_adjunct, "", topic, qc_suru_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_movement_parts = movement_event_action_parts(topic, old_event) if topic and old_event and not event_is_negative(old_event) and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1 else None
            if old_movement_parts and qc_movement_parts and topic == qc_topic:
                input_quantity, input_adjunct, input_bare = split_event_quantity_prefix(qc_movement_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_quantity_prefix(old_movement_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_movement_parts[1], old_movement_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if same_time and same_action and adjunct_ok and not input_bare and not old_bare:
                    new_event = None
                    if (
                        input_quantity and old_quantity and input_quantity != old_quantity
                        and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(input_quantity)
                        and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(old_quantity)
                    ):
                        new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    elif input_quantity and not old_quantity and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(input_quantity):
                        new_event = quantity_corrected_movement_event(old_event, old_adjunct, input_quantity, topic, qc_movement_parts[1])
                    elif old_quantity and not input_quantity and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(old_quantity):
                        new_event = quantity_corrected_movement_event(old_event, old_adjunct, "", topic, qc_movement_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
    replacement = EVENT_REPLACEMENT_RE.fullmatch(rest)
    if replacement:
        return replacement_correction(replacement, replacement.group("positive"))
    compound = COMPOUND_CORRECTION_RE.fullmatch(rest)
    if compound:
        negative = EVENT_NEGATIVE_RE.fullmatch(compound.group("negative").strip())
        if negative:
            return replacement_correction(negative, compound.group("positive"))
    negative_write = parse_event_write(raw_rest)
    # explicit-time negative corrections only: a timeless negative has no target date here,
    # and taking this path would bypass timeless_negative_correction's date inference — the
    # correction then acked but left the positive memory intact (`いや、整理しなかった`)
    if negative_write and event_is_negative(negative_write[1]) and event_time_prefix(negative_write[1]):
        negative_topic, negative_event = negative_write
        positive_event = negative_correction_positive_candidate(negative_topic, negative_event)
        if positive_event:
            target_date = time_target_date(event_time_prefix(negative_event))
            return "delete_negative", negative_topic, positive_event, negative_event, target_date
    # discourse-adjacent bare correction BEFORE the timeless objectless scan: in crowded
    # memory the objectless stem-topic scan (`見なかった` probing index `見`) hijacks a
    # correction the user aimed at the just-written object event and silently rewrites an
    # unrelated objectless memory. the discourse target is the stronger signal; the timeless
    # scan stays as the fallback when no discourse-adjacent target matches
    bare_negative = bare_negative_correction(rest)
    if bare_negative:
        return bare_negative
    timeless = timeless_negative_correction(rest)
    if timeless:
        return timeless
    positive_inverse = positive_inverse_correction(rest)
    if positive_inverse:
        return positive_inverse
    match = EVENT_NEGATIVE_RE.fullmatch(rest)
    if not match:
        return None
    topic = match.group("topic")
    old_event = correction_candidates(topic, match.group("time") or "", correction_input_action(match), event_adjunct_from_match(match), group_semantic=True)
    if not old_event:
        return None
    target_date = time_target_date(match.group("time") or "") if match.group("time") else None
    return "delete", topic, old_event, target_date


def _delete_experience_event_record(topic, event, target_date=None):
    global DISCOURSE_LAST_EVENT, DISCOURSE_LAST_EVENT_DATE, DISCOURSE_LAST_EVENTS
    events = experience_index.get(topic, [])
    if event not in events:
        return False
    date_counts = event_date_counts(event)
    if target_date and target_date in date_counts and len(date_counts) > 1:
        date_counts = dict(date_counts)
        date_counts.pop(target_date)
        experience_index.setdefault(EVENT_DATE_KEY, {})[event] = date_counts
        experience_index.setdefault(EVENT_COUNT_KEY, {})[event] = sum(int(value) for value in date_counts.values())
        if DISCOURSE_LAST_EVENT == event and DISCOURSE_LAST_EVENT_DATE == target_date:
            remaining = sorted(date_counts)
            DISCOURSE_LAST_EVENT_DATE = remaining[-1] if remaining else None
        save_experience_index(experience_index)
        return True
    events.remove(event)
    if not events:
        experience_index.pop(topic, None)
    for extra_topic in list(experience_index):
        if extra_topic.startswith("__") or extra_topic == topic:
            continue
        extra_events = experience_index[extra_topic]
        if isinstance(extra_events, list) and event in extra_events:
            extra_events.remove(event)
            if not extra_events:
                experience_index.pop(extra_topic, None)
    experience_index.get(EVENT_COUNT_KEY, {}).pop(event, None)
    experience_index.get(EVENT_DATE_KEY, {}).pop(event, None)
    experience_index.get(EVENT_RANGE_KEY, {}).pop(event, None)
    order = experience_index.get(EVENT_ORDER_KEY, [])
    if event in order:
        order.remove(event)
    if DISCOURSE_LAST_EVENT == event:
        DISCOURSE_LAST_EVENT = order[-1] if order else None
        DISCOURSE_LAST_EVENT_DATE = None
    DISCOURSE_LAST_EVENTS = [candidate for candidate in DISCOURSE_LAST_EVENTS if candidate != event]
    save_experience_index(experience_index)
    return True


def delete_experience_event(topic, event, target_date=None):
    group = semantic_past_event_group(topic, event)
    if not group:
        return False
    deleted = False
    for grouped_event in list(group):
        deleted = _delete_experience_event_record(topic, grouped_event, target_date) or deleted
    return deleted


MAX_EVENTS_PER_RESPONSE = 5
MAX_EVENT_ANSWER_TOKENS = int(os.environ.get("MAX_EVENT_ANSWER_TOKENS", "120"))
EVENT_ORDER_KEY = "__order__"
EVENT_COUNT_KEY = "__counts__"
EVENT_DATE_KEY = "__dates__"
DISCOURSE_LAST_EVENT = None
DISCOURSE_LAST_EVENT_DATE = None
DISCOURSE_LAST_TIME_WORD = None
DISCOURSE_LAST_EVENTS = []
DISCOURSE_FRAME_SOURCE = None
DISCOURSE_FRAME_ADJACENT = False
# single-message client chain state: history-less requests cannot scan back, so continuity is
# tracked across requests in module state (single-user server — see handler comment)
DISCOURSE_SM_PREV = None
DISCOURSE_SM_PREV_WRITE = None
DISCOURSE_SM_CHAIN = False
DISCOURSE_SM_DEPTH = 0
DISCOURSE_WRITE_ADJACENT_EVENT = None
DISCOURSE_LAST_CORRECTED_EVENT = None
DISCOURSE_LAST_FAVORITE_KEY = None


def event_count(event):
    return int(experience_index.get(EVENT_COUNT_KEY, {}).get(event, 1))


def event_date_counts(event):
    raw = experience_index.get(EVENT_DATE_KEY, {}).get(event, {})
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, list):
        if len(raw) == 1:
            return {raw[0]: event_count(event)}
        return {day: 1 for day in raw}
    return {}


def event_count_on_date(event, target_date):
    if not target_date:
        return event_count(event)
    return int(event_date_counts(event).get(target_date, 1))


def set_event_count(event, count, target_date=None):
    counts = experience_index.setdefault(EVENT_COUNT_KEY, {})
    date_counts = event_date_counts(event).copy()
    if target_date and date_counts:
        if count <= 0:
            date_counts.pop(target_date, None)
        else:
            date_counts[target_date] = count
        if date_counts:
            experience_index.setdefault(EVENT_DATE_KEY, {})[event] = date_counts
            counts[event] = sum(int(value) for value in date_counts.values())
        else:
            experience_index.get(EVENT_DATE_KEY, {}).pop(event, None)
            counts[event] = 0
        return
    counts[event] = count
    if len(date_counts) == 1:
        only_date = next(iter(date_counts))
        date_counts[only_date] = count
        experience_index.setdefault(EVENT_DATE_KEY, {})[event] = date_counts


def counted_event_text(event, count=None):
    count = event_count(event) if count is None else count
    if event_is_future(event) or event_is_negative(event):
        return event
    time_word = event_time_prefix(event)
    rest = event[len(time_word):]
    count_prefix = str(count) + "回" if count > 1 else ""
    topic = topic_for_event(event)
    match = re.fullmatch(r"(?P<topic>[^を]{1,15})を(?P<action>.+)", rest)
    if match:
        quantity, adjunct, bare_action = split_event_action_quantity(match.group("action"))
        quantity_prefix = quantity if quantity and not count_quantity_value(quantity) else ""
        return time_word + match.group("topic") + "を" + adjunct + count_prefix + quantity_prefix + bare_action
    if topic:
        movement = movement_event_action_parts(topic, event)
        if movement:
            prefix, particle_action = movement
            _surface_count, prefix = split_trailing_count_quantity(prefix)
            particle = "から" if particle_action.startswith("から") else particle_action[0]
            action = particle_action[len(particle):]
            return time_word + prefix + topic + particle + count_prefix + action
        suru = suru_event_action_parts(topic, event)
        if suru:
            prefix, action = suru
            _surface_count, prefix = split_trailing_count_quantity(prefix)
            return time_word + prefix + count_prefix + topic + action
        intransitive = intransitive_event_action_parts(topic, event)
        if intransitive:
            prefix, action = intransitive
            _surface_count, prefix = split_trailing_count_quantity(prefix)
            return time_word + prefix + count_prefix + action
    if count <= 1:
        return event
    for action in sorted(EVENT_INTRANSITIVE_ACTION_TOPICS, key=len, reverse=True):
        if rest.endswith(action):
            return time_word + rest[:-len(action)] + count_prefix + action
    movement = re.fullmatch(r"(?P<head>.+(?:から|に|へ))(?P<action>" + MOVEMENT_VERB_PAST + r")", rest)
    if movement:
        return time_word + movement.group("head") + count_prefix + movement.group("action")
    return event + "（" + str(count) + "回）"


def relative_time_for_date(event, day):
    prefix = event_time_prefix(event)
    try:
        future_event = event_is_future(event)
        relative_prefix = bool(prefix and day_offset(prefix) is not None)
        if prefix and (future_event or relative_prefix) and time_target_date(prefix, future=future_event) == day:
            return prefix
        delta = (current_date() - date.fromisoformat(day)).days
    except ValueError:
        return prefix
    if delta == 0:
        return "今日"
    if delta < 0:
        future_delta = -delta
        if future_delta == 1:
            return "明日"
        if future_delta == 2:
            return "明後日"
        return str(future_delta) + "日後"
    if delta == 1:
        return "昨日"
    return str(delta) + "日前"


def event_occurrences(event):
    date_counts = event_date_counts(event)
    if not date_counts:
        return [(event_time_prefix(event), event_count(event), event)]
    return [
        (relative_time_for_date(event, day), int(count), event)
        for day, count in sorted(date_counts.items())
        if int(count) > 0
    ]


def event_has_upcoming_occurrence(event):
    today = current_date().isoformat()
    if any(day >= today for day in stored_event_dates(event)):
        return True
    event_range = experience_index.get(EVENT_RANGE_KEY, {}).get(event)
    if event_range and event_range[1] >= today:
        return True
    # undated future events (timeless obligations like `牛乳買わなきゃ`) carry no completion
    # evidence — there is no completion machinery — so they stay pending indefinitely
    return not stored_event_dates(event) and not event_range


def occurrence_past_reference(event, time_word):
    today = current_date().isoformat()
    # stored date metadata is authoritative: bare month-day surfaces re-infer toward the past
    # (`12月18日` -> 2025) and future plans rendered as `予定でした` — a tense lie
    stored = sorted(stored_event_dates(event))
    if stored:
        if len(stored) > 1:
            # recurring events: match the occurrence's own month-day against each stored date
            for day in stored:
                mm, dd = int(day[5:7]), int(day[8:10])
                if time_word in (str(mm) + "月" + str(dd) + "日", str(mm) + "月" + str(dd).zfill(2) + "日"):
                    return day < today
        return stored[-1] < today
    target = time_target_date(time_word)
    if target:
        return target < today
    date_range = time_range(time_word)
    if not date_range and event_time_prefix(event) == time_word:
        date_range = experience_index.get(EVENT_RANGE_KEY, {}).get(event)
        if isinstance(date_range, list):
            date_range = tuple(date_range)
    if date_range:
        return date_range[1] < today
    return True



def compressed_listing_text(rows):
    order = experience_order()
    ordered = sorted(rows, key=lambda row: order.index(row) if row in order else -1)
    full = chr(10).join(ordered) + "。"
    if len(ordered) <= MAX_EVENTS_PER_RESPONSE or len(encode(full)) <= MAX_EVENT_ANSWER_TOKENS:
        return full
    return str(len(ordered)) + "件の記録があります。" + chr(10) + chr(10).join(ordered[-MAX_EVENTS_PER_RESPONSE:]) + "。"


def compressed_event_phrases(topic, events):
    groups = {}
    for event in events:
        rest = event[len(event_time_prefix(event)):]
        prefix = topic + "を"
        object_frame = rest.startswith(prefix)
        action = rest[len(prefix):] if object_frame else event
        for time_word, count, base_event in event_occurrences(event):
            groups.setdefault((object_frame, action), []).append((time_word, count, base_event))
    phrases = []
    for (object_frame, action), items in groups.items():
        if object_frame and len(items) > 1 and all(time_word for time_word, _, _ in items) and all(count == 1 for _, count, _ in items):
            phrases.append("・".join(time_word for time_word, _, _ in items) + "に" + topic + "を" + action)
        else:
            phrases.extend(
                status_retimed_event_text(
                    event,
                    time_word,
                    count,
                    future_query=False,
                    past_reference=occurrence_past_reference(event, time_word),
                )
                for time_word, count, event in items
            )
    return phrases


def canonical_event_text(topic, events, subject_query=None):
    events = without_duplicate_past_surfaces(without_duplicate_future_surfaces(without_confirmed_future_plans(topic, events)), topic)
    subject_text = subject_query + "の" if subject_query else ""
    prompt = f"ユーザー: {subject_text}{topic}の経験は？" + chr(10) + "応答: "
    all_answer = "\n".join(compressed_event_phrases(topic, events)) + "。"
    full_text = prompt + all_answer + "◆" + chr(10)
    if len(events) <= MAX_EVENTS_PER_RESPONSE or len(encode(full_text)) <= MAX_EVENT_ANSWER_TOKENS:
        return full_text
    shown_events = events[-MAX_EVENTS_PER_RESPONSE:]
    answer = str(len(events)) + "件の記録があります。\n" + "\n".join(compressed_event_phrases(topic, shown_events)) + "。"
    return prompt + answer + "◆" + chr(10)


def experience_order():
    order = experience_index.setdefault(EVENT_ORDER_KEY, [])
    known = set(order)
    for topic, topic_events in experience_index.items():
        if topic.startswith("__"):
            continue
        for event in topic_events:
            if event not in known:
                order.append(event)
                known.add(event)
    return order



def bare_action_for_event(topic, event):
    rest = event[len(event_time_prefix(event)):]
    prefix = topic + "を"
    action = rest[len(prefix):] if rest.startswith(prefix) else rest
    _adjunct, bare_action = split_event_adjunct(action)
    return bare_action


def stored_event_dates(event):
    dates = set(event_date_counts(event))
    if dates:
        return dates
    write_date = event_write_date(event)
    return {write_date} if write_date else set()




def godan_past_forms(base):
    # exact euphony for unambiguous non-る godan endings; final 行く stays irregular in compounds
    if len(base) < 2:
        return ()
    root, ending = base[:-1], base[-1]
    if ending == "う":
        return root + "った", root + "いました"
    if ending == "つ":
        return root + "った", root + "ちました"
    if ending == "く":
        casual = root + ("った" if base.endswith("行く") else "いた")
        return casual, root + "きました"
    if ending == "ぐ":
        return root + "いだ", root + "ぎました"
    if ending == "す":
        return root + "した", root + "し" + "ました"
    if ending == "ぬ":
        return root + "んだ", root + "に" + "ました"
    if ending == "ぶ":
        return root + "んだ", root + "び" + "ました"
    if ending == "む":
        return root + "んだ", root + "み" + "ました"
    return ()


def polite_godan_past_forms(stem):
    if len(stem) < 2:
        return ()
    ending = stem[-1]
    dictionary_ending = {"い": "う", "き": "く", "ぎ": "ぐ", "ち": "つ", "び": "ぶ", "み": "む", "に": "ぬ"}.get(ending)
    if not dictionary_ending:
        return ()
    return godan_past_forms(stem[:-1] + dictionary_ending)


def future_plan_action_matches(plan_action, actual_action):
    stem = None
    if plan_action.endswith("予定"):
        base = plan_action[:-2]
        godan_forms = godan_past_forms(base)
        if godan_forms:
            return actual_action in godan_forms
        if base.endswith("する"):
            stem = base[:-2]
        elif base.endswith("る"):
            stem = base[:-1]
    elif plan_action.endswith("ます"):
        stem = plan_action[:-2]
        if actual_action in polite_godan_past_forms(stem):
            return True
        if stem.endswith("り") and actual_action == stem[:-1] + "った":
            return True
    if not stem or not actual_action.startswith(stem):
        return False
    # shortcut: compounds and negatives are not inferred; unmapped stems use exact surface suffixes only
    return actual_action[len(stem):] in ("た", "ました", "しました", "した", "んだ", "いた", "った", "だ")


def future_plan_confirmed(topic, plan):
    if not event_is_future(plan):
        return False
    plan_action = bare_action_for_event(topic, plan)
    plan_dates = stored_event_dates(plan)
    if not plan_action or not plan_dates:
        return False
    for event in experience_index.get(topic, []):
        if event == plan or event_is_future(event) or not plan_dates.intersection(stored_event_dates(event)):
            continue
        action = bare_action_for_event(topic, event)
        if future_plan_action_matches(plan_action, action):
            return True
    return False


def without_confirmed_future_plans(topic, events):
    return [event for event in events if not future_plan_confirmed(topic, event)]


def future_action_compare_key(action):
    # shortcut: only unambiguous suru/ichidan/polite stems normalize; godan -ru/-ri pairs stay distinct
    if action.endswith("予定"):
        base = action[:-2]
        if base.endswith("する"):
            return base[:-2] + "し"
        if base.endswith("る"):
            return base[:-1]
    if action.endswith("ます"):
        return action[:-2]
    return None


MOVEMENT_FUTURE_ACTION_KEYS = {
    "行ってくる予定": "行ってき", "行ってきます": "行ってき",
    "行く予定": "行き", "行きます": "行き",
    "来る予定": "来", "来ます": "来",
    "帰る予定": "帰り", "帰ります": "帰り",
    "向かう予定": "向かい", "向かいます": "向かい",
    "寄る予定": "寄り", "寄ります": "寄り",
    "着く予定": "着き", "着きます": "着き",
    "乗る予定": "乗り", "乗ります": "乗り",
    "会う予定": "会い", "会います": "会い",
    "入る予定": "入り", "入ります": "入り",
}


def movement_future_surface_parts(topic, event):
    rest = event[len(event_time_prefix(event)):]
    for particle in ("に", "へ", "から"):
        marker = topic + particle
        topic_index = rest.rfind(marker)
        if topic_index < 0:
            continue
        action = rest[topic_index + len(marker):]
        action_key = MOVEMENT_FUTURE_ACTION_KEYS.get(action)
        if action_key:
            return rest[:topic_index], particle, action_key
    return None


def suru_future_surface_parts(topic, event):
    rest = event[len(event_time_prefix(event)):]
    for action in ("する予定", "します"):
        if not rest.endswith(action):
            continue
        stem = rest[:-len(action)]
        if stem.endswith(topic):
            return stem[:-len(topic)], "し"
    return None


def intransitive_future_surface_parts(topic, event):
    rest = event[len(event_time_prefix(event)):]
    for action in sorted(EVENT_INTRANSITIVE_FUTURE_ACTION_KEYS, key=len, reverse=True):
        if rest.endswith(action) and EVENT_INTRANSITIVE_FUTURE_ACTION_KEYS[action] == topic:
            return rest[:-len(action)], EVENT_INTRANSITIVE_FUTURE_ACTION_KEYS[action]
    return None


def future_surface_key(event):
    if not event_is_future(event):
        return None
    rest = event[len(event_time_prefix(event)):]
    dates = frozenset(stored_event_dates(event))
    if not dates:
        return None
    match = re.match(r"^(?P<topic>[^を]{1,15})を(?P<action>.+)", rest)
    if match:
        action = match.group("action")
        action_key = future_action_compare_key(action)
        if not action_key:
            return None
        quantity, adjunct, bare_action = split_event_action_quantity(action)
        if bare_action in ("する予定", "します") and future_action_compare_key(bare_action) == "し":
            return "suru", match.group("topic"), dates, adjunct + quantity, "し"
        return match.group("topic"), dates, action_key
    topic = topic_for_event(event)
    if not topic:
        return None
    movement = movement_future_surface_parts(topic, event)
    if movement:
        modifier, particle, action_key = movement
        return "movement", topic, dates, modifier, particle, action_key
    suru = suru_future_surface_parts(topic, event)
    if suru:
        modifier, action_key = suru
        return "suru", topic, dates, modifier, action_key
    intransitive = intransitive_future_surface_parts(topic, event)
    if intransitive:
        modifier, action_key = intransitive
        return "intransitive", topic, dates, modifier, action_key
    return None

def without_duplicate_future_surfaces(events):
    latest = {}
    order = {event: index for index, event in enumerate(experience_order())}
    for position, event in enumerate(events):
        key = future_surface_key(event)
        if key is None:
            continue
        rank = (order.get(event, -1), position)
        if key not in latest or rank > latest[key][0]:
            latest[key] = (rank, event)
    keep = {event for _rank, event in latest.values()}
    return [event for event in events if future_surface_key(event) is None or event in keep]


def negative_past_action_surface_match(action_a, action_b):
    def polite_matches(polite, casual):
        if not polite.endswith("ませんでした") or not casual.endswith("なかった"):
            return False
        stem = polite[:-len("ませんでした")]
        if casual == stem + "なかった":
            return True
        if stem.endswith("き") and stem[:-1].endswith(("て", "で")) and casual == stem[:-1] + "こなかった":
            return True
        negative_ending = POLITE_NEGATIVE_GODAN_ENDINGS.get(stem[-1:] or "")
        return bool(negative_ending and casual == stem[:-1] + negative_ending + "なかった")

    return polite_matches(action_a, action_b) or polite_matches(action_b, action_a)


def teform_to_past(te):
    if te.endswith("て"):
        return te[:-1] + "た"
    if te.endswith("で"):
        return te[:-1] + "だ"
    return None


def tekita_base_action(action):
    # `行ってきた` confirms `行った` — the completive carries the movement. conversion from the
    # te-form is mechanical (`買って`→`買っ`+`た`), so this is safe beyond the movement lexicon;
    # the shimau transform already relies on the same sound conversion
    for suffix in ("きました", "きた"):
        if action.endswith(suffix):
            te = action[:-len(suffix)]
            if te in MOVEMENT_TE_TO_PAST:
                return MOVEMENT_TE_TO_PAST[te]
            past = teform_to_past(te)
            if past and len(te) >= 2:
                return past
    return action


POTENTIAL_TO_PLAIN_PAST = {
    "取れた": "取った", "とれた": "取った", "行けた": "行った", "いけた": "行った",
    "買えた": "買った", "見れた": "見た", "見られた": "見た", "寝られた": "寝た",
    "寝れた": "寝た", "食べられた": "食べた", "食べれた": "食べた", "飲めた": "飲んだ",
    "読めた": "読んだ", "書けた": "書いた", "会えた": "会った", "帰れた": "帰った",
    "作れた": "作った", "乗れた": "乗った", "入れた": "入った",
    "聞けた": "聞いた", "聴けた": "聞いた", "泳げた": "泳いだ", "走れた": "走った",
    "遊べた": "遊んだ", "話せた": "話した", "送れた": "送った",
}


def potential_base_action(action):
    polite = action.endswith("ました")
    core = action[:-3] + "た" if polite else action
    plain = POTENTIAL_TO_PLAIN_PAST.get(core)
    if not plain:
        return action
    if polite:
        return plain[:-1] + "ました"
    return plain


def progressive_base_action(action):
    # `見ていた`/`読んでいた` progressive-past: the underlying occurrence is the same event as
    # the simple past, and the echo always carries the verbatim surface — normalization only
    # affects matching, never what the user is told. limited to the long forms: no plain-past
    # verb ends in ていた/でいた, so this cannot corrupt same-form matching. the contracted
    # forms てた/でた collide with plain pasts of て/で-stem verbs (`出た`/`立てた`) and stay out
    for aux, ending in (("ていました", "ました"), ("でいました", "ました"), ("ていた", "た"), ("でいた", "だ")):
        if action.endswith(aux):
            return action[:-len(aux)] + ending
    # suru progressive contractions (`してた`/`してる`/`している`): し is the suru stem and no
    # plain-past verb ends in してた — zero collision, unlike the Xてた object-verb case where
    # te-stem ichidan plain pasts (`捨てた`) are indistinguishable. cross-aspect matching is
    # truthful: the echo surfaces the verbatim memory either way
    for aux in ("していました", "していた", "しています", "している", "してた", "してる"):
        if action.endswith(aux):
            return "した"
    return action


def shimau_base_action(action):
    for aux, ending in (("てしまった", "た"), ("でしまった", "だ"), ("てしまいました", "た"), ("でしまいました", "だ")):
        if action.endswith(aux):
            return action[:-len(aux)] + ending
    return action


def excess_base_past_forms(action):
    stem = None
    for aux in ("すぎました", "過ぎました", "すぎた", "過ぎた"):
        if action.endswith(aux):
            stem = action[:-len(aux)]
            break
    if not stem:
        return ()
    forms = [stem + "た", stem + "ました"]
    forms.extend(polite_godan_past_forms(stem))
    if stem.endswith("り"):
        forms.append(stem[:-1] + "った")
    return tuple(dict.fromkeys(forms))


def past_action_surface_match(action_a, action_b):
    for particle in ("から", "に", "へ"):
        if action_a.startswith(particle) or action_b.startswith(particle):
            if not action_a.startswith(particle) or not action_b.startswith(particle):
                return False
            return past_action_surface_match(action_a[len(particle):], action_b[len(particle):])
    action_a = potential_base_action(shimau_base_action(progressive_base_action(tekita_base_action(action_a))))
    action_b = potential_base_action(shimau_base_action(progressive_base_action(tekita_base_action(action_b))))
    if action_a == action_b:
        return True

    def polite_matches(polite, casual):
        if not polite.endswith("ました"):
            return False
        stem = polite[:-3]
        if casual == stem + "た":
            return True
        if casual in polite_godan_past_forms(stem):
            return True
        return bool(stem.endswith("り") and casual == stem[:-1] + "った")

    return (
        polite_matches(action_a, action_b)
        or polite_matches(action_b, action_a)
        or negative_past_action_surface_match(action_a, action_b)
    )


def object_event_action_parts(topic, event):
    rest = event[len(event_time_prefix(event)):]
    # clock adjunct between time and object (`昨日10時に手袋を買った`): the clock is extra
    # precision on the same event — stripping it here lets plain queries reach clocked
    # memories instead of denying them, while 何時-queries still read the verbatim surface
    rest = re.sub(r"^(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?に", "", rest)
    prefix = topic + "を"
    if not topic:
        return None
    if rest.startswith(prefix):
        return split_event_adjunct(rest[len(prefix):])
    # modifier-prefixed objects (`推しのCDを`/`新しいゲームを`/`クリスマスプレゼントを`): the
    # modifier is not object identity — extract through any particle-free noun run. the
    # retrieval layer suffix-matches these keys, the filter must agree or it empties the
    # result into a lying denial
    modifier = re.match(r"^[^をはがにへでと？\s、。]{1,12}?" + re.escape(prefix), rest)
    if modifier:
        return split_event_adjunct(rest[len(modifier.group(0)):])
    return None


# canonical occurrence surfaces (`桜が咲いた`/`試験に受かった`) — shared by the write frame
# and the yes/no query derivation. keyed by surface verb, not by EVENT_INTRANSITIVE_ACTION_TOPICS:
# those keys are verb-stem topics (`疲れ`), while occurrences index under the noun (`桜`)
OCCURRENCE_SURFACE_ACTIONS = ("遅れてた", "遅れていた", "止まってた", "止まっていた", "壊れてた", "壊れていた", "消えてた", "消えていた", "降ってた", "降っていた", "やんでた", "積もってた", "鳴ってた", "吹いてた", "咲いた", "咲きました", "終わった", "終わりました", "治った", "治りました", "生まれた", "生まれました", "死んだ", "死にました", "亡くなった", "亡くなりました", "なくなった", "なくなりました", "壊れた", "壊れました", "固まった", "固まりました", "乾いた", "乾きました", "遅れた", "遅れました", "落ちた", "落ちました", "消えた", "消えました", "止まった", "止まりました", "切れた", "切れました", "受かった", "受かりました", "間に合った", "間に合いました", "繋がった", "繋がりました", "勝った", "勝ちました", "負けた", "負けました", "下がった", "下がりました", "暮れた", "暮れました", "昇った", "昇りました", "解けた", "解けました", "凍った", "凍りました", "見えた", "見えました")
OCCURRENCE_ATTAINMENT_ACTIONS = ("受かった", "受かりました", "間に合った", "間に合いました")


def intransitive_event_action_parts(topic, event):
    stem_topic_validated = topic in EVENT_INTRANSITIVE_ACTION_TOPICS.values()
    rest = event[len(event_time_prefix(event)):]
    negative_actions = tuple(INTRANSITIVE_NEGATIVE_TO_POSITIVE)
    for action in sorted(tuple(EVENT_INTRANSITIVE_ACTION_TOPICS) + negative_actions + OCCURRENCE_SURFACE_ACTIONS, key=len, reverse=True):
        if rest.endswith(action):
            stem = rest[:-len(action)]
            # noun-topic occurrences canonicalize to `桜が咲いた`/`試験に受かった`: the stem is
            # topic+が (or +に for attainment). accepting exactly that form extends the verb-stem
            # topics without letting arbitrary wo-events ending in lookalike suffixes match
            positive_form = INTRANSITIVE_NEGATIVE_TO_POSITIVE.get(action, action)
            # quantity/amount infix leniency (`会費が3000円かかった`): cost extraction inserts
            # the amount pre-verb, so the stem is topic+が+amount rather than topic+が exactly
            occurrence_infix = re.fullmatch(
                re.escape(topic) + r"(?P<particle>が|に)(?:" + EVENT_NUMERIC_QUANTITY_CORE[3:-1] + r"|(?:[0-9]+|[一二三四五六七八九十])(?:万)?円)",
                stem,
            ) if stem.startswith(topic) else None
            occurrence_validated = positive_form in OCCURRENCE_SURFACE_ACTIONS and (
                stem == topic + "が" or (positive_form in OCCURRENCE_ATTAINMENT_ACTIONS and stem == topic + "に")
                or (occurrence_infix and occurrence_infix.group("particle") == "が")
                or (positive_form in OCCURRENCE_ATTAINMENT_ACTIONS and occurrence_infix and occurrence_infix.group("particle") == "に")
            )
            if stem_topic_validated or occurrence_validated:
                return stem, action
    return None


def suru_event_action_parts(topic, event):
    rest = event[len(event_time_prefix(event)):]
    for action in ("しました", "しませんでした", "しなかった", "していませんでした", "していなかった", "していない", "してない", "していました", "していた", "しています", "している", "してた", "してる", "した"):
        if not rest.endswith(action):
            continue
        stem = rest[:-len(action)]
        if stem.endswith(topic):
            return stem[:-len(topic)], action
    return None


def movement_event_action_parts(topic, event):
    rest = event[len(event_time_prefix(event)):]
    for particle in ("に", "へ", "から"):
        for action in MOVEMENT_PAST_ACTIONS + tuple(MOVEMENT_NEGATIVE_TO_POSITIVE) + ("行っていない", "行ってない", "帰っていない", "帰ってない"):
            suffix = topic + particle + action
            if rest.endswith(suffix):
                # keep the movement particle in the action key; different particles are not collapse-equivalent
                return rest[:-len(suffix)], particle + action
    return None


def semantic_event_action_parts(topic, event):
    return object_event_action_parts(topic, event) or intransitive_event_action_parts(topic, event) or suru_event_action_parts(topic, event) or movement_event_action_parts(topic, event)


def event_temporal_identity(event):
    dates = frozenset(stored_event_dates(event))
    if dates:
        return "dates", dates
    event_range = experience_index.get(EVENT_RANGE_KEY, {}).get(event) or time_range(event_time_prefix(event))
    if event_range:
        return "range", tuple(event_range)
    return None


def day_precision_time_prefix(time_word):
    canonical_time = canonical_time_word(time_word)
    return bool(
        canonical_time in ("昨日", "今日", "明日", "明後日")
        or re.fullmatch(r"[0-9]+日(?:前|後)", canonical_time)
        or re.fullmatch(ABSOLUTE_EVENT_DATE_PATTERN, canonical_time)
    )


def object_attributive_quantity(topic, event):
    if not topic:
        return ""
    rest = event[len(event_time_prefix(event)):]
    match = re.search(r"(?P<quantity>" + EVENT_NUMERIC_QUANTITY_CORE + r"|" + EVENT_ATTRIBUTIVE_MEASURE_CORE + r")の" + re.escape(topic) + r"を", rest)
    return match.group("quantity") if match else ""


def same_semantic_past_event(topic, event_a, event_b):
    if event_a == event_b or event_is_future(event_a) or event_is_future(event_b):
        return False
    # attributive object quantity is object identity (`2時間の映画` vs `3時間の映画`),
    # not interchangeable event duration; merging/replacing across it loses distinct events
    if object_attributive_quantity(topic, event_a) != object_attributive_quantity(topic, event_b):
        return False
    # counts are explicitly meaningful today; merging counted repetitions would lose user intent
    if event_count(event_a) != 1 or event_count(event_b) != 1:
        return False
    identity = event_temporal_identity(event_a)
    if identity is None or identity != event_temporal_identity(event_b):
        return False
    prefix_a = event_time_prefix(event_a)
    prefix_b = event_time_prefix(event_b)
    # 今日/今朝/さっき often resolve to the same date but carry different temporal granularity.
    # cross-prefix merges are allowed only between forms that are both whole-day precision
    if prefix_a != prefix_b and not (day_precision_time_prefix(prefix_a) and day_precision_time_prefix(prefix_b)):
        return False
    parts_a = semantic_event_action_parts(topic, event_a)
    parts_b = semantic_event_action_parts(topic, event_b)
    if not parts_a or not parts_b or parts_a[0] != parts_b[0]:
        return False
    return past_action_surface_match(parts_a[1], parts_b[1])


def without_duplicate_past_surfaces(events, topic=None):
    result = []
    for event in events:
        event_topic = topic or topic_for_event(event) or ""
        replacement = None
        for index, kept in enumerate(result):
            kept_topic = topic or topic_for_event(kept) or ""
            if event_topic == kept_topic and same_semantic_past_event(event_topic, event, kept):
                replacement = index
                break
        if replacement is None:
            result.append(event)
        else:
            result[replacement] = event
    return result


def event_compound_topics(event):
    topics = event_purpose_location_topics(event)
    for topic in _event_compound_topics_core(event):
        if topic not in topics:
            topics.append(topic)
    return topics


def event_purpose_location_topics(event):
    event = re.sub(r"^(" + EVENT_TIME_PATTERN + r")?(?:毎日|毎朝|毎晩|毎週|毎月)", lambda m: m.group(1) or "", event)
    # purpose-form movement (`映画を見に計測館に行った`) is indexed under the object (`映画`),
    # but the surface ASSERTS the destination visit — the purpose is uncertain, the going is
    # not. without the destination key `計測館の経験は？` denied a memory that exists
    # (write-ack lying). the echo carries the verbatim purpose surface either way
    topics = []
    movement_negative = "|".join(sorted(MOVEMENT_NEGATIVE_TO_POSITIVE, key=len, reverse=True))
    purpose_movement = re.search(
        r"を(?:" + "|".join(PURPOSE_MASU_STEMS) + r")(?:に|るため(?:に)?)(?P<dest>[^をはがにへでと、。]{1,15})(?:に|へ)(?:" + MOVEMENT_VERB_PAST + r"|" + movement_negative + r"|" + MOVEMENT_VERB_FUTURE + r"(?:予定)?)",
        event,
    )
    if purpose_movement:
        topics.append(purpose_movement.group("dest"))
    # location adjuncts (`計測館で映画を見た`/`計測館で泳いだ`): the event happened AT the place,
    # so the place is a truthful retrieval key — denying `計測館の経験は？` while the surface
    # asserts the location is write-ack lying. verb te-forms (`泳いで`/`遊んで`) end in い/ん
    # before で and are excluded; chain markers 後で/あとで likewise. instrumental で
    # (`ナイフで切った`) is indexed too — using the instrument is a truthful event about it
    # chained surfaces (`映画を見てから家で本を読んだ`) mix clauses: the loc regex cannot tell
    # clause boundaries and captures cross-boundary garbage (`見てから家`). chained events are
    # already reachable through their chained object topics — skip location extraction there
    # transfer recipients (`手紙を母に送った`/`土産を友達にあげた`): the surface asserts the
    # recipient's involvement, so the recipient is a truthful retrieval key — `母の経験は？`
    # denying the memory is write-ack lying. the lookahead restricts to transfer verb stems
    # (送/あげ/渡/伝え/届け/貸/売/教え/見せ), so movement destinations (`計測館に行った`) and
    # meeting targets (`母に会った`) never fire here. extraction is verb-anchored and precise,
    # so it runs BEFORE the chain skip — chained transfer surfaces (`手紙を母に送って映画を
    # 見た`) assert the recipient in their first clause as strongly as standalone ones.
    # captures still reject te/de fragments (`見て母`) since the charset cannot tell a chain
    # verb boundary from the noun
    for recipient in re.findall(r"([^をはがにへでと、。]{1,15})に(?=送|あげ|渡|伝え|届け|貸|売っ|教え|見せ)", event):
        recipient = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", recipient)
        if "て" in recipient or "で" in recipient:
            continue
        if recipient and recipient not in topics:
            topics.append(recipient)
    # nagara/zuni chains (`計測館で走りながら音楽を聞いた`) carry their place adjunct in the
    # same pre-stem slot as standalone events — the chain skip false-matches them because
    # `で+stem+ながら+object+を` fits the skip's loose shape, and the place is then never
    # extracted (write-ack lying). these surfaces are single-occurrence with one adjunct
    # zone, so location extraction is safe for them
    chain_parseable = EVENT_NAGARA_CHAIN_RE.fullmatch(event) or EVENT_ZUNI_CHAIN_RE.fullmatch(event)
    if not chain_parseable and re.search(r"(?:[てで](?:から)?|後(?:で)?|あと(?:で)?)、?[^を、。]{1,15}を", event):
        return topics
    # companion adjuncts (`映画を母と見た`/`母と計測館に行った`): the surface asserts the shared
    # activity, so the companion is a truthful retrieval key — `母の経験は？` denying the memory
    # is write-ack lying (person keys already exist in the design: `母が来た` keys 母)
    for comp in re.findall(r"(" + EVENT_COMPANION_CORE + r")と", event):
        if comp not in topics:
            topics.append(comp)
    for loc in re.findall(r"([^をはがにへでと、。]{1,15})で", event):
        # strip the fused time prefix (`昨日計測館で泳いだ` — no boundary separates them on the
        # canonical surface) and reject false positives: verb te-forms end in い/ん before で
        # (`泳いで`/`遊んで`), chain markers in 後/あと (`見た後で`). a candidate ending in ま is
        # the まで goal particle fused (`計測館まで` -> `計測館ま`) — place nouns ending in ま
        # (埼玉) are the rare casualty, the particle is systematic corruption
        loc = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", loc)
        if loc.endswith(("後", "あと")) or loc[-1:] in ("い", "ん", "ま"):
            continue
        if loc and loc not in topics:
            topics.append(loc)
    # generalized movement destination (`子供を連れて計測館に行った`/`傘を持って計測館に行った`):
    # the surface asserts the arrival at the destination regardless of what was transported —
    # indexing only the transported object denies `計測館の経験は？` a memory that exists.
    # recipient に (`母に送った`) never collides: transfer verbs are not movement verbs
    movement_terminal = "|".join(sorted(set((MOVEMENT_VERB_PAST + "|" + MOVEMENT_VERB_FUTURE).split("|")) | set(MOVEMENT_NEGATIVE_TO_POSITIVE), key=len, reverse=True))
    # require an object-を before the destination: without one the event IS a plain movement
    # whose primary key already is the destination — extracting it as a compound inverts the
    # primary/compound classification and topic_for_event can no longer tell which key owns
    # the event (the duration correction then targets the companion bucket and fails)
    dest_match = re.search(r"([^をはがにへでと、。]{1,15})(?:に|へ)(?:" + movement_terminal + r")(?:予定)?$", event)
    if dest_match and "を" not in event[:dest_match.start()]:
        dest_match = None
    if dest_match:
        # strip the transport te-form prefix — `連れて計測館`/`持って計測館` fuse into the capture
        # because the charset cannot tell verb boundary from noun
        dest = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", dest_match.group(1))
        dest = re.sub(r"^(?:連れて|つれて|持って|もって|乗って|押して|引いて)", "", dest)
        # strip the movement's own quantity adjunct (`3回計測館に行った` — the count belongs to
        # the going, not the place name) and reject captures spanning a chain boundary
        # (`映画を見て計測館に行った` — 見て is the first clause's verb, not part of the noun)
        dest = re.sub(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間半|時間|分間|分半|分|メートル|キロメートル|キロ|センチ|cm|mm|m)", "", dest)
        # purpose stems (`砕氷船を見に行かなかった` — the に is the purpose marker, not a
        # destination particle): the purpose branch owns those surfaces; a stem capture here
        # is the verb fragment `見`, never a place
        if dest in PURPOSE_MASU_STEMS:
            dest = ""
        if "て" in dest or "で" in dest or not dest:
            dest = ""
        if dest and dest not in topics:
            topics.append(dest)
    # goal/source movement adjuncts (`計測館まで歩いた`/`計測館から歩いた`): the surface asserts
    # the place as the walk's goal or origin — a truthful retrieval key either way. clocks and
    # chain markers (`見てから`/`これから`) are filtered; the てから marker is already excluded
    # because chained surfaces return above
    for goal in re.findall(r"([^をはがにへでと、。]{1,15}?)(?:まで|から)", event):
        goal = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", goal)
        if goal.endswith(("後", "あと", "これ", "それ", "あれ")) or re.fullmatch(r"(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃)?", goal):
            continue
        if goal and goal not in topics:
            topics.append(goal)
    return topics


def _event_compound_topics_core(event):
    # habitual surfaces lead with a freq word (`毎日母と映画を見た`) — like the time prefix it
    # is frame metadata, never part of any companion/place/topic noun. strip it for extraction
    # or the capture charsets fuse it into junk keys (`毎日母`)
    event = re.sub(r"^(" + EVENT_TIME_PATTERN + r")?(?:毎日|毎朝|毎晩|毎週|毎月)", lambda m: m.group(1) or "", event)
    # te-form chains like `昨日映画を見て本を読んだ` are one surface but multiple events.
    # index the full surface under each chained topic so no event is silently lost;
    # counts/dates stay single because the surface is one utterance
    # nagara background stems (`昨日走りながら音楽を聞いた`): simultaneous activities are both
    # asserted — without the stem key `走りの経験は？` denies a memory the surface states. the
    # stem belongs in the core because the surface is multi-event for correction guards
    # the nagara/zuni searches must run on the time-stripped rest: the capture charset
    # excludes と, so a time word containing it (`おととい`) can never be captured whole —
    # the match starts mid-word (`い映画`/`い走り`) and the post-capture time strip is
    # powerless because the prefix characters never made it into the capture. redated
    # surfaces hit this exactly: the redate rewrote the surface correctly but indexed it
    # under the phantom key
    compound_rest = event[len(event_time_prefix(event)):]
    nagara = re.search(r"([^をはがにへでと、。]{1,10})ながら[^を、。]{1,15}を", compound_rest)
    if nagara:
        stem = re.sub(r"^(?:" + EVENT_COMPANION_CORE + r")と", "", nagara.group(1))
        if stem and "て" not in stem and "で" not in stem:
            return [stem]
    # zuni negated objects (`昨日映画を見ずに寝た`): the surface asserts the non-occurrence of
    # the object action — `映画の経験は？` denying the memory is write-ack lying because the
    # echo carries the negative visibly on the verbatim surface
    zuni = re.search(r"([^をはがにへでと、。]{1,15})を[^を、。]{1,10}ずに", compound_rest)
    if zuni:
        negobj = re.sub(r"^(?:" + EVENT_COMPANION_CORE + r")と", "", zuni.group(1))
        if negobj:
            return [negobj]
    movement_object = re.search(r"(?:に|へ)(?:" + "|".join(MOVEMENT_TE_ACTIONS) + r")(?P<object>[^をはがにへでと、。]{1,15})を", event)
    if movement_object:
        # the early return bypasses every extraction below, so pre-movement adjuncts were never
        # indexed: `母と計測館に行って映画を見た` denied `母の経験は？` — write-ack lying. scan the
        # pre-movement segment for companion/place heads; the destination itself ends in に/へ
        # so it never matches these patterns
        mv_topics = [movement_object.group("object")]
        pre_segment = event[:movement_object.start()]
        pre_segment = re.sub(r"^(" + EVENT_TIME_PATTERN + r")", "", pre_segment)
        for mv_companion in re.findall(r"(" + EVENT_COMPANION_CORE + r")と", pre_segment):
            if mv_companion not in mv_topics:
                mv_topics.append(mv_companion)
        for mv_place in re.findall(r"([^をはがにへでとて、。]{1,10})で", pre_segment):
            if mv_place and mv_place + "で" not in ACTIVITY_TE_ACTIONS and mv_place not in mv_topics:
                mv_topics.append(mv_place)
        # mid-chain movement destination (`映画を見て計測館に行って本を読んだ`): the に/へ head
        # immediately before the movement verb is the destination — when the movement sits in
        # a non-first clause it never becomes the primary, so without this `計測館の経験は？`
        # denies a memory the surface asserts (write-ack lying). first-position destinations
        # are already the primary and dedupe harmlessly
        mv_dest = re.search(r"([^をはがにへでとて、。]{1,10})$", pre_segment)
        if mv_dest:
            mv_dest_head = re.sub(r"^(?:" + EVENT_COMPANION_CORE + r")と", "", mv_dest.group(1))
            mv_dest_head = re.sub(r"^(" + EVENT_TIME_PATTERN + r")", "", mv_dest_head)
            if mv_dest_head and mv_dest_head not in mv_topics:
                mv_topics.append(mv_dest_head)
        return mv_topics
    boundary = event.find("を")
    if boundary < 0:
        # 3+-clause intransitive chains (`泳いで走って寝た`): the fullmatch regexes below capture
        # only two-clause shapes — the tail pair wins while earlier clauses (泳ぎ) stay
        # unindexed behind the write ack (write-ack lying). scan every te-form clause first:
        # each asserts its activity, and a single hit is not a chain (progressives etc.)
        multi_chain_rest = re.sub(r"^(" + EVENT_TIME_PATTERN + r")", "", event)
        multi_chain_topics = []
        for multi_te, (multi_te_topic, _multi_te_past) in ACTIVITY_TE_ACTIONS.items():
            te_at = multi_chain_rest.find(multi_te)
            if 0 <= te_at < len(multi_chain_rest) - len(multi_te):
                if multi_te_topic not in multi_chain_topics:
                    multi_chain_topics.append(multi_te_topic)
        if len(multi_chain_topics) >= 2:
            for final_action, final_topic in EVENT_INTRANSITIVE_ACTION_TOPICS.items():
                if multi_chain_rest.endswith(final_action) and final_topic not in multi_chain_topics:
                    multi_chain_topics.append(final_topic)
                    break
            return multi_chain_topics
        # passive agent (`昨日母に褒められた`): the に-marked agent is a truthful involvement
        # key like recipients/companions — the surface asserts the mother did the praising, so
        # `母の経験は？` denying the memory is write-ack lying. movement destinations never end
        # in られた/された and object clauses never reach this branch (boundary<0)
        passive_agent = re.search(r"([^をはがにへでとて、。]{1,10})に[^を、。]{0,8}(?:られた|された|れた)(?:よね|よ|ね|の)?。?$", multi_chain_rest)
        if passive_agent:
            agent_head = passive_agent.group(1)
            agent_head = re.sub(r"^(" + EVENT_TIME_PATTERN + r")", "", agent_head)
            if agent_head:
                return [agent_head]
        movement_chain = EVENT_MOVEMENT_INTRANSITIVE_CHAIN_RE.fullmatch(event)
        if movement_chain:
            chain_topic = EVENT_INTRANSITIVE_ACTION_TOPICS.get(movement_chain.group("action"))
            return [chain_topic] if chain_topic and chain_topic != movement_chain.group("topic") else []
        activity_chain = EVENT_ACTIVITY_INTRANSITIVE_CHAIN_RE.fullmatch(event)
        if activity_chain:
            chain_topic = EVENT_INTRANSITIVE_ACTION_TOPICS.get(activity_chain.group("action"))
            first_topic = ACTIVITY_TE_ACTIONS[activity_chain.group("activity")][0]
            # return BOTH clause topics: the extraction cannot know which one the write picked
            # as primary — freq-led surfaces (`毎日泳いで寝た`) fall outside the chain write
            # frames and key on the FINAL verb, so the first-clause-only return left the
            # swimming unindexed and `泳ぎの経験は？` denied a memory the surface asserts
            # (write-ack lying). duplicates are impossible: the write path dedupes extras
            chain_both = []
            for chain_piece in (first_topic, chain_topic):
                if chain_piece and chain_piece not in chain_both:
                    chain_both.append(chain_piece)
            return chain_both
        return []
    action = event[boundary + 1:]
    main_topic = event[:boundary]
    main_topic = re.sub(r"^(" + EVENT_TIME_PATTERN + r")", "", main_topic)
    # noun-list coordination (`卵と牛乳とパンを買った`): the event is one shopping surface but
    # every element is a truthful retrieval key — without this the list fuses into a single
    # index key and `卵買った？` dead-ends (write-ack lying). a single と splits too: the
    # companion-first guard below is the disambiguation — `友達と映画` never splits because
    # 友達 is companion-like, while `卵と牛乳` has no companion reading and both elements are
    # objects of the same verb
    list_elements = []
    if main_topic.count("と") >= 1:
        elements = [element for element in main_topic.split("と") if element]
        if len(elements) >= 2 and all(not re.search(r"[でにへをがは、。]", element) for element in elements):
            if not re.match(r"^(?:" + EVENT_COMPANION_CORE + r")$", elements[0]):
                list_elements = elements
    # たり-listing chains (`映画を見たり本を読んだりした`): the たり/だり auxiliary is the same
    # clause connective as て/で — without it the second-listing object is never indexed and
    # `本の経験は？` denies a memory the surface states (write-ack lying). single-listing
    # surfaces (`映画を見たりした`) carry no second を so they never match
    raw_topics = re.findall(r"(?:[てで](?:から)?|後(?:で)?|あと(?:で)?|[ただ]り)、?([^を、。]{1,15})を", action)
    topics = []
    for topic in raw_topics:
        topic = re.sub(r"^(?:そのあと|その後|それから|そして)[、]?", "", topic)
        while True:
            companion = re.match(r"^(?:" + EVENT_COMPANION_CORE + r")と", topic)
            if not companion:
                break
            # the second-clause companion is a truthful involvement key like the recipient/
            # place heads below — `映画を見て母と本を読んだ` denying `母の経験は？` is write-ack
            # lying; stripping without indexing silently drops the companion
            if companion.group(0)[:-1] not in topics:
                topics.append(companion.group(0)[:-1])
            topic = topic[companion.end():]
        # place-で fusion (`計測館で見て本を読んだ`): the extraction regex matches at the place
        # particle too, so the candidate starts with the first clause's te-form verb (`見て本`)
        # and the true object is never indexed. objects never contain て — strip the leading
        # te-form fragment so the object behind it is recovered
        while True:
            te_prefix = re.match(r"^[^をはがにへでと、。]{1,10}て(?=[^をはがにへでと、。])", topic)
            if not te_prefix:
                break
            topic = topic[te_prefix.end():]
        # second-clause adjunct prefixes (`母に手紙`/`計測館で本`): the particle-marked prefix is
        # the clause's recipient/place adjunct, not part of the object noun. skipping the whole
        # candidate loses the true object (`手紙`/`本`) behind a write ack — write-ack lying.
        # strip the prefix so the object is extracted, and keep a で-place as its own truthful
        # key: location extraction is chain-skipped, so without this the second-clause place is
        # never indexed either
        # quantity-led chained objects (`見て3時間本を読んだ`): the quantity is the clause's
        # action adjunct, never part of the object noun — nouns don't start with quantities.
        # without stripping, the candidate fuses into a fake topic key (`3時間本`) behind a
        # write ack while the true object stays unindexed — write-ack corruption. same design
        # as the movement chain's quantity-led rejection, but stripping recovers the object
        topic = re.sub(r"^(?:[0-9０-９]+|[一二三四五六七八九十]+)(?:時間|分|回|メートル|センチ|m|cm|個|本|枚|人|杯|冊|度)", "", topic)
        while True:
            prefix = re.match(r"^([^をはがにへでと、。]{1,10})(に|で|へ)", topic)
            if not prefix or len(prefix.group(1)) + 1 >= len(topic):
                break
            head, particle = prefix.group(1), prefix.group(2)
            topic = topic[len(head) + 1:]
            # both particles mark truthful involvement: で is the clause's place (chain-skipped
            # from location extraction, so only indexed here) and に the recipient/benefactive
            # (`母に手紙を送った` — the verb-anchored recipient extraction only catches the
            # canonical object-first order, chains put the recipient first)
            if particle in ("で", "に") and head and head not in topics and topic:
                topics.append(head)
        # chained-object extraction is not a full adjunct parser. keep simple compound objects,
        # but skip residual place/coordination fragments rather than indexing `駅で切符` or
        # `友達や家族と本` as if they were object nouns
        if re.search(r"や.*と", topic) or re.search(r"[でにへ]", topic):
            continue
        if topic != main_topic and topic not in topics:
            topics.append(topic)
    for element in list_elements:
        if element != main_topic and element not in topics:
            topics.append(element)
    # first-clause adjunct extraction (`映画を母と見て本を読んだ`/`映画を計測館で見て本を読んだ`):
    # companion/place extraction is chain-skipped wholesale, so first-clause adjuncts were
    # never indexed — `母の経験は？` denying the memory is write-ack lying. the canonical
    # surface moves adjuncts after the first を, so the segment before the second を carries
    # exactly the first clause's adjuncts. objects never contain the particles, so a head
    # match is always an adjunct
    if raw_topics or topics:
        second_wo = action.find("を")
        first_segment = action[:second_wo] if second_wo >= 0 else action
        for first_companion in re.findall(r"(" + EVENT_COMPANION_CORE + r")と", first_segment):
            if first_companion != main_topic and first_companion not in topics:
                topics.append(first_companion)
        for first_place in re.findall(r"([^をはがにへでとて、。]{1,10})で", first_segment):
            first_place = re.sub(r"^から", "", first_place)
            # the clause-final connective で/て is a verb form, not a place particle — heads
            # forming a known activity te-form (`飲んで`/`見て`) are the chain connective itself
            if not first_place or first_place + "で" in ACTIVITY_TE_ACTIONS or first_place + "て" in ACTIVITY_TE_ACTIONS:
                continue
            if first_place != main_topic and first_place not in topics:
                topics.append(first_place)
    # chained movement destination (`映画を見て計測館に行った`): the raw_topics extraction keys
    # on a second を, which movement clauses never carry — the destination was completely
    # unindexed and `計測館の経験は？` denied a memory the surface asserts (write-ack lying).
    # the に/へ head before a movement verb inside a chain segment is always the destination
    for chain_dest in re.findall(r"(?:て|で|たり|だり)、?([^をはがにへでと、。]{1,10})(?:に|へ)(?:行っ|行き|帰っ|帰り|出かけ|向かっ|来)", action):
        chain_dest = re.sub(r"^(?:" + EVENT_COMPANION_CORE + r")と", "", chain_dest)
        if chain_dest and chain_dest != main_topic and chain_dest not in topics:
            topics.append(chain_dest)
    chain_parts = chained_intransitive_action_parts(action)
    if chain_parts and chain_parts[3] and not transport_compound_chain_parts(chain_parts):
        chain_topic = chain_parts[0]
        if chain_topic != main_topic and chain_topic not in topics:
            topics.append(chain_topic)
    # chain first-clause object: the extraction treats main_topic as the implicit primary and
    # never returns it, but rewrite-reindex (replace_experience_event_surface) re-derives every
    # extra key from here — a correction triggered from a later-clause bucket (`いや、本を読んだ`
    # on `映画を見て本を読まなかった`) dropped the surface from 映画 entirely, losing the chain's
    # other clause memory. the first-clause object is a truthful involvement key (the write
    # path indexes it), so include it whenever the surface is a multi-clause chain. と-bearing
    # mains are coordination/companion shapes already covered by the element/companion logic
    transport_compound = bool(chain_parts) and bool(transport_compound_chain_parts(chain_parts))
    if (raw_topics or (chain_parts and chain_parts[3] and not transport_compound)) and main_topic and main_topic not in topics:
        if not re.search(r"[でにへをがは、。と]", main_topic):
            topics.append(main_topic)
    return topics


def discourse_time_candidates():
    candidates = []
    if DISCOURSE_LAST_EVENT and topic_for_event(DISCOURSE_LAST_EVENT):
        candidates.append(event_time_prefix(DISCOURSE_LAST_EVENT))
    if DISCOURSE_LAST_TIME_WORD:
        candidates.append(DISCOURSE_LAST_TIME_WORD)
    return [canonical_time_word(time_word) for time_word in candidates if time_word]


def discourse_time_for_event(event):
    future = event_is_future(event)
    if DISCOURSE_LAST_EVENT and topic_for_event(DISCOURSE_LAST_EVENT):
        canonical_time = canonical_time_word(event_time_prefix(DISCOURSE_LAST_EVENT))
        if canonical_time and event_is_future(DISCOURSE_LAST_EVENT) == future:
            return canonical_time
    if DISCOURSE_LAST_TIME_WORD:
        canonical_time = canonical_time_word(DISCOURSE_LAST_TIME_WORD)
        # 今日 is direction-neutral: `今日何した？` and `今日何する？` share the frame, and the
        # answer's own tense decides which half of today it belongs to — both are truthful
        if canonical_time and (is_future_write_time(canonical_time) == future or canonical_time == "今日"):
            return canonical_time
    return ""


def discourse_inherited_time(content, event):
    # bare answers bind like connective-led ones: after `昨日何した？` the answer `映画を見た`
    # can only be about yesterday — the question itself makes the frame salient. the direction
    # guard in discourse_time_for_event still blocks past-into-future mismatches
    if event_time_prefix(event):
        return ""
    # habitual events (`毎日ちくわ食べてる`) carry their own frequency frame — it is not in
    # EVENT_TIME_PATTERN (it is not a date) but the event is fully self-framed, so binding a
    # discourse date corrupts the surface (`昨日毎日ちくわ食べてる`)
    if re.match(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", event):
        return ""
    if not DISCOURSE_TIME_CONNECTIVE_RE.match(content.strip()) and not DISCOURSE_FRAME_ADJACENT:
        return ""
    return discourse_time_for_event(event)


def timeless_meal_simple_negative(event):
    if event_time_prefix(event):
        return False
    return bool(re.match(r"^(?:朝食|朝ご飯|朝飯|昼食|昼ご飯|昼飯|夕食|夕飯|夜食|夜ご飯|夜飯|晩ご飯|晩飯)を", event) and event.endswith(("なかった", "ませんでした")))


def valid_quantity_write(event):
    for match in EVENT_QUANTITY_NUMERAL_RE.finditer(event):
        number_text = match.group(1)
        if not number_text.isdigit() and parse_count_text(number_text) <= 0:
            return False
    if event_is_negative(event) or event_is_future(event):
        return True
    return all(
        (count_quantity_value(match.group(0)) or 0) > 0
        for match in re.finditer(EVENT_COUNT_NUMBER_CORE + r"回", event)
    )


def parse_event_write_discourse(content):
    parsed = parse_event_write(content)
    if parsed and not valid_quantity_write(parsed[1]):
        return None
    if parsed:
        topic, event = parsed
        inherited_time = discourse_inherited_time(content, event)
        if inherited_time:
            return topic, inherited_time + event
        if timeless_meal_simple_negative(event):
            # episodic negatives need a date for safe correction/supersede. the meal noun is
            # intrinsically daypart-framed, so the unframed utterance uses the same implicit-today
            # convention as bare leading dayparts — after discourse binding gets first claim
            return topic, "今日" + event
        return parsed
    # timeless future forms fail ordinary parsing because the future grammar requires a time
    # word. retry with the discourse frame prepended; past/future mismatches still reject in
    # the underlying directional parsers. bare answers (no connective) bind the same way —
    # the frame reading is the only natural conversational one
    connective = DISCOURSE_TIME_CONNECTIVE_RE.match(content.strip())
    if not connective and not DISCOURSE_FRAME_ADJACENT:
        return None
    inner = content.strip()[connective.end():] if connective else content.strip()
    # leading noise (`そういえば明日休みになった`) must be stripped before the frame bind —
    # otherwise it fuses into the topic (`そういえば明日休み`) or survives inside the surface
    inner = re.sub(r"^(?:(?:あの|あのー|えっと|えーっと|えーと|うーん|そういえば|そういや|ところで|ちなみに|実は|本当は|ほんとは|正直)[、，]?)+", "", inner)
    if not inner:
        return None
    # a self-framed body (`明日休みになった`) that failed parsing must never receive a
    # discourse frame — prepending `昨日` to an explicit `明日` invents a contradiction.
    # honest fallback is the truthful answer for unsupported self-framed content
    if re.search(EVENT_TIME_PATTERN, inner):
        return None
    for time_word in discourse_time_candidates():
        reparsed = parse_event_write(time_word + inner)
        if reparsed:
            return reparsed
    return None


def positive_correction_fallback_write(content):
    # shared by the store path and the ack/intent gates: correction-prefixed positive
    # truth-assertions (`いや、映画見た`) get stored as plain writes when no correction
    # target resolves. every gate deciding ack-vs-fallback must recognize the same inputs —
    # otherwise memory stores silently behind a failure ack (the user believes nothing was
    # recorded, later queries echo it: inverted-ack lying class)
    correction_prefixed = CORRECTION_PREFIX_RE.match(content.strip())
    if not correction_prefixed:
        return None
    correction_rest = re.sub(r"^(?:(?:あの|あのー|えっと|えー|ええと|その|うーん|うん)[、。\s]*)+", "", correction_prefixed.group("rest"))
    if re.search(r"(?:なかった|てない|ていない|でない|でいない|ないんだ)(?:の)?。?$", correction_rest.strip()):
        return None
    if malformed_leading_quantity_numeral(correction_rest.strip()):
        return None
    fallback_write = parse_event_write_discourse(correction_rest)
    # quantity corrections to this scoped negative target must rewrite it or fail honestly;
    # an independent write would leave contradictory duration claims side by side
    if fallback_write and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
        target_topic = topic_for_event(DISCOURSE_LAST_EVENT)
        target_parts = negative_duration_quantity_object_event_parts(target_topic, DISCOURSE_LAST_EVENT) if target_topic else None
        input_parts = quantity_correction_input_parts(fallback_write[0], fallback_write[1])
        if target_parts and input_parts:
            return None
    return fallback_write


COUNT_QUANTITY_RE = re.compile(EVENT_COUNT_NUMBER_CORE + r"回")


def count_quantity_value(quantity):
    if not quantity or not re.fullmatch(COUNT_QUANTITY_RE, quantity):
        return None
    return parse_count_text(quantity[:-1])


def split_trailing_count_quantity(text):
    match = re.search(EVENT_COUNT_NUMBER_CORE + r"回$", text)
    if not match:
        return None, text
    return parse_count_text(match.group(0)[:-1]), text[:match.start()]


def explicit_event_occurrence_count(topic, event):
    rest = event[len(event_time_prefix(event)):]
    object_prefix = topic + "を"
    if rest.startswith(object_prefix):
        quantity, _adjunct, _bare = split_event_action_quantity(rest[len(object_prefix):])
        return count_quantity_value(quantity)
    movement = movement_event_action_parts(topic, event)
    if movement:
        # movement events carry the count inside the pre-destination prefix (`母と5回計測館に…`)
        # — the plain leading-quantity split only fires when the count leads the whole rest,
        # so an adjunct-first surface silently recorded count 1 and the count query re-rendered
        # the event with its count claim dropped (write-ack lying)
        quantity, _adjunct, _bare = split_event_quantity_prefix(movement[0])
        return count_quantity_value(quantity)
    quantity, _adjunct, _bare = split_event_action_quantity(rest)
    return count_quantity_value(quantity)


def write_experience_event(topic, event):
    global DISCOURSE_LAST_EVENT, DISCOURSE_LAST_EVENT_DATE, DISCOURSE_LAST_TIME_WORD, DISCOURSE_LAST_EVENTS, DISCOURSE_LAST_FAVORITE_KEY
    DISCOURSE_LAST_FAVORITE_KEY = None
    for conflict in exact_polarity_conflicts(topic, event):
        delete_experience_event(topic, conflict, event_write_date(event))
    DISCOURSE_LAST_EVENT = event
    DISCOURSE_LAST_EVENT_DATE = event_write_date(event)
    DISCOURSE_LAST_TIME_WORD = None
    DISCOURSE_LAST_EVENTS = [event]
    events = experience_index.setdefault(topic, [])
    counts = experience_index.setdefault(EVENT_COUNT_KEY, {})
    negative_repeat = event in events and event_is_negative(event)
    future_repeat = event in events and event_is_future(event)
    write_count = 1 if event_is_negative(event) or event_is_future(event) else explicit_event_occurrence_count(topic, event) or 1
    if event not in events:
        events.append(event)
        counts[event] = write_count
        order = experience_order()
        if event not in order:
            order.append(event)
    elif not negative_repeat and not future_repeat:
        counts[event] = counts.get(event, 1) + write_count
    for extra in event_compound_topics(event):
        extra_events = experience_index.setdefault(extra, [])
        if event not in extra_events:
            extra_events.append(event)
    write_date = event_write_date(event)
    if write_date:
        date_counts = event_date_counts(event).copy()
        # repeating a negative assertion or future plan is emphasis/restatement, not multiple occurrences
        date_counts[write_date] = 1 if negative_repeat or future_repeat else int(date_counts.get(write_date, 0)) + write_count
        experience_index.setdefault(EVENT_DATE_KEY, {})[event] = date_counts
    else:
        event_range = time_range(event_time_prefix(event))
        if event_range:
            experience_index.setdefault(EVENT_RANGE_KEY, {})[event] = list(event_range)
    supersede_completed_obligations(topic, event)
    save_experience_index(experience_index)


def obligation_completion_stem(obligation, topic):
    # canonical obligation surfaces are `(time)?(topic)(stem)(なきゃ|ないと…)` — the stem
    # sits between the topic prefix and the ender. godan negative stems end in an a-row
    # kana that is NOT part of the verb root (書か→書), ichidan/suru stems are the root
    stemmed = re.search(r"(?:なきゃ|ないといけない|ないと)$", obligation)
    if not stemmed:
        return None
    prefix = event_time_prefix(obligation)
    body = obligation[len(prefix):] if prefix else obligation
    ender = stemmed.group(0)
    if not body.startswith(topic):
        return None
    stem = body[len(topic):-len(ender)] if ender else body[len(topic):]
    if not stem:
        return None
    if stem[-1] in "わかがさざたなばまら":
        return stem[:-1]
    return stem


def supersede_completed_obligations(topic, event):
    # completion supersede: a positive past write on the same object with the same verb
    # family fulfills the pending obligation (`報告書書かなきゃ` then `報告書を書いた`).
    # without this the obligation echoed forever — a stale-obligation lying class made
    # visible by the `何しなきゃ？` listing. verb-family check is the safety core: same
    # object alone overfires (`卵を見た` must never clear `卵買わなきゃ`). conservative
    # exactly-one gate: ambiguous or multi-matching obligations stay untouched
    if topic.startswith("__"):
        return
    if event_is_negative(event) or event_is_future(event):
        return
    if re.search(r"(?:なきゃ|ないといけない|ないと|たい|たいなあ?|たくない)$", event):
        return
    if not re.search(r"(?:た|だ|ました)$", event):
        return
    prefix = event_time_prefix(event)
    body = event[len(prefix):] if prefix else event
    if body.startswith(topic + "を"):
        verb = body[len(topic) + 1:]
    elif body.startswith(topic):
        verb = body[len(topic):]
    else:
        return
    if not verb:
        return
    matched = []
    for candidate in list(experience_index.get(topic) or []):
        if candidate == event or not re.search(r"(?:なきゃ|ないといけない|ないと)$", candidate):
            continue
        root = obligation_completion_stem(candidate, topic)
        if root and verb.startswith(root):
            matched.append(candidate)
    if len(matched) == 1:
        delete_experience_event(topic, matched[0])
        return
    if not matched:
        # cross-topic suru completion: objectless suru writes (`予約した`) fulfill compound
        # object+suru obligations (`会議室予約しなきゃ`) — the suru noun IS the verb family
        # and the object is a mere qualifier, so same-topic scanning misses the fulfillment.
        # scan-wide with the same exactly-one gate: multiple outstanding reservations stay
        # pending rather than guessing which one completed
        cross = []
        for x_topic, x_events in experience_index.items():
            if x_topic.startswith("__"):
                continue
            for candidate in list(x_events):
                if not re.search(r"(?:なきゃ|ないといけない|ないと)$", candidate):
                    continue
                root = obligation_completion_stem(candidate, x_topic)
                if root and root == topic + "し" and verb.startswith("し"):
                    cross.append((x_topic, candidate))
        if len(cross) == 1:
            delete_experience_event(cross[0][0], cross[0][1])


def time_target_date(time_word, future=False):
    canonical_time = canonical_time_word(time_word, future=future)
    absolute = absolute_date_for_time(canonical_time, future=future)
    if absolute:
        return absolute
    offset = day_offset(canonical_time)
    if offset is None:
        return None
    return (current_date() - timedelta(days=offset)).isoformat()


def time_target_dates(time_word):
    if not time_word:
        return set()
    return {
        target for target in (
            time_target_date(time_word, future=False),
            time_target_date(time_word, future=True),
        )
        if target
    }


def time_range(time_word):
    # week/month-granularity absolute resolution: 先週 = previous ISO week (Mon-Sun), 先月 = previous calendar month
    today = current_date()
    if time_word == "最近":
        # shortcut: 最近 is genuinely vague; the trailing 7 days is a documented approximation.
        # answers carry exact date surfaces, so the response content stays truthful even though
        # the selection window is a convention. upgrade: user-calibrated range from usage logs
        return ((today - timedelta(days=6)).isoformat(), today.isoformat())
    if time_word == "先週":
        week_start = today - timedelta(days=today.weekday() + 7)
        return (week_start.isoformat(), (week_start + timedelta(days=6)).isoformat())
    if time_word == "先週末":
        week_start = today - timedelta(days=today.weekday() + 7)
        return ((week_start + timedelta(days=5)).isoformat(), (week_start + timedelta(days=6)).isoformat())
    if time_word == "先月":
        first = today.replace(day=1)
        last_month_end = first - timedelta(days=1)
        return (last_month_end.replace(day=1).isoformat(), last_month_end.isoformat())
    if time_word == "来週":
        week_start = today + timedelta(days=7 - today.weekday())
        return (week_start.isoformat(), (week_start + timedelta(days=6)).isoformat())
    if time_word == "再来週":
        week_start = today + timedelta(days=14 - today.weekday())
        return (week_start.isoformat(), (week_start + timedelta(days=6)).isoformat())
    if time_word == "来週末":
        week_start = today + timedelta(days=7 - today.weekday())
        return ((week_start + timedelta(days=5)).isoformat(), (week_start + timedelta(days=6)).isoformat())
    if time_word in ("来月", "再来月"):
        first = today.replace(day=1)
        month_index = first.month - 1 + (1 if time_word == "来月" else 2)
        year = first.year + month_index // 12
        month = month_index % 12 + 1
        next_first = date(year, month, 1)
        month_end = (next_first + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        return (next_first.isoformat(), month_end.isoformat())
    if time_word == "今週":
        week_start = today - timedelta(days=today.weekday())
        return (week_start.isoformat(), (week_start + timedelta(days=6)).isoformat())
    if time_word == "今週末":
        week_start = today - timedelta(days=today.weekday())
        return ((week_start + timedelta(days=5)).isoformat(), (week_start + timedelta(days=6)).isoformat())
    if time_word == "今月":
        first = today.replace(day=1)
        month_end = (first + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        return (first.isoformat(), month_end.isoformat())
    return None


EVENT_RANGE_KEY = "__ranges__"


def _events_for_time(time_word, future=False):
    canonical_time = canonical_time_word(time_word, future=future)
    target_date = time_target_date(canonical_time, future=future)
    dates = experience_index.get(EVENT_DATE_KEY, {})
    if target_date is None:
        query_range = time_range(canonical_time)
        if query_range is None:
            events = [event for event in experience_order() if event.startswith(time_word)]
            return events
        start, end = query_range
        ranges = experience_index.get(EVENT_RANGE_KEY, {})
        events = []
        for event in experience_order():
            event_dates = dates.get(event)
            if event_dates and any(start <= day <= end for day in event_dates):
                events.append(event)
                continue
            stored_range = ranges.get(event)
            # shortcut: vague-time events match only when fully contained in the query range —
            # exact knowledge aggregates upward, vague knowledge stays in its own bucket. upgrade by probabilistic temporal reasoning
            if stored_range and start <= stored_range[0] and stored_range[1] <= end:
                events.append(event)
                continue
            if not event_dates and not stored_range and event.startswith(canonical_time):
                events.append(event)
        return events
    events = []
    for event in experience_order():
        event_dates = dates.get(event)
        if event_dates:
            if target_date in event_dates:
                events.append(event)
        elif event.startswith(canonical_time):
            events.append(event)
    return events


FIRST_PERSON_WORDS = ("私", "僕", "俺", "わたし", "ぼく", "おれ")
QUERY_SUBJECT_PATTERN = r"(?:" + "|".join(FIRST_PERSON_WORDS) + r"|" + EVENT_COMPANION_CORE + r")"


def event_subject(event):
    rest = event[len(event_time_prefix(event)):]
    match = re.match(r"^[^を]{1,15}を(?P<action>.+)", rest)
    if not match:
        return None
    subject_match = re.match(r"(?P<subject>" + EVENT_COMPANION_CORE + r")が", match.group("action"))
    return subject_match.group("subject") if subject_match else None


def canonical_subject_query(subject):
    return "" if subject in FIRST_PERSON_WORDS else subject


def events_for_time(time_word, subject=None, future=False):
    events = _events_for_time(time_word, future=future)
    events = [event for event in events if not future_plan_confirmed(topic_for_event(event) or "", event)]
    events = without_duplicate_past_surfaces(without_duplicate_future_surfaces(events))
    if subject is not None:
        expected = canonical_subject_query(subject)
        events = [event for event in events if (event_subject(event) or "") == expected]
    return events


def parse_time_subject_query(content):
    subject = r"(?P<subject>" + QUERY_SUBJECT_PATTERN + r")"
    suffix = r"(?P<suffix>何をした？|何をする？)"
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")は?" + subject + r"は" + suffix, content)
    if not match:
        match = re.fullmatch(subject + r"は(" + EVENT_TIME_PATTERN + r")" + suffix, content)
    if not match:
        return None
    groups = match.groupdict()
    time_match = re.search(EVENT_TIME_PATTERN, content)
    return canonical_time_word(time_match.group(0)), groups["subject"], groups["suffix"] == "何をする？"


def parse_subject_experience_query(content):
    match = re.fullmatch(
        r"(?P<subject>" + QUERY_SUBJECT_PATTERN + r")の(?P<topic>[^は？\s]{1,15}?)の経験(?:は？|を教えて)",
        content,
    )
    if not match:
        return None
    return match.group("subject"), match.group("topic")


def retimed_event_text(event, time_word, count=None):
    text = counted_event_text(event, count)
    prefix = event_time_prefix(text)
    # range queries keep the original day-precision surface: retiming an exact-date event
    # to the range word would drop information the index actually has
    if prefix and time_range(time_word) is None and (day_offset(prefix) is not None or absolute_date_for_time(prefix)):
        return time_word + text[len(prefix):]
    return text


def parse_negative_casual_event_query(content):
    content = content.replace("ごはん", "ご飯")
    # polite negative か is an explicit question marker like ましたか/ありますか — the negative
    # gate below otherwise requires a literal ？ and drops the documented 見ませんでしたか shape
    content = re.sub(r"ませんでしたか$", "ませんでした？", content)
    if re.search(r"っけ(?:か)?？$", content):
        content = re.sub(r"っけ(?:か)?？$", "？", content)
    content = re.sub(r"か覚えて(?:る|いる|います)(?:か)?？$", "？", content)
    # simple-present occurrence questions (`返事来ない？`/`集会終わらない？`) ask the same current non-arrival/non-completion state
    # as the write-side `まだ…` form; rewrite only the closed non-volitional arrival endings
    content = re.sub(
        r"(" + PRESENT_NEGATIVE_OCCURRENCE_ACTIONS + r")((?:の)?(?:か)?？)$",
        lambda match: PRESENT_NEGATIVE_OCCURRENCE_COMPLETION[match.group(1)] + match.group(2),
        content,
    )
    if not re.search(r"(?:なかった|ませんでした|てない|ていない|でない|でいない)(?:の)?(?:か)?？$", content):
        return None
    probe = re.sub(r"(?:の)?(?:か)?？$", "", content)
    # hedge particles (`納豆なんか食べなかった？`) — same class as the positive path: the hedge
    # broadens the question, the plain negative memory is a truthful answer
    probe = re.sub(r"(?<=[^をはがにへ？\s、。])(?:なんか|とか|なんて|だって|ぐらい|くらい|でも)(?=[^？]{0,15}(?:なかった|ませんでした|てない|ていない)$)", "", probe)
    # manner adjuncts (`映画一人で見てない？`) — same strip as the positive path: unstripped
    # the reparse fabricates a verb-fragment topic and denies memories that exist
    probe = re.sub(r"(?:[一二三四五六七八九十]人で|みんなで|みんなと|家族で|一人っきりで|独りで)(?=[^？]{0,15}(?:なかった|ませんでした|てない|ていない)$)", "", probe)
    # aspect adverbs (`まだ宿題やってない？`/`宿題まだやってない？`): the write side strips these
    # only at sentence start, but the negative-query path prepends a frame (`昨日まだ…`) which
    # defeats that anchor and fuses the adverb into the topic — retrieval then denies a memory
    # that exists. in negative-completion sentences these adverbs are pure aspect markers
    # wherever they appear, so stripping loses nothing
    probe = re.sub(r"まだ|全然|ぜんぜん|全く|まったく", "", probe)
    explicit_probe_time = bool(re.match(EVENT_TIME_PATTERN, probe))
    frame = "" if explicit_probe_time else "昨日"
    # wo-drop negative existence (`在庫なかった？`) is natural casual Japanese, but an open
    # morphological parse collides with godan negatives (`行かなかった`). memory keys are a
    # safe oracle: once `在庫` is indexed, the boundary is known and the canonical particle
    # form can be parsed without guessing
    probe_time = re.match(EVENT_TIME_PATTERN, probe)
    probe_rest = probe[len(probe_time.group(0)):] if probe_time else probe
    negative_oracle_topics = sorted((key for key in experience_index.keys() if not key.startswith("__")), key=len, reverse=True)
    for oracle_topic in negative_oracle_topics:
        for negative_ending in ("なかった", "ありませんでした"):
            if probe_rest != oracle_topic + negative_ending:
                continue
            # objectless action negatives (`見なかった?`/`起きませんでした?`) also use a stem-like
            # index key. only an actual negative-existence memory makes the が-insertion truthful
            if not any(event_is_negative(event) and event[len(event_time_prefix(event)):].startswith(oracle_topic + "が" + negative_ending) for event in experience_index.get(oracle_topic, [])):
                continue
            oracle_parsed = parse_event_write(((probe_time.group(0) if probe_time else frame)) + oracle_topic + "が" + negative_ending)
            if oracle_parsed and oracle_parsed[0] == oracle_topic and event_is_negative(oracle_parsed[1]):
                return oracle_parsed[0], oracle_parsed[1], explicit_probe_time
            negative_oracle_hit = True
    parsed = parse_event_write(frame + probe)
    if not parsed or not event_is_negative(parsed[1]):
        return None
    return parsed[0], parsed[1], bool(re.match(EVENT_TIME_PATTERN, probe))


def future_time_past_tense_query(content):
    time_lead = re.match(EVENT_TIME_PATTERN, content.strip())
    if not time_lead or not is_strictly_future_write_time(time_lead.group(0)):
        return False
    # `明日用の/明日の` makes 明日 adnominal ("for tomorrow"), not the event time
    if content.strip()[time_lead.end():].startswith(("用", "の")):
        return False
    probe = content.strip()
    probe = re.sub(r"(?:か覚えて(?:る|いる|います)(?:か)?|かどうか(?:教えて|おしえて)(?:ください|ほしい|くれる)?|かどうか)[?？]?$", "", probe)
    probe = re.sub(r"(?:んですか|よね(?:か)?|でしょ(?:う)?|じゃん|っけ(?:か)?|かな|かしら|の)(?:か)?[?？]?$", "", probe)
    probe = probe.rstrip("?？")
    probe = re.sub(r"(?:ことある|か)$", "", probe)
    return bool(re.search(r"(?:ました|た|んだ|いだ)$", probe))


def parse_experience_casual_query(content):
    # noise/interjections carry no query content but fuse into probe bodies (`そういえばカレー…`
    # builds the probe `昨日そういえばカレーを食べた`) — the memory exists but never matches,
    # a lying-class denial. writes never reach this function so correction prefixes are safe to omit
    # bare single-char interjections (`え、映画見た？`/`あ、…`/`あれ、…`/`ねえ、…`) — surprise/
    # hesitation openers are constant in real chat. the comma is REQUIRED: え/あ word-initially
    # are legitimate noun parts (映画) — an optional comma would eat them
    content = re.sub(r"^(?:(?:そういえば|ところで|ちなみに|えーっと|えっと|えーと|あの|うーん|えー)[、，]?|(?:あれ|あら|ねえ|ねぇ|ほら|え|あ)[、，])", "", strip_trailing_noise(content.strip()))
    # embedded-か yes/no recall (`食べなかったか覚えてる？`) must normalize before the
    # negative-ending gate below — unstripped, the form fails the negative gate and falls
    # through to the generic head regex, which fabricates the whole body into the topic
    content = re.sub(r"か覚えて(?:る|いる|います)(?:か)?？$", "？", content)
    # ことある variants (`泳いだことありますか？`/`ことあるの？`/`ことない？`): the matchers only
    # recognize the bare ことある tail — the polite/explanatory/negative variants fell through
    # to garbage plan-shaped denial for memories that exist. normalizing to the bare form is
    # truthful: echoing the positive event answers the negative question correctly (yes, I have)
    content = re.sub(r"こと(?:あります|あるの|ない)(?:か)?[?？]?$", "ことある？", content)
    # temporal-scope leads (`今まで泳いだことある？`/`昔泳いだ？`/`前に`/`過去に`): episodic memory
    # is inherently past, so the scope word adds no filter — and the echo surfaces carry their
    # own dates, making the answer truthful regardless of recency (same design as いつ strip)
    content = re.sub(r"^(?:今までに?|これまでに?|昔は?|前に|過去に)[、]?", "", content)
    # nominalizer-の confirmation (`焦がしたの覚えてる？`): the の nominalizes the verb phrase —
    # unstripped it fuses into the topic (`焦がしたの`) and denies memories that exist.
    # anchored on た/だ so noun-の (`父の`) is untouched
    content = re.sub(r"(?<=[ただ])の覚えて", "覚えて", content)
    # verb-た recall confirmation (`泳いだの覚えてる？`/`映画を見た覚えてる？`): the strip above
    # leaves the surface form as the topic (`泳いだ`) but retrieval keys on stems (`泳ぎ`) —
    # the mismatch denies memories that exist. route the verb body through the write parser:
    # its topic IS the retrieval key (same canonicalization design as wodrop query infix).
    # non-event bodies (noun recall `誕生日覚えてる？`) parse to None and fall through unchanged
    verb_recall = re.fullmatch(r"(?P<body>[^？]{1,20}?)覚えて(?:る|いる|います)(?:か)?？", content)
    if verb_recall:
        recall_body = re.sub(r"^(?:そういえば|ところで|ちなみに)[、，]?", "", verb_recall.group("body"))
        recall_parsed = parse_event_write(recall_body)
        if recall_parsed:
            return recall_parsed[0]
    # 経験ある recall (`泳いだ経験ある？`/`映画を見た経験がある？`): same retrieval mismatch —
    # the ことある form normalizes to the stem but 経験ある fell to garbage plan-shaped denial
    experience_recall = re.fullmatch(r"(?P<body>[^？]{1,20}?)(?:の)?経験(?:は)?(?:が)?ある(?:か)?？", content)
    if experience_recall:
        experience_parsed = parse_event_write(experience_recall.group("body"))
        if experience_parsed:
            return experience_parsed[0]
    # strict-future time + past tense is incoherent as an episodic query (`明日飲んだ？`).
    # parse rejection must not fall through to generic topic extraction: that would enumerate
    # a same-topic past memory whose date contradicts the asked time
    if future_time_past_tense_query(content):
        return None
    # bare interrogatives are never real topics: without this guard `何を見たっけ？` fabricates
    # a 何-topic query whose empty answer is a lie
    if re.match(r"^(?:(?:何|なに|なん)(?:を|が|か)|(?:何|なに|なん)[?？])", content.strip()):
        return None
    # time-prefixed eval wh-queries (`昨日のコンサートはどうだった？`) must run BEFORE the
    # bare form: the bare topic charset includes 昨日の so it would otherwise swallow the
    # time prefix into the topic (denial for memories that exist). the echo surfaces carry
    # their own dates, so dropping the time prefix is the same unfiltered-enumeration design
    timed_eval = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:の)?(?P<topic>[^をはが？\s、。]{1,15}?)(?:は)?どう(?:だった|でしたか|でした|ですか|かな)(?:の)?[?？]?", content.strip())
    if timed_eval:
        return timed_eval.group("topic")
    eval_query = re.fullmatch(r"(?P<topic>[^をはが？\s、。]{1,15}?)(?:は)?どう(?:だった|でしたか|でした|ですか|かな)(?:の)?[?？]?", content.strip())
    if eval_query:
        return eval_query.group("topic")
    # bare-adj state confirmation (`昨日忙しかった？`/`だるかった？`): the write side indexes
    # these under the adjective itself, but no query shape recognized them at all — every
    # direct confirmation denied memories that exist (latent frame-wide lying class).
    # mirrors the write-side adj_state lexicon; the retrieval matcher still verifies the
    # stored surface, so a mismatched adjective answers unknown truthfully
    adj_confirm = re.fullmatch(r"(?:(" + EVENT_TIME_PATTERN + r"))?(?:は)?(?P<adj>忙しかった|楽しかった|嬉しかった|悲しかった|つまらなかった|暇だった|暑かった|寒かった|涼しかった|暖かかった|温かかった|だるかった|だるい|眠かった|眠い|忙しすぎた|楽しすぎた|嬉しすぎた|悲しすぎた|暇すぎた|暑すぎた|寒すぎた|疲れすぎた|眠すぎた)(?:の)?(?:か)?？", content.strip())
    if adj_confirm:
        return adj_confirm.group("adj")
    # copula-state yes/no  — the topic IS the whole event for day-states; retrieval by
    # topic returns the stored state surface which carries its own date
    copula_query = re.fullmatch(r"(?P<topic>休み|仕事|授業|会議|試験|面接|出張|旅行|検診|歯医者|病院|在宅勤務|在宅|出勤|祝日|祭日|振替休日|休日|打ち合わせ|研修|飲み会|会食|商談|面談|説明会|発表会|ミーティング|セミナー|イベント|ライブ|コンサート|試合|パーティー|パーティ|デート|食事会|合コン)(?:ですか|か)?[?？]", content.strip())
    if copula_query:
        return copula_query.group("topic")
    # alternative questions (`映画とドラマどっち見た？`): the question presupposes exactly one
    # alternative — rewrite to the singular object query for the alternative memory actually
    # holds. both or neither holding stays unparsed → honest fallback, never a coin-flip guess.
    # the singular rewrite then passes through the normal retrieval matcher, so verb agreement
    # is still verified and a mismatched alternative answers unknown truthfully
    alt_query = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?P<a>[^とをはが？\s、。]{1,10})と(?P<b>[^とをはが？\s、。]{1,10})(?:どっち|どちら)(?P<verb>[^？?]{1,12}(?:た|ました))(?:か)?？", content)
    if alt_query:
        alt_a, alt_b = alt_query.group("a"), alt_query.group("b")
        a_in, b_in = alt_a in experience_index, alt_b in experience_index
        if a_in != b_in:
            alt_pick = alt_a if a_in else alt_b
            content = (alt_query.group("time") or "") + alt_pick + "を" + alt_query.group("verb") + "？"
    # indirect questions `見たかどうか(教えて)` are the same confirmation question embedded
    # in a request frame
    content = re.sub(r"かどうか(?:教えて|おしえて)(?:ください|ほしい|くれる)?[。？]?$", "？", content)
    content = re.sub(r"かどうか[？?]?$", "？", content)
    # っけ/かな/かしら are interrogative-only markers; users often drop the question mark after them
    if re.search(r"(?:っけ|っけか|かな|かしら)$", content):
        content = content + "？"
    # polite negative か is equally interrogative-only (`見ませんでしたか`) — the negative branch
    # below keys on literal ？, so supply it before the branch gate
    if re.search(r"ませんでしたか$", content):
        content = content + "？"
    # explanatory interrogative `見たんですか？` is the same question with the のだ-frame
    if re.search(r"んですか[?？]?$", content):
        content = re.sub(r"んですか[?？]?$", "", content) + "？"
    # `Xを見たっけ？`/`見たかな？`/`見たかしら？`/`見たよね(？)` are the same confirmation
    # question with recollection/wondering/confirmation markers
    if re.search(r"(?:よね(?:か)?|でしょ(?:う)?|じゃん)[?？]?$", content):
        content = re.sub(r"(?:よね(?:か)?|でしょ(?:う)?|じゃん)[?？]?$", "", content) + "？"
    if re.search(r"(?:っけ(?:か)?|かな|かしら)？$", content):
        content = re.sub(r"(?:っけ(?:か)?|かな|かしら)？$", "？", content)
    # casual experience/confirmation questions. the canonical `Xの経験は？` is a form no real user
    # types; natural forms are `映画を見た？`, `映画を見たことある？`, `映画覚えてる？`
    # を-anchored segmentation is unambiguous; を-less uses index keys as the segmentation oracle
    # (memory-guided, not morphology) — documented risk: an unindexed topic that merely starts
    # with an indexed one mis-segments to the indexed topic
    # exact negative-surface confirmation (`行かなかった？`) is memory-guided: negative
    # memory does not imply positive occurrence, so match only the stored negative surface
    if re.search(r"(?:" + PRESENT_NEGATIVE_OCCURRENCE_ACTIONS + r"|なかった|ませんでした|てない|ていない|でない|でいない)(?:の)?(?:か)?？$", content):
        for topic, events in experience_index.items():
            if topic.startswith("__"):
                continue
            for event in events:
                if event_is_negative(event) and re.fullmatch(re.escape(event[len(event_time_prefix(event)):]) + r"(?:か)?？", content):
                    return topic
        # parseable negative confirmation is a topic intent even when no stored negative
        # matches; retrieval applies action/adjunct/time filtering and can answer unknown
        negative_query = parse_negative_casual_event_query(content)
        if negative_query:
            return negative_query[0]
        return None
    intransitive = re.fullmatch(r"(?P<action>" + "|".join(sorted(EVENT_INTRANSITIVE_ACTION_TOPICS, key=len, reverse=True)) + r")(?:ことある)?(?:か)?？", content)
    if intransitive:
        return EVENT_INTRANSITIVE_ACTION_TOPICS[intransitive.group("action")]
    positive = parse_positive_casual_event_query(content)
    if positive:
        return positive[0]
    match = re.fullmatch(r"([^をは？\s、。]{1,15})を(?:[^？]{1,15}(?:た|だ|ました)(?:ことある)?|覚えてる|覚えています)(?:か)?？", content)
    if match and match.group(1) not in ("何", "なに", "誰", "どこ", "いつ"):
        # freq-prefixed object queries (`毎日映画を見た？`): the habitual write indexes under
        # the bare object, so the freq word must strip for the bucket lookup or the query
        # fabricates a `毎日映画` recall denial for a memory that exists. the verification's
        # habitual-object pair logic compares modulo the freq prefix either way
        freq_object = re.match(r"^(?:毎日|毎朝|毎晩|毎週|毎月)(.+)$", match.group(1))
        if freq_object:
            return freq_object.group(1)
        return match.group(1)
    match = re.fullmatch(r"([^をは？\s、。]{1,15}?)(?:のこと)?覚えて(?:る|います)(?:か)?？", content)
    if match and match.group(1) not in ("何", "なに", "誰", "どこ", "いつ"):
        return match.group(1)
    match = re.fullmatch(r"(.+?)(?:た|だ|ました)(?:ことある)?(?:か)?？", content)
    if match:
        head = match.group(1)
        topics = [key for key in experience_index.keys() if not key.startswith("__")]
        for topic in sorted(topics, key=len, reverse=True):
            if not head.startswith(topic):
                continue
            rest = head[len(topic):]
            if rest.startswith(("を", "が")):
                rest = rest[1:]
            if 1 <= len(rest) <= 4:
                return topic
    return None


def parse_positive_wo_casual_event_query(content):
    if re.search(r"っけ(?:か)?？$", content):
        content = re.sub(r"っけ(?:か)?？$", "？", content)
    if re.search(r"(?:なかった|ませんでした)(?:か)?？$", content):
        return None
    match = re.fullmatch(r"(?P<body>[^を？]+を[^？]{1,15}(?:た|だ|ました))(?:の)?(?:ことある)?(?:か)?？", content)
    if not match:
        return None
    probe = match.group("body")
    explicit_time = bool(re.match(EVENT_TIME_PATTERN, probe))
    frame = "" if explicit_time else "昨日"
    parsed = parse_event_write(frame + probe)
    if not parsed or event_is_negative(parsed[1]) or event_is_future(parsed[1]):
        return None
    return parsed[0], parsed[1], explicit_time


def parse_positive_woless_casual_event_query(content):
    # amount-first payment/spend queries may carry the object particle (`5000円を払った？`);
    # the amount is self-delimiting, so the particle adds no segmentation information
    content = re.sub(r"^((?:[0-9]+(?:万|千)?|[一二三四五六七八九十百千万]+)円)を(?=(?:使|払)(?:った|いました)(?:の)?(?:ことある)?(?:か)?？$)", r"\1", content)
    if re.search(r"っけ(?:か)?？$", content):
        content = re.sub(r"っけ(?:か)?？$", "？", content)
    if re.search(r"(?:なかった|ませんでした)(?:か)?？$", content):
        return None
    # progressive endings (`してる`/`している`) included: habitual queries (`毎日ジョギングしてる？`)
    # end in the progressive, not a past suffix — without them the entry regex rejected before
    # the re-parse machinery could run at all
    match = re.fullmatch(r"(?P<body>[^を？]{1,25}(?:してる|している|してます|します|てる|ている|た|だ|ました|んでる|んでた|ってる|ってた|いでる|いでた|いてる|いてた))(?:の)?(?:ことある)?(?:か)?？", content)
    if not match:
        return None
    body = match.group("body")
    # money amounts are self-delimiting nouns: no memory-key oracle is needed to segment
    # `500円使った？` safely, and spend memories may be indexed under their purpose instead
    money_spend = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")?(?P<amount>(?:[0-9]+(?:万|千)?|[一二三四五六七八九十百千万]+)円)(?P<action>使った|使いました|払った|払いました)", body)
    if money_spend:
        # the amount and verb are already unambiguous; do not depend on the write-side
        # frames accepting a timed amount-only payment
        explicit_time = bool(money_spend.group("time"))
        event = canonical_time_word(money_spend.group("time") or "") + money_spend.group("amount") + "を" + money_spend.group("action")
        return money_spend.group("amount"), event, explicit_time
    topics = [key for key in experience_index.keys() if not key.startswith("__")]
    # possessor-modified keys (`ミケのご飯`) can never oracle a query phrased by the head noun
    # (`ご飯あげたっけ`) — index the head noun as an additional oracle term. the returned topic
    # is the parsed one; the consumer's suffix matching joins the events back
    oracle_topics = set(topics)
    for key in topics:
        if "の" in key:
            head = key.rsplit("の", 1)[-1]
            if head:
                oracle_topics.add(head)

    topics = sorted(oracle_topics)
    blocked_positions = set()
    for topic in sorted(topics, key=len, reverse=True):
        start = 0
        while True:
            pos = body.find(topic, start)
            if pos < 0:
                break
            if pos not in blocked_positions:
                action = body[pos + len(topic):]
                # topic-attached colloquial markers (`映画って見た？`/`映画なんて見た？`): って/なんて
                # are topic-marking particles, never part of the verb — without stripping they fuse
                # into the fabricated query surface (`映画をって見た`) and the memory is denied.
                # the oracle only fires when a noun key is present in the body, so te-form verbs
                # (`待ってた` — no object noun) never reach here
                if action.startswith("なんて"):
                    action = action[len("なんて"):]
                elif action.startswith("って"):
                    action = action[len("って"):]
                elif action.startswith("は"):
                    # contrastive/topic は (`映画は見た？`): same blocking particle as って —
                    # the write side strips it identically (`昨日映画は見た`→映画を見た)
                    action = action[len("は"):]
                explicit_time = bool(re.match(EVENT_TIME_PATTERN, body))
                frame = "" if explicit_time else "昨日"
                # spend exact queries are particle-leading after the purpose topic
                # (`コーヒーに500円使った？`). try just that shape before the particle guard;
                # unrestricted early parsing steals existence queries (`食パンがあった？`)
                raw_parsed = None
                if re.search(r"(?:に|で)(?:[0-9]+(?:万|千)?|[一二三四五六七八九十百千万]+)円(?:使|払)(?:った|いました)$", body):
                    raw_parsed = parse_event_write(frame + body)
                    if raw_parsed and raw_parsed[0] == topic and not event_is_negative(raw_parsed[1]) and not event_is_future(raw_parsed[1]):
                        return raw_parsed[0], raw_parsed[1], explicit_time
                # object-passive occurrence queries keep the subject particle naturally
                # (`電気代が引き落とされた？`). unlike the existence trap (`食パンがあった？`),
                # these verbs are unambiguous undergoer events, so the raw write parse is safe
                if raw_parsed is None and re.search(r"が(?:発送された|発送されました|引き落とされた|引き落とされました|返金された|返金されました)$", body):
                    raw_parsed = parse_event_write(frame + body)
                    if raw_parsed and raw_parsed[0] == topic and not event_is_negative(raw_parsed[1]) and not event_is_future(raw_parsed[1]):
                        return raw_parsed[0], raw_parsed[1], explicit_time
                if action and not action.startswith(("で", "に", "へ", "から", "と", "が", "は")):
                    if re.fullmatch(r"(?:だった|でした|だ|です|てた|していた|していました|してる|している|しています|してた|てた|ていた|ていました|てる|ている|ています)", action):
                        probe = body[:pos] + topic + action
                    else:
                        particle = "に" if re.fullmatch(MOVEMENT_VERB_PAST, action) else "を"
                        probe = body[:pos] + topic + particle + action
                    # raw-body first: contraction writes (weather `雨降った`/emergence `熱出た`/
                    # occurrence `桜咲いた`) canonicalize through their own frames — inserting を
                    # fabricates a garbage query surface (`昨日雨を降った`) that filters the real
                    # memory out, a lying denial. the wo-drop write frame canonicalizes legit
                    # object contractions identically, so nothing is lost by trying raw first
                    if raw_parsed is None:
                        raw_parsed = parse_event_write(frame + body)
                    if raw_parsed and raw_parsed[0] == topic and not event_is_negative(raw_parsed[1]) and not event_is_future(raw_parsed[1]):
                        return raw_parsed[0], raw_parsed[1], explicit_time
                    # bare object progressive (`野菜食べてた？`): casual speech drops を, but the
                    # episodic object-progressive write frame requires it — retry with を
                    # inserted so a stored `昨日野菜を食べてた` is not denied (lying class)
                    if not raw_parsed and re.search(r"(?:てた|ていた|ていました)$", body):
                        wo_probe = body[:pos] + topic + "を" + action
                        wo_parsed = parse_event_write(frame + wo_probe)
                        if wo_parsed and wo_parsed[0] == topic and not event_is_negative(wo_parsed[1]) and not event_is_future(wo_parsed[1]):
                            return wo_parsed[0], wo_parsed[1], explicit_time
                    # habitual queries (`毎日ジョギングしてる？`): the frequency word IS the
                    # time frame — prepending 昨日 breaks the habitual write frame, so parse
                    # the bare body. timeless surfaces match verbatim in the parts-less path
                    if re.match(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", body):
                        habitual_parsed = parse_event_write(body)
                        if habitual_parsed and habitual_parsed[0] == topic:
                            return habitual_parsed[0], habitual_parsed[1], explicit_time
                    # bare progressive query (`ジョギングしてる？`): no frame parses, but the
                    # habitual frame accepts it with any frequency prepended — the frequency
                    # is a retrieval key only; the matcher freq-strip handles any mismatch
                    # trigger widened to any te-progressive (`新聞読んでる？`): the object-
                    # habitual frame parses the 毎日-prepended probe, so a stored habit
                    # answers the bare query — the topic-equality guard keeps non-habit
                    # shapes out
                    if re.search(r"(?:てる|ている|てます|ています|してます|します|んでる|ってる|いでる|いてる)$", body):
                        habitual_probe = parse_event_write("毎日" + body)
                        if habitual_probe and habitual_probe[0] == topic:
                            return habitual_probe[0], habitual_probe[1], explicit_time
                    parsed = parse_event_write(frame + probe)
                    if parsed and parsed[0] == topic and not event_is_negative(parsed[1]) and not event_is_future(parsed[1]):
                        return parsed[0], parsed[1], explicit_time
                blocked_positions.add(pos)
            start = pos + 1
    return None


def parse_positive_incoming_casual_event_query(content):
    if re.search(r"っけ(?:か)?？$", content):
        content = re.sub(r"っけ(?:か)?？$", "？", content)
    if re.search(r"(?:なかった|ませんでした)(?:か)?？$", content):
        return None
    actions = "|".join(sorted(("あった", "ありました", "来た", "来ました"), key=len, reverse=True))
    match = re.fullmatch(r"(?P<body>[^を？]{0,35}(?:" + actions + r"))(?:の)?(?:ことある)?(?:か)?？", content)
    if not match:
        return None
    probe = match.group("body")
    explicit_time = bool(re.match(EVENT_TIME_PATTERN, probe))
    frame = "" if explicit_time else "昨日"
    parsed = parse_event_write(frame + probe)
    if not parsed or event_is_negative(parsed[1]) or event_is_future(parsed[1]):
        return None
    parts = object_event_action_parts(parsed[0], parsed[1])
    if not parts or not parts[1].endswith(("もらった", "もらいました")):
        return None
    return parsed[0], parsed[1], explicit_time


def parse_positive_movement_casual_event_query(content):
    if re.search(r"っけ(?:か)?？$", content):
        content = re.sub(r"っけ(?:か)?？$", "？", content)
    if re.search(r"(?:なかった|ませんでした)(?:か)?？$", content):
        return None
    actions = "|".join(sorted(MOVEMENT_PAST_ACTIONS, key=len, reverse=True))
    match = re.fullmatch(r"(?P<body>[^を？]{0,35}(?:" + actions + r"))(?:の)?(?:ことある)?(?:か)?？", content)
    if not match:
        return None
    probe = match.group("body")
    explicit_time = bool(re.match(EVENT_TIME_PATTERN, probe))
    frame = "" if explicit_time else "昨日"
    parsed = parse_event_write(frame + probe)
    if not parsed or event_is_negative(parsed[1]) or event_is_future(parsed[1]):
        return None
    if not movement_event_action_parts(parsed[0], parsed[1]):
        return None
    return parsed[0], parsed[1], explicit_time


def parse_positive_intransitive_casual_event_query(content):
    if re.search(r"っけ(?:か)?？$", content):
        content = re.sub(r"っけ(?:か)?？$", "？", content)
    if re.search(r"(?:なかった|ませんでした)(?:か)?？$", content):
        return None
    actions = "|".join(sorted(tuple(EVENT_INTRANSITIVE_ACTION_TOPICS) + OCCURRENCE_SURFACE_ACTIONS, key=len, reverse=True))
    match = re.fullmatch(r"(?P<body>[^を？]{0,30}(?:" + actions + r"))(?:の)?(?:ことある)?(?:か)?？", content)
    if not match:
        return None
    probe = match.group("body")
    explicit_time = bool(re.match(EVENT_TIME_PATTERN, probe))
    # habitual queries (`毎朝走ってる？`): the frequency word IS the frame — prepending 昨日
    # breaks the habitual write frame. freq-prefixed probes parse bare, and the stored
    # habitual surface matches verbatim in the parts-less path
    if re.match(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", probe):
        freq_parsed = parse_event_write(probe)
        if freq_parsed:
            return freq_parsed[0], freq_parsed[1], explicit_time
    # bare progressive habitual-object probe (`豆腐食べてる？`): no frame parses it, but the
    # habitual-object frame accepts it with any frequency prepended — the frequency is a
    # retrieval key only; the echo answers with the full verbatim surface either way
    if re.search(r"(?:てる|ている)$", probe):
        habitual_probe = parse_event_write("毎日" + probe)
        if habitual_probe:
            return habitual_probe[0], habitual_probe[1], explicit_time
    frame = "" if explicit_time else "昨日"
    parsed = parse_event_write(frame + probe)
    if not parsed or event_is_negative(parsed[1]) or event_is_future(parsed[1]):
        return None
    # te-chain/benefactive events (`祝ってもらった`): no simple intransitive parts exist, but
    # the chain parts extraction keys the same (activity, final-action) pair both sides —
    # the matcher's chain-aware comparison then matches on the action with the agent ignored
    if not intransitive_event_action_parts(parsed[0], parsed[1]) and not movement_intransitive_chain_parts(parsed[0], parsed[1]) and not activity_intransitive_chain_parts(parsed[0], parsed[1]) and not suru_intransitive_chain_parts(parsed[0], parsed[1]):
        return None
    return parsed[0], parsed[1], explicit_time


def parse_positive_casual_event_query(content):
    # evaluative wh-queries (`映画はどうだった？`) are NOT action recalls: parsed as actions,
    # the interrogative どうだった fabricates a pseudo-verb into the query surface and the
    # matcher filters out the eval memory that exists — a lying denial. the eval branch in
    # parse_experience_casual_query already extracted the topic; retrieval must enumerate
    # the topic's events unfiltered so the canonical echo answers with the eval surface
    if re.search(r"(?:は)?どう(?:だった|でしたか|でした|ですか|かな)(?:の)?[?？]?$", content):
        return None
    # ごはん→ご飯: same script normalization as the write side — the write canonicalizes to
    # ご飯, so a hiragana query must meet it there. without this the は inside ごはん broke
    # every query-frame charset before the write-reparse fallback could run: memory existed
    # but the hiragana query fell to honest-None (a query-side coverage hole of the #706 fix)
    content = content.replace("ごはん", "ご飯")
    # event-topic は before a destination (`2次会はカラオケに行った？`): mirror the write-side
    # occasion conversion. without it the query parses the occasion noun as a fake object —
    # pre-compound-index that miss fell through to the movement fallback, but once the
    # occasion noun is itself an index key the object-frame mismatch shadows the memory
    content = re.sub(r"^(" + EVENT_TIME_PATTERN + r"の?)?(2次会|二次会|3次会|三次会|飲み会|忘年会|新年会|同窓会|打ち上げ|歓迎会|送別会)は(?=[^をはがにへ？\s、。]{1,15}に)", lambda match: (match.group(1) or "") + match.group(2) + "で", content, count=1)
    # っけ recall ending must go first: the infix/leading question-word strips below anchor
    # on た directly before ？, so a surviving っけ (`ドライブ誰と行ったっけ？`) defeats the
    # lookahead and the adjunct fabricates into the query surface — a lying denial for
    # memories that exist. same normalization as the negative path
    if re.search(r"っけ(?:か)?？$", content):
        content = re.sub(r"っけ(?:か)?？$", "？", content)
    # ことある variants (`泳いだことありますか？`/`ことあるの？`/`ことない？`): the topic extraction
    # strip (parse_experience_casual_query) is not enough — the retrieval verb-match below reads
    # the raw surface and the ありますか tail defeats it, filtering out events that exist (the
    # plan-denial mystery of #1265: parse correct, retrieval empty). same normalization here
    content = re.sub(r"こと(?:あります|あるの|ない)(?:か)?[?？]?$", "ことある？", content)
    # temporal-scope leads (`前に`/`過去に`/`今まで`): unstripped, the scope word embeds in the
    # fabricated query event (`昨日前に泳いだ`) and the verb-match filters out every real event
    # — the denial mechanism behind the #1266 residual. `昔` escaped only because its positive
    # parse failed entirely (unfiltered enumeration). same strip as the topic-extraction path
    content = re.sub(r"^(?:今までに?|これまでに?|昔は?|前に|過去に)[、]?", "", content)
    # polite past queries (`映画を見ましたか`): reverse-map the polite verb to its casual sibling
    # through the lexicon-validated pairs — the write side accepts polite register, so the query
    # side must meet it. unmapped verbs stay honest-None rather than risk a wrong-form query
    # terminal か or ？ is required: a bare polite statement (`昨日映画を見ました`) is a write
    # shape and must pass through untouched — the write frames own it
    if re.search(r"ました(?:(?:の)?(?:か)?[?？]|(?:の)?か)$", content):
        for polite, casual in sorted(polite_past_to_casual().items(), key=lambda item: -len(item[0])):
            tail = re.escape(polite) + r"(?:(?:の)?(?:か)?[?？]|(?:の)?か)$"
            if re.search(tail, content):
                content = re.sub(tail, casual + "？", content)
                break
    # embedded-か yes/no recall (`読書してたか覚えてる？`): the か-nominalized form of the plain
    # yes/no query — without stripping, the whole `してたか` contaminates the query surface
    content = re.sub(r"か覚えて(?:る|いる|います)(?:か)?？$", "？", content)
    # infix adjunct questions (`映画を誰と見た？`): without stripping, the adjunct fabricates into
    # the query surface and matches nothing — a lying denial for events that exist. the answer
    # surface carries the adjunct, so the plain query answers the question (same design as lead)
    infix_adj = re.search(r"(?<=を)(?:誰と|だれと|どこで|どこに|どこへ)", content)
    if infix_adj:
        content = content[:infix_adj.start()] + content[infix_adj.end():]
    # leading question-adjunct in objectless queries (`どこで走った？`/`誰と走った？`): the
    # intransitive path has no を for the infix rule above, so the question word contaminates
    # the query surface and denies memories that exist. the echo carries the truthful place/
    # companion either way, so stripping loses nothing — same design as the infix form
    content = re.sub(r"^(?:どこで|誰と|だれと|誰に|だれに|どこに|どこへ)[、]?(?=.{1,20}(?:た|てる|ている|ました)(?:の)?(?:か)?？$)", "", content)
    # infix/leading question words (`映画いつ見た？`/`なんで映画見た？`/`映画誰と見た？`): event
    # surfaces never contain question words, so they can only contaminate the query surface —
    # the same lying-by-omission class as the leading forms. the echo answers with the truthful
    # surface (date/companion included) either way. いつも/いつか and count 何回 are not
    # question words here and stay untouched
    content = re.sub(r"(?:いつ頃|いつごろ|いつ(?!も|か|頃|ごろ)|なんで|どうして|何で|どうやって|誰と|だれと|誰に|だれに|どこで|どこに|どこへ)[、]?(?=[^？]{0,12}(?:た|てる|ている|ました)(?:の)?(?:か)?？$)", "", content)
    # hedge particles in topic infix (`カラオケなんか行った？`/`カラオケとか行った？`): the hedge
    # broadens the question but the plain event is a truthful answer — without stripping the
    # particle fabricates into the query surface and denies memories that exist (lying-class)
    content = re.sub(r"(?<=[^をはがにへ？\s、。])(?:なんか|とか|なんて|だって|ぐらい|くらい|でも)(?=[^？]{1,15}(?:た|てる|ている|ました)(?:の)?(?:か)?？$)", "", content)
    # manner adjuncts (`映画一人で見た？`/`みんなで行った？`): unstripped, the objectless write
    # reparse cannot segment the adjunct and the query either fabricates a verb-fragment topic
    # (`見`) — garbage denial for memories that exist — or falls to honest fallback. the echo
    # carries the truthful companion surface either way, so stripping loses nothing: same
    # design as the question-word/hedge strips above
    content = re.sub(r"(?:[一二三四五六七八九十]人で|みんなで|みんなと|家族で|一人っきりで|独りで)(?=[^？]{0,12}(?:た|てる|ている|ました)(?:の)?(?:か)?？$)", "", content)
    # confirmation-seeking endings (`走ったよね？`/`走ったでしょ？`): the user asserts the event
    # and asks for verification — semantically the same lookup as the plain query. write-side
    # rejects よね as non-statement, but in a query the question force IS the point
    content = re.sub(r"(?:よねっけ|よね|でしょ|でしょう|だよね|かなあ?|かしら)(?:か)?？$", "？", content)
    return parse_positive_intransitive_casual_event_query(content) or parse_positive_wo_casual_event_query(content) or parse_positive_incoming_casual_event_query(content) or parse_positive_woless_casual_event_query(content) or parse_positive_movement_casual_event_query(content)


def negative_casual_query_event_match(topic, query_event, event, explicit_time=False, include_positive=False, allow_progressive=False):
    negative_event = event_is_negative(event)
    if not negative_event and not include_positive:
        return False
    query_parts = semantic_event_action_parts(topic, query_event)
    event_parts = semantic_event_action_parts(topic, event)
    if not query_parts or not event_parts:
        # canonical-surface equality: negative weather/emergence verbs (`雨が降らなかった`/
        # `熱が出なかった`) have no action parts, but both sides canonicalize through the same
        # write frames — identical sentences modulo time are the same event. polarity is
        # carried inside the surface, so equality can never mix negative with positive
        event_rest = event[len(event_time_prefix(event)):]
        query_rest = query_event[len(event_time_prefix(query_event)):]
        if event_rest == query_rest:
            if not explicit_time:
                return True
            # parts-less negative events (existence/weather/emergence) otherwise bypass every
            # date check: the canonical surfaces already include the same time prefix, and the
            # stored date metadata is authoritative when present
            query_time = event_time_prefix(query_event)
            query_dates = time_target_dates(query_time)
            if query_dates:
                stored_dates = stored_event_dates(event)
                if stored_dates:
                    return bool(query_dates.intersection(stored_dates))
                return event_time_prefix(event) == query_time
            return event_time_prefix(event) == query_time
        if not explicit_time:
            if allow_progressive:
                # progressive aspectual pairs the splitter cannot parse (`野菜食べてない？` query
                # vs `毎日野菜食べてる` memory): both surfaces reduce to the same stem once
                # particles, the frequency lead and the aspectual ending are stripped — the echo
                # carries the frequency verbatim, so the contradiction answer stays truthful
                event_progressive_rest = re.sub(r"^(?:毎日|毎朝|毎晩|毎週|いつも|たいてい|だいたい)", "", event_rest)
                event_flat = strip_aspectual_progressive(re.sub(r"[をにへがは]", "", event_progressive_rest))
                query_flat = strip_aspectual_progressive(re.sub(r"[をにへがは]", "", query_rest))
                if event_flat and event_flat == query_flat:
                    return True
        query_negative_completion = re.search(r"(?:てない|ていない|でない|でいない)$", query_rest)
        if query_negative_completion and not negative_event and include_positive and negative_positive_correction_match(topic, query_event, event, allow_progressive=allow_progressive):
            return True
        return False
    if query_parts[0] and not quantity_notation_prefix_match(query_parts[0], event_parts[0]):
        return False
    if explicit_time:
        query_time = event_time_prefix(query_event)
        query_dates = time_target_dates(query_time)
        if query_dates:
            stored_dates = stored_event_dates(event)
            if stored_dates and not query_dates.intersection(stored_dates):
                return False
            if not stored_dates and event_time_prefix(event) != query_time:
                return False
    if negative_event:
        if not negative_prefix_quantity_scope_match(query_parts, event_parts):
            return False
        return past_action_surface_match(normalize_quantity_notation_text(event_parts[1]), normalize_quantity_notation_text(query_parts[1]))
    return negative_positive_correction_match(topic, query_event, event, allow_progressive=allow_progressive)


# transitivity pairs (`熱を出した` write vs `熱出た？` query): the same real-world event
# canonicalizes into two shapes — を-write keeps the transitive verb, while the contraction
# query re-parses through the intransitive/emergence frame. within one topic key they are the
# same event; normalized comparison keys the intransitive form onto the transitive. bounded to
# high-frequency self-log pairs — both sides normalize, so same-form comparisons are unchanged
INTRANSITIVE_TRANSITIVE_PAIRS = {
    "出た": "出した", "付いた": "付けた", "消えた": "消した", "壊れた": "壊した",
    "止まった": "止めた", "入った": "入れた", "冷えた": "冷やした", "沸いた": "沸かした",
    "始まった": "始めた", "集まった": "集めた", "閉まった": "閉めた", "開いた": "開けた",
    "乾いた": "乾かした", "温まった": "温めた", "変わった": "変えた", "増えた": "増やした",
    "減った": "減らした", "落ちた": "落とした",
}


def transitivity_normalized_flat(surface):
    flat = re.sub(r"[をにへがは]", "", surface)
    for intrans, trans in sorted(INTRANSITIVE_TRANSITIVE_PAIRS.items(), key=lambda kv: -len(kv[0])):
        flat = flat.replace(intrans, trans)
    # noun script normalization: body-part nouns are written in either script with identical
    # meaning (`のど渇いた` write vs `喉渇いた？` query). both sides normalize to kanji, so
    # same-script comparisons are unchanged and normalization is deterministic — collisions
    # only merge strings that were already the same event
    flat = flat.replace("のど", "喉").replace("おなか", "お腹")
    return flat


def casual_positive_query_event_match(topic, query_event, event, explicit_time=False, time_frame_events=None):
    # amount-first payment/spend recall scans events across purpose keys. the stored surface
    # may postpose the amount (`電気代を5000円払った`) while the query canonicalizes it as the
    # object (`5000円を払った`); both assert payment of the same amount
    if not explicit_time and EVENT_MONEY_AMOUNT_RE.fullmatch(topic):
        query_pay = re.search(r"(?:使|払)(?:った|いました)", query_event)
        if query_pay and topic in event and query_pay.group(0) in event:
            return True
    # an attributive quantity in the query is part of the asked object (`2時間の映画`),
    # not a loose modifier: otherwise exact queries over-echo every other cut/length
    query_attributive = object_attributive_quantity(topic, query_event)
    if query_attributive and query_attributive != object_attributive_quantity(topic, event):
        return False
    # normalized-flat equality first: within one topic key, surfaces identical modulo
    # particles and transitivity-pair form ARE the same event — quantities/adjuncts stay in
    # the flat, so equality implies no contradiction. the parts path below rejects these on
    # the object slot (`水道を止めた` write vs `水道止まった？` query) — a lying denial for
    # memories that exist
    if not explicit_time:
        early_event_rest = event[len(event_time_prefix(event)):]
        early_query_rest = query_event[len(event_time_prefix(query_event)):]
        if transitivity_normalized_flat(early_event_rest) == transitivity_normalized_flat(early_query_rest):
            return True
        # noun-list object leniency (`卵と牛乳とパンを買った` stored, `卵買った？` queried):
        # the list event IS the purchase of each element and the echo answers with the
        # verbatim list surface either way — reducing the stored object to the queried
        # element is truthful, same design as the place-adjunct leniency. the compound
        # index already keys the event under each element; this is the matcher half
        list_object = re.fullmatch(r"(?P<object>[^を]{2,30})を(?P<action>.+)", early_event_rest)
        if list_object and "と" in list_object.group("object") and topic in list_object.group("object").split("と"):
            reduced = topic + "を" + list_object.group("action")
            if transitivity_normalized_flat(reduced) == transitivity_normalized_flat(early_query_rest):
                return True
    # chain-surface clause entailment (`昨日走りながら音楽を聞いた` stored, `昨日音楽を
    # 聞いた？` queried): the stored surface verbatim-contains the queried object+stem clause
    # — chain surfaces assert the object action as strongly as a standalone write, and the
    # echo answers with the full verbatim surface so the chain context stays visible. without
    # this every chain type (te/nagara/zuni/movement) denied plain queries for memories that
    # exist — the chain-wide write-ack lying gap. polarity/quantity mismatches stay visible on
    # the echoed surface, same design as the existing leniency family
    clause_query = re.fullmatch(r"(?P<object>[^を]{1,30})を(?P<action>[^を、。]{1,15}(?:た|だ|ました))", query_event[len(event_time_prefix(query_event)):])
    if clause_query:
        clause_stem = re.sub(r"(?:ました|た|だ)$", "", clause_query.group("action"))
        # the stem must participate in an ASSERTIVE ending, not a compound auxiliary:
        # `見に行った` (purpose — going to see never asserts seeing, #1007 guard), `見る`
        # (intention), and `買ってこなかった` (te-ki roundtrip — an exact compound claim by
        # #1019 design that must not broaden into the plain action) all carry the same
        # object+stem substring while asserting something weaker/different. reject when the
        # stem continues into に/る/よう or a te-form roundtrip/movement auxiliary
        # adjunct-tolerant clause match: canonical reordering moves companions/places inside
        # the clause (`映画を母と見て本を読んだ`), so the contiguous substring never appears
        # and every adjunct-bearing chain denied plain queries for memories that exist.
        # adjuncts are particle-terminated noun chunks or quantities — objects never match
        # that shape, so skipping them inside the clause is unambiguous
        clause_adjunct_slot = r"(?:[^をはがにへでとて、。]{1,10}(?:に|で|と|へ)|[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|センチ|m|cm|個|本|枚|人))"
        clause_match = re.search(re.escape(clause_query.group("object")) + "を(?:" + clause_adjunct_slot + r")*" + re.escape(clause_stem), event) if clause_stem else None
        clause_pos = clause_match.start() if clause_match else -1
        clause_tail = event[clause_match.end():] if clause_match else ""
        clause_compound = bool(re.match(r"(?:に|る|よう|て(?:こ|き|く|行|い)|で(?:こ|き|行|い)|なかった|ませんでした|ない)", clause_tail))
        if clause_stem and clause_pos >= 0 and not clause_compound:
            if not explicit_time:
                return True
            # explicit-time queries verify the date like the parts path: a chain surface
            # carries one time prefix for the whole utterance, so prefix equality or stored
            # date intersection is the same contract
            clause_time = event_time_prefix(query_event)
            clause_dates = time_target_dates(clause_time)
            if clause_dates:
                clause_stored = stored_event_dates(event)
                if clause_stored and clause_dates.intersection(clause_stored):
                    return True
            if event_time_prefix(event) == clause_time:
                return True
    # movement-clause entailment, same design as the object clause above: `昨日計測館に
    # 行って映画を見た` stores the destination visit in its first clause, so `昨日計測館に
    # 行った？` must not be denied — the surface verbatim-contains `計測館に行` and the echo
    # carries the chain context. the same assertive-ending guard applies: a stem continuing
    # into a roundtrip/movement auxiliary is a compound claim, not the plain visit
    movement_clause_query = re.fullmatch(r"(?P<dest>[^をにへ]{1,15})(?P<particle>に|へ)(?P<action>[^を、。]{1,12}(?:た|だ|ました))", query_event[len(event_time_prefix(query_event)):])
    if movement_clause_query:
        movement_stem = re.sub(r"(?:ました|た|だ)$", "", movement_clause_query.group("action"))
        movement_clause = movement_clause_query.group("dest") + movement_clause_query.group("particle") + movement_stem
        movement_pos = event.find(movement_clause) if movement_stem else -1
        movement_tail = event[movement_pos + len(movement_clause):] if movement_pos >= 0 else ""
        movement_compound = bool(re.match(r"(?:に|る|よう|て(?:こ|き|く)|で(?:こ|き))", movement_tail))
        if movement_stem and movement_pos >= 0 and not movement_compound:
            if not explicit_time:
                return True
            movement_time = event_time_prefix(query_event)
            movement_dates = time_target_dates(movement_time)
            if movement_dates:
                movement_stored = stored_event_dates(event)
                if movement_stored and movement_dates.intersection(movement_stored):
                    return True
            if event_time_prefix(event) == movement_time:
                return True
    query_parts = movement_intransitive_chain_parts(topic, query_event) or activity_intransitive_chain_parts(topic, query_event) or suru_intransitive_chain_parts(topic, query_event) or semantic_event_action_parts(topic, query_event)
    chain_event_parts = movement_intransitive_chain_parts(topic, event) or activity_intransitive_chain_parts(topic, event) or suru_intransitive_chain_parts(topic, event)
    event_parts = chain_event_parts or semantic_event_action_parts(topic, event)
    if not query_parts or not event_parts:
        # copula/noun states (`今日最悪だった`/`幸せだった`): no action parts exist by design —
        # the topic IS the state. the query body referencing the same state word is a truthful
        # match; rejecting here denied memories that exist (lying class)
        event_rest = event[len(event_time_prefix(event)):]
        query_rest = query_event[len(event_time_prefix(query_event)):]
        # explicit-time date verification, mirroring the parts path below: parts-less events
        # (occurrence/weather/emergence) return early here and never reach that check, so
        # timed queries (`昨日雨降った？`) were blanket-denied even when the memory exists
        # (lying class). verify the date inside the equality path instead
        def explicit_time_date_ok():
            if not explicit_time:
                return True
            query_time = event_time_prefix(query_event)
            query_dates = time_target_dates(query_time)
            if query_dates:
                stored_dates = stored_event_dates(event)
                if stored_dates:
                    return bool(query_dates.intersection(stored_dates))
                return event_time_prefix(event) == query_time
            if time_frame_events is not None:
                return event in time_frame_events
            return True
        # canonical-surface equality: both sides pass through the same write canonicalization,
        # so identical action sentences modulo time ARE the same event — weather/emergence/
        # nominalized-event verbs (`雨が降った`/`熱が出た`/`いいことがあった`) have no action
        # parts by design, and rejecting here denied memories that exist (lying class)
        if event_rest == query_rest and explicit_time_date_ok():
            return True
        # cross-transitivity writes (`熱を出した` stored, `熱出た？` queried): particles and the
        # verb-pair form are the only difference — the echo answers with the verbatim stored
        # surface either way, so a normalized comparison is truthful and missing it denies
        # memories that exist (lying class)
        if transitivity_normalized_flat(event_rest) == transitivity_normalized_flat(query_rest) and explicit_time_date_ok():
            return True
        # embedded place adjuncts (`荷物がコンビニで届いた`): parts-less surfaces carry no
        # te-chains (those have parts by construction), so a medial `Xで` segment is always a
        # place/method adjunct — a bare query does not name the place and the echo answers
        # with the verbatim surface either way, same design as the unfiltered enumeration path
        # strip place segments BEFORE flattening: after flattening the noun boundaries are
        # gone and the topic itself is indistinguishable from the adjunct. canonical
        # surfaces never lead with an adjunct (time is already stripped), so a `Xで`
        # segment following another particle is always a place/method adjunct
        strip_de = lambda surface: transitivity_normalized_flat(re.sub(r"(?<=[がをにへは])[^をにへがはでと、。]{1,10}で", "", surface))
        if strip_de(event_rest) == strip_de(query_rest) and explicit_time_date_ok():
            return True
        # season/first-time attributive leniency (`今年初めての雪が降った` stored, `雪降った？`
        # queried): the write-side index strips the attributive (#915), but the surface keeps
        # it verbatim and surface equality never matches. stripping the same pattern from both
        # rests mirrors the index contract — the echo answers with the verbatim surface, so
        # the response stays truthful (the first-time-ness is extra information, never a
        # contradiction). same design as the place-adjunct leniency above
        strip_attributive = lambda surface: re.sub(r"(?:今年|今シーズン|今月|今週)?(?:初めて|最初)の(?=\S)", "", surface)
        if strip_attributive(event_rest) == strip_attributive(query_rest) and explicit_time_date_ok():
            return True
        # habitual memory (`毎日ジョギングしてる`): the frequency frame is not a date — a bare
        # progressive query (`ジョギングしてる？`) is exactly the habitual surface minus that
        # frame. strip the frequency prefix from BOTH sides before comparing: cross-frequency
        # queries (`毎朝` write vs `毎日` probe) and bare queries then match on the shared
        # remainder. the echo answers with the full verbatim surface either way
        # habitual memory (`毎日ジョギングしてる`): the frequency frame is not a date — a bare
        # progressive query (`ジョギングしてる？`) is exactly the habitual surface minus that
        # frame. the freq lead may already be consumed by event_time_prefix, so strip the full
        # adjunct chain (freq/place/companion — all adjuncts the verbatim echo carries) from
        # both sides and compare the remainder. gated on the memory carrying a freq frame in
        # the raw surface so episodic events never overmatch
        def strip_habitual_chain(surface):
            # freq lead first; then place/companion adjuncts. the place strip must validate
            # its remainder: godan te-forms end in で (`読んで`), so an unguarded `Xで` strip
            # eats object+verb chunks — a real place adjunct is short and never leaves a
            # verb-fragment remainder
            rest = re.sub(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", "", surface)
            place_lead = re.match(r"^([^をはがにへ？\s、。]{1,4}?で)(?P<rem>.{2,})$", rest)
            if place_lead and not re.match(r"^(?:る|た|り|んで|って)", place_lead.group("rem")):
                rest = place_lead.group("rem")
            rest = re.sub(r"^" + EVENT_COMPANION_CORE + r"と", "", rest)
            return rest
        event_is_habitual = re.match(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", event)
        if not explicit_time and event_is_habitual:
            habitual_compare = strip_habitual_chain(event[len(event_time_prefix(event)):])
            query_compare = strip_habitual_chain(query_rest)
            if habitual_compare and habitual_compare == query_compare:
                return True
        existence_copula_query = re.fullmatch(re.escape(topic) + r"が(?:あった|ありました)", query_rest)
        copula_occurrence = re.fullmatch(re.escape(topic) + r"(?:だった|でした)", event_rest)
        if existence_copula_query and copula_occurrence and explicit_time_date_ok():
            return True
        state_surface = re.fullmatch(re.escape(topic) + r"(?:だった|だ|です|じゃなかった|ではなかった)", event_rest)
        if state_surface and event_rest == query_rest:
            return True
        # aspect mismatch (`昼寝した？` completive query vs `昼寝してた` progressive memory):
        # the echo surfaces the verbatim memory, so cross-aspect matching is truthful — the
        # user is asking about the same event under a different aspect. both sides reduce to
        # the stem once particles and aspect endings strip. negatives/desires never reduce to
        # the same stem (なかった/たい are not in the strip set), so polarity is safe
        if not explicit_time:
            strip_aspect = lambda surface: re.sub(
                r"(?:していました|していた|しています|している|でいました|でいた|でいます|でいる|ていました|ていた|ています|ている|してた|してる|てた|でた|てる|でる|ていない|てない|でいない|でない|ました|した|た|だ)$",
                "",
                re.sub(r"[をにへがは]", "", surface),
            )
            event_stem = strip_aspect(event_rest)
            query_stem = strip_aspect(query_rest)
            if event_stem and len(event_stem) >= 2 and event_stem == query_stem:
                # positive queries may truthfully echo a negative-completion memory
                # (`商品届いた？` -> `商品が届いてない。`). simple-past negatives are
                # deliberately not stripped: their aspect is a different claim
                if event_is_negative(event) and not re.search(r"(?:ていない|てない|でいない|でない)$", event_rest):
                    return False
                return True
        # receipt-normalized positive queries (`連絡来た？` -> `連絡をもらった`) and arrival
        # negative completion (`連絡が来てない`) are the same polarity pair despite different
        # canonical frames; without the bridge the positive query denies the negative memory
        if event_is_negative(event) and re.fullmatch(re.escape(topic) + r"が(?:来てない|来ていない)", event_rest) and re.fullmatch(INCOMING_COMMUNICATION_CORE, topic) and negative_positive_correction_match(topic, event, query_event, inverse_positive=True, allow_progressive=True) and explicit_time_date_ok():
            return True
        return False
    query_object = query_parts[0] or ""
    object_suffix_match = bool(query_object) and len(query_object) >= 2 and (event_parts[0] or "").endswith(query_object)
    # frequency frames are not objects: habitual memories (`毎朝走ってる`) carry 毎日/毎朝… in
    # the naive parts split's object slot, so a cross-frequency or freq-probe query must not
    # hard-reject on the mismatch — the action comparison below is the real check
    freq_object_pair = bool(
        re.fullmatch(r"毎日|毎朝|毎晩|毎週|毎月", query_parts[0] or "")
        and re.fullmatch(r"毎日|毎朝|毎晩|毎週|毎月", event_parts[0] or "")
    )
    if not freq_object_pair:
        # companion lead in the habitual object slot (`毎日弟と` vs `毎日`): the naive split
        # fuses the companion into the object slot — stripping freq+companion from both sides
        # leaves the same empty slot, and the action comparison below is the real check
        strip_freq_companion = lambda surface: re.sub(
            r"^" + EVENT_COMPANION_CORE + r"と", "",
            re.sub(
                r"^[^をはがにへ？\s、。]{1,10}?で", "",
                re.sub(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", "", surface or ""),
            ),
        )
        freq_object_pair = bool(
            re.match(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", query_parts[0] or "")
            and re.match(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", event_parts[0] or "")
            and not strip_freq_companion(query_parts[0])
            and not strip_freq_companion(event_parts[0])
        )
    # habitual object slots carry the adjunct chain verbatim (`毎朝駅で新聞` vs query `毎日新聞`):
    # freq/place/companion are adjuncts the echo surfaces, so compare the stripped remainder —
    # a hard reject here denies object-habitual memories that exist (lying class)
    strip_habitual_object = lambda surface: re.sub(
        r"^" + EVENT_COMPANION_CORE + r"と", "",
        re.sub(
            r"^[^をはがにへ？\s、。]{1,10}?で", "",
            re.sub(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", "", surface or ""),
        ),
    )
    habitual_object_match = bool(
        query_parts[0]
        and re.match(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", query_parts[0])
        and re.match(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", event_parts[0] or "")
        and strip_habitual_object(query_parts[0])
        and strip_habitual_object(query_parts[0]) == strip_habitual_object(event_parts[0])
    )
    # adjunct-subset leniency: query adjuncts verify a SUBSET of the stored adjunct chain —
    # `母と計測館で泳いだ` IS swimming with mom, so `母と泳いだ？` must not be denied (the
    # natural partial-recall shape: users rarely remember every adjunct). chunks are particle-
    # terminated adjunct units, so subset matching never crosses an object boundary. the
    # reverse direction (query names an adjunct the event lacks) correctly stays rejected —
    # the event does not verify that companion/place
    def adjunct_chunk_list(adjunct_text):
        return re.findall(r"[^をはがにへでとて、。]{1,10}(?:に|で|と|へ)|[0-9０-９一二三四五六七八九十]+(?:時間|分|回)", adjunct_text or "")
    query_adjunct_chunks = adjunct_chunk_list(query_parts[0])
    event_adjunct_chunks = adjunct_chunk_list(event_parts[0])
    adjunct_subset_match = bool(query_adjunct_chunks) and len(query_adjunct_chunks) < len(event_adjunct_chunks) or (bool(query_adjunct_chunks) and query_adjunct_chunks != event_adjunct_chunks)
    if adjunct_subset_match:
        scan_pos = 0
        for chunk in query_adjunct_chunks:
            found = False
            while scan_pos < len(event_adjunct_chunks):
                if event_adjunct_chunks[scan_pos] == chunk:
                    found = True
                    scan_pos += 1
                    break
                scan_pos += 1
            if not found:
                adjunct_subset_match = False
                break
    if query_parts[0] and event_parts[0] != query_parts[0] and not object_suffix_match and not freq_object_pair and not habitual_object_match and not adjunct_subset_match:
        # intransitive quantity slot: a verification count in the query (`3回走った？`) must not
        # contradict the stored quantity — the surface answer shows the truth either way, while
        # a hard rejection denies experiences that exist (lying class)
        if not re.fullmatch(EVENT_QUANTITY_CORE + r"?", query_parts[0] or ""):
            return False
    if explicit_time:
        query_time = event_time_prefix(query_event)
        query_dates = time_target_dates(query_time)
        if query_dates:
            stored_dates = stored_event_dates(event)
            if stored_dates and not query_dates.intersection(stored_dates):
                return False
            if not stored_dates and event_time_prefix(event) != query_time:
                return False
        elif time_frame_events is not None and event not in time_frame_events:
            return False
    query_quantity, _query_adjunct, query_bare = split_event_action_quantity(query_parts[1])
    event_quantity, _event_adjunct, event_bare = split_event_action_quantity(event_parts[1])
    if query_quantity and query_quantity != event_quantity:
        # count-vs-measurement mixed families (`3回走った？` vs stored `5キロ走った`) are not
        # contradictions — the 回 in the query is a verification count, not the event's unit.
        # rejecting here denied experiences that DO exist (lying class); fall through to the
        # loose surface match, which answers with the truthful surface
        query_is_count = query_quantity.endswith("回")
        event_is_count = (event_quantity or "").endswith("回")
        if query_is_count and not event_is_count:
            pass
        elif quantity_notation_scope_key(query_quantity) == quantity_notation_scope_key(event_quantity):
            pass
        elif query_is_count and event_is_count and count_quantity_value(query_quantity) == event_count(event):
            # count corrections retune the metadata count but keep the surface fossil — the
            # infix `3回` in `昨日映画を3回見た` stays after correction to 5. the truth is the
            # metadata count: without this check the exact query naming the TRUE count was
            # strict-rejected while the stale fossil count query echoed (inverted truthfulness)
            pass
        else:
            return False
    if event_is_negative(event):
        if not negative_prefix_quantity_scope_match(query_parts, event_parts):
            return False
        # general object te-ki negatives are exact compound claims, not plain core negation.
        # unlike corrections (where the user's `いや` retracts the prior claim), a positive
        # query must not treat `買ってきませんでした` as evidence about bare `買った`
        event_teki_positive_forms = teki_negative_core_positive_forms(event_parts[1])
        if event_teki_positive_forms and query_bare not in event_teki_positive_forms:
            return False
        # intransitive manner te-ki negatives (`泳いでこなかった`) are likewise exact:
        # they deny coming-by-that-manner, not the bare activity itself
        if event_parts[1] in ("走ってこなかった", "走ってきませんでした", "歩いてこなかった", "歩いてきませんでした", "泳いでこなかった", "泳いできませんでした"):
            return False
        # pass the full actions, not the pre-split bares: the splitter absorbs verb-internal
        # particles (`繋がる`) into the adjunct, leaving fragments (`らなかった`) that the
        # negative→positive normalization inside correction_action_matches cannot key on
        return correction_action_matches(normalize_quantity_notation_text(query_parts[1]), normalize_quantity_notation_text(event_parts[1]))
    if past_action_surface_match(query_bare, event_bare):
        return True
    # excess memory entails the plain action (`飲みすぎた` -> `飲んだ`), but not vice versa:
    # only reduce the STORED action, never infer excess from a plain memory
    if query_bare in excess_base_past_forms(event_bare):
        return True
    chain_parts = chained_intransitive_action_parts(event_bare)
    if chain_parts and chain_parts[3]:
        first_action = chained_first_past_surface(event_bare)
        return bool(first_action and past_action_surface_match(query_bare, first_action))
    # object-first chains (`薬を飲んで寝た`): the naive parts split puts the chain's te-form
    # into the object slot (`飲んで`) and the final verb into the action slot — a plain query
    # (`薬飲んだ？`) asks about the FIRST action, which the chain did perform. the echo
    # surfaces the full chain verbatim, so matching on the first action is truthful
    if event_parts[0] and event_parts[0] in ACTIVITY_TE_ACTIONS:
        first_action = ACTIVITY_TE_ACTIONS[event_parts[0]][1]
        return past_action_surface_match(query_bare, first_action)
    return False


COUNT_EXPERIENCE_QUERY_LEAD_RE = re.compile(r"^何回[、]?")
TEMPORAL_EXPERIENCE_QUERY_LEAD_RE = re.compile(r"^いつ(?!も|か)(?:は|ごろ|頃)?[、]?")
ADJUNCT_EXPERIENCE_QUERY_LEAD_RE = re.compile(r"^(?:どこで|どこに|どこへ|誰と|だれと|誰に|だれに|誰が|だれが|どうして|何で|なんで|なにで)[、]?")


def parse_count_experience_query(content):
    # aggregate lead `合計何時間泳いだ？`: the user asks the same amount question with an
    # aggregation framing — unstripped, the temporal parser fuses `合計`+`間` into a garbage
    # topic denial while the counted memory exists. exact aggregation is unsupported by
    # design; strip and delegate to the same truthful enumeration
    content = re.sub(r"^合計(?=何|どの|どれ|いくつ)", "", content.strip())
    # `何回XをVた？` asks about past counts; the memory answer is the topic's canonical
    # counted surfaces, identical to the topic-experience answer, so strip and delegate
    match = COUNT_EXPERIENCE_QUERY_LEAD_RE.match(content)
    if match and match.end() < len(content):
        return parse_experience_casual_query(content[match.end():])
    # time-prefixed count question `昨日は何回映画を見た？` — the natural word order puts the
    # time first; without this shape the query is unsupported even though the counted memory
    # exists (same lying-adjacent class as the infix form below)
    timelead = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")は?何回(?![目])(?P<rest>[^？]{1,15}?)[?？]", content.strip())
    if timelead:
        return parse_experience_casual_query(timelead.group("time") + timelead.group("rest") + "？")
    # infix form `映画を何回見た？` — without this rewrite the count filter matched nothing and
    # the answer lied `まだ覚えていません` despite existing events
    infix = re.fullmatch(r"(?P<head>.+?を)何回(?P<tail>[^？]{1,15}？)", content.strip())
    if infix:
        return parse_experience_casual_query(infix.group("head") + infix.group("tail"))
    # wo-drop infix `カレー何回食べた？` — same lying class; canonicalize through the write
    # parser so the segmentation oracle gets the を-anchored surface
    infix_wodrop = re.fullmatch(r"(?P<head>[^をはが？\s、。]{1,15}?)何回(?P<tail>[^？]{1,15}?)[?？]", content.strip())
    if infix_wodrop:
        parsed_body = parse_event_write(infix_wodrop.group("head") + infix_wodrop.group("tail"))
        if parsed_body:
            return parse_experience_casual_query(parsed_body[1] + "？")
    # object-quantity counters (`何個`/`何杯`/`何冊`...) ask the same kind of question as
    # 何回 but about object amount. exact numeric aggregation is unsupported; the counted
    # canonical surfaces themselves carry the answer (`リンゴを3個食べた`), so rewrite to the
    # plain experience query rather than fabricating a `何個リンゴ` topic denial
    # どのくらい/どれくらい + duration units are amount interrogatives — same truthful delegation: the canonical surface carries its quantity
    object_counter = r"(?:いくつ|何個|何杯|何冊|何枚|何本|何曲|何種類|何グラム|何キログラム|何リットル|何ミリリットル|何ページ|何カロリー|何キロカロリー|何メートル|何キロメートル|何キロ|何時間|何分|何日間|どのくらい|どれくらい|どのぐらい|どれぐらい)"
    lead = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")?(?:は)?(?P<count>" + object_counter + r")(?:の)?(?P<rest>[^？]{1,15}?)[?？]", content.strip())
    if lead and lead.group("rest"):
        return parse_experience_casual_query((lead.group("time") or "") + lead.group("rest") + "？")
    infix_object = re.fullmatch(r"(?P<head>.+?を)(?P<count>" + object_counter + r")(?P<tail>[^？]{1,15}?)[?？]", content.strip())
    if infix_object:
        return parse_experience_casual_query(infix_object.group("head") + infix_object.group("tail") + "？")
    infix_wodrop_object = re.fullmatch(r"(?P<head>[^をはが？\s、。]{1,15}?)(?P<count>" + object_counter + r")(?P<tail>[^？]{1,15}?)[?？]", content.strip())
    if infix_wodrop_object:
        parsed_body = parse_event_write(infix_wodrop_object.group("head") + infix_wodrop_object.group("tail"))
        if parsed_body:
            return parse_experience_casual_query(parsed_body[1] + "？")
    # cost amount questions (`コーヒーをいくらで買った？`/`コーヒーに何円使った？`) —
    # the purchase/spend surface carries the amount. as with count questions the topic
    # experience answer is the truthful answer carrier; extracting no topic fabricates
    # fragments like `買い` and denies memories that exist
    cost = re.fullmatch(r"(?:" + EVENT_TIME_PATTERN + r")?(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?:を|に|で|は)?(?:いくら|何円)(?:で)?(?P<tail>[^？]{0,15}?)[?？]", content.strip())
    if cost:
        return cost.group("topic")
    return None


WHEN_QUERY_INVERTED_RE = re.compile(r"^(?!いつ)(?P<body>.+?)(?:のは|は|の)いつ(?:ですか？|だっけ？?|かな？?|っけ？?|？)$")


def parse_temporal_experience_query(content):
    if future_time_past_tense_query(content):
        return None
    # aggregate lead `合計何時間泳いだ？`: unstripped, the 何 time arm consumes 何時 and fuses
    # `合計`+`間` into a garbage topic denial while the counted memory exists. same strip as
    # the count parser — the composition passes the original content to every parser
    content = re.sub(r"^合計(?=何|どの|どれ|いくつ)", "", content.strip())
    # `いつ映画を見た？` asks when; the answer is the topic's events, which already carry
    # their time surfaces, so strip the いつ lead and treat it as an experience query.
    # いつも/いつか are different words, not the when-question lead
    match = TEMPORAL_EXPERIENCE_QUERY_LEAD_RE.match(content)
    if match and match.end() < len(content):
        return parse_experience_casual_query(content[match.end():])
    time_lead = re.match(EVENT_TIME_PATTERN, content.strip())
    if time_lead and time_lead.end() < len(content.strip()):
        # `昨日のコンサートは…`: the time's attributive の must strip with the time word —
        # leftover の fused into eval-query topics (`のコンサート`) and denied memories
        # that exist. real topics essentially never start with の
        rest = re.sub(r"^(?:は|、|の)", "", content.strip()[time_lead.end():])
        casual = parse_experience_casual_query(rest)
        if casual:
            return casual
    # causal explanatory ending (`何で寝たの？`): the の is the explanation marker, not content.
    # strip it only behind an explicit causal lead; bare explanatory queries stay conservative
    if re.match(r"^(?:どうして|何で|なんで)[、]?", content):
        content = re.sub(r"の(?:ですか)?[?？]$", "？", content)
    # adjunct questions (`どこで/誰と映画を見た？`) — the stored surfaces carry the adjuncts, so the
    # plain experience answer answers the question. without this the query hit the topic index
    # empty-handed and answered `まだ覚えていません` for events that DO exist — a lying response
    adjunct = ADJUNCT_EXPERIENCE_QUERY_LEAD_RE.match(content)
    if adjunct and adjunct.end() < len(content):
        return parse_experience_casual_query(content[adjunct.end():])
    # infix adjunct questions (`映画を誰と見た？`): Japanese floats the adjunct after the object
    # as often as to the front; without this the form hit the empty topic index and answered
    # `まだ覚えていません` for events that DO exist — the same lying class as the lead form
    infix_adj = re.search(r"(?<=を)(?:誰と|だれと|どこで|どこに|どこへ)", content)
    if infix_adj:
        return parse_experience_casual_query(content[:infix_adj.start()] + content[infix_adj.end():])
    # direct form `飲みはいつ？`/`田中さんとの飲みはいつ？` — nominalized events carry their
    # dates in the surface, so the plain experience answer answers the question. companion
    # prefixes (`Xとの`/`Xと`) strip to the bare activity topic
    direct = re.fullmatch(r"(?P<body>[^？\s]{1,20}?)(?:は|って)いつ(?:だっけ|かな|ですか)?(?:か)?[?？]?", content.strip())
    if direct:
        direct_body = direct.group("body")
        direct_body = re.sub(r"^" + EVENT_COMPANION_CORE + r"との?", "", direct_body)
        if direct_body and not re.search(EVENT_TIME_PATTERN, direct_body) and direct_body not in ("何", "なに") and not re.search(r"(?:た|る|く|ぐ|す|つ|ぬ|ぶ|む|い|き|し|ます|の)$", direct_body):
            # noun-ish activity topics only — verb-ending bodies are real experience queries
            # handled elsewhere; returning the topic lets retrieval answer with dated surfaces
            # or honestly deny when nothing is stored
            if experience_index.get(direct_body):
                return direct_body
            # modifier stripping: `XのY` bodies index under the head noun Y
            stripped_body = re.sub(r"^[^の]{1,10}の", "", direct_body)
            if stripped_body != direct_body and experience_index.get(stripped_body):
                return stripped_body
            # no events under the topic: fall through so fact paths (birthday queries) still answer
    # inverted form `映画を見たのはいつ？` — rewrite to the plain experience query.
    # wo-drop bodies (`映画見たのいつだっけ？`) are canonicalized through the write parser first:
    # the casual query segments を-less input with index keys as oracle, but memory-guided
    # segmentation cannot split `映画見た` when 見た is not itself indexed — a false-negative
    # (lying) response for events that exist
    inverted = WHEN_QUERY_INVERTED_RE.fullmatch(content.strip())
    if inverted:
        body = inverted.group("body")
        parsed_body = parse_event_write(body)
        if parsed_body:
            body = parsed_body[1]
        return parse_experience_casual_query(body + "？")
    # infix-いつ inverted form `映画いつ見た？` — same question with the いつ floated forward
    infix_inverted = re.fullmatch(r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?:は|って)?いつ(?:頃|ごろ)?(?P<verb>[^？\s]{1,12}?)(?:の)?[?？]?", content.strip())
    if infix_inverted and not (infix_inverted.group("verb").rstrip("っけ").endswith(("た", "ました", "だ")) and not infix_inverted.group("topic").endswith("日")):
        # episodic when-queries are past-oriented: non-past verbs (`猫はいつ来る？`) and date-ish
        # fact topics (`入籍日いつだっけ`) belong to other paths — shadowing them is a lying inversion
        infix_inverted = None
    if infix_inverted:
        body = infix_inverted.group("topic") + re.sub(r"っけ$", "", infix_inverted.group("verb"))
        parsed_body = parse_event_write(body)
        if parsed_body:
            body = parsed_body[1]
            return parse_experience_casual_query(body + "？")
        # reconstruction can fail when the user drops the movement particle (`歯医者いつ行った？`
        # for a `歯医者に行った` event) — the bare topic still identifies the events, which is
        # truthful, while falling through would let the filter fabricate a lying empty answer
        return infix_inverted.group("topic")
    # clock-time recall `昨日何時に歯医者に行った？` — the event surface already carries the
    # clock, so plain retrieval answers it. strip the 何時/何時に infix and canonicalize;
    # without this the positive parser fabricates a lying 何時-topic or misses entirely
    # っけ/かな are interrogative-only markers; users often drop the question mark after them.
    # normalized here rather than at entry: inverted rewrites above need the っけ intact
    # only 何-leading forms: inverted `見たのいつだっけ` rewrites downstream need the っけ intact
    if re.match(r"^何(?:時|回|日)", content):
        if re.search(r"(?:っけ|っけか|かな|かしら)$", content):
            content = content + "？"
        if re.search(r"(?:っけ(?:か)?|かな|かしら)？$", content):
            content = re.sub(r"(?:っけ(?:か)?|かな|かしら)？$", "？", content)
    clock = re.fullmatch(r"(?P<head>^[^をはが？\s、。]{0,15}?)?何時(?!間|分)(?:に)?(?P<body>[^？\s]{2,20}?)(?:の)?[?？]", content.strip())
    if clock and clock.group("body"):
        head = (clock.group("head") or "").strip()
        body = head + clock.group("body")
        parsed_body = parse_event_write(body)
        if parsed_body:
            return parse_experience_casual_query(parsed_body[1] + "？")
        if head:
            return parse_experience_casual_query(clock.group("body") + "？")
    # verb-less date recall `歯医者いつだっけ？` — the topic alone identifies the events
    verbless = re.fullmatch(r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)いつ(?:だっけ|っけ|ですか|かな)?[?？]", content.strip())
    if verbless:
        return verbless.group("topic")
    return None


def casual_structured_query_body(content):
    # noise carries no query content but otherwise blocks every pattern below — a memory that
    # exists would be denied (`Xいつ食べたっけ😋`/`Xいつだっけ！`). interjections fuse into the
    # inverted-query topic (`えーっとカレー...` -> topic `えーっとカレー`) — same lying class.
    # correction-significant prefixes (いや/ごめん) never appear on query-shaped input here
    content = strip_trailing_noise(content.strip())
    content = re.sub(r"^(?:(?:そういえば|ところで|ちなみに|えーっと|えっと|えーと|あの|うーん|えー)[、，]?|(?:あれ|あら|ねえ|ねぇ|ほら|え|あ)[、，])", "", content)
    if re.match(r"^(?:どうして|何で|なんで)[、]?", content):
        content = re.sub(r"の(?:ですか)?[?？]$", "？", content)
    # cost questions resolve to the topic-level experience answer. keeping the verb here lets
    # the positive filter compare a cost-stripped surface against the cost-bearing memory and
    # empty an existing answer (`コーヒーを500円で買った` vs `コーヒーを買った？` is safe, but
    # `Xに使った` has no faithful action rewrite at all)
    cost = re.fullmatch(r"(?:" + EVENT_TIME_PATTERN + r")?(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?:を|に|で|は)?(?:いくら|何円)(?:で)?(?P<tail>[^？]{0,15}?)[?？]", content)
    if cost:
        return cost.group("topic") + "？"
    # inverted when-queries (`映画見たのいつだっけ？`/`映画いつ見た？`) resolve to the topic, but
    # the positive-confirmation filter would otherwise match the mangled interrogative surface
    # against events and empty the result — a lying response. rewrite to the canonical body
    inverted = WHEN_QUERY_INVERTED_RE.fullmatch(content.strip())
    if inverted:
        body = inverted.group("body")
        parsed_body = parse_event_write(body)
        return (parsed_body[1] if parsed_body else body) + "？"
    infix_inverted = re.fullmatch(r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?:は|って)?いつ(?:頃|ごろ)?(?P<verb>[^？\s]{1,12}?)(?:の)?[?？]?", content.strip())
    if infix_inverted and not (infix_inverted.group("verb").rstrip("っけ").endswith(("た", "ました", "だ")) and not infix_inverted.group("topic").endswith("日")):
        # episodic when-queries are past-oriented: non-past verbs (`猫はいつ来る？`) and date-ish
        # fact topics (`入籍日いつだっけ`) belong to other paths — shadowing them is a lying inversion
        infix_inverted = None
    if infix_inverted:
        body = infix_inverted.group("topic") + re.sub(r"っけ$", "", infix_inverted.group("verb"))
        parsed_body = parse_event_write(body)
        if parsed_body:
            return parsed_body[1] + "？"
        return infix_inverted.group("topic") + "？"
    # verb-less date recall `歯医者いつだっけ？` — without this the positive-confirmation parser
    # treats いつだっけ as a verb and fabricates the garbage query surface `歯医者をいつだ`,
    # emptying retrieval for events that exist. the bare topic carries no action to filter on
    verbless = re.fullmatch(r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)いつ(?:だっけ|っけ|ですか|かな)?[?？]", content.strip())
    if verbless:
        return verbless.group("topic") + "？"
    clock = re.fullmatch(r"(?P<head>^[^をはが？\s、。]{0,15}?)?何時(?!間|分)(?:に)?(?P<body>[^？\s]{2,20}?)(?:の)?[?？]", content.strip())
    if clock and clock.group("body"):
        head = (clock.group("head") or "").strip()
        parsed_clock = parse_event_write(head + clock.group("body"))
        if parsed_clock:
            return parsed_clock[1] + "？"
    for lead_re in (COUNT_EXPERIENCE_QUERY_LEAD_RE, TEMPORAL_EXPERIENCE_QUERY_LEAD_RE, ADJUNCT_EXPERIENCE_QUERY_LEAD_RE):
        match = lead_re.match(content)
        if match and match.end() < len(content):
            return content[match.end():]
    infix = re.fullmatch(r"(?P<head>.+?を)何回(?P<tail>[^？]{1,15}？)", content.strip())
    if infix:
        return infix.group("head") + infix.group("tail")
    infix_wodrop = re.fullmatch(r"(?P<head>[^をはが？\s、。]{1,15}?)何回(?P<tail>[^？]{1,15}?)[?？]", content.strip())
    if infix_wodrop:
        parsed_body = parse_event_write(infix_wodrop.group("head") + infix_wodrop.group("tail"))
        if parsed_body:
            return parsed_body[1] + "？"
    return content


def parse_clock_query(content):
    match = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r")の)?(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?:は)?何時(?:から|まで|ごろ|頃)?(?:だっけ|かな|なの)?(?:か)?[?？]", content.strip())
    if match:
        topic = match.group("topic")
        if topic in ("何", "なに", "いつ", "どこ", "誰"):
            return None
        return topic
    # verb-suffixed clock query (`明日何時に起きる？`/`何時に起きた？`): the topic-form regex
    # above cannot match (the verb trails 何時) — without this the query fell through every
    # path to `その予定は覚えていません` while the plan exists (misleading denial). resolve
    # the body through the write frame for the exact same topic derivation; unparseable
    # bodies return None and fall through unchanged
    # 何時間/何分 are duration interrogatives (`何時間泳いだ？` asks how LONG, not at what
    # o'clock) — the count parser owns them with truthful enumeration. without the lookahead
    # the verb-clock frame captured `間泳いだ` as a garbage body and misrouted the query
    verb_clock = re.fullmatch(r"(?:(?P<time>" + EVENT_TIME_PATTERN + r"))?(?:は)?何時(?!間|分)(?:に)?(?P<body>[^？\s]{2,20}?)(?:の)?[?？]", content.strip())
    if verb_clock:
        body = (verb_clock.group("time") or "") + verb_clock.group("body")
        parsed = parse_event_write(body)
        if not parsed and not verb_clock.group("time"):
            # timeless verb-only bodies (`何時に起きる？`) often parse only with a time
            # prefix — the topic derivation is direction-agnostic, so retry with a dummy
            parsed = parse_event_write("明日" + verb_clock.group("body"))
        if parsed:
            return parsed[0]
    return None


AVAILABILITY_QUERY_RE = re.compile(
    r"^(?P<time>" + EVENT_TIME_PATTERN + r")(?:は|って)?"
    r"(?P<state>空いて(?:る|いる|います|ます|ない|いない)|あいて(?:る|いる|います|ます|ない|いない)|暇|ひま)"
    r"(?:だ|です)?(?:の)?(?:か)?[?？]$"
)


def parse_availability_query(content):
    text = content.strip()
    # query-local particle drop: `日曜空いてる？` is unambiguous because the availability
    # predicate anchors the end, while bare weekday nouns remain protected everywhere else
    text = re.sub(r"^([月火水木金土日]曜日?)(?=空いて|あいて|暇|ひま)", r"\1は", text)
    # bare day-of-month (`24日は空いてる？`): same month inference as the copula-plan write —
    # availability questions are future-directed, so later this month else next
    bare_day_avail = re.match(r"^(?P<day>[0-9]{1,2}|[一二三四五六七八九十]{1,3})日(?=は|って)", text)
    if bare_day_avail:
        day_number = parse_count_text(bare_day_avail.group("day"))
        if day_number is not None and 1 <= day_number <= 31:
            today = current_date()
            month = today.month + (1 if day_number < today.day else 0)
            if month > 12:
                month = 1
            text = str(month) + "月" + str(day_number) + "日" + text[bare_day_avail.end():]
    match = AVAILABILITY_QUERY_RE.fullmatch(text)
    if not match:
        return None
    time_word = canonical_time_word(match.group("time"), future=True)
    negative = match.group("state").endswith(("ない", "いない"))
    return time_word, time_target_date(time_word, future=True), negative


def availability_event_state(event):
    rest = event[len(event_time_prefix(event)):].rstrip("。")
    rest = re.sub(r"(?:だ|です)$", "", rest)
    rest = re.sub(r"^(?:かなり|とても|すごく|めちゃくちゃ|めっちゃ|めちゃ|ちょっと|少し)", "", rest)
    if rest == "忙しい" or rest in ("空いてない", "空いていない", "あいてない", "あいていない"):
        return "busy"
    if rest in ("暇", "休み", "休日", "振替休日", "空いてる", "空いている", "空いています", "空いてます", "あいてる", "あいている", "あいています", "あいてます"):
        return "free"
    if rest in ("疲れている", "疲れています"):
        return "other"
    return None


def availability_query_answer(time_word, target_date, negative=False):
    if not target_date:
        return time_word + "の空き状況にはまだ答えられません。"
    events = [event for event in events_for_time(time_word, None, future=True) if event_is_future(event)]
    busy_events = [event for event in events if availability_event_state(event) == "busy"]
    free_events = [event for event in events if availability_event_state(event) == "free"]
    schedule_events = [event for event in events if availability_event_state(event) is None]
    if busy_events:
        # explicit busy/not-free memory answers both polarities truthfully
        return ("はい。" if negative else "いいえ。") + busy_events[-1] + "。"
    if schedule_events:
        if len(schedule_events) > MAX_EVENTS_PER_RESPONSE:
            return str(len(schedule_events)) + "件の予定があります。"
        return "予定があります。\n" + "\n".join(schedule_events) + "。"
    if free_events:
        return ("いいえ。" if negative else "はい。") + free_events[-1] + "。"
    # absence of a remembered plan is not evidence that the user is free; say exactly what is known
    return time_word + "の予定はまだ覚えていません。"


def parse_existence_yesno_query(content):
    # casual recall endings (`出張あるっけ`/`明日出張あるよね`) normalize to the plain yes/no
    # shape — っけ/よね are unambiguous interrogative markers, never write content
    if re.search(r"(?:っけ|よね)(?:か)?[?？]?$", content.strip()):
        content = re.sub(r"(?:っけ|よね)(?:か)?[?？]?$", "？", content.strip())
    # polite register (`明日出張がありますか`/`明日出張はありますか`): collapse ありますか to the
    # plain existence shape — verb-free copula morphology, no godan ambiguity. general polite
    # verb collapse (`見ましたか`) is the design-level backlog item: stems need the
    # polite_godan_past_forms reverse mapping validated against the action lexicons
    if re.search(r"ありますか[?？]?$", content.strip()):
        content = re.sub(r"(?:は)?ありますか[?？]?$", "ある？", content.strip())
    # bare weekday times mirror the write-side extension: `金曜飲み会ある？` resolves forward
    # like any future existence question
    match = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)(?:は)?(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?:が)?ある(?:の)?[?？]", content.strip())
    if not match:
        return None
    topic = match.group("topic")
    # こと-nominalized verb topics (`泳いだことある？` — also produced by the ありますか collapse
    # above) are experience queries, not plan-existence questions — owning them here denies
    # memories that exist with plan vocabulary (lying class). the experience path owns them
    if re.search(r"(?:た|だ|ました)こと$", topic):
        return None
    if topic in ("何", "なに", "予定"):
        return None
    # interrogative-containing topics (`明日何か予定ある？`/`何かある？`) are day-listing
    # queries owned by parse_time_query — the optional-が shape would otherwise shadow them
    # with a yes/no answer about the garbage topic `何か予定`
    if re.search(r"何|なに|なん", topic):
        return None
    return match.group("time"), topic


def parse_future_yesno_plan_query(content):
    content = normalize_transport_kuru_orthography(content.strip())
    content = MOVEMENT_FUTURE_POLITE_QUERY_RE.sub(lambda match: match.group(1) + "？", content)
    # こと-nominalized experience questions (`泳いだことありますか？`): the generic yes/no verb
    # matcher below treats `泳いだことあります` as a verb and owns the input, denying memories
    # that exist with plan vocabulary (the #1265 root cause). experience queries belong to
    # the casual-event path — refuse them here
    if re.search(r"(?:た|だ|ました)こと(?:は|が)?(?:ある|あります|ない)", content):
        return None
    # experience-existence queries (`泳いだ経験ある？`/`泳ぎの経験はある？`): ある ends in る,
    # so the generic matcher captures it as a future verb and owns the input with plan
    # vocabulary — denying experience memories that exist. an experience question is never
    # a future plan — same ownership-preemption design as the ことある guard
    if re.search(r"経験(?:は)?(?:が)?(?:ある|あります|ない)(?:か)?[?？]?$", content):
        return None
    # progressive queries (`泳いでる？`/`映画見てる？`): the generic yes/no matcher below ends
    # verbs at dictionary-form る, so a progressive surface (`泳いでる` ends in る!) is captured
    # as a future plan and owned with plan vocabulary — denying habitual/progressive memories
    # that exist. progressive aspect is present/ongoing, never a future plan — refuse here,
    # same ownership-preemption design as the ことある guard above
    if re.search(r"(?:てる|ている|てます|ています|でる|でいる|でます|でいます|してる|している)(?:か)?[?？]?$", content):
        return None
    polite_terminal = re.search(r"[^をはがにへ？\s、。]{1,10}ますか[?？]?$", content)
    if polite_terminal:
        content = re.sub(r"か[?？]?$", "？", content)
    purpose_query = re.fullmatch(
        r"(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)?(?:は)?"
        r"(?P<object>[^をはがにへ？\s、。]{1,15}?)(?P<objp>を)?(?P<stem>" + "|".join(PURPOSE_MASU_STEMS) + r")に"
        r"(?P<movement>" + MOVEMENT_VERB_FUTURE + r")(?:予定)?(?:の)?[?？]",
        content,
    )
    if purpose_query:
        purpose_object = purpose_query.group("object")
        purpose_stem = purpose_query.group("stem")
        if purpose_object in ("何", "なに", "誰", "どこ", "いつ"):
            return None
        # lexical activity nouns (`お花見に行く`) stay movement events; object-purpose
        # writes canonicalize with を, so the fused query needs the same boundary
        lexical_activity = purpose_object + purpose_stem in PURPOSE_LEXICAL_ACTIVITY_NOUNS or (len(purpose_object) == 1 and len(purpose_stem) == 1) or not valid_purpose_object_stem(purpose_object, purpose_stem)
        if purpose_query.group("objp") or not lexical_activity:
            return purpose_query.group("time"), purpose_object, purpose_stem + "に" + purpose_query.group("movement")
    drop_future_query = EVENT_DROP_WO_FUTURE_QUERY_RE.fullmatch(content)
    if drop_future_query and drop_future_query.group("topic") not in ("何", "なに", "誰", "どこ", "いつ") and not re.fullmatch(EVENT_TIME_PATTERN, drop_future_query.group("topic")):
        action = drop_future_query.group("action")
        if invalid_transport_drop_wo_topic(drop_future_query.group("topic"), action):
            drop_future_query = None
        elif not polite_terminal or polite_future_casual_forms(action):
            return drop_future_query.group("time"), drop_future_query.group("topic"), action
    match = re.fullmatch(
        r"(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)?(?:は)?(?:(?P<object>[^をはがにへ？\s、。]{1,15}?)(?:を|に|へ))?"
        r"(?P<verb>[^をはがにへ？\s、。]{1,10}?(?:う|く|ぐ|す|つ|ぬ|ぶ|む|る))(?:する)?(?:予定)?(?:の)?[?？]",
        content,
    )
    if not match:
        return None
    if polite_terminal and not polite_future_casual_forms(match.group("verb")):
        return None
    obj = match.group("object") or ""
    if obj in ("何", "なに", "誰", "どこ", "いつ") or match.group("verb") in ("する", "やる", "ある", "いる"):
        return None
    # indefinite-existence queries (`明日なにかある？`/`なんかある？`): the pronoun splits
    # across the object/verb boundary (`な`+`かある`) so neither group alone shows the
    # interrogative — these are plan-listing queries owned by parse_time_query, and a
    # yes/no capture here answers a schedule denial for plans that exist
    if re.search(r"(?:何|なに|なん)か(?:が)?(?:ある|あります)(?:の)?(?:か)?[?？]$", content.strip()):
        return None
    # interrogative verbs (`明日何する？`/`何をする？`) are time-listing queries handled by
    # parse_time_query — the yes/no branch runs earlier and must not shadow them. the 何 can
    # sit inside the verb when an unsupported time word fuses into it (`24日何する？` with bare
    # N日 unrecognized: verb `24日何する`) — digits in a verb are always fusion garbage too
    # どこ/誰/いつ lead the same listing-owned interrogatives as 何: `明日どこ行く？` is a
    # where-listing question owned by parse_time_query, and captured here the interrogative
    # fuses into the fake verb `どこ行く` — answering a schedule denial for plans that exist
    if re.search(r"(?:何|なに|なんか|どこ|誰|だれ|いつ)|[0-9０-９]|[一二三四五六七八九十]日", match.group("verb")):
        if re.search(r"(?:何|なに|なんか|どこ|誰|だれ|いつ)|[一二三四五六七八九十]日", match.group("verb")) or not quantity_movement_query_verb(match.group("verb")):
            return None
    # `明日予定ある？` is the bare plan-existence listing query, not a yes/no about a specific
    # plan — parse_time_query owns it and must not be shadowed
    if "予定" in match.group("verb") or match.group("verb").startswith("ある"):
        return None
    # time-less bare queries must be conservative: progressive (`してる？`) and experience
    # (`送ったことある？`) shapes end in the same u-class chars and would otherwise be captured
    # here, shadowing the habitual/past-experience paths behind them (the branch answers even
    # on zero matches). timed queries keep the loose shape — the time word already signals
    # future intent. bare ichidan future (`捨てる？`) is the accepted casualty
    if not match.group("time") and ("ことある" in match.group("verb") or re.search(r"(?:てる|ている|てた|ていた|んでる|んでた)$", match.group("verb"))):
        return None
    # benefactive request endings (`犬を教えてくれる？`/`説明してもらえる？`) are requests for
    # information, not yes/no questions about the user's plans — the fact-query path owns
    # them; capturing them here answers a knowledge request with a schedule denial (lying class)
    if re.search(r"て(?:くれる|くれ|もらえる|もらえます|ください|ほしい|ちょうだい|いただけます)(?:か)?$", match.group("verb")):
        return None
    return match.group("time"), obj, match.group("verb")


def parse_time_query(content):
    content = re.sub(r"^(?:そういえば|ところで|ちなみに|そして|それから|そのあと|その後|実は|あの[、ー]|えっと[、]?|うーん[、]?)[、]?", "", content.strip())
    # bare day-of-month lead (`24日は何をする？`): events are stored under absolute canonicals
    # (`12月24日`) — infer the month the same way the copula-plan write does. direction comes
    # from the verb suffix: future forms look forward (later this month else next), past forms
    # look back (earlier this month else last)
    bare_day_query = re.match(r"^(?P<day>[0-9]{1,2}|[一二三四五六七八九十]{1,3})日(?=は|の|何|なに|って)", content)
    if bare_day_query:
        day_number = parse_count_text(bare_day_query.group("day"))
        if day_number is not None and 1 <= day_number <= 31:
            future_cue = re.search(r"する|します|やる|ある|あります|予定", content)
            today = current_date()
            year, month = today.year, today.month
            if future_cue:
                if day_number < today.day:
                    month += 1
                    if month > 12:
                        month = 1
                        year += 1
            else:
                if day_number > today.day:
                    month -= 1
                    if month < 1:
                        month = 12
                        year -= 1
            content = str(month) + "月" + str(day_number) + "日" + content[bare_day_query.end():]
    content = resolve_bare_weekend(content)
    content = resolve_bare_weekday(content)
    content = re.sub(r"^([月火水木金土日]曜日?)(?=の(?:予定|用事|出来事))", lambda m: m.group(1) + "は", content)
    # bare weekday + interrogative (`土曜何する？`/`金曜何した？`): the time pattern requires
    # a particle after a bare weekday and the query never has one — without this the whole
    # listing query is unparseable even though weekday resolution is already direction-aware
    content = re.sub(r"^([月火水木金土日]曜日?)(?![にへはがをも、。の？?])(?=何|なに|誰|だれ|どこ|.{1,15}の(?:予定|予約|日)(?:がある|ある|あります|だ|です|か|？|$))", lambda m: m.group(1) + "は", content)
    # casual recall questions often drop the question mark after っけ/か
    if re.fullmatch(r".+(?:っけ|っけか|か)", content):
        content = content + "？"
    # casual questions drop the question mark after の (`昨日何してたの`). appending it is safe:
    # every consumer pattern still requires the full interrogative shape, and write-side
    # interrogative rejection means nothing here can flip a statement into a memory write
    if re.fullmatch(r".+(?<!。)(?<![0-9０-９])の", content):
        content = content + "？"
    # canonical plus conservative casual variants: dropped は/を, hiragana なに, してた/やった stems,
    # の/っけ/か endings, 何があった. excluded as different intents: どうだった(evaluation),
    # 何かした(yes/no), 教えて(indirect)
    daypart = r"(?:の(?:朝|昼|夜|夕方|晩))?"
    # `何かした？` is often classified yes/no, but the event list IS the correct answer to
    # both readings: empty means no, non-empty IS what happened. って is casual topicalization
    # of the time word. `昨日の出来事は？` is the same listing question
    match = re.fullmatch(r"(?:午前中|午前|午後|朝|昼|夜|夕方|晩)は?(?:何か|なにか|何|なに)(?:を)?(?:した|しました|してた|していた|やった)(?:の|っけ)?(?:か)?？", content)
    if match:
        return "今日", False
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")の出来事は?[?？]", content)
    if match:
        return match.group(1), False
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:のこと)?(?:を)?覚えて(?:る|いる|います)(?:か)?[?？]?", content)
    if match:
        return match.group(1), False
    # embedded-か listing (`昨日何してたか覚えてる？`): the か-nominalized form of the plain
    # listing query — without it the whole `何してたか` fuses into a fake topic and the answer
    # denies memories that exist
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")" + daypart + r"(?:って)?は?(?:何か|なにか|何|なに)(?:を)?(?:した|しました|してた|していた|やった)か覚えて(?:る|いる|います)(?:か)?[?？]?", content)
    if match:
        return match.group(1), False
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")" + daypart + r"(?:って)?は?(?:何か|なにか|何|なに)(?:を)?(?:した|しました|してた|していた|やった|があった)(?:の|っけ)?(?:か)?？", content)
    if match:
        return match.group(1), False
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")" + daypart + r"は?(?:何|なに)(?:を)?(?:するんだ|するの|する|します|やる)(?:の|っけ)?(?:か)?？", content)
    if match:
        return match.group(1), True
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")" + daypart + r"は?(?:何か|なにか|なんか)(?:あった|ありました)(?:の)?(?:か)?？", content)
    if match:
        return match.group(1), False
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")" + daypart + r"は?何(?:を)?する(?:予定|つもり)?(?:だっけ|の)?(?:か)?[?？]", content)
    if match:
        return match.group(1), True
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")" + daypart + r"は?(?:何か|なにか|なんか)(?:予定|用)?(?:がある|ある|あります)(?:の)?(?:か)?？", content)
    if match:
        return match.group(1), True
    # copula-plan yes/no queries (`金曜ディナーの予定ある？`/`明日ゴミの日？`): the yes/no
    # parser needs a verb and these noun-copula plans have none — but the day listing IS
    # the truthful evidence: the plan surfaces verbatim when it exists, and an empty day
    # answers no. same interrogative-is-the-answer design as the where/who shapes
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?[^をはがにへ、。？]{1,15}(?:の予定|の予約|の日)(?:がある|ある|あります|だ|です)?(?:の)?(?:か)?？", content)
    if match:
        return match.group(1), True
    # `明日予定ある？` — bare plan existence question, same listing answer
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:は|の)?予定(?:が)?(?:ある|あります)(?:の)?(?:か)?？", content)
    if match:
        return match.group(1), True
    # `何するか決めた？`/`考えてる？`/`かな` asks about FUTURE plans (the decision or the plan
    # itself), never a past event — without this the verb-recall pattern below eats the た of
    # 決めた and answers with past-direction memories, the wrong frame entirely
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")" + daypart + r"は?(?:何|なに)(?:を)?するか(?:決めた|決めました|考えて(?:る|いる|います)|かな)(?:の|っけ)?(?:か)?？", content)
    if match:
        return match.group(1), True
    # `Xは何がある？`/`何があるんだっけ` — existence-flavored day listing: same semantics as the
    # 予定ある？ shape above. future-oriented (people ask about what is ahead or due today)
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?(?:何|なに)(?:が)?ある(?:んだっけ|んだ|のっけ|の|っけ)?(?:か)?？", content)
    if match:
        return match.group(1), True
    # verb-specific object recall `昨日何を見たっけ？` — without this the positive parser
    # fabricates a 何-topic query and LIES empty. the day listing is truthful (the watched
    # items are in it); verb filtering would be better but needs action-keyed retrieval
    # count queries (`昨日何回ジム行った？`) are NOT this shape: the count path answers them
    # filtered by topic, while the day listing dumps every event of the day — including
    # answering a count question about events that never happened with unrelated memories
    # (misleading). the `回` right after 何 is the count interrogative — exclude it
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?(?:何|なに)(?!回)(?:を)?[^をはが、。？]{1,6}た(?:っけ|の)?(?:か)?？", content)
    if match:
        return match.group(1), False
    # where/who movement queries (`昨日どこ行った？`/`誰と行った？`): the interrogative is the
    # asked element, and the day listing answers truthfully — every movement surface carries
    # its destination/companion verbatim. same accepted design as verb-object recall above:
    # unfiltered enumeration beats the fabricated-topic denial (lying class) these fell into
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?どこ(?:に|へ|かに|かへ|か)?行(?:った|きました)(?:の|っけ)?(?:か)?？", content)
    if match:
        return match.group(1), False
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?誰(?:か)?と行(?:った|きました)(?:の|っけ)?(?:か)?？", content)
    if match:
        return match.group(1), False
    # general where/who activity queries (`昨日どこで遊んだ？`/`誰と遊んだ？`): same structure as
    # the movement shapes — the surfaces carry place/companion verbatim, and the alternative is
    # a fabricated-topic denial or generic fallback for memories that exist (lying class).
    # verb width mirrors the object-recall pattern above; 誰と行った is already covered but
    # the overlap is harmless — identical answer
    # godan nasal-stem verbs end in だ not た (`遊んだ`/`読んだ`) — [ただ] covers both
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?どこで[^をはが、。？]{1,6}[ただ](?:っけ|の)?(?:か)?？", content)
    if match:
        return match.group(1), False
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?誰(?:か)?と[^をはが、。？]{1,6}[ただ](?:っけ|の)?(?:か)?？", content)
    if match:
        return match.group(1), False
    # visitor queries (`昨日誰か来た？`/`誰来た？`): arrival memories are person-topic events
    # (`母が来た`) and the day listing answers truthfully — the surfaces carry the visitor
    # verbatim. same interrogative-is-the-answer design as the movement shapes
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?誰(?:か)?(?:が)?来(?:た|ました)(?:の|っけ)?(?:か)?？", content)
    if match:
        return match.group(1), False
    # time-less where/who movement queries (`どこ行った？`/`誰と行った？`): the MOST natural
    # recall shape drops the time word entirely. a time default would be a fabrication —
    # the truthful semantics is scan-all: every movement event answers the question, and
    # the surfaces carry their own dates. sentinel consumed in the retrieval branch
    if re.fullmatch(r"どこ(?:に|へ|かに|かへ|か)?行(?:った|きました)(?:の|っけ)?(?:か)?？", content):
        return "__scan_all_movement__", False
    if re.fullmatch(r"誰(?:か)?と行(?:った|きました)(?:の|っけ)?(?:か)?？", content):
        return "__scan_all_movement__", False
    # timed bare cost queries (`昨日いくら使った？`): the time word resolves normally —
    # the consumer post-filters the day's events to cost-bearing surfaces keyed off the
    # raw query shape (surfaces carry amount+date verbatim, truthful enumeration)
    timed_cost = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?(?:いくら|何円)(?:で)?(?:使った|使いました|かかった|かかりました|払った|払いました)(?:の|っけ)?(?:か)?？", content)
    if timed_cost:
        return timed_cost.group(1), False
    # time-less bare cost queries (`いくら使った？`/`何円かかった？`): no object means every
    # cost-bearing memory answers the question — the surfaces carry amount+date verbatim.
    # the topic-requiring cost regex cannot represent this, and falling through emptied
    # into a misleading denial while 円-amount memories existed. scan-all sentinel, same
    # design as movement
    if re.fullmatch(r"(?:いくら|何円)(?:で)?(?:使った|使いました|かかった|かかりました|払った|払いました)(?:の|っけ)?(?:か)?？", content):
        return "__scan_all_cost__", False
    # future where/who movement queries (`明日どこ行く？`/`誰と行く？`): same interrogative-is-
    # the-answer structure as the past shapes — the plan surfaces carry destination/companion
    # verbatim, and the alternative was `その予定は覚えていません` for plans that exist (lying)
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?どこ(?:に|へ|かに|かへ|か)?行(?:く|きます)(?:の|っけ)?(?:か)?？", content)
    if match:
        return match.group(1), True
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?誰(?:か)?と行(?:く|きます)(?:の|っけ)?(?:か)?？", content)
    if match:
        return match.group(1), True
    # means/manner yes/no movement queries (`昨日電車で行った？`): で never marks a movement
    # destination (those take に/へ), so a leading Xで segment is always a means/place
    # adjunct. the surface carries the adjunct verbatim — the listing answers truthfully
    # either way (same accepted design as 何かした？: the events ARE the answer to both
    # readings); the alternative was fabricated-topic denial for memories that exist
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?[^をはがにへ、。？]{1,6}で行(?:った|きました)(?:の|っけ)?(?:か)?？", content)
    if match:
        return match.group(1), False
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")の予定(?:は？|を?(?:全部)?教えて(?:ください|ほしい)?。?|を?全部教えて(?:ください|ほしい)?。?)", content)
    if match:
        return match.group(1), True
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")の経験(?:は？|を?(?:全部)?教えて(?:ください|ほしい)?。?|を?全部教えて(?:ください|ほしい)?。?)", content)
    if match:
        return match.group(1), False
    # bare time-only question `日曜は？`/`明日は？` — the time frame itself is the question;
    # future-directed since nobody asks about a bare past day this way without more context
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")は[?？]", content)
    if match:
        return match.group(1), True
    # bare weekday question `日曜は？` — the weekday pattern already eats the は particle,
    # so the question is just the time word plus the question mark
    match = re.fullmatch(r"((?:[月火水木金土日]曜日?)(?:に|は))[?？]", content)
    if match:
        return match.group(1), True
    return None


def is_time_plan_query_topic(text):
    # genitive `日曜の予定` drops the particle that EVENT_TIME_PATTERN normally requires;
    # in this guard position the bare weekday is a time expression, not a topic noun
    return bool(
        re.fullmatch(EVENT_TIME_PATTERN + r"(?:の(?:朝|昼|夜|夕方|晩))?", text)
        or re.fullmatch(r"[月火水木金土日]曜日?", text)
    )


def time_query_suffix(time_word, future=False):
    return "何をする？" if future or is_future_time_word(time_word) else "何をした？"


def status_retimed_event_text(event, time_word, count=None, future_query=False, past_reference=True):
    text = retimed_event_text(event, time_word, count)
    if future_query or not past_reference or not event_is_future(event):
        return text
    if text.endswith("予定"):
        return text + "でした"
    prefix = event_time_prefix(text)
    rest = text[len(prefix):] if prefix else text
    return (prefix or time_word) + "「" + rest + "」という予定でした"


def compressed_time_event_phrases(counted, time_word):
    return counted[:1] + [event[len(time_word):] if event_time_prefix(event) == time_word else event for event in counted[1:]]


def canonical_time_event_text(time_word, events, future=False, subject_query=None):
    target_date = time_target_date(time_word, future=future)
    past_reference = not future and (target_date is None or target_date <= current_date().isoformat())

    def render(selected_events, prefix=""):
        counted = [status_retimed_event_text(event, time_word, event_count_on_date(event, target_date), future, past_reference) for event in selected_events]
        answer = prefix + "\n".join(compressed_time_event_phrases(counted, time_word)) + "。"
        subject_text = subject_query + "は" if subject_query else ""
        return f"ユーザー: {time_word}{subject_text}{time_query_suffix(time_word, future)}" + chr(10) + f"応答: {answer}◆" + chr(10)

    full_text = render(events)
    if len(events) <= MAX_EVENTS_PER_RESPONSE or len(encode(full_text)) <= MAX_EVENT_ANSWER_TOKENS:
        return full_text
    shown_events = events[-MAX_EVENTS_PER_RESPONSE:]
    return render(shown_events, str(len(events)) + "件の記録があります。\n")


ALL_FUTURE_PLAN_QUERY_RE = re.compile(r"^(?:今後の)?(?:何か|なにか)?予定(?:は？|を?(?:全部)?教えて(?:ください|ほしい)?。?|(?:は|が)?ある[?？]?|(?:は|が)?あります(?:か)?[?？]?)$")


def all_future_plan_items():
    rows = []
    order = {event: index for index, event in enumerate(experience_order())}
    for topic, topic_events in experience_index.items():
        if topic.startswith("__"):
            continue
        today = current_date().isoformat()
        future_events = [
            event for event in topic_events
            if event_is_future(event) and event_has_upcoming_occurrence(event)
        ]
        future_events = without_duplicate_future_surfaces(without_confirmed_future_plans(topic, future_events))
        for event in future_events:
            dates = sorted(stored_event_dates(event))
            if dates:
                sort_date = dates[0]
            else:
                # undated events must not sort as infinitely-future: week/month-range events
                # (`来週検診がある`) carry no date metadata by design (count-correction range
                # semantics), but sorting them at 9999 lets a handful of them flood the
                # tail-slice of long plan listings and push real dated plans out of view
                prefix = event_time_prefix(event).rstrip("に")
                event_range = time_range(prefix)
                sort_date = event_range[0] if event_range else (time_target_date(canonical_time_word(prefix), future=True) or "9999-12-31")
            rows.append((sort_date, order.get(event, -1), topic, event))
    rows.sort()
    return rows


DESIRE_QUERY_RE = re.compile(r"^(?:何か|なにか)?(?:やりたいこと|したいこと)(?:は|が)?(?:ある|あります)(?:か)?[?？]?$|^(?:やりたいこと|したいこと)(?:は?|を?)(?:教えて|は？)[。?？]?$")


def all_desire_items():
    rows = []
    order = {event: index for index, event in enumerate(experience_order())}
    for topic, topic_events in experience_index.items():
        if topic.startswith("__"):
            continue
        for event in topic_events:
            if re.search(r"たい(?:なあ|な)?。?$", event):
                rows.append((order.get(event, -1), topic, event))
    rows.sort()
    return rows


def all_future_plan_answer(rows):
    if not rows:
        return "予定はまだ覚えていません。"
    lines = []
    for _date, _order, _topic, event in rows:
        for time_word, count, base_event in event_occurrences(event):
            lines.append(retimed_event_text(base_event, time_word, count))
    if len(lines) <= MAX_EVENTS_PER_RESPONSE:
        return chr(10).join(lines) + "。"
    return str(len(lines)) + "件の予定があります。" + chr(10) + chr(10).join(lines[-MAX_EVENTS_PER_RESPONSE:]) + "。"


FACT_QUERY_RE = re.compile(
    r"(?!好きな)([^は？\s]{1,15}?)(?:(?:について|を|のこと|のことを)(?:詳しく)?(?:教えて|おしえて|説明して|せつめいして)(?:ください|ほしい|くれる？|もらえる？|もらえますか？|いただけますか？)?|の意味を(?:教えて|おしえて|説明して|せつめいして)(?:ください|くれる？|もらえる？)?|(?:って|は)何(?:なの)?か(?:教えて|おしえて|説明して|せつめいして)(?:ください|くれる？|もらえる？)?|の意味が(?:わからない|分からない|分かりません)(?:です)?(?:。)?(?:？)?|とはなんですか？|とはなに？|とはなんなの？|はどんなものですか？|ってどんなものですか？|はどういうものですか？|ってどういうものですか？|はどういう意味ですか？|ってどういう意味ですか？|の意味ってなんですか？|の意味って何？|の意味ってなに？|について知っている？|を知っている？|って知っている？|は知っている？|のことを知っている？|のこと知っている？|の意味は何？|の意味は？|の意味を教えて|の意味が知りたい|ってどんなもの？|ってどういうもの？|のことが知りたい|のこと知りたい|が知りたい|って何なのか教えて|は何なのか教えて|って何か教えて|は何か教えて|について詳しく教えてほしい|を詳しく教えてほしい|について詳しく教えて|を詳しく教えて|について詳しく説明してほしい|を詳しく説明してほしい|について詳しく説明して|を詳しく説明して|のことを説明してほしい|のことを説明して|のこと説明して|について説明してほしい|を説明してほしい|とは？|とは何？|は何？|は何ですか？|は何なの？|って何？|って何ですか？|って何なの？|はなに？|ってなに？|はなんですか？|ってなんですか？|はなんなの？|ってなんなの？|はどんなもの？|はどんな[^は？\s]{1,10}？|ってどんな[^は？\s]{1,10}？|はどういうもの？|ってどういう意味？|はどういう意味？|はどんな？|ってどんな？|はどう？|ってどう？|ってどういうこと？|はどういうこと？|のこと教えて|のことを教えて|について教えて|を教えて|教えて$|について(?:全部|もっと)(?:詳しく)?教えて(?:ください|ほしい)?|のこと(?:を)?(?:全部|もっと)(?:詳しく)?教えて(?:ください|ほしい)?|について教えてほしい|を教えてほしい|について知りたい|を知りたい|について知ってる？|を知ってる？|って知ってる？|は知ってる？|って知っていますか？|は知っていますか？|のこと知ってる？|のことを知ってる？|について知っていますか？|を知っていますか？|について説明して|を説明して|の図鑑説明(?:を)?(?:教えて|説明して|ください)?|の説明(?:を)?(?:教えて|説明して|ください)?|が気になる|はいつ？|はいつですか？|はいつなの？|っていつ？|っていつだっけ|はいつだっけ|いつだっけ|はいつかな|いつかな|はどこ？|はどこですか？|はどこなの？|ってどこ？|ってどこですか？|はどこだっけ(?:か)?？?|ってどこだっけ(?:か)?？?|は何だっけ(?:か)?？?|はなんだっけ(?:か)?？?|って何だっけ(?:か)?？?|ってなんだっけ(?:か)?？?|なんだっけ(?:か)?？?|は何歳？|は何歳ですか？|は何歳だっけ(?:か)?？?|って何歳？|は何歳かな？?|は？|って？|(?<![ただ])？)"
)


FACT_FORGET_RE = re.compile(r"^(?P<name>[^は？\s、。]{1,15})(?:のこと|について)(?:は)?忘れて(?:ください)?[。]?$")


FACT_VERIFICATION_RE = re.compile(r"^(?P<name>[^は？\s、。]{1,15})(?:は|って)(?P<value>[^は？。]{1,30}?)(?:です)?(?:か|の)?[?？]$")
VERIFICATION_INTERROGATIVE_RE = re.compile(r"何|なに|なん|どこ|いつ|どう|どんな|誰")


FAVORITE_QUERY_RE = re.compile(r"(?:私の|うちの)?好きな([^は？\s]{1,15}?)(?:は何ですか？|はなんですか？|は何なの？|はなんなの？|は何だっけ(?:か)?？?|はなんだっけ(?:か)?？?|って何だっけ(?:か)?？?|ってなんだっけ(?:か)?？?|は何？|はなに？|はなん？|って何ですか？|ってなんですか？|って何なの？|ってなんなの？|って何？|ってなに？|ってなん？|は？|って？)")


def canonical_user_text(content):
    # shortcut: canonicalize fact statements to the trained punctuated form; upgrade by variety-training write-ack examples (they are static today)
    match = re.fullmatch(r"(好きな[^は？]{1,20}は[^。？]{1,30}です)", content)
    if match:
        return match.group(1) + "。"
    copula_less_fact = favorite_fact_parts(content)
    if copula_less_fact:
        return "好きな" + copula_less_fact[0] + "は" + copula_less_fact[1] + "です。"
    favorite_query = FAVORITE_QUERY_RE.fullmatch(content)
    if favorite_query and content != "好きな" + favorite_query.group(1) + "は？":
        return "好きな" + favorite_query.group(1) + "は？"
    # shortcut: rewrite generic queries "Xとは？" / "Xは何ですか？" into the trained favorite-schema query
    qm = FACT_QUERY_RE.fullmatch(content)
    eq = re.fullmatch(r"([^は？\s]{1,15})の経験を教えて", content)
    if not eq:
        plan_eq = re.fullmatch(r"([^は？\s]{1,15})の予定(?:は？|を?(?:全部)?教えて(?:ください|ほしい)?。?)", content)
        if plan_eq and not is_time_plan_query_topic(plan_eq.group(1)):
            eq = plan_eq
    tq = parse_time_query(content)
    subject_tq = parse_time_subject_query(content)
    subject_eq = parse_subject_experience_query(content)
    if subject_eq:
        subject, topic = subject_eq
        return subject + "の" + topic + "の経験は？"
    if eq:
        return eq.group(1) + "の経験は？"
    if subject_tq:
        time_word, subject, future = subject_tq
        return time_word + subject + "は" + time_query_suffix(time_word, future)
    if tq:
        time_word, future = tq
        time_word = canonical_time_word(time_word, future=future)
        return time_word + time_query_suffix(time_word, future)
    # count before temporal: count is strictly more specific (requires 何回) and temporal greedily
    # swallows the count infix into its topic (`昨日何回映画を見た？` -> `何回映画`), a lying-class denial
    casual_eq = parse_count_experience_query(content) or parse_temporal_experience_query(content) or parse_experience_casual_query(content)
    if casual_eq:
        casual_eq = resolve_pronoun_query_topic(casual_eq)
    if casual_eq:
        return casual_eq + "の経験は？"
    if qm:
        return "好きな" + qm.group(1) + "は？"
    return content


def messages_to_prompt(messages):
    # full conversation history; prefix training made the model robust to multi-turn context.
    # shortcut: drop historical fact-write/query turns (and their response) once a later user turn exists —
    # facts and answers live in memory, and their echo in context breaks first-token selection (Q23) and
    # drags retrieval onto the wrong episode or gibberish (research-log #94). upgrade by echo-resistant training
    last_user = max((i for i, m in enumerate(messages) if m.get("role", "user") == "user"), default=-1)
    skip = set()
    for i, message in enumerate(messages):
        if message.get("role", "user") == "user" and i < last_user:
            content = canonical_user_text(message_content(message).strip())
            if is_fact_write(content) or content.endswith("？"):
                skip.add(i)
                if i + 1 < len(messages) and messages[i + 1].get("role") == "assistant":
                    skip.add(i + 1)
    lines = []
    for i, message in enumerate(messages):
        if i in skip:
            continue
        content = message_content(message).strip().replace("◆", "")
        if not content:
            continue
        role = message.get("role", "user")
        if role != "assistant":
            content = canonical_user_text(content)
        lines.append(("応答: " if role == "assistant" else "ユーザー: ") + content)
    return "\n".join(lines) + "\n応答: " if lines else "応答: "


REMEMBER_COMMAND_RE = re.compile(r"^(?P<inner>.+?)(?:って|ことを?)(?:覚えて|おぼえて)(?:おいて|いて|ください)?[。！!]?$")


def unwrap_remember_command(content):
    # explicit memory-directed commands (`映画を見たって覚えておいて`) unwrap to the inner
    # statement, which still goes through full write validation. state forms (`覚えてる/いる`)
    # do not match: they end in る, not the imperative te-form
    match = REMEMBER_COMMAND_RE.fullmatch(content.strip())
    if match and len(match.group("inner")) >= 4:
        return match.group("inner")
    return content


def latest_user_memory_text(messages):
    global DISCOURSE_LAST_CORRECTED_EVENT
    for message in reversed(messages):
        if message.get("role", "user") == "user":
            content = message_content(message)
            content = unwrap_remember_command(content)
            event_cancellation = parse_event_cancellation(content)
            if event_cancellation:
                cancel_topic, cancel_events, cancel_date = event_cancellation
                for cancel_event in cancel_events:
                    delete_experience_event(topic_for_event(cancel_event) or cancel_topic, cancel_event, cancel_date)
                return ""
            bare_favorite = parse_bare_favorite_correction(content)
            if bare_favorite:
                bare_key, bare_value = bare_favorite
                knowledge_index.setdefault(bare_key, [])[:] = [bare_value]
                save_knowledge(knowledge_index)
                return ""
            fact_replacement = parse_fact_replacement(content)
            if fact_replacement:
                replace_key, replace_old, replace_new = fact_replacement
                aspects = knowledge_index.get(replace_key, [])
                if replace_old in aspects:
                    aspects[aspects.index(replace_old)] = replace_new
                save_knowledge(knowledge_index)
                return ""
            fact_retraction = parse_fact_retraction(content)
            if fact_retraction:
                retract_key, retract_value = fact_retraction
                aspects = knowledge_index.get(retract_key, [])
                if retract_value in aspects:
                    aspects.remove(retract_value)
                if not aspects:
                    knowledge_index.pop(retract_key, None)
                save_knowledge(knowledge_index)
                return ""
            event_correction = parse_event_correction(content) or parse_postponement(content)
            if event_correction:
                kind = event_correction[0]
                if kind == "replace":
                    _, old_topic, old_event, new_topic, new_event, target_date = event_correction
                    if old_event:
                        delete_experience_event(old_topic, old_event, target_date)
                    write_experience_event(new_topic, new_event)
                elif kind == "delete_time":
                    time_word = event_correction[1]
                    target_date = time_target_date(time_word)
                    for event in list(events_for_time(time_word)):
                        topic = topic_for_event(event)
                        if topic:
                            delete_experience_event(topic, event, target_date)
                elif kind == "delete_events":
                    for topic, event, target_date in event_correction[1]:
                        delete_experience_event(topic, event, target_date)
                elif kind == "delete_negative":
                    _, topic, event, negative_event, target_date = event_correction
                    # chain cancellation recomposition: dropping the whole chain surface loses
                    # the non-cancelled clauses with it — rewrite to the remainder when the
                    # cancelled clause isolates cleanly, delete only when it does not
                    remaining_surface = chain_cancel_remaining_surface(topic, event)
                    if remaining_surface:
                        if replace_experience_event_surface(topic, event, remaining_surface):
                            if topic not in remaining_surface:
                                # the rewritten remainder no longer involves the cancelled topic —
                                # rekey to the remainder's own primary, parsed properly: te-chain
                                # scanning only covers object clauses, so nagara remainders
                                # (`昨日走った` — stem-activity intransitive) stranded the surface
                                # in the cancelled bucket with every stem query denying it
                                cancel_rekey = None
                                parsed_remainder = parse_event_write(remaining_surface)
                                if parsed_remainder:
                                    cancel_rekey = parsed_remainder[0]
                                if not cancel_rekey:
                                    cancel_leftovers = chain_cancel_remaining_objects(topic, event)
                                    cancel_rekey = cancel_leftovers[0] if cancel_leftovers else None
                                if cancel_rekey:
                                    cancel_bucket = experience_index.get(topic, [])
                                    if remaining_surface in cancel_bucket:
                                        cancel_bucket.remove(remaining_surface)
                                        if not cancel_bucket:
                                            experience_index.pop(topic, None)
                                        rekey_bucket = experience_index.setdefault(cancel_rekey, [])
                                        if remaining_surface not in rekey_bucket:
                                            rekey_bucket.append(remaining_surface)
                                        save_experience_index(experience_index)
                    else:
                        delete_experience_event(topic, event, target_date)
                    write_experience_event(topic, negative_event)
                elif kind == "replace_negative":
                    _, topic, negative_event, positive_event, target_date = event_correction
                    delete_experience_event(topic, negative_event, target_date)
                    write_experience_event(topic, positive_event)
                elif kind == "duration":
                    _, topic, event, duration, _target_date = event_correction
                    new_event = duration_replaced_event_text(topic, event, duration)
                    if new_event:
                        replace_experience_event_surface(topic, event, new_event)
                elif kind == "count":
                    _, topic, event, count, target_date = event_correction
                    if count <= 0 and not (target_date and len(event_date_counts(event)) > 1):
                        delete_experience_event(topic, event)
                    else:
                        # a count correction resolves the alias ambiguity: keep the matched
                        # representative and make its count the total for the semantic group
                        collapse_semantic_past_event_group(topic, event)
                        set_event_count(event, count, target_date)
                        save_experience_index(experience_index)
                elif kind == "object_replace":
                    _, topic, event, new_object, _target_date = event_correction
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    _object_part, action_part = rest_surface.split("を", 1)
                    new_event = prefix + new_object + "を" + action_part
                    old_dates = dict(event_date_counts(event))
                    delete_experience_event(topic, event)
                    write_experience_event(new_object, new_event)
                    if old_dates:
                        experience_index.setdefault(EVENT_DATE_KEY, {})[new_event] = old_dates
                        save_experience_index(experience_index)
                elif kind == "event_rewrite":
                    rekey_target = event_correction[5] if len(event_correction) > 5 else None
                    _, topic, event, new_event, _target_date = event_correction[:5]
                    rewrite_replaced = replace_experience_event_surface(topic, event, new_event)
                    # a rewrite whose time prefix changed (time+adjunct simultaneous correction)
                    # moves the occurrence itself — the surface replace copies the OLD resolved
                    # date verbatim, so exact-date queries keep matching the wrong day. rebuild
                    # the metadata exactly like the adjunct_replace arm does — AFTER the replace,
                    # which would otherwise overwrite the rebuild with the stale copied dates
                    old_time_prefix = event_time_prefix(event)
                    new_time_prefix = event_time_prefix(new_event)
                    if rewrite_replaced and new_time_prefix and new_time_prefix != old_time_prefix:
                        total = sum(event_date_counts(new_event).values()) or 1
                        was_future = bool(stored_event_dates(new_event)) and all(d >= current_date().isoformat() for d in stored_event_dates(new_event))
                        rebuild_dates = weekend_range_dates(new_time_prefix)
                        if not rebuild_dates:
                            fallback_date = time_target_date(new_time_prefix, future=True) if was_future else time_target_date(new_time_prefix)
                            rebuild_dates = {fallback_date} if fallback_date else set()
                        if rebuild_dates:
                            experience_index.setdefault(EVENT_DATE_KEY, {})[new_event] = {d: total for d in rebuild_dates}
                            save_experience_index(experience_index)
                    if rewrite_replaced and rekey_target and rekey_target != topic:
                        old_bucket = experience_index.get(topic, [])
                        if new_event in old_bucket:
                            old_bucket.remove(new_event)
                            if not old_bucket:
                                experience_index.pop(topic, None)
                            rekey_bucket = experience_index.setdefault(rekey_target, [])
                            # the compound reindex may already have filed the surface under the
                            # rekey target (first-clause objects are extraction topics since
                            # #1118) — a blind append duplicates the surface in the bucket and
                            # the recall echo renders it twice (`昨日・昨日に…`)
                            if new_event not in rekey_bucket:
                                rekey_bucket.append(new_event)
                            save_experience_index(experience_index)
                elif kind == "token_rewrite":
                    # subject/clock corrections can remove the very token the event is indexed
                    # under (`母じゃなくて父だった` leaves `昨日父が来た` filed under 母) — without
                    # rekeying every subject-scoped query denies a memory that exists (lying)
                    _tr_extra = event_correction[5] if len(event_correction) > 5 else None
                    _, topic, event, new_event, _target_date = event_correction[:5]
                    if replace_experience_event_surface(topic, event, new_event) and topic and topic not in new_event:
                        # the repl token is the correct new key — topic_for_event would scan
                        # the index AFTER replacement and find the event still sitting in the
                        # old bucket, rekeying it to the very key being vacated
                        rekeyed_topic = _tr_extra or topic_for_event(new_event)
                        if rekeyed_topic and rekeyed_topic != topic:
                            old_bucket = experience_index.get(topic, [])
                            if new_event in old_bucket:
                                old_bucket.remove(new_event)
                                if not old_bucket:
                                    experience_index.pop(topic, None)
                                experience_index.setdefault(rekeyed_topic, []).append(new_event)
                                save_experience_index(experience_index)
                elif kind == "adjunct_add":
                    _, topic, event, insertion, _target_date = event_correction
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    object_part, action_part = rest_surface.split("を", 1)
                    new_event = prefix + object_part + "を" + insertion + action_part
                    replace_experience_event_surface(topic, event, new_event)
                elif kind == "adjunct_replace":
                    new_time = event_correction[5] if len(event_correction) > 5 else ""
                    _, topic, event, new_adjunct, _target_date = event_correction[:5]
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    # split at the FIRST を: chains carry multiple object clauses
                    # (`映画を母と見て本を読んだ`) and rsplit split at the last clause — injecting
                    # the replacement adjunct into the second clause (`本を父と読んだ`) — a
                    # semantic corruption of the correction. actions never contain を, so
                    # single-clause surfaces split identically either way
                    object_part, action_part = rest_surface.split("を", 1)
                    old_parts = object_event_action_parts(topic, event)
                    # the canonical surface carries the old adjunct as a prefix of the action
                    # segment; it must be stripped or the rewrite concatenates both adjuncts
                    if old_parts and old_parts[0] and action_part.startswith(old_parts[0]):
                        action_part = action_part[len(old_parts[0]):]
                    # when the replacement adjunct embeds a duration/length quantity (combined
                    # quantity+adjunct correction), the old quantity still prefixes the action
                    # segment — strip it or the rewrite duplicates both (`3時間2時間見た`)
                    if re.search(r"(?:時間|分|メートル|センチ|m|cm)$", new_adjunct):
                        action_part = re.sub(r"^(?:[0-9０-９一二三四五六七八九十]+(?:時間|分|メートル|センチ|m|cm))+", "", action_part)
                    new_event = (new_time or prefix) + object_part + "を" + new_adjunct + action_part
                    total = sum(event_date_counts(event).values()) or 1
                    old_dates = stored_event_dates(event)
                    if replace_experience_event_surface(topic, event, new_event) and new_time:
                        was_future = bool(old_dates) and all(d >= current_date().isoformat() for d in old_dates)
                        new_dates = weekend_range_dates(new_time)
                        if not new_dates:
                            fallback_date = time_target_date(new_time, future=True) if was_future else time_target_date(new_time)
                            new_dates = {fallback_date} if fallback_date else set()
                        experience_index.setdefault(EVENT_DATE_KEY, {})[new_event] = {d: total for d in new_dates}
                        save_experience_index(experience_index)
                elif kind == "clockchange":
                    _, topic, event, new_clock, _unused = event_correction
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    clock_re = r"(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃)?"
                    if re.search(clock_re, rest_surface):
                        new_rest, subs = re.subn(clock_re, new_clock, rest_surface, count=1)
                        new_event = prefix + new_rest
                    else:
                        new_event = prefix + new_clock + "に" + rest_surface
                    # same date, new surface: copy the date metadata verbatim
                    total_dates = dict(event_date_counts(event))
                    if replace_experience_event_surface(topic, event, new_event):
                        if total_dates:
                            experience_index.setdefault(EVENT_DATE_KEY, {})[new_event] = total_dates
                            save_experience_index(experience_index)
                elif kind == "redate":
                    _, topic, event, new_time, _target_date = event_correction
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    new_event = new_time + rest_surface
                    # date metadata is keyed by surface but still holds the OLD resolved date
                    # after the surface swap; redate moves the occurrence itself, so rebuild it
                    total = sum(event_date_counts(event).values()) or 1
                    if replace_experience_event_surface(topic, event, new_event):
                        # direction-aware re-resolution:  bare-absolute year inference
                        # needs future=True when moving a future plan, or it lands last year
                        old_dates = stored_event_dates(event)
                        was_future = bool(old_dates) and all(d >= current_date().isoformat() for d in old_dates)
                        new_dates = weekend_range_dates(new_time)
                        if not new_dates:
                            fallback_date = time_target_date(new_time, future=True) if was_future else time_target_date(new_time)
                            new_dates = {fallback_date} if fallback_date else set()
                        experience_index.setdefault(EVENT_DATE_KEY, {})[new_event] = {d: total for d in new_dates}
                        save_experience_index(experience_index)
                elif kind == "noop":
                    # exact restatement correction — nothing was corrected and nothing changes;
                    # the ack below stays truthful because no memory claim is made or retracted
                    pass
                else:
                    _, topic, event, target_date = event_correction
                    delete_experience_event(topic, event, target_date)
                try:
                    if new_event:
                        DISCOURSE_LAST_CORRECTED_EVENT = new_event
                except NameError:
                    pass
                return ""
            event_write = parse_event_write_discourse(content)
            if not event_write:
                # positive-correction fallback (`違う、一昨日映画を見た`/`いや、あの、昨日走った`):
                # the correction pipeline above owns negative/ambiguous inputs; what falls through
                # here with a correction prefix is a positive truth-assertion the user expects
                # remembered. original-content parse runs first so interjection-noise forms
                # (`いやー美味しかった`) keep their existing handling. negative-form remainders
                # stay rejected — they are the pipeline's ambiguity-conservative domain.
                # supersede of the corrected memory stays the documented design-level gap
                event_write = positive_correction_fallback_write(content)
            if event_write:
                topic, event = event_write
                write_experience_event(topic, event)
                if RECONSOLIDATION_ENABLED:
                    return ""
                return canonical_event_text(topic, experience_index.get(topic, []))
            multi_writes = parse_event_write_multi(content)
            if multi_writes:
                for topic, event in multi_writes:
                    write_experience_event(topic, event)
                if RECONSOLIDATION_ENABLED:
                    return ""
                return "".join(canonical_event_text(topic, experience_index.get(topic, [])) for topic, _ in multi_writes)
            # change-announcement fact update (`好きな食べ物は寿司に変わった`): the speaker
            # states the new value with the change verb — without this shape the whole
            # surface (`寿司に変わった`) was stored verbatim as an aspect, corrupting the
            # fact value into garbage (`カレーと寿司に変わったです`). the change verb makes
            # replacement intent explicit, so the new value replaces existing aspects
            change_update = re.fullmatch(r"([^は？\s、。]{1,15})は([^。？、]{1,30}?)に(?:変わった|変わりました|かわった|かわりました)[。]?", content.strip())
            if change_update:
                ch_name, ch_value = change_update.group(1), change_update.group(2)
                ch_key = user_fact_key(ch_name[len("好きな"):]) if ch_name.startswith("好きな") else ch_name
                knowledge_index.setdefault(ch_key, [])[:] = [ch_value]
                save_knowledge(knowledge_index)
                return canonical_fact_text(ch_key, knowledge_index[ch_key])
            # negative-compound correction: "XはYではなくZです" replaces X's value with Z
            # rather than storing the whole compound as one broken value (found by realworld stress bench)
            neg = re.fullmatch(r"(?:いや|違う|違います|訂正|本当は)?[、。:：\s]*([^は？\s、。]{1,15})は[^。？、]{1,30}ではなく([^。？、]{1,30})(?:です|だ)[。]?", content.strip())
            if neg:
                name, value = neg.group(1), neg.group(2)
                key = user_fact_key(name[len("好きな"):]) if name.startswith("好きな") else name
                knowledge_index.setdefault(key, [])[:] = [value]
                save_knowledge(knowledge_index)
                return canonical_fact_text(key, knowledge_index[key])
            # end-anchored: unanchored search let interrogatives like `好きな果物は何ですか？`
            # match value `何`+`です` mid-sentence and corrupted the fact with the question word
            match = re.search(r"好きな([^は？]{1,20})は([^。？]{1,30})です[。]?$", content)
            copula_less_fact = favorite_fact_parts(content)
            if match or copula_less_fact:
                kind, value = match.groups() if match else copula_less_fact
                key = user_fact_key(kind)
                global DISCOURSE_LAST_FAVORITE_KEY
                DISCOURSE_LAST_FAVORITE_KEY = key
                aspects = knowledge_index.setdefault(key, [])
                if is_correction(content):
                    aspects[:] = [value]
                elif value not in aspects:
                    aspects.append(value)
                save_knowledge(knowledge_index)
                return canonical_fact_text(key, aspects)
            # experiment: queries and noise are not worth memorizing; only fact-shaped content writes memory.
            # writing everything crowds the cache and degrades retrieval (Q23)
            if UNCERTAIN_FACT_RE.search(content.strip()):
                return ""
            if os.environ.get("SELECTIVE_WRITE", "1") == "1" and not is_fact_write(content.strip()):
                return ""
            # shortcut: canonicalize generic "XはYです" clauses (including compound sentences) into the trained
            # favorite-schema; the memory mechanism is semantics-agnostic. upgrade by schema-general copy training, see open-questions Q22
            # copula variants なんだ/なのです etc are semantically identical to だ/です here;
            # normalizing avoids the regex backtracking into corrupted values (Yなん)
            # leading discourse adverbs are not part of the fact: without stripping,
            # `実は犬は大型です` extracts topic `実` and silently corrupts the index
            fact_content = re.sub(r"^(実は|正直)[、]?", "", content)
            fact_content = re.sub(r"な(ん|の)(だ|です)", lambda m: m.group(2), fact_content)
            favorite_probe = CORRECTION_PREFIX_RE.match(fact_content)
            favorite_probe_text = favorite_probe.group("rest") if favorite_probe else fact_content
            # GENERIC_FACT_RE is unanchored, so a negative lookahead for 好きな can be bypassed
            # by starting the match at きな. unsupported favorite forms must be honest non-writes,
            # never generic facts under a corrupted substring topic
            if favorite_probe_text.strip().startswith("好きな"):
                return ""
            parts = generic_fact_parts(fact_content)
            if not parts:
                copulaless_noun_fact = copulaless_noun_fact_parts(fact_content)
                if copulaless_noun_fact:
                    parts.append(copulaless_noun_fact)
            if parts:
                out = []
                correction = is_correction(content)
                for name, value in parts:
                    aspects = knowledge_index.setdefault(name, [])
                    if correction:
                        aspects[:] = [value]
                    else:
                        for piece in split_compound_aspect(value):
                            if piece not in aspects:
                                aspects.append(piece)
                    compound = "と".join(aspects)
                    out.append(f"ユーザー: 好きな{name}は？" + chr(10) + f"応答: {compound}です。◆" + chr(10))
                save_knowledge(knowledge_index)
                return "".join(out)
            return "ユーザー: " + content + chr(10)
    return None


def serialized_request(handler):
    def wrapper(*args, **kwargs):
        # index writes, discourse state and cache reconsolidation are process-global; CPU generation
        # cannot usefully parallelize anyway, so serialize the whole request instead of racing them
        with request_lock:
            return handler(*args, **kwargs)
    return wrapper


class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/v1/models":
            self.send_json({"object": "list", "data": [{"id": "tiny-titans-cpu", "object": "model", "created": 0, "owned_by": "local"}]})
        else:
            self.send_json({"error": "not found"}, 404)

    @serialized_request
    def do_POST(self):
        global DISCOURSE_LAST_EVENT, DISCOURSE_LAST_EVENT_DATE, DISCOURSE_LAST_TIME_WORD, DISCOURSE_LAST_EVENTS, DISCOURSE_FRAME_ADJACENT, DISCOURSE_FRAME_SOURCE, DISCOURSE_WRITE_ADJACENT_EVENT, DISCOURSE_SM_PREV, DISCOURSE_SM_PREV_WRITE, DISCOURSE_SM_CHAIN, DISCOURSE_SM_DEPTH, DISCOURSE_LAST_CORRECTED_EVENT
        if self.path != "/v1/chat/completions":
            self.send_json({"error": "not found"}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            request = json.loads(self.rfile.read(length))
            # ground-truth fallback: knowledge questions are answerable only for topics actually stored.
            # without this the model attributes the strongest memory to any similar query (false knowledge)
            unknown_reply = None
            msgs = request.get("messages", [])
            prime_discourse_from_messages(msgs)
            frame_user_indices = [index for index, message in enumerate(msgs) if message.get("role", "user") == "user"]
            if len(frame_user_indices) >= 2 and DISCOURSE_FRAME_SOURCE:
                # adjacency persists through a chain of bound writes: after `昨日何した？` the user
                # typically lists several events (`映画を見た` then `買い物もした`), and each write
                # continues the frame rather than ending it. any non-write message breaks the chain
                DISCOURSE_FRAME_ADJACENT = False
                scan = 0
                for index in reversed(frame_user_indices[:-1]):
                    scan += 1
                    if scan > 4:
                        break
                    content = message_content(msgs[index]).strip()
                    if content == DISCOURSE_FRAME_SOURCE:
                        DISCOURSE_FRAME_ADJACENT = True
                        break
                    if not (parse_event_write(content) or parse_event_write_discourse(content) or parse_event_write_multi(content)):
                        break
            else:
                # single-message clients carry no history, so the scan above can never grant
                # adjacency — but the frame state is still live in module memory from the
                # previous request. reproduce the scan semantics across requests: the chain is
                # alive when the previous processed turn was the frame question itself or a
                # continuation of write-parseable turns (same shape the scan accepts). shared-
                # process cross-talk is accepted — this is a single-user personal memory server
                if DISCOURSE_SM_PREV is not None and DISCOURSE_FRAME_SOURCE is not None and DISCOURSE_SM_PREV == DISCOURSE_FRAME_SOURCE:
                    DISCOURSE_SM_CHAIN = True
                    DISCOURSE_SM_DEPTH = 0
                elif not (
                    DISCOURSE_SM_CHAIN
                    and DISCOURSE_SM_DEPTH < 4
                    and DISCOURSE_SM_PREV
                    and (parse_event_write(DISCOURSE_SM_PREV) or parse_event_write_discourse(DISCOURSE_SM_PREV) or parse_event_write_multi(DISCOURSE_SM_PREV))
                ):
                    DISCOURSE_SM_CHAIN = False
                    DISCOURSE_SM_DEPTH = 0
                elif DISCOURSE_SM_CHAIN:
                    DISCOURSE_SM_DEPTH += 1
                DISCOURSE_FRAME_ADJACENT = DISCOURSE_SM_CHAIN and DISCOURSE_FRAME_SOURCE is not None
            DISCOURSE_WRITE_ADJACENT_EVENT = None
            pending_corrected_event = DISCOURSE_LAST_CORRECTED_EVENT
            DISCOURSE_LAST_CORRECTED_EVENT = None
            if len(frame_user_indices) >= 2:
                scan_back = 0
                for index in reversed(frame_user_indices[:-1]):
                    scan_back += 1
                    if scan_back > 3:
                        break
                    prev_content = message_content(msgs[index]).strip()
                    parsed_prev = parse_event_write(prev_content)
                    if not parsed_prev:
                        multi_prev = parse_event_write_multi(prev_content)
                        if multi_prev:
                            # adjacency follows the LAST assertion in a multi-write —
                            # `昨日映画を見た！面白かった！` leaves the eval as the freshest
                            # memory, so a bare adjective correction on the next turn targets
                            # it. len==1 was a degenerate case that silently excluded every
                            # genuine multi-write from anaphora (write-ack lying adjacent)
                            for cand in reversed(multi_prev):
                                if cand[1] in experience_index.get(cand[0], []):
                                    parsed_prev = cand
                                    break
                    if parsed_prev:
                        ptopic, pevent = parsed_prev
                        if pevent in experience_index.get(ptopic, []):
                            DISCOURSE_WRITE_ADJACENT_EVENT = pevent
                        break
                    if prev_content.rstrip("。！!") in ("へー", "へえ", "ふーん", "なるほど", "そうなんだ", "そうなんですね", "そっか", "うん", "はい", "ええ"):
                        continue
                    if not prev_content.endswith(("？", "?")):
                        break
            if not DISCOURSE_WRITE_ADJACENT_EVENT and len(frame_user_indices) == 1 and (DISCOURSE_SM_PREV_WRITE or DISCOURSE_SM_PREV):
                # single-message bridge: history-less clients never satisfy the scan above, so
                # every anaphora keyed on write-adjacency (eval/cancel/adjunct correction) was
                # dead in real single-turn usage — `それはやめた` fell back and the plan survived.
                # reproduce the scan semantics across requests exactly like the frame-adjacency
                # bridge: only the immediately previous turn, only when it was itself a write.
                # the write-tracked variant skips intervening QUERIES exactly like the multi-turn
                # scan does — without it a query-then-correct flow (`昨日何した？` then `いや、
                # 走った`) lost adjacency entirely and the correction fell to an independent
                # write beside the surviving original (the #1276 arm dead in real usage)
                sm_parsed = parse_event_write(DISCOURSE_SM_PREV_WRITE or DISCOURSE_SM_PREV)
                if not sm_parsed:
                    sm_multi = parse_event_write_multi(DISCOURSE_SM_PREV)
                    if sm_multi:
                        for sm_cand in reversed(sm_multi):
                            if sm_cand[1] in experience_index.get(sm_cand[0], []):
                                sm_parsed = sm_cand
                                break
                if sm_parsed and sm_parsed[1] in experience_index.get(sm_parsed[0], []):
                    DISCOURSE_WRITE_ADJACENT_EVENT = sm_parsed[1]
            if not DISCOURSE_WRITE_ADJACENT_EVENT and pending_corrected_event:
                # correction-output bridge: the rewritten memory is the live correction target
                # even though the original write text no longer resolves in the index. bounded
                # to the immediately following turn — chained corrections re-arm it each time
                if any(pending_corrected_event in events for events in experience_index.values() if isinstance(events, list)):
                    DISCOURSE_WRITE_ADJACENT_EVENT = pending_corrected_event
            KNOWN_NOISE = ("こんにちは", "おはよう", "ありがとう", "さようなら", "名前", "元気", "はい", "うん")
            # exact noise/greeting inputs get fixed honest replies: free-form generation for them is
            # ungrounded garbage at real cost, the same reason fact unknowns are deterministic
            NOISE_REPLIES = {
                "こんにちは": "こんにちは。",
                "おはよう": "おはようございます。",
                "おはようございます": "おはようございます。",
                "ありがとう": "どういたしまして。",
                "ありがとうございます": "どういたしまして。",
                "さようなら": "さようなら。",
                "はい": "はい。",
                "うん": "はい。",
                "元気？": "元気です。",
                "元気ですか？": "元気です。",
                "へえ": "そうです。",
                "いいね": "そうですね。",
                "いいよ": "はい。",
                "それはよかったね": "そうですね。",
                "それはよかった": "そうですね。",
                "そうなんだよね": "そうですね。",
                "うんうん": "はい。",
                "わかる": "そうですね。",
                "わかるわ": "そうですね。",
                "それは疲れるね": "そうですね。",
                "それは疲れる": "そうですね。",
                "早いね": "そうですね。",
                "楽しみだね": "そうですね。",
                "楽しみ": "そうですね。",
                "大変だね": "そうですね。",
                "大変だったね": "そうですね。",
                "そうなんだ": "そうです。",
                "そうだよ": "そうですね。",
                "そうだね": "そうですね。",
                "ほんと": "そうですね。",
                "本当": "そうですね。",
                "たしかに": "そうですね。",
                "なるほど": "そうです。",
                "そっか": "そうです。",
                "そうか": "そうです。",
                "お疲れ": "お疲れさまです。",
                "お疲れさま": "お疲れさまです。",
                "お疲れ様": "お疲れさまです。",
                "お疲れ様です": "お疲れさまです。",
                "大丈夫？": "はい。",
                "大丈夫ですか？": "はい。",
                "よかった": "そうですね。",
                "おつかれ": "お疲れさまです。",
                "お疲れ様でした": "お疲れさまでした。",
                "お疲れさまでした": "お疲れさまでした。",
                "ありがとうございました": "どういたしまして。",
                "すみません": "いえ。",
                "ごめんね": "いえ。",
                "ごめんなさい": "いえ。",
                "大丈夫です": "はい。",
                "了解": "はい。",
                "了解です": "はい。",
                "りょ": "はい。",
                "おけ": "はい。",
                "うい": "はい。",
                "よろ": "よろしくお願いします。",
                "はじめまして": "はじめまして。",
                "元気ですか": "元気です。",
                "調子はどう": "元気です。",
                "おやすみ": "おやすみなさい。",
                "おやすみなさい": "おやすみなさい。",
                "またね": "またね。",
                "じゃあね": "またね。",
                "バイバイ": "さようなら。",
                "いいね": "そうですね。",
                "いいですね": "そうですね。",
                "ただいま": "おかえりなさい。",
                "おかえり": "おかえりなさい。",
                "行ってきます": "いってらっしゃい。",
                "いってきます": "いってらっしゃい。",
                "頑張って": "はい。",
                "がんばって": "はい。",
                "よろしく": "よろしくお願いします。",
                "よろしくお願いします": "よろしくお願いします。",
                "ばいばい": "さようなら。",
                "バイバイ": "さようなら。",
                "じゃあね": "さようなら。",
                "またね": "さようなら。",
                "おやすみ": "おやすみなさい。",
                "おやすみなさい": "おやすみなさい。",
                "こんばんは": "こんばんは。",
                "ただいま": "おかえりなさい。",
                "すごい": "そうです。",
                "わかった": "はい。",
                "了解": "はい。",
                "了解です": "はい。",
                "ok": "はい。",
                "OK": "はい。",
            }
            for message in reversed(msgs):
                if message.get("role", "user") == "user":
                    c = message_content(message).strip()
                    # query-shaped input (ends with ？or recall suffixes — writes never do) gets
                    # noise/interjection stripping at entry: every downstream query parser keys off
                    # c, and unstripped noise either blocks the match or fuses into the topic —
                    # both deny existing memories (lying class). correction prefixes (いや/ごめん)
                    # are statement openers, not query openers, so they are never in this list
                    if re.search(r"(?:[?？]|っけ|かな|だっけ)\s*$", c):
                        c = strip_trailing_noise(c)
                        c = re.sub(r"^(?:そういえば|ところで|ちなみに|えーっと|えっと|えーと|あの|うーん|えー)[、，]?", "", c)
                    if c.rstrip("。！!") not in ("へー", "へえ", "ふーん", "なるほど", "そうなんだ", "そうなんですね", "そっか", "うん", "はい", "ええ"):
                        DISCOURSE_SM_PREV = c
                        # write-turn tracking for the adjacency bridge: queries never overwrite
                        # the last-write pointer, so a query-then-correct flow keeps its target
                        if parse_event_write(c) or parse_event_write_multi(c):
                            DISCOURSE_SM_PREV_WRITE = c
                    qm = FACT_QUERY_RE.fullmatch(c)
                    fq = FAVORITE_QUERY_RE.fullmatch(c)
                    eq = re.fullmatch(r"([^は？\s]{1,15})の経験(?:は？|を教えて)", c)
                    if not eq:
                        plan_eq = re.fullmatch(r"([^は？\s]{1,15})の予定(?:は？|を?(?:全部)?教えて(?:ください|ほしい)?。?)", c)
                        if plan_eq and not is_time_plan_query_topic(plan_eq.group(1)):
                            eq = plan_eq
                    casual_eq = parse_count_experience_query(c) or parse_temporal_experience_query(c) or parse_experience_casual_query(c)
                    if casual_eq:
                        casual_eq = resolve_pronoun_query_topic(casual_eq)
                    tq = parse_time_query(c)
                    subject_tq = parse_time_subject_query(c)
                    subject_eq = parse_subject_experience_query(c)
                    forget_answer = None
                    forget_match = FACT_FORGET_RE.fullmatch(c)
                    if forget_match:
                        forget_key = forget_match.group("name")
                        if forget_key in knowledge_index:
                            del knowledge_index[forget_key]
                            save_knowledge(knowledge_index)
                            forget_answer = forget_key + "のことは忘れました。"
                        else:
                            forget_answer = forget_key + "のことはもともと覚えていません。"
                    fv_answer = None
                    if True:
                        fv = FACT_VERIFICATION_RE.fullmatch(c)
                        if fv and not VERIFICATION_INTERROGATIVE_RE.search(fv.group("value")):
                            fv_key = fv.group("name")
                            fv_value = re.sub(r"です$", "", fv.group("value"))
                            if fv_key in knowledge_index:
                                fv_aspects = knowledge_index[fv_key]
                                if fv_value in fv_aspects:
                                    fv_answer = "はい、そうです。"
                                else:
                                    fv_answer = "いいえ。" + fv_key + "は" + "と".join(fv_aspects) + "です。"
                            elif fv_value in ("好き", "大好き", "嫌い", "苦手"):
                                # inverse preference verification `パクチーは好き？`: the fact lives on the
                                # preference key (`嫌いな食べ物`), not the food — scan aspect membership.
                                # aspect containment is substring-based because aspects can be compound
                                # (`寿司とラーメン`); the keys' polarity carries the answer
                                positive_hit = False
                                negative_hit = False
                                negative_ground = None
                                for k, aspects in knowledge_index.items():
                                    if not any(fv_key in aspect for aspect in aspects):
                                        continue
                                    kneg = bool(re.match(r"(?:私の|うちの)?(?:嫌いな|大嫌いな|苦手な)", k))
                                    if kneg:
                                        negative_hit = True
                                        negative_ground = k
                                    elif k.startswith("user:") or re.match(r"(?:私の|うちの)?好きな", k):
                                        positive_hit = True
                                asked_positive = fv_value in ("好き", "大好き")
                                if asked_positive and positive_hit and not negative_hit:
                                    fv_answer = "はい、そうです。"
                                elif asked_positive and negative_hit:
                                    fv_answer = "いいえ。" + (negative_ground or "嫌いなもの") + "です。"
                                elif not asked_positive and negative_hit:
                                    fv_answer = "はい、そうです。"
                                elif not asked_positive and positive_hit:
                                    fv_answer = "いいえ。好きなものです。"
                    query_topic = qm.group(1) if qm else (fq.group(1) if fq else None)
                    query_key = user_fact_key(query_topic) if fq and query_topic else (personal_fact_key_name(query_topic) if query_topic else query_topic)
                    weekday_reply = weekday_query_answer(c) or weekday_date_query_answer(c) or weekend_date_query_answer(c) or days_until_query_answer(c)
                    all_plans_match = ALL_FUTURE_PLAN_QUERY_RE.fullmatch(c)
                    bare_followup_event = resolve_bare_followup_query(c)
                    if MEMORY_INVENTORY_QUERY_RE.fullmatch(c):
                        unknown_reply = memory_inventory_answer()
                    elif bare_followup_event:
                        unknown_reply = counted_event_text(bare_followup_event) + "。"
                    elif HOKA_FOLLOWUP_QUERY_RE.fullmatch(c) and DISCOURSE_LAST_TIME_WORD:
                        hoka_events = resolve_hoka_followup()
                        if hoka_events is None:
                            pass
                        elif not hoka_events:
                            unknown_reply = "他にはありません。"
                        else:
                            hoka_time = DISCOURSE_LAST_TIME_WORD
                            hoka_future = is_future_time_word(hoka_time)
                            hoka_date = time_target_date(hoka_time, future=hoka_future)
                            hoka_past = not hoka_future and (hoka_date is None or hoka_date <= current_date().isoformat())
                            counted = [status_retimed_event_text(event, hoka_time, event_count_on_date(event, hoka_date), hoka_future, hoka_past) for event in hoka_events]
                            DISCOURSE_LAST_EVENTS = list(DISCOURSE_LAST_EVENTS or []) + hoka_events
                            unknown_reply = "\n".join(compressed_time_event_phrases(counted, hoka_time)) + "。"
                    elif weekday_reply:
                        unknown_reply = weekday_reply
                    elif re.fullmatch(r"(?:何か|なにか)?(?P<dstem>食べ|行き|見|飲み|読み|買い|聞き|会い|泊まり|遊び|泳ぎ|走り|書き|作り|乗り|撮り|歌い|話し|入り)たい(?P<dnoun>もの|ところ|こと)(?:は|が)?(?:ある|あります)(?:か)?[?？]?$", c.strip()):
                        # stem-specific desire listing (`食べたいものある？`/`行きたいところある？`):
                        # the generic inventory query (`やりたいことある？`) reached desires but
                        # the stem-specific form — the more natural conversational shape — fell
                        # to the plan-listing denial `その予定は覚えていません` even when a
                        # matching wish existed: a misleading denial with memory present
                        dstem_match = re.fullmatch(r"(?:何か|なにか)?(?P<dstem>食べ|行き|見|飲み|読み|買い|聞き|会い|泊まり|遊び|泳ぎ|走り|書き|作り|乗り|撮り|歌い|話し|入り)たい(?P<dnoun>もの|ところ|こと)(?:は|が)?(?:ある|あります)(?:か)?[?？]?$", c.strip())
                        dstem = dstem_match.group("dstem")
                        dnoun = dstem_match.group("dnoun")
                        stem_rows = [row for row in all_desire_items() if re.search(dstem + r"たい(?:なあ|な)?$", row[2])]
                        if stem_rows:
                            unknown_reply = chr(10).join(row[2] for row in stem_rows) + "。"
                        else:
                            unknown_reply = dstem + "たい" + dnoun + "はまだ覚えていません。"
                    elif re.fullmatch(r"(?:何|なに)(?:か|を)?(?:し|やら)なきゃ(?:いけない)?(?:の)?[?？]$", c.strip()):
                        # direct obligation interrogative (`何しなきゃ？`): the casual-native
                        # inventory shape. without it the memory answered "知りません" while
                        # obligations were stored — the same denial-in-presence class as the
                        # nominal `やることある？` listing below
                        obligation_rows = []
                        for ob_topic, ob_events in experience_index.items():
                            if ob_topic.startswith("__"):
                                continue
                            for ob_event in ob_events:
                                if re.search(r"(?:なきゃ|ないといけない|ないと)$", ob_event):
                                    obligation_rows.append(ob_event)
                        if obligation_rows:
                            unknown_reply = compressed_listing_text(obligation_rows)
                        else:
                            unknown_reply = "やることはまだ覚えていません。"
                    elif re.fullmatch(r"(?:(?:何か|なにか)[、]?)??(?:やること|やらなきゃいけないこと|やらなきゃいけないもの|買わなきゃいけないもの|しなきゃいけないこと)(?:は|が)?(?:ある|あります)(?:か)?[?？]?$", c.strip()):
                        # obligation listing (`やることある？`): the nakya frame stores pending
                        # tasks verbatim but no listing query ever scanned them — obligations
                        # existed yet every natural inventory question dead-ended. scan the
                        # obligation surfaces across topics, same shape as all_desire_items
                        obligation_rows = []
                        for ob_topic, ob_events in experience_index.items():
                            if ob_topic.startswith("__"):
                                continue
                            for ob_event in ob_events:
                                if re.search(r"(?:なきゃ|ないといけない|ないと)$", ob_event):
                                    obligation_rows.append(ob_event)
                        if obligation_rows:
                            unknown_reply = compressed_listing_text(obligation_rows)
                        else:
                            unknown_reply = "やることはまだ覚えていません。"
                    elif DESIRE_QUERY_RE.fullmatch(c):
                        desire_rows = all_desire_items()
                        if desire_rows:
                            unknown_reply = compressed_listing_text([event for _order, _topic, event in desire_rows])
                        else:
                            unknown_reply = "やりたいことはまだ覚えていません。"
                    elif re.search(r"たい(?:なあ|な)?(?:の)?(?:か)?[?？]$", c.strip()) and parse_event_write(re.sub(r"(?:の)?(?:か)?[?？]$", "", c.strip())):
                        # desire yes/no query (`沖縄行きたい？`): the write frame stores the wish
                        # verbatim indexed under its object/stem topic, but no query shape ever
                        # reached it — the memory was invisible even to its own verbatim query,
                        # a write-ack lying class. reparse the query body through the write frame
                        # to reuse the exact same topic derivation, then echo the topic's desire
                        # surfaces verbatim. non-desire events of the topic stay out: a wish query
                        # answered by an unrelated past event would mislead. without a denial the
                        # owned-but-unanswered input fell through to the neural fallback, which
                        # generated garbage text for in-coverage shapes — truthfully deny instead
                        desire_parse = parse_event_write(re.sub(r"(?:の)?(?:か)?[?？]$", "", c.strip()))
                        desire_topic_events = experience_index.get(desire_parse[0], [])
                        desire_matches = [event for event in desire_topic_events if re.search(r"たい(?:なあ|な)?$", event)]
                        if desire_matches:
                            unknown_reply = chr(10).join(desire_matches) + "。"
                        else:
                            unknown_reply = "その希望はまだ覚えていません。"
                    elif re.search(r"(?:なきゃ|ないといけない|ないと)(?:か)?[?？]$", c.strip()) and parse_event_write(re.sub(r"(?:か)?[?？]$", "", c.strip())):
                        # obligation yes/no query (`牛乳買わなきゃ？`): same write-ack lying class
                        # as the desire shape above — the nakya frame stores the pending task
                        # verbatim but no query shape reached it. same reparse+echo design;
                        # non-obligation events of the topic stay out
                        obligation_parse = parse_event_write(re.sub(r"(?:か)?[?？]$", "", c.strip()))
                        obligation_topic_events = experience_index.get(obligation_parse[0], [])
                        obligation_matches = [event for event in obligation_topic_events if re.search(r"(?:なきゃ|ないといけない|ないと)$", event)]
                        if obligation_matches:
                            unknown_reply = chr(10).join(obligation_matches) + "。"
                        else:
                            # same neural-garbage hole as the desire branch above: owned but
                            # unanswered inputs fell through to garbage generation
                            unknown_reply = "そのやることはまだ覚えていません。"
                    elif all_plans_match:
                        plan_rows = all_future_plan_items()
                        unknown_reply = all_future_plan_answer(plan_rows)
                        plan_events = [event for _date, _order, _topic, event in plan_rows]
                        DISCOURSE_LAST_EVENT = plan_events[-1] if plan_events else None
                        DISCOURSE_LAST_EVENT_DATE = plan_rows[-1][0] if plan_rows else None
                        DISCOURSE_LAST_TIME_WORD = None
                        DISCOURSE_LAST_EVENTS = plan_events
                    elif parse_clock_query(c):
                        clock_topic = parse_clock_query(c)
                        clock_events = []
                        for candidate_topic, candidate_events in experience_index.items():
                            if candidate_topic.startswith("__"):
                                continue
                            if clock_topic not in candidate_topic and not any(clock_topic in event for event in candidate_events):
                                continue
                            for event in candidate_events:
                                if clock_topic in event or clock_topic in candidate_topic:
                                    clock_events.append(event)
                        clock_found = None
                        clock_event = None
                        for event in clock_events:
                            clock_match = EVENT_CLOCK_TIME_RE.search(event)
                            if clock_match:
                                clock_found = clock_match.group(0).rstrip("に")
                                clock_event = event
                                break
                        if clock_found and clock_event:
                            unknown_reply = clock_event + "。"
                        elif clock_events:
                            unknown_reply = clock_events[-1] + "。"
                        else:
                            unknown_reply = "その予定は覚えていません。"
                    elif parse_availability_query(c):
                        availability_time, availability_date, availability_negative = parse_availability_query(c)
                        unknown_reply = availability_query_answer(availability_time, availability_date, availability_negative)
                    elif parse_existence_yesno_query(c):
                        ex_time, ex_topic = parse_existence_yesno_query(c)
                        ex_canonical = canonical_time_word(ex_time, future=True)
                        ex_events = [event for event in events_for_time(ex_canonical, None, future=True) if event_is_future(event)]
                        ex_matches = [event for event in ex_events if ex_topic in event]
                        if ex_matches:
                            unknown_reply = "はい。" + ex_matches[-1] + "。"
                        else:
                            # attribute-existence questions (`アレルギーある？`): the shape is
                            # identical to plan-existence but the intent is the person's
                            # attributes — aspects carry them, and echoing the aspect answers
                            # truthfully where the plan-domain denial was a wrong-domain lie
                            ex_aspect_hits = []
                            for ex_key, ex_aspects in knowledge_index.items():
                                for ex_aspect in ex_aspects:
                                    if ex_topic in ex_aspect and ex_aspect not in ex_aspect_hits:
                                        ex_aspect_hits.append(ex_aspect)
                            if ex_aspect_hits:
                                unknown_reply = "はい。" + "と".join(ex_aspect_hits) + "です。"
                            else:
                                unknown_reply = "その予定は覚えていません。"
                    elif parse_future_yesno_plan_query(c):
                        yn_time, yn_object, yn_verb = parse_future_yesno_plan_query(c)
                        if yn_time:
                            yn_canonical = canonical_time_word(yn_time, future=True)
                            yn_events = [event for event in events_for_time(yn_canonical, None, future=True) if event_is_future(event)]
                        else:
                            # bare future yes/no (`歯医者行くの？`): no time scope — scan every indexed
                            # event for future plans; the object/verb filter below still applies
                            yn_events = [event for topic_events in experience_index.values() for event in topic_events if event_is_future(event)]
                        yn_matches = []
                        yn_event_topics = None
                        for event in yn_events:
                            # particles vary freely between write and query (`明日病院行く` stored as
                            # `明日病院に行く予定`, queried as `病院行く？`) — compare on the particle-less
                            # surface or every ni/を-drop variant denies a plan that exists (lying)
                            yn_flat = normalize_quantity_notation_text(re.sub(r"[をにへがは]", "", event))
                            if yn_object and normalize_quantity_notation_text(yn_object) not in yn_flat:
                                continue
                            # fused existence verbs (`ミーティングある？`): the real question is
                            # whether a plan for the noun exists — copula-plan surfaces carry no
                            # ある, so the full fused stem never matches and every copula plan is
                            # denied in its own yes/no query. strip the trailing ある for fused
                            # shapes (len>=4 keeps genuine -aru verbs like 分かる/かかる intact)
                            yn_stem = normalize_quantity_notation_text(yn_verb[:-1])
                            if yn_verb.endswith("ある") and len(yn_verb) >= 4:
                                yn_stem = yn_verb[:-2]
                            polite_casual = MOVEMENT_FUTURE_POLITE_TO_CASUAL.get(yn_verb)
                            future_casuals = polite_future_casual_forms(yn_verb)
                            future_polites = casual_future_polite_forms(yn_verb)
                            fused_existence = yn_verb.endswith("ある") and len(yn_verb) >= 4
                            if polite_casual:
                                if not event.endswith((yn_verb, polite_casual + "予定")):
                                    continue
                            elif fused_existence:
                                if yn_stem not in yn_flat:
                                    continue
                            elif future_casuals or future_polites:
                                if future_casuals:
                                    polite_surfaces = (yn_verb,)
                                    casual_forms = future_casuals
                                else:
                                    polite_surfaces = future_polites
                                    casual_forms = (yn_verb,)
                                accepted_surfaces = polite_surfaces + tuple(form + "予定" for form in casual_forms)
                                if yn_object:
                                    action_topic = yn_object
                                    object_quantity = EVENT_QUANTITY_NUMERAL_RE.match(yn_object)
                                    if object_quantity and wellformed_count_text(object_quantity.group(1)) and yn_object[len(object_quantity.group(0)):]:
                                        action_topic = yn_object[len(object_quantity.group(0)):]
                                    object_action = future_object_event_action(action_topic, event)
                                    if object_action not in accepted_surfaces:
                                        continue
                                elif "を" in event or "に" in event or "へ" in event:
                                    if yn_event_topics is None:
                                        # the reverse map must resolve the PRIMARY topic: with
                                        # compound indexing an event sits under several keys and
                                        # a last-write-wins comprehension keys it under whichever
                                        # adjunct/location/companion bucket iterates last — the
                                        # action extraction then fails and the yes/no query denies
                                        # a plan that exists
                                        yn_event_topics = {
                                            indexed_event: topic_for_event(indexed_event) or indexed_topic
                                            for indexed_topic, indexed_events in experience_index.items()
                                            if not indexed_topic.startswith("__")
                                            for indexed_event in indexed_events
                                        }
                                    event_topic = yn_event_topics.get(event)
                                    object_action = future_object_event_action(event_topic, event) if event_topic else None
                                    composite_action = event_topic + object_action if event_topic and object_action else None
                                    quantity_composite_action = None
                                    if event_topic and object_action:
                                        topic_quantity = movement_quantity_before_topic(event_topic, event)
                                        if topic_quantity:
                                            quantity_composite_action = topic_quantity + composite_action
                                    accepted_keys = tuple(normalize_quantity_notation_text(surface) for surface in accepted_surfaces)
                                    if (
                                        normalize_quantity_notation_text(object_action) not in accepted_keys
                                        and normalize_quantity_notation_text(composite_action) not in accepted_keys
                                        and normalize_quantity_notation_text(quantity_composite_action) not in accepted_keys
                                    ):
                                        continue
                                elif not event.endswith(accepted_surfaces):
                                    continue
                            elif yn_stem not in yn_flat:
                                continue
                            yn_matches.append(event)
                        if yn_matches:
                            unknown_reply = "はい。" + yn_matches[-1] + "。"
                        else:
                            # attribute-existence questions that reached here (`アレルギーある？` parses
                            # as time-less verb `アレルギーある`): no plan matches, but the intent may be
                            # the person's attributes — aspects carry them. the leading topic segment
                            # of the fused verb is the attribute category; scan before denying in the
                            # wrong domain (the plan denial for an attribute question is a lie by frame)
                            yn_aspect_hits = []
                            if not yn_object and len(yn_verb) >= 3:
                                yn_category = yn_verb[:-2] if yn_verb.endswith("ある") else yn_verb
                                for yn_key, yn_aspects in knowledge_index.items():
                                    for yn_aspect in yn_aspects:
                                        if yn_category and yn_category in yn_aspect and yn_aspect not in yn_aspect_hits:
                                            yn_aspect_hits.append(yn_aspect)
                            if yn_aspect_hits:
                                unknown_reply = "はい。" + "と".join(yn_aspect_hits) + "です。"
                            else:
                                unknown_reply = "その予定は覚えていません。"
                    elif tq or subject_tq:
                        raw_tq_word = (subject_tq or tq)[0]
                        if subject_tq:
                            time_word, query_subject, future_query = subject_tq
                        else:
                            time_word, future_query = tq
                            time_word = canonical_time_word(time_word, future=future_query)
                            query_subject = None
                        if time_word == "__scan_all_movement__":
                            # time-less movement recall: scan everything — the movement
                            # surfaces carry their own dates, so the enumeration answers
                            # the question truthfully without inventing a time frame
                            time_events = without_duplicate_past_surfaces(without_duplicate_future_surfaces([
                                scan_event for scan_event in experience_order()
                                if re.search(r"(?:行った|行きました)(?:。|$)", scan_event)
                            ]))
                        elif time_word == "__scan_all_cost__":
                            # time-less cost recall: scan everything — cost surfaces carry
                            # amount+date verbatim (`昨日3000円を使った`), so the enumeration
                            # answers truthfully without inventing a time frame or object
                            # past-only: the 円 regex alone also matches future plans
                            # (500円課金する予定 etc) which never answer a past-tense spend
                            # question — the movement scan is inherently tense-safe through
                            # its 行った verb anchor, the cost scan needs the explicit filter
                            time_events = without_duplicate_past_surfaces(without_duplicate_future_surfaces([
                                scan_event for scan_event in experience_order()
                                if re.search(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)円", scan_event) and not event_is_future(scan_event)
                            ]))
                        else:
                            time_events = events_for_time(time_word, query_subject, future=future_query)
                            # timed bare cost (`昨日いくら使った？`): the truthful answer is the
                            # day's COST events only — unfiltered listing would over-answer,
                            # empty filtered-to-nothing would deny memories that exist
                            if re.fullmatch(r"(?:" + EVENT_TIME_PATTERN + r")(?:って)?は?(?:いくら|何円)(?:で)?(?:使った|使いました|かかった|かかりました|払った|払いました)(?:の|っけ)?(?:か)?？", c.strip()):
                                time_events = [ev for ev in time_events if re.search(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)円", ev)]
                        if not time_events and future_query and re.fullmatch(r"[月火水木金土日]曜日?(?:は)?", raw_tq_word.strip()):
                            # bare-weekday plan query on an empty day: `金曜日の予定は？` asked on a
                            # Friday with the plan stored NEXT Friday must not deny — look at the
                            # same weekday up to 3 weeks out before answering
                            weekday_order = "月火水木金土日"
                            wanted = weekday_order.index(raw_tq_word.strip()[0])
                            dates_index = experience_index.get(EVENT_DATE_KEY, {})
                            base = current_date()
                            first_forward = (wanted - base.weekday()) % 7
                            if first_forward == 0:
                                first_forward = 7
                            for weeks_ahead in (0, 1, 2):
                                scan_date = (base + timedelta(days=first_forward + 7 * weeks_ahead)).isoformat()
                                for event in experience_order():
                                    event_dates = dates_index.get(event)
                                    if event_dates and scan_date in event_dates and event_is_future(event):
                                        time_events.append(event)
                                if time_events:
                                    break
                        weekday_fallback_hit = bool(time_events) and not events_for_time(time_word, query_subject, future=future_query)
                        if not time_events:
                            DISCOURSE_LAST_EVENTS = []
                            DISCOURSE_LAST_TIME_WORD = time_word
                            DISCOURSE_FRAME_SOURCE = c
                            # scan-all sentinels are internal markers, never a time word — denying
                            # with the sentinel literal leaks  to
                            # the user (pre-existing leak, exposed whenever the scan comes up
                            # empty). the truthful empty-scan answer names the category instead
                            if time_word == "__scan_all_cost__":
                                unknown_reply = "お金を使った経験はまだ覚えていません。"
                            elif re.fullmatch(r"(?:" + EVENT_TIME_PATTERN + r")(?:って)?は?(?:いくら|何円)(?:で)?(?:使った|使いました|かかった|かかりました|払った|払いました)(?:の|っけ)?(?:か)?？", c.strip()):
                                # timed cost query empty after filtering: the day may HAVE
                                # memories (just no cost ones) — `X日の経験はまだ覚えていません`
                                # would mislead. name the category instead
                                unknown_reply = time_word + "使ったお金はまだ覚えていません。"
                            elif time_word == "__scan_all_movement__":
                                unknown_reply = "出かけた経験はまだ覚えていません。"
                            else:
                                unknown_reply = time_word + ("の予定はまだ覚えていません。" if future_query else "の経験はまだ覚えていません。")
                        elif weekday_fallback_hit:
                            # the events live on a LATER same-weekday date — reconsolidation keyed to
                            # the canonical (empty) date generated garbage; answer the truthful surfaces
                            DISCOURSE_LAST_EVENT = time_events[-1]
                            DISCOURSE_LAST_EVENT_DATE = None
                            DISCOURSE_LAST_TIME_WORD = time_word
                            DISCOURSE_FRAME_SOURCE = c
                            DISCOURSE_LAST_EVENTS = list(time_events)
                            unknown_reply = chr(10).join(time_events) + "。"
                        else:
                            DISCOURSE_LAST_EVENT = time_events[-1]
                            DISCOURSE_LAST_EVENT_DATE = time_target_date(time_word, future=future_query)
                            DISCOURSE_LAST_TIME_WORD = time_word
                            DISCOURSE_FRAME_SOURCE = c
                            DISCOURSE_LAST_EVENTS = list(time_events)
                            bump_importance("time:" + time_word)
                            if RECONSOLIDATION_ENABLED:
                                reconsolidate_time_events(time_word, future_query, query_subject)
                            # deterministic echo — same copy-confusion hole as the experience path
                            canonical_time_echo = canonical_time_event_text(time_word, time_events, future_query, query_subject)
                            if "\n応答: " in canonical_time_echo and "◆" in canonical_time_echo:
                                unknown_reply = canonical_time_echo.split("\n応答: ", 1)[1].split("◆", 1)[0]
                    elif subject_eq or eq or casual_eq:
                        query_subject = None
                        if subject_eq:
                            query_subject, event_topic = subject_eq
                        elif eq:
                            event_topic = eq.group(1)
                        else:
                            event_topic = casual_eq
                        topic_events = experience_index.get(event_topic, [])
                        if not topic_events and event_topic == EVENT_INTRANSITIVE_ACTION_TOPICS.get("行った"):
                            # bare `行った？` is an action-stem query, while negative movement memory
                            # truthfully indexes under its destination. scan only negative movement
                            # events so the positive confirmation can echo the contradictory surface
                            # without resurrecting the old fake `行き` write key
                            topic_events = [
                                event
                                for candidate_topic, candidate_events in experience_index.items()
                                if not candidate_topic.startswith("__")
                                for event in candidate_events
                                if event_is_negative(event) and movement_event_action_parts(candidate_topic, event)
                            ]
                        if not topic_events:
                            # possessor-modified keys: `ミケのご飯をあげた` indexes under `ミケのご飯`,
                            # while the natural recall query is `ご飯あげたっけ` — the head noun is a
                            # suffix of the key. matching is truthful: surfaces carry the full object
                            for candidate_topic, candidate_events in experience_index.items():
                                if candidate_topic.startswith("__") or candidate_topic == event_topic:
                                    continue
                                if candidate_topic.endswith(event_topic):
                                    # adjective-prefixed objects (`新しいゲームを買った` -> query `ゲームいつ買ったっけ`):
                                    # same truthful-suffix logic as possessor keys — the surface
                                    # carries the full object, the adjective is just a modifier
                                    adj_prefix = candidate_topic[:-len(event_topic)]
                                    if len(event_topic) >= 2 and adj_prefix:
                                        topic_events = list(candidate_events)
                                        break

                        if not topic_events and EVENT_MONEY_AMOUNT_RE.fullmatch(event_topic):
                            # spend events index under their purpose (`コーヒー`) while the amount
                            # remains in the surface (`500円をコーヒーに使った`). amount-first recall
                            # (`500円使った？`) is still a valid memory query — scan for that exact
                            # amount rather than denying the stored spend
                            for candidate_topic, candidate_events in experience_index.items():
                                if candidate_topic.startswith("__"):
                                    continue
                                for candidate_event in candidate_events:
                                    if event_topic in candidate_event and re.search(r"(?:使|払)(?:った|いました)", candidate_event) and candidate_event not in topic_events:
                                        topic_events.append(candidate_event)
                        topic_had_index_entries = bool(topic_events)
                        if casual_eq:
                            structured_query_body = casual_structured_query_body(c)
                            casual_negative = parse_negative_casual_event_query(structured_query_body)
                            if casual_negative and casual_negative[0] == event_topic:
                                _negative_topic, negative_query_event, negative_explicit_time = casual_negative
                                topic_events = [
                                    event for event in topic_events
                                    if negative_casual_query_event_match(event_topic, negative_query_event, event, negative_explicit_time, include_positive=True, allow_progressive=True)
                                ]
                            casual_positive = parse_positive_casual_event_query(structured_query_body)
                            if casual_positive and casual_positive[0] == event_topic:
                                _positive_topic, positive_query_event, positive_explicit_time = casual_positive
                                positive_time_frame_events = None
                                if positive_explicit_time:
                                    positive_query_time = event_time_prefix(positive_query_event)
                                    if not time_target_dates(positive_query_time) and time_range(canonical_time_word(positive_query_time)):
                                        positive_time_frame_events = set(_events_for_time(positive_query_time))
                                topic_events = [
                                    event for event in topic_events
                                    if casual_positive_query_event_match(event_topic, positive_query_event, event, positive_explicit_time, positive_time_frame_events)
                                ]
                        if query_subject is not None:
                            expected_subject = canonical_subject_query(query_subject)
                            topic_events = [event for event in topic_events if (event_subject(event) or "") == expected_subject]
                        if not topic_events:
                            DISCOURSE_LAST_EVENTS = []
                            if topic_had_index_entries:
                                # the index DOES hold memories for this topic — verb/time/subject
                                # filtering removed them all (`昨日熱が出た` stored, query `熱下がった？`).
                                # claiming "no experience with X at all" overstates what memory holds
                                # (misleading denial), so fall back to honest unknown instead
                                unknown_reply = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
                            elif (re.search(r"覚えて(?:る|いる|います)(?:か)?[?？]$", c.strip()) or re.search(r"(?:のは|は|の)?いつ(?:ですか？|だっけ？?|かな？?|っけ？?|？)$", c.strip())) and event_topic in knowledge_index:
                                # recall-confirmation/when-query on a fact topic (`誕生日覚えてる？`/
                                # `誕生日いつ？`/`母の名前覚えてる？`): the user asks whether memory holds
                                # anything about the topic — the fact IS the memory, so answering with it
                                # is grounded truth (date facts directly answer when-queries). scoped to
                                # these forms only: plain event queries (`パン食べた？`) must not pull
                                # unrelated facts into an episodic answer
                                unknown_reply = "と".join(str(aspect) for aspect in knowledge_index[event_topic]) + "です。"
                            else:
                                unknown_reply = event_topic + "の経験はまだ覚えていません。"
                        else:
                            DISCOURSE_LAST_EVENT = topic_events[-1]
                            dates = sorted(event_date_counts(DISCOURSE_LAST_EVENT))
                            DISCOURSE_LAST_EVENT_DATE = dates[-1] if dates else None
                            DISCOURSE_LAST_TIME_WORD = None
                            DISCOURSE_LAST_EVENTS = list(topic_events)
                            bump_importance("event:" + event_topic)
                            if RECONSOLIDATION_ENABLED:
                                reconsolidate_experience(event_topic, query_subject, topic_events)
                            # deterministic echo: retrieval already selected the exact truthful events,
                            # and generation only copies the canonical episode — but under copy-cache
                            # crowding the model can copy a DIFFERENT recently-reconsolidated episode
                            # (wrong-event echo = lying, see #583). the negative yes/no path is already
                            # deterministic for the same reason; compose the answer from the canonical
                            # constructor instead of trusting the copy
                            canonical_echo = canonical_event_text(event_topic, topic_events, query_subject)
                            if "\n応答: " in canonical_echo and "◆" in canonical_echo:
                                unknown_reply = canonical_echo.split("\n応答: ", 1)[1].split("◆", 1)[0]
                    elif c.rstrip("。！!") in NOISE_REPLIES or re.sub(r"^(?:それじゃ|じゃあ|じゃ)[、]?", "", c.rstrip("。！!")) in NOISE_REPLIES:
                        noise_key = c.rstrip("。！!")
                        unknown_reply = NOISE_REPLIES.get(noise_key) or NOISE_REPLIES[re.sub(r"^(?:それじゃ|じゃあ|じゃ)[、]?", "", noise_key)]
                    elif forget_answer:
                        unknown_reply = forget_answer
                    elif fv_answer:
                        unknown_reply = fv_answer
                    elif query_key and query_key not in knowledge_index:
                        # attribute-shaped keys (): the base topic's aspects ARE about
                        # the right entity, so answering with them is grounded truth — synthesize the reply
                        # directly rather than remapping keys (remap desyncs memory text from chain replay
                        # and produces garbage, see #435)
                        base_key = query_key.split("の", 1)[0] if "の" in query_key else None
                        if base_key and base_key != query_key and base_key in knowledge_index:
                            unknown_reply = "と".join(knowledge_index[base_key]) + "です。"
                        elif len(query_topic) >= 2 and not re.search(r"(?:の|た|な|る|く|い|し|き|ます)$", query_topic):
                            # inverse attribute lookup (`アレルギーは何？`/`アレルギーは？`): attributes
                            # live as aspects on the person key (`私` -> [`卵アレルギー`]) — the natural
                            # question names the attribute CATEGORY, which only exists inside the
                            # aspects. scanning for aspect membership is truthful: the aspect itself
                            # is the fact, echoed verbatim. without this every inverse attribute
                            # question answered "知りません" while the fact was in memory (lying class)
                            inverse_hits = []
                            for inverse_key, inverse_aspects in knowledge_index.items():
                                for inverse_aspect in inverse_aspects:
                                    if query_topic in inverse_aspect and inverse_aspect not in inverse_hits:
                                        inverse_hits.append(inverse_aspect)
                            if inverse_hits:
                                unknown_reply = "と".join(inverse_hits) + "です。"
                            else:
                                unknown_reply = query_topic + "についてはまだ知りません。教えてもらえれば覚えます。" if len(query_topic) <= 8 else "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
                        else:
                            # echo only helps for pure noun topics (`ルギアは？`). anything with an
                            # interrogative, a verb/sentence ending, or a time word is a malformed
                            # question or clause — echoing it is nonsense regardless of length
                            if re.search(r"何|いつ|どこ|どう|誰", query_topic) or re.search(r"(?:の|た|な|る|く|い|し|き|ます)$", query_topic) or re.search(EVENT_TIME_PATTERN, query_topic):
                                unknown_reply = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
                            elif len(query_topic) <= 8:
                                unknown_reply = query_topic + "についてはまだ知りません。教えてもらえれば覚えます。"
                            else:
                                # long unmatched inputs are whole sentences, not topics (`じゃあ買い物行かない？`):
                                # echoing them as `Xについては知りません` parrots the user's own words back —
                                # worse than the generic honest fallback
                                unknown_reply = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
                    elif query_key:
                        bump_importance("fact:" + query_key)
                        if RECONSOLIDATION_ENABLED:
                            reconsolidate_topic(query_key)
                        # deterministic echo — same copy-confusion exposure as the experience
                        # path (#584): the aspects ARE the truthful answer, generation only
                        # copies the canonical episode and can grab a wrong one under crowding
                        fact_aspects = knowledge_index.get(query_key)
                        if fact_aspects:
                            canonical_fact_echo = canonical_fact_text(query_key, fact_aspects)
                            if "\n応答: " in canonical_fact_echo and "◆" in canonical_fact_echo:
                                unknown_reply = canonical_fact_echo.split("\n応答: ", 1)[1].split("◆", 1)[0]
                    elif not is_fact_write(c) and not is_event_write_any(c) and not positive_correction_fallback_write(c) and not parse_event_correction(c) and not parse_postponement(c) and not parse_event_cancellation(c) and not parse_fact_retraction(c) and not parse_fact_replacement(c) and not parse_bare_favorite_correction(c):
                        # inverted fallback: inputs matching no known intent get honesty instead of garbage
                        unknown_reply = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
                    break
            prompt = messages_to_prompt(msgs)
            max_tokens = min(int(request.get("max_tokens", 120)), 512)
            temperature = float(request.get("temperature", 0.8))
            # ack predicates must be evaluated before latest_user_memory_text consumes
            # corrections/cancellations (they are one-shot: the mutation empties the candidates)
            last_user = next((message_content(message) for message in reversed(msgs) if message.get("role", "user") == "user"), "")
            ack_intent = bool(is_event_write_any(last_user) or positive_correction_fallback_write(last_user) or parse_event_correction(last_user) or parse_postponement(last_user) or parse_event_cancellation(last_user) or parse_fact_retraction(last_user) or parse_fact_replacement(last_user) or parse_bare_favorite_correction(last_user))
            memory_text = latest_user_memory_text(msgs)
            # event writes/corrections are persisted in the index above; a fixed ack avoids
            # ungrounded free-form fragments and the generation cost entirely
            write_ack = RECONSOLIDATION_ENABLED and memory_text == "" and ack_intent
            if not write_ack and RECONSOLIDATION_ENABLED and is_fact_write(last_user.strip()):
                # fact writes are persisted in the knowledge index above; replaying the canonical episode
                # through generation only reproduces the ack unreliably (tokenization-dependent), so ack
                # deterministically exactly like event writes
                write_ack = True
            if unknown_reply is not None:
                # deterministic replies still honor the generation contract: a reply that
                # does not fit max_tokens is truncated and reported as "length", exactly as
                # copied generation was (#586 reliability regression)
                reply_ids = encode(unknown_reply)
                if len(reply_ids) > max_tokens:
                    truncated_ids = reply_ids[:max_tokens]
                    text = decode(truncated_ids)
                    # token boundaries split multi-byte characters — a truncated reply ended in
                    # mojibake (`算盤を�`) before this backoff. replacement chars never appear in
                    # legitimate memory surfaces, so dropping trailing tokens until the decode is
                    # clean is safe; a mid-line cut at a newline boundary is the next-best tail
                    while "�" in text and truncated_ids:
                        truncated_ids = truncated_ids[:-1]
                        text = decode(truncated_ids)
                    if chr(10) in text and not text.endswith(("。", chr(10))):
                        text = text[:text.rfind(chr(10))] + "。"
                    text, prompt_tokens, completion_tokens, finish_reason = text, 0, max_tokens, "length"
                else:
                    text, prompt_tokens, completion_tokens, finish_reason = unknown_reply, 0, len(reply_ids), "stop"
            elif write_ack:
                if memory_text and CORRECTION_PREFIX_RE.match(last_user.strip()):
                    # deterministic acks bypass generation, but a correction still has to replace
                    # the older canonical episode in copy cache or the stale answer survives
                    reconsolidate_text(memory_text, canonical_memory_importance(memory_text))
                text, prompt_tokens, completion_tokens, finish_reason = "はい。", 0, 0, "stop"
            else:
                text, prompt_tokens, completion_tokens, finish_reason = generate(prompt, max_tokens, temperature, memory_text, return_finish_reason=True)
                # hallucinated ack guard: generation copies the trained write-ack (`はい。`) for
                # statement-like inputs even when nothing was stored — the user believes the memory
                # exists and every later query denies it (lying-class). a bare ack for a past-tense
                # statement that parsed nowhere is never truthful — replace with the honest fallback
                if (
                    text.strip() in ("はい。", "はい")
                    and not ack_intent
                    and memory_text == ""
                    and re.search(r"(?:た|ました|だ)(?:の)?。?$", last_user.strip())
                    and not re.search(r"[?？]|っけ|かな", last_user)
                    and len(last_user.strip()) >= 6
                ):
                    text = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
                    completion_tokens = len(encode(text))
                    finish_reason = "stop"
            with EXPERIENCE_PATH.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"time": time.time(), "prompt": prompt, "response": text}, ensure_ascii=False) + "\n")
            self.send_json({
                "id": "chatcmpl-" + uuid.uuid4().hex,
                "object": "chat.completion",
                "created": int(time.time()),
                "model": request.get("model", "tiny-titans-cpu"),
                "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": finish_reason}],
                "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens, "total_tokens": prompt_tokens + completion_tokens},
            })
        except Exception as exc:
            self.send_json({"error": {"message": str(exc), "type": "server_error"}}, 500)

    def log_message(self, fmt, *args):
        print(fmt % args, flush=True)


if __name__ == "__main__":
    print(f"serving tiny-titans-cpu on http://127.0.0.1:{PORT}/v1", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
