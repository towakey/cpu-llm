"""Synthesize schema-aligned knowledge training episodes from hermes_knowledge.json.

Builds the knowledge episode bank (results/knowledge_episode_bank.json) and variant
corpora under data/japanese_greedy256_knowledge_{va,vb,vc}/:

- VA (chain): `好きなXはYです。`write+ack then `好きなXは？`recall — the exact production
  canonical schema. chains directly exercise the copy circuit with real factual content,
  testing whether schema-aligned knowledge data reinforces instead of competing with it
- VB (towa): `Xとは何ですか` natural question form — fluency/world-prior oriented
- VC (mixed): half chain + half towa

shortcut: topics are used as-is from hermes_knowledge.json (already cleaned by ingest);
episodes sample deterministically (seed 1337) <when accuracy matters re-curate topic quality>
"""
import json
import random
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
BASE = ROOT / "data" / "japanese_greedy256"
SEED = 1337

knowledge = json.loads((ROOT / "hermes_knowledge.json").read_text(encoding="utf-8"))
topics = sorted(knowledge.keys())


def chain_episode(topic):
    joined = "と".join(knowledge[topic])
    return f"ユーザー: 好きな{topic}は{joined}です。\n応答: はい。◆\nユーザー: 好きな{topic}は？\n応答: {joined}です。◆"


def towa_episode(topic):
    first = knowledge[topic][0]
    return f"ユーザー: {topic}とは何ですか\n応答: {topic}は{first}です。◆"


bank = {
    "chain": {topic: chain_episode(topic) for topic in topics},
    "towa": {topic: towa_episode(topic) for topic in topics},
}
(ROOT / "results").mkdir(exist_ok=True)
(ROOT / "results" / "knowledge_episode_bank.json").write_text(
    json.dumps(bank, ensure_ascii=False, indent=1), encoding="utf-8"
)

base_examples = json.loads((BASE / "examples.json").read_text(encoding="utf-8"))


def build_variant(name, extra_examples):
    out = ROOT / "data" / f"japanese_greedy256_knowledge_{name}"
    out.mkdir(exist_ok=True)
    shutil.copy(BASE / "meta.pkl", out / "meta.pkl")
    examples = list(base_examples) + extra_examples
    (out / "examples.json").write_text(json.dumps(examples, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "input.txt").write_text((BASE / "input.txt").read_text(encoding="utf-8"), encoding="utf-8")
    return {"variant": name, "base": len(base_examples), "added": len(extra_examples), "total": len(examples)}


rng = random.Random(SEED)
shuffled = list(topics)
rng.shuffle(shuffled)

n_chain, n_towa = 300, 300
va_topics = shuffled[:n_chain]
vb_topics = shuffled[:n_towa]
vc_chain_topics = shuffled[:150]
vc_towa_topics = shuffled[150:300]

report = [
    build_variant("va", [bank["chain"][t] for t in va_topics]),
    build_variant("vb", [bank["towa"][t] for t in vb_topics]),
    build_variant("vc", [bank["chain"][t] for t in vc_chain_topics] + [bank["towa"][t] for t in vc_towa_topics]),
]
print(json.dumps({"bank_topics": len(topics), "variants": report}, ensure_ascii=False))
