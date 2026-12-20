from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            if input_kind == "object":
                topic_ok = fc_topic == topic
            elif target_kind in ("intransitive", "suru") and input_kind == target_kind:
                topic_ok = fc_topic == topic
            else:
                topic_ok = True'''
new='''            if input_kind == "object":
                topic_ok = fc_topic == topic
            elif input_kind == "movement":
                # a movement input names its destination explicitly — without this check
                # `いや、5回観察小屋に行った` retuned the count of the 計測館 memory
                topic_ok = fc_topic == topic
            elif target_kind in ("intransitive", "suru") and input_kind == target_kind:
                topic_ok = fc_topic == topic
            else:
                topic_ok = True'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1069b applied')
