from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    starts = []
    for m in re.finditer(r"[^をはがにへでとて、。]{1,15}を", rest):
        pos = m.start()
        if pos == 0 or rest[pos - 1] in "てで":
            starts.append((pos, m.end()))
    if len(starts) < 2:
        return None
    spans = []
    for i, (start, obj_end) in enumerate(starts):
        # the span reaches up to the next clause's object start, so the te/de connective
        # (one char before it) stays inside the piece — dropping it fuses the neighbours
        # (`映画を見`+`手紙を書いた`) and strips the very connective the final-clause
        # conversion needs
        end = starts[i + 1][0] if i + 1 < len(starts) else len(rest)
        obj = rest[start:obj_end - 1]
        spans.append((start, end, obj))'''
new='''    # starts carry (clause_start, object_start, object_end): a clause opening with an
    # adjunct (`母と本を読んだ`) scans its object after the adjunct-final particle, so the
    # bare object position is neither detected as a clause start (preceded by と/に/へ, not
    # て/で) nor the true piece boundary — the piece would drop the adjunct with the
    # cancelled clause or strand it in the wrong piece. walking back over the adjunct noun
    # is safe only when what precedes it is a connective or the string start: anything else
    # means the particle belongs to a more complex structure the machinery cannot recompose
    starts = []
    for m in re.finditer(r"[^をはがにへでとて、。]{1,15}を", rest):
        pos = m.start()
        if pos == 0 or rest[pos - 1] in "てで":
            starts.append((pos, pos, m.end()))
        elif rest[pos - 1] in "とにへ" and pos >= 2:
            walk = pos - 2
            while walk > 0 and rest[walk - 1] not in "をはがにへでとて、。り":
                walk -= 1
            if walk == 0 or rest[walk - 1] in "てでり":
                starts.append((walk, pos, m.end()))
    if len(starts) < 2:
        return None
    spans = []
    for i, (start, obj_start, obj_end) in enumerate(starts):
        # the span reaches up to the next clause's object start, so the te/de connective
        # (one char before it) stays inside the piece — dropping it fuses the neighbours
        # (`映画を見`+`手紙を書いた`) and strips the very connective the final-clause
        # conversion needs
        end = starts[i + 1][0] if i + 1 < len(starts) else len(rest)
        obj = rest[obj_start:obj_end - 1]
        spans.append((start, end, obj))'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1129 applied')
