from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    # te-form fragments are never topic material: unregistered chain-lead verbs fragment'''
assert s.count(old)==1
s=s.replace(old,'''    # object-first topicalization (`映画昨日見た`) fuses the time word into the topic
    # (`映画昨日` + nonsense `映画昨日を見た` behind an ack — write-ack lying). no japanese
    # noun embeds a core date word; honest rejection beats the corrupted memory
    if any(w in topic for w in ("昨日", "今日", "明日", "おととい", "あさって")):
        return None
    # te-form fragments are never topic material: unregistered chain-lead verbs fragment''',1)
p.write_text(s)
print('code1203 applied')
