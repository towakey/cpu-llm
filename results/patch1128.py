from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def chain_cancel_remaining_surface(topic, event):'''
new='''def chain_piece_canonical_quantity(piece):
    # a quantity-leading clause piece (`3時間本を読ん…`) recombines into a non-canonical
    # surface: canonical quantity position is post-object (`本を3時間読ん…`), and everything
    # downstream — write-parse canonicalization, rekey, extraction — assumes it. without the
    # reorder the recomposed remainder keys under the fake topic `3時間本` (write-ack lying
    # produced by the recomposition itself)
    qm = re.match(r"^([0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|枚|人))([^を]{1,15}を)", piece)
    if qm:
        return qm.group(2) + qm.group(1) + piece[qm.end():]
    return piece


def chain_cancel_remaining_surface(topic, event):'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''    pieces = []
    for i, (start, end, obj) in enumerate(spans):
        if i != idx:
            pieces.append(rest[start:end])'''
new2='''    pieces = []
    for i, (start, end, obj) in enumerate(spans):
        if i != idx:
            pieces.append(chain_piece_canonical_quantity(rest[start:end]))'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
old3='''        tari_pieces = [clause for i, clause in enumerate(tari_clauses) if i != tari_hit[0] and tari_objs[i]]'''
new3='''        tari_pieces = [chain_piece_canonical_quantity(clause) for i, clause in enumerate(tari_clauses) if i != tari_hit[0] and tari_objs[i]]'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
# rekey parse condition: accept canonicalized parse surfaces too
old4='''                                parsed_remainder = parse_event_write(remaining_surface)
                                if parsed_remainder and parsed_remainder[1] == remaining_surface:
                                    cancel_rekey = parsed_remainder[0]'''
new4='''                                parsed_remainder = parse_event_write(remaining_surface)
                                if parsed_remainder:
                                    cancel_rekey = parsed_remainder[0]'''
assert s.count(old4)==1
s=s.replace(old4,new4,1)
p.write_text(s)
print('patch1128 applied')
