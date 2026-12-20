# #1434: んだ-explanatory confirmation queries (`泳いだんだよね？`) — the confirmation-endings
# strip removes よね but leaves the んだ explanatory shell, so the query surface keeps
# fabricating and denies memories that exist (topic-contaminated misleading denial).
# the ん/の shell is pure explanation modality — stripping loses nothing, same design
# as the confirmation endings themselves
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''    content = re.sub(r"(?:よねっけ|よなっけ|よね|よな|でしょ|でしょう|だよね|だよな|かなあ?|かしら)(?:か)?？$", "？", content)'''
new = '''    content = re.sub(r"(?:よねっけ|よなっけ|よね|よな|でしょ|でしょう|だよね|だよな|かなあ?|かしら)(?:か)?？$", "？", content)
    # んだ/のだ explanatory shells (`泳いだんだよね？`/`映画見たの？`) — after the confirmation
    # ending strips the shell remains and contaminates the query surface (scan 957).
    # the shell is pure explanation modality — the lookup body is unchanged
    content = re.sub(r"(?<=[ただ])んだ(?=[?？]$)|(?<=[ただ])のだ(?=[?？]$)", "", content)'''
assert old in text, "anchor missing"
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1434 applied")
