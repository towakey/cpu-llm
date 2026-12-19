from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    # comparative fusion (`泳ぐより走った` → `泳ぐよりを走った` nonsense insertion): no japanese'''
assert s.count(old)==1
s=s.replace(old,'''    # list-etc insertion (`パンなど食べた` → `パンなどを食べた` / `パン等を食べた`): the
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
    # comparative fusion (`泳ぐより走った` → `泳ぐよりを走った` nonsense insertion): no japanese''',1)
p.write_text(s)
print('code1208 applied')
