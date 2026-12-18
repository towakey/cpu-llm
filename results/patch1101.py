from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        while True:
            companion = re.match(r"^(?:" + EVENT_COMPANION_CORE + r")と", topic)
            if not companion:
                break
            topic = topic[companion.end():]'''
new='''        while True:
            companion = re.match(r"^(?:" + EVENT_COMPANION_CORE + r")と", topic)
            if not companion:
                break
            # the second-clause companion is a truthful involvement key like the recipient/
            # place heads below — `映画を見て母と本を読んだ` denying `母の経験は？` is write-ack
            # lying; stripping without indexing silently drops the companion
            if companion.group(0)[:-1] not in topics:
                topics.append(companion.group(0)[:-1])
            topic = topic[companion.end():]'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1101 applied')
