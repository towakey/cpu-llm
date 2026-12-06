"""Ingest wiki articles into memory as per-topic compound facts (retrieval-grounded knowledge).

shortcut: extraction is heuristic (first sentence, clause split, readings stripped); upgrade with a proper parser when aspect quality matters
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def parse_article(article):
    first = re.split(r"(?<=。)", article.strip(), maxsplit=1)[0]
    m = re.match(r"^([^（\sは]{2,12})(?:（[^）]*）)?は[、]?(.+?)。(?:\s|$)", first)
    if not m:
        return None
    topic, body = m.group(1), m.group(2)
    if len(topic) < 2 or any(c in topic for c in "、。?!？"):
        return None
    # corpus fragments sometimes start mid-phrase (Xとは/または), making particles part of the title
    if topic.endswith("と") or "また" in topic or body.startswith("とは"):
        return None
    body = re.sub(r"（[^）]*）", "", body)
    clauses = []
    for clause in re.split(r"[、，]", body):
        clause = clause.strip().strip(" ")
        clause = re.sub(r"(である|でした|だ|です|ます|する|した|される|れた)$", "", clause)
        clause = clause.strip()
        # shortcut: drop continuative/truncated fragments (で/さ/れ-endings are almost always mid-predicate cuts)
        # and clauses opening with conjunctions (mid-sentence fragments); upgrade with a proper parser
        if (4 <= len(clause) <= 18 and not any(c in clause for c in "「」『』（）()") and clause[-1] not in "やとのにをがはへもですられ"
                and not clause.startswith(("および", "また", "さらに", "そして"))):
            clauses.append(clause)
        if len(clauses) >= 3:
            break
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
