from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if occurrence and re.fullmatch(r"(?:[0-9]+|[一二三四五六七八九十]{1,2})(?:時間半|時間|分間|分半|分|日間|日|週間|か月|ヶ月|年|キロメートル|キロ|メートル|回)", occurrence_topic):
'''
new='''    if occurrence and re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分|日間|日|週間|か月|ヶ月|年|キロメートル|キロ|メートル|回)", occurrence_topic):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        if re.match(EVENT_TIME_PATTERN, topic) or "と" in topic or "や" in topic or "で" in topic or invalid_ni_initial_topic(topic) or re.match(r"^(?:[0-9]+|[一二三四五六七八九十])(?:回|時間|分間|分|日|週間)", topic):
'''
new='''        if re.match(EVENT_TIME_PATTERN, topic) or "と" in topic or "や" in topic or "で" in topic or invalid_ni_initial_topic(topic) or re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間|分間|分|日|週間)", topic):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('guard parity patched')
