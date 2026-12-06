# one-off cleanup for parser artifacts in the tracked knowledge index; keeps factual entries under normalized topics
import json
import sys
from pathlib import Path

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "hermes_knowledge.json"
index = json.loads(path.read_text(encoding="utf-8"))
renames = {
    "プラモデルと": "プラモデル",
    "ラマダーンまた": "ラマダーン",
}
drop = {"また"}
out = {}
changed = []
for topic, aspects in index.items():
    normalized = topic
    if len(normalized) > 2 and ((normalized.startswith("「") and normalized.endswith("」")) or (normalized.startswith("『") and normalized.endswith("』"))):
        normalized = normalized[1:-1]
    normalized = renames.get(normalized, normalized)
    if topic in drop:
        changed.append({"topic": topic, "action": "drop"})
        continue
    if normalized != topic:
        changed.append({"topic": topic, "action": "rename", "normalized": normalized})
    values = out.setdefault(normalized, [])
    for aspect in aspects:
        if aspect not in values:
            values.append(aspect)
if changed:
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({"changed": changed, "before": len(index), "after": len(out)}, ensure_ascii=False))
