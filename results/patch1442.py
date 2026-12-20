# #1442: それ-deictic bare followups (`それはいつ？`/`それ誰と？`) — false denial family
# (scan 986). the bare followup machinery resolves verb-less wh questions against the
# primed discourse event, but the それ prefix defeated the regex. それ in this position is
# pure discourse deixis pointing at the same primed event the followup already resolves
# against — accepting it changes nothing about which event answers
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''    bare_simple = re.fullmatch(r"^(?:いつ|誰と|だれと|どこで|どこに|どこへ|何時間|何分|何時に?|なんじに?|どのくらい|どれくらい|どのぐらい|どれぐらい)(?:だっけ|っけ)?[?？]$", content.strip())'''
new = '''    # それ-deictic prefix (`それはいつ？`/`それ誰と？`): pure discourse deixis pointing at
    # the same primed event the followup resolves against — accepting it changes nothing
    bare_sore = re.fullmatch(r"^それ(?:は)?(?P<rest>(?:いつ|誰と|だれと|どこで|どこに|どこへ|何時間|何分|何時に?|なんじに?|どのくらい|どれくらい|どのぐらい|どれぐらい)(?:だっけ|っけ)?[?？])$", content.strip())
    if bare_sore:
        content = bare_sore.group("rest")
    bare_simple = re.fullmatch(r"^(?:いつ|誰と|だれと|どこで|どこに|どこへ|何時間|何分|何時に?|なんじに?|どのくらい|どれくらい|どのぐらい|どれぐらい)(?:だっけ|っけ)?[?？]$", content.strip())'''
assert old in text, "anchor missing"
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1442 applied")
