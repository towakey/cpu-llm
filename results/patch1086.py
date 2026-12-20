from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        # chained-object extraction is not a full adjunct parser. keep simple compound objects,
        # but skip residual place/coordination fragments rather than indexing `駅で切符` or
        # `友達や家族と本` as if they were object nouns
        if re.search(r"や.*と", topic) or re.search(r"[でにへ]", topic):
            continue'''
new='''        # second-clause adjunct prefixes (`母に手紙`/`計測館で本`): the particle-marked prefix is
        # the clause's recipient/place adjunct, not part of the object noun. skipping the whole
        # candidate loses the true object (`手紙`/`本`) behind a write ack — write-ack lying.
        # strip the prefix so the object is extracted, and keep a で-place as its own truthful
        # key: location extraction is chain-skipped, so without this the second-clause place is
        # never indexed either
        while True:
            prefix = re.match(r"^([^をはがにへでと、。]{1,10})(に|で|へ)", topic)
            if not prefix or len(prefix.group(1)) + 1 >= len(topic):
                break
            head, particle = prefix.group(1), prefix.group(2)
            topic = topic[len(head) + 1:]
            if particle == "で" and head and head not in topics and topic:
                topics.append(head)
        # chained-object extraction is not a full adjunct parser. keep simple compound objects,
        # but skip residual place/coordination fragments rather than indexing `駅で切符` or
        # `友達や家族と本` as if they were object nouns
        if re.search(r"や.*と", topic) or re.search(r"[でにへ]", topic):
            continue'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1086 applied')
