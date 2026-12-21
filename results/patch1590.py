src = open('memory_server.py').read()
# recognition: hiragana companion variants (unambiguous family/common relations only)
old = '''    "幼馴染", "同期", "両親", "兄弟", "姉妹", "親戚",'''
assert src.count(old) == 1
new = '''    "幼馴染", "同期", "両親", "兄弟", "姉妹", "親戚",
    # hiragana variants — casual input writes family relations in hiragana constantly
    # (`ははとえいがをみた`); without recognition the companion fuses into a garbage
    # `とえいが` topic (write-ack lying). おじ/おば are 叔父/伯父-ambiguous and stay out
    "はは", "ちち", "あに", "あね", "おとうと", "いもうと", "そふ", "そぼ",
    "ともだち", "かぞく", "せんせい", "こども", "かのじょ", "かれし",'''
src = src.replace(old, new)
# canonicalization: central adjunct helper covers all 48 call sites uniformly
old2 = '''def event_adjunct_from_match(match, skip_clock_place=False):
    adjunct = ""'''
assert src.count(old2) == 1
new2 = '''EVENT_COMPANION_ORTHOGRAPHY = {
    "はは": "母", "ちち": "父", "あに": "兄", "あね": "姉", "おとうと": "弟", "いもうと": "妹",
    "そふ": "祖父", "そぼ": "祖母", "ともだち": "友達", "かぞく": "家族", "せんせい": "先生",
    "こども": "子供", "かのじょ": "彼女", "かれし": "彼氏",
}


def event_adjunct_from_match(match, skip_clock_place=False):
    adjunct = ""'''
src = src.replace(old2, new2)
old3 = '''    companions = [c for c in (match.groupdict().get("companion"), match.groupdict().get("companion_after"), match.groupdict().get("companion_late")) if c]
    if companions:
        adjunct += "".join(c + "と" for c in companions)'''
assert src.count(old3) == 1
new3 = '''    companions = [EVENT_COMPANION_ORTHOGRAPHY.get(c, c) for c in (match.groupdict().get("companion"), match.groupdict().get("companion_after"), match.groupdict().get("companion_late")) if c]
    if companions:
        adjunct += "".join(c + "と" for c in companions)'''
src = src.replace(old3, new3)
open('memory_server.py','w').write(src)
print('applied1590')
