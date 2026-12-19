from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    # non-.5 decimal quantities digit-split into garbage keys/surfaces (`2.3時間` → key `2.`)'''
assert s.count(old)==1
s=s.replace(old,'''    # count-quantity negative fusion (`一度泳がなかった`/`1度も`): the count+negative frame
    # path fuses quantity+stem into the junk key `一度泳` behind an ack — write-ack lying.
    # 回-count negatives already reject honestly; 一度 is the leak. negative scope design
    # (NEGATIVE_UNSUPPORTED_MODIFIER_RE) rejects rather than stripping
    if re.search(r"(?:一|1)度も?[ぁ-ん一-龯ァ-ヶ]{0,12}(?:なかった|ませんでした)", content.strip()):
        return None
    # positive count-度 fusion (`3度泳いだ` → `3度を泳いだ` nonsense object insertion /
    # `2度映画` junk key — write-ack lying): 度 is unregistered as a count counter
    # (temperature ambiguity) while 回 is supported. honest-None beats corruption;
    # だった/でした are copula (weather `30度だった` legitimate) and 度目 ordinals
    # end in 目 so neither matches this shape
    if re.search(r"(?:[0-9０-９]+|[一二三四五六七八九十]+)度(?:だけ|も)?(?!だった|でした|目)[ぁ-ん一-龯ァ-ヶ]{1,10}[ただ](?:よね|よ|ね|の)?。?$", content.strip()):
        return None
    # non-.5 decimal quantities digit-split into garbage keys/surfaces (`2.3時間` → key `2.`)''',1)
# negative intensifier reject extension
old2='''    r"|全然|特に|あまり|全く|ほとんど|全部|半分|一部"'''
assert s.count(old2)==1
s=s.replace(old2,'''    r"|全然|ぜんぜん|特に|あまり|全く|ほとんど|全部|半分|一部|一度も|二度と|少しも|すこしも"''',1)
p.write_text(s)
print('code1204 applied')
