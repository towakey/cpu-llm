from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        dest = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", dest_match.group(1))
        dest = re.sub(r"^(?:連れて|つれて|持って|もって|乗って|押して|引いて)", "", dest)
        if dest and dest not in topics:
            topics.append(dest)'''
new='''        dest = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", dest_match.group(1))
        dest = re.sub(r"^(?:連れて|つれて|持って|もって|乗って|押して|引いて)", "", dest)
        # strip the movement's own quantity adjunct (`3回計測館に行った` — the count belongs to
        # the going, not the place name) and reject captures spanning a chain boundary
        # (`映画を見て計測館に行った` — 見て is the first clause's verb, not part of the noun)
        dest = re.sub(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間半|時間|分間|分半|分|メートル|キロメートル|キロ|センチ|cm|mm|m)", "", dest)
        if "て" in dest or "で" in dest or not dest:
            dest = ""
        if dest and dest not in topics:
            topics.append(dest)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1080c applied')
