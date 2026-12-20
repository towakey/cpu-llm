# #1443: あれ-deictic bare followups (`あれはいつ？`) — same false denial family as #1442;
# hearer-distant deixis in practice refers to the same discussed event in conversation
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''    bare_sore = re.fullmatch(r"^それ(?:は)?(?P<rest>(?:いつ|誰と|だれと|どこで|どこに|どこへ|何時間|何分|何時に?|なんじに?|どのくらい|どれくらい|どのぐらい|どれぐらい)(?:だっけ|っけ)?[?？])$", content.strip())'''
new = '''    bare_sore = re.fullmatch(r"^(?:それ|あれ)(?:は)?(?P<rest>(?:いつ|誰と|だれと|どこで|どこに|どこへ|何時間|何分|何時に?|なんじに?|どのくらい|どれくらい|どのぐらい|どれぐらい)(?:だっけ|っけ)?[?？])$", content.strip())'''
assert old in text, "anchor missing"
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1443 applied")
