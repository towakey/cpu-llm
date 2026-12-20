from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            head, particle = prefix.group(1), prefix.group(2)
            topic = topic[len(head) + 1:]
            if particle == "で" and head and head not in topics and topic:
                topics.append(head)'''
new='''            head, particle = prefix.group(1), prefix.group(2)
            topic = topic[len(head) + 1:]
            # both particles mark truthful involvement: で is the clause's place (chain-skipped
            # from location extraction, so only indexed here) and に the recipient/benefactive
            # (`母に手紙を送った` — the verb-anchored recipient extraction only catches the
            # canonical object-first order, chains put the recipient first)
            if particle in ("で", "に") and head and head not in topics and topic:
                topics.append(head)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1086b applied')
