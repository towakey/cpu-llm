# #1446: progressive explanatory-shell queries (`泳いでるんだっけ？`/`泳いでるん？`) —
# #1434's んだ strip covered only た/だ-endings; progressive る-endings fell through to
# generic topic extraction fabricating a garbage topic (`泳いでるんだっけについては…`)
# while the habitual memory existed — fabricated-topic misleading denial
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''    content = re.sub(r"(?<=[ただ])んだ(?=[?？]$)|(?<=[ただ])のだ(?=[?？]$)", "", content)
'''
new = '''    content = re.sub(r"(?<=[ただ])んだ(?=[?？]$)|(?<=[ただ])のだ(?=[?？]$)", "", content)
    content = re.sub(r"((?:て|で)(?:い)?る)ん(?:だっけ|だ)?(?=[?？]$)", r"\\1", content)
'''
assert old in text, "anchor missing"
assert text.count(old) == 1
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1446 applied")
