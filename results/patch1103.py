from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        clause_pos = event.find(clause_query.group("object") + "を" + clause_stem) if clause_stem else -1
        clause_tail = event[clause_pos + len(clause_query.group("object") + "を" + clause_stem):] if clause_pos >= 0 else ""
        clause_compound = bool(re.match(r"(?:に|る|よう|て(?:こ|き|く|行|い)|で(?:こ|き|行|い))", clause_tail))
        if clause_stem and clause_pos >= 0 and not clause_compound:'''
new='''        # adjunct-tolerant clause match: canonical reordering moves companions/places inside
        # the clause (`映画を母と見て本を読んだ`), so the contiguous substring never appears
        # and every adjunct-bearing chain denied plain queries for memories that exist.
        # adjuncts are particle-terminated noun chunks or quantities — objects never match
        # that shape, so skipping them inside the clause is unambiguous
        clause_adjunct_slot = r"(?:[^をはがにへでとて、。]{1,10}(?:に|で|と|へ)|[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|センチ|m|cm|個|本|枚|人))"
        clause_match = re.search(re.escape(clause_query.group("object")) + "を(?:" + clause_adjunct_slot + r")*" + re.escape(clause_stem), event) if clause_stem else None
        clause_pos = clause_match.start() if clause_match else -1
        clause_tail = event[clause_match.end():] if clause_match else ""
        clause_compound = bool(re.match(r"(?:に|る|よう|て(?:こ|き|く|行|い)|で(?:こ|き|行|い))", clause_tail))
        if clause_stem and clause_pos >= 0 and not clause_compound:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1103 applied')
