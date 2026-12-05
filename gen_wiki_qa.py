"""Synthesize QA-format dialogue text from wiki intro sentences and append to the corpus.

shortcut: titles are not fetched separately; uses the first noun-phrase before は in the first sentence as the topic, <when accuracy matters fetch titles via the API>
"""
import re
from pathlib import Path

BODY = Path(__file__).parent / "data" / "japanese_wiki" / "input.txt"
text = BODY.read_text(encoding="utf-8")
articles = [a for a in text.split("\n\n") if len(a) > 500]
pairs = []
for article in articles:
    first = re.split(r"(?<=。)", article.strip(), maxsplit=1)[0]
    m = re.match(r"^(.{2,20}?)(?:とは|は)(?:、|)(.{5,120}?)。", first)
    if not m:
        continue
    topic, desc = m.group(1), m.group(2)
    if "、" in topic or "。" in topic:
        continue
    pairs.append(f"ユーザー: {topic}とは何ですか\n応答: {topic}は{desc}です。◆")
    if len(pairs) >= 2000:
        break
with BODY.open("a", encoding="utf-8") as f:
    f.write("\n\n" + "\n\n".join(pairs) + "\n")
print({"qa_pairs": len(pairs)})
