# ingest pokemon facts from pokedex-online-v3 generated-data into knowledge_index (structured, clean source)
# aspects per pokemon: classification + type + first evolution target; canonical memory write path identical to wiki ingestion
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
POKEMON_DIR = Path(os.environ.get("POKEMON_DIR", str(ROOT.parent / "pokedex-online-v3" / "generated-data" / "pokemon")))


def pokemon_facts(max_dex=1025):
    facts = {}
    for path in sorted(POKEMON_DIR.glob("*.json")):
        stem = path.stem
        if "_" in stem or not stem.isdigit():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        name = data.get("name")
        if not name or int(stem) > max_dex:
            continue
        aspects = []
        classification = (data.get("classification") or "").strip()
        if classification and 2 <= len(classification) <= 18:
            aspects.append(classification)
        types = [t for t in (data.get("types") or []) if t]
        if types:
            aspects.append("・".join(types) + "タイプ")
        evolutions = data.get("evolutions") or []
        if evolutions:
            target = evolutions[0].get("name")
            if target and target != name and 2 <= len(target) <= 12:
                aspects.append(target + "へ進化")
        if aspects:
            facts[name] = aspects[:3]
    return facts


def main():
    import memory_server as ms
    import torch

    facts = pokemon_facts()
    state = ms.memory_state
    if state is not None:
        state = (ms.clone_part(state[0]), ms.clone_part(state[1]))
    written = 0
    for name, aspects in facts.items():
        compound = "と".join(aspects)
        canonical = f"ユーザー: 好きな{name}は？" + chr(10) + f"応答: {compound}です。◆" + chr(10)
        ids = ms.encode(canonical)
        state = ms.update_memory(ids, state)
        ms.knowledge_index[name] = aspects
        written += 1
    ms.memory_state = (ms.clone_part(state[0]), ms.clone_part(state[1]))
    torch.save({"memory": ms.memory_state[0], "momentum": ms.memory_state[1]}, ms.MEMORY_PATH)
    ms.save_knowledge(ms.knowledge_index)
    print({"pokemon": written, "total_index": len(ms.knowledge_index), "examples": list(facts.items())[:2]})


if __name__ == "__main__":
    main()
