from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    # count-quantity negative fusion (`一度泳がなかった`/`1度も`): the count+negative frame'''
assert s.count(old)==1
s=s.replace(old,'''    # concessive/cause adjunct fusion cluster — write-ack lying shapes with no truthful parse:
    # (a) `にもかかわらず` mangled into `かかわらずを雨に泳いだ` nonsense, (b) bare `のため`
    # object insertion `雨のためを泳いだ`. positive adjunct surfaces stay verbatim-truthful.
    # the negative cause adjunct stem fusion (`疲れて泳` junk key) is root-fixed in the
    # existence-negative guard below — adjunct charset extended と/で → と/で/て/に
    if re.search(r"にも(?:かか|関)わらず", content.strip()):
        return None
    if re.search(r"のため(?!に|の|は)(?=[ぁ-ん一-龯ァ-ヶ]{0,12}(?:た|だ|なかった|ませんでした))", content.strip()):
        return None
    # comparative fusion (`泳ぐより走った` → `泳ぐよりを走った` nonsense insertion): no japanese
    # noun embeds dictionary-form+より before a past verb — honest-None beats corruption
    if re.search(r"[ぁ-ん一-龯]より[ぁ-ん一-龯ァ-ヶ]{1,8}(?:た|だ)(?:よね|よ|ね)?。?$", content.strip()):
        return None
    # count-quantity negative fusion (`一度泳がなかった`/`1度も`): the count+negative frame''',1)
old2='re.search(r"[とで]", existence_negative.group("topic"))'
assert s.count(old2)==1
s=s.replace(old2,'re.search(r"[とでてに]", existence_negative.group("topic"))',1)
p.write_text(s)
print('code1207 applied')
