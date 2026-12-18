from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# hoist quantity strip into helper and use in hit detection (te-chain + objects helper + tari)
old='''    hit = [i for i, (_st, _en, obj) in enumerate(spans) if obj == topic]
    if len(hit) != 1:
        return None
    idx = hit[0]'''
new='''    hit = [i for i, (_st, _en, obj) in enumerate(spans) if chain_piece_strip_quantity(obj) == topic]
    if len(hit) != 1:
        return None
    idx = hit[0]'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''    objects = []
    for start, obj_end in starts:
        obj = rest[start:obj_end - 1]
        if obj != topic:
            objects.append(obj)
    return objects'''
new2='''    objects = []
    for start, obj_end in starts:
        obj = chain_piece_strip_quantity(rest[start:obj_end - 1])
        if obj != topic:
            objects.append(obj)
    return objects'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
old3='''        tari_hit = [i for i, tobj in enumerate(tari_objs) if tobj == topic]'''
new3='''        tari_hit = [i for i, tobj in enumerate(tari_objs) if chain_piece_strip_quantity(tobj or "") == topic]'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
old4='''def chain_piece_canonical_quantity(piece):'''
new4='''def chain_piece_strip_quantity(obj):
    # the clause scan's object capture includes a leading quantity (`3時間本` for the clause
    # `3時間本を読んで`) because digits and counter characters are valid noun characters —
    # comparing it raw against the cancellation topic misses the hit and the recomposition
    # falls back to deleting the whole chain (the data loss the machinery exists to prevent)
    return re.sub(r"^[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|枚|人)", "", obj)


def chain_piece_canonical_quantity(piece):'''
assert s.count(old4)==1
s=s.replace(old4,new4,1)
p.write_text(s)
print('patch1128b applied')
