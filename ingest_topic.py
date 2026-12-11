"""Fetch a Japanese Wikipedia article intro and ingest it as memory facts.

usage: python ingest_topic.py 猫 犬 ...
shortcut: intro-only extraction, same heuristics as ingest_wiki_facts; upgrade with full-article parsing when aspect coverage matters
"""
import json
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, ".")
from ingest_wiki_facts import parse_article

UA = {"User-Agent": "cpu-llm-research/0.1 (github.com/towakey/cpu-llm)"}


def fetch_intro(title):
    url = (
        "https://ja.wikipedia.org/w/api.php?action=query&prop=extracts&exintro&explaintext"
        "&format=json&redirects=1&titles=" + urllib.parse.quote(title)
    )
    req = urllib.request.Request(url, headers=UA)
    data = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
    for page in data["query"]["pages"].values():
        return page.get("title", title), page.get("extract", "")
    return title, ""


def ingest_topics(titles):
    import memory_server as ms
    import torch

    state = ms.memory_state
    written = []
    for title in titles:
        resolved, extract = fetch_intro(title)
        if not extract:
            print(f"skip {title}: no extract")
            continue
        # parse_article expects article text where the first line/sentence carries the definition;
        # prepend the topic head the same way corpus articles are shaped
        article = extract.replace("\n", " ")
        parsed = parse_article(article)
        if not parsed:
            print(f"skip {title}: unparseable intro")
            continue
        topic, clauses = parsed
        # the wiki title is the canonical key; parser-extracted heads can differ (e.g. ネコ vs 猫),
        # so index under both when they differ and the requested title is absent
        keys = {topic, resolved, title}
        compound = "と".join(clauses)
        canonical = f"ユーザー: 好きな{topic}は？" + chr(10) + f"応答: {compound}です。◆" + chr(10)
        ids = ms.encode(canonical)
        state = ms.update_memory(ids, state)
        for key in keys:
            ms.knowledge_index.setdefault(key, [])
            for clause in clauses:
                if clause not in ms.knowledge_index[key]:
                    ms.knowledge_index[key].append(clause)
        written.append((sorted(keys), clauses))

    ms.memory_state = (ms.clone_part(state[0]), ms.clone_part(state[1]))
    torch.save({"memory": ms.memory_state[0], "momentum": ms.memory_state[1]}, ms.MEMORY_PATH)
    ms.save_knowledge(ms.knowledge_index)
    print({"written": len(written), "topics": [w[0][0] for w in written]})


if __name__ == "__main__":
    ingest_topics(sys.argv[1:])
