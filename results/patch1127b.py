from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        tari_starts = []
        for tm in re.finditer(r"[^をはがにへでとて、。]{1,15}を", tari_body):
            tpos = tm.start()
            if tpos == 0 or tari_body[tpos - 1] == "り":
                tari_starts.append((tpos, tm.end()))
        if len(tari_starts) < 2:
            return None
        tari_spans = []
        for i, (tstart, tobj_end) in enumerate(tari_starts):
            tend = tari_starts[i + 1][0] if i + 1 < len(tari_starts) else len(tari_body)
            tobj = tari_body[tstart:tobj_end - 1]
            tari_spans.append((tstart, tend, tobj))
        tari_hit = [i for i, (_st, _en, tobj) in enumerate(tari_spans) if tobj == topic]
        if len(tari_hit) != 1:
            return None
        tari_pieces = [tari_body[st:en] for i, (st, en, _o) in enumerate(tari_spans) if i != tari_hit[0]]'''
new='''        # tari clauses split mechanically at the connective: the object charset cannot
        # exclude た/だ/り (they are valid noun characters), so a charset scan greedily
        # fuses `見たり本` into one object. the connectives are unambiguous instead
        tari_bounds = [tm.end() for tm in re.finditer(r"[ただ]り", tari_body)]
        if len(tari_bounds) < 2 or (tari_bounds and tari_bounds[-1] != len(tari_body)):
            return None
        tari_clauses = []
        prev_end = 0
        for tb in tari_bounds:
            tari_clauses.append(tari_body[prev_end:tb])
            prev_end = tb
        tari_objs = []
        for clause in tari_clauses:
            om = re.match(r"([^をはがにへでとて、。]{1,15})を", clause)
            tari_objs.append(om.group(1) if om else None)
        tari_hit = [i for i, tobj in enumerate(tari_objs) if tobj == topic]
        if len(tari_hit) != 1:
            return None
        tari_pieces = [clause for i, clause in enumerate(tari_clauses) if i != tari_hit[0] and tari_objs[i]]'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1127b applied')
