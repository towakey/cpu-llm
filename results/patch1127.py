from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if "ずに" in rest or "ないで" in rest or "たり" in rest or "だり" in rest:
        return None'''
new='''    if "たり" in rest or "だり" in rest:
        # tari chain cancellation (`映画を見たり本を読んだりした` + `いや、本を読まなかった`):
        # same data-loss class as te-chains — the whole surface is deleted and the other
        # listings' assertions vanish. drop the cancelled clause; one remaining clause
        # becomes the plain past (`たり`→`た` — mechanically exact), two or more keep the
        # tari listing with its した tail
        tari_tail = re.search(r"(?:した|しました)$", rest)
        if not tari_tail:
            return None
        tari_body = rest[:tari_tail.start()]
        tari_starts = []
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
        tari_pieces = [tari_body[st:en] for i, (st, en, _o) in enumerate(tari_spans) if i != tari_hit[0]]
        if not tari_pieces:
            return None
        if len(tari_pieces) == 1:
            single = tari_pieces[0]
            if single.endswith("たり"):
                single = single[:-2] + "た"
            elif single.endswith("だり"):
                single = single[:-2] + "だ"
            else:
                return None
            return prefix + single
        return prefix + "".join(tari_pieces) + "した"
    if "ずに" in rest or "ないで" in rest:
        return None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1127 applied')
