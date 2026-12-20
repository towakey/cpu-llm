from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if clause_stem and (clause_query.group("object") + "を" + clause_stem) in event:'''
new='''        # the stem must participate in an ASSERTIVE ending, not a compound auxiliary:
        # `見に行った` (purpose — going to see never asserts seeing, #1007 guard), `見る`
        # (intention), and `買ってこなかった` (te-ki roundtrip — an exact compound claim by
        # #1019 design that must not broaden into the plain action) all carry the same
        # object+stem substring while asserting something weaker/different. reject when the
        # stem continues into に/る/よう or a te-form roundtrip/movement auxiliary
        clause_pos = event.find(clause_query.group("object") + "を" + clause_stem) if clause_stem else -1
        clause_tail = event[clause_pos + len(clause_query.group("object") + "を" + clause_stem):] if clause_pos >= 0 else ""
        clause_compound = bool(re.match(r"(?:に|る|よう|て(?:こ|き|く|行|い)|で(?:こ|き|行|い))", clause_tail))
        if clause_stem and clause_pos >= 0 and not clause_compound:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1088c applied')
