"""Ingest wiki articles into memory as per-topic compound facts (retrieval-grounded knowledge).

shortcut: extraction is heuristic (first sentence, clause split, readings stripped); upgrade with a proper parser when aspect quality matters
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


COPULA_HEAD_RE = re.compile(r"(もの|こと|名称|言語|学問|作品|音楽|権利|集まり|総称|システム|クラブ|ドラマ|映画|漫画|楽曲|哲学者|県|市|州|技術|分野|物質|方法|略称|呼称|しくみ|[一1]つ|人|者|機|士|家|院|団|組織|企業|宗|派|系|種|類|部|草)$")

def clean_clause(clause):
    clause = re.sub(r"（[^）]*）|\([^)]*\)", "", clause)
    clause = re.sub(r"\s+", " ", clause).strip()
    clause = re.sub(r"^(および|または|もしくは|あるいは|また|さらに|そして|かつ(?!て)|すなわち)[、]?", "", clause).strip()
    clause = re.sub(r"^(狭義|広義)的?には[、]?", "", clause).strip()
    return clause.translate(str.maketrans("", "", "「」『』"))


def valid_noun_phrase(clause):
    if not (2 <= len(clause) <= 64):
        return False
    if any(c in clause for c in "（）()"):
        return False
    if clause.startswith(("は", "が", "を", "に", "で", "と", "も")):
        return False
    if clause.endswith("など"):
        return False
    if clause.endswith(("こと", "もの", "一つ", "1つ", "ひとつ")):
        return True
    return not clause.endswith(tuple("やとのにをがはへもでされるたるいしてえすうくむぶぬつ"))


def terminal_noun_phrase(clause, allow_aru=True):
    clause = clean_clause(clause)
    clause = re.sub(r"(?:である|でした|です|だ)$", "", clause).strip()
    clause = re.sub(r"であり$", "", clause).strip()
    # encyclopedic definitions often end with metalinguistic `Xを指す/いう`; X itself is the noun fact
    for suffix in ("を指す", "をいう"):
        if clause.endswith(suffix):
            clause = clause[:-len(suffix)].strip()
            break
    if clause.endswith("ある") and allow_aru:
        without_aru = clause[:-2].strip()
        if valid_noun_phrase(without_aru):
            return without_aru
    return clause if valid_noun_phrase(clause) else None


def continuative_fragment(clause):
    # object/place particles plus a masu-stem ending are normally a mid-predicate cut
    # (`音の動きを最小限に抑え`), not a noun phrase; noun endings like `集まり` do not have those particles
    return clause.endswith(tuple("えりしきぎみび")) and bool(re.search(r"[をにで]", clause))


def parse_article(article):
    first = re.split(r"(?<=。)", article.strip(), maxsplit=1)[0]
    # `AあるいはBは` contains the copula-like は inside あるいは; keep A as the index topic
    # and drop the alias rather than creating the bogus topic `Aあるい`
    first = re.sub(r"^([^（\sは]{2,12}?)あるいは[^は\s（]+?(?:（[^）]*）)?は", r"\1は", first, count=1)
    m = re.match(r"^([^（\sは]{2,12})(?:（[^）]*）)?は[、]?(.+)。$", first)
    if not m:
        return None
    topic, body = m.group(1), m.group(2)
    if len(topic) < 2 or any(c in topic for c in "、。?!？"):
        return None
    # corpus fragments sometimes start mid-phrase (Xとは/または), making particles part of the title
    if topic.endswith("と") or "また" in topic or body.startswith("とは"):
        return None
    # strip parenthesized readings/explanations before comma splitting; otherwise a comma inside
    # `（キリスト、メシア）` is mistaken for a clause boundary and leaves unbalanced fragments
    body = re.sub(r"（[^）]*）|\([^)]*\)", "", body)
    raw_parts = re.split(r"[、，]", body)
    parts = [clean_clause(part) for part in raw_parts]

    # profession/category enumerations are parallel noun phrases (`小説家、エッセイスト、劇作家`).
    # location/modifier lists usually contain a verbal linker later (`...をホームタウンとする`),
    # so only use this path when every clause is purely nominal
    nominal_parts = []
    for part in parts:
        nominal = terminal_noun_phrase(part, allow_aru=False)
        # `AやB` / `Xのうち` items are usually members of one modifier list, not parallel facts
        enum_ok = nominal and "や" not in nominal and not nominal.endswith("うち")
        nominal_parts.append(nominal if enum_ok and not continuative_fragment(part) else None)
    if len(parts) > 1 and all(nominal_parts):
        return topic, list(dict.fromkeys(nominal_parts))[:3]

    clauses = []
    for index, clause in enumerate(parts[:-1]):
        candidate = None
        if clause.endswith("であり"):
            candidate = clause[:-3].strip()
        elif clause.endswith("で") and COPULA_HEAD_RE.search(clause[:-1]):
            candidate = clause[:-1].strip()
        elif index + 1 < len(raw_parts) and re.match(r"^\s*(および|または|もしくは|あるいは)", raw_parts[index + 1]):
            candidate = terminal_noun_phrase(clause, allow_aru=False)
        if candidate and valid_noun_phrase(candidate):
            clauses.append(candidate)

    # Japanese definitions place the core predicate after comma-separated modifiers; unlike the
    # old first-clause heuristic, use the final noun predicate so locative/modifier fragments do not become facts
    final = terminal_noun_phrase(parts[-1])
    if final:
        clauses.append(final)
    clauses = list(dict.fromkeys(clauses))[:3]
    if not clauses:
        return None
    return topic, clauses


def parse_topics(max_topics=80):
    text = Path("data/japanese_wiki/input.txt").read_text(encoding="utf-8")
    articles = [a for a in text.split("\n\n") if len(a) > 500]
    topics = {}
    for article in articles:
        if len(topics) >= max_topics:
            break
        parsed = parse_article(article)
        if parsed:
            topic, clauses = parsed
            if topic not in topics:
                topics[topic] = clauses
    return topics


def main():
    import os
    import memory_server as ms
    import torch

    max_topics = int(os.environ.get("INGEST_TOPICS", "80"))
    topics = parse_topics(max_topics)
    state = None
    written = 0
    for topic, aspects in topics.items():
        compound = "と".join(aspects)
        canonical = f"ユーザー: 好きな{topic}は？" + chr(10) + f"応答: {compound}です。◆" + chr(10)
        ids = ms.encode(canonical)
        state = ms.update_memory(ids, state)
        ms.knowledge_index[topic] = aspects
        written += 1

    ms.memory_state = (ms.clone_part(state[0]), ms.clone_part(state[1]))
    torch.save({"memory": ms.memory_state[0], "momentum": ms.memory_state[1]}, ms.MEMORY_PATH)
    ms.save_knowledge(ms.knowledge_index)
    print({"topics": written, "examples": list(topics.items())[:3]})


if __name__ == "__main__":
    main()
