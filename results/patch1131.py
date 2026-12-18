from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# insert movement-first chain handling before the generic object scan in chain_cancel_remaining_surface
old='''    starts = []
    for m in re.finditer(r"[^をはがにへでとて、。]{1,15}を", rest):
        pos = m.start()
        if pos == 0 or rest[pos - 1] in "てで":
            starts.append((pos, pos, m.end()))'''
new='''    # movement-first chain cancellation (`計測館に行って映画を見た` + `いや、映画を見なかった`):
    # the movement clause carries no を, so the object scan below never counts it as a clause —
    # len(starts) < 2 and the whole surface is deleted, losing the movement assertion (same
    # data-loss class). the truthful remainder is the movement clause alone with its te-form
    # closed to past — the same mechanical conversion as the object-chain final clause
    movement_chain = re.match(r"^([^をはがにへでとて、。]{1,15})に((?:行|来|帰|入|出|向か|向)っ?(?:いて|いで|って|って|きて|んで)?)(て|で)([^を].*)$", rest)
    if movement_chain and "を" in movement_chain.group(4) and rest.count("を") == 1:
        object_tail = movement_chain.group(4)
        tail_object = re.match(r"([^をはがにへでとて、。]{1,15})を", object_tail)
        if tail_object and chain_piece_strip_quantity(tail_object.group(1)) == topic:
            movement_head = movement_chain.group(1) + "に" + movement_chain.group(2)
            if movement_head.endswith("て"):
                movement_head = movement_head[:-1] + "た"
            elif movement_head.endswith("で"):
                movement_head = movement_head[:-1] + "だ"
            if re.search(r"(?:た|だ)$", movement_head):
                return prefix + movement_head
        return None
    starts = []
    for m in re.finditer(r"[^をはがにへでとて、。]{1,15}を", rest):
        pos = m.start()
        if pos == 0 or rest[pos - 1] in "てで":
            starts.append((pos, pos, m.end()))'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1131 applied')
