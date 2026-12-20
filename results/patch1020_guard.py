from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        tsuke_resplit = _resplit_tsuke_compound(raw_topic, positive_action)
        if tsuke_resplit is None:
            continue
        resplit_topic, resplit_positive = tsuke_resplit
'''
new='''        # bare compound-verb steal, negative edition (`読んできませんでした`): surrogate reparsing
        # can steal the first stem char as an object (`読`+`みました`) even though the whole input
        # is objectless te-ki compound morphology. exact concatenation is the established guard —
        # a real object input never makes topic+positive exactly one registered verb surface
        if raw_topic + positive_action in EVENT_DROP_WO_ACTIONS:
            return None
        tsuke_resplit = _resplit_tsuke_compound(raw_topic, positive_action)
        if tsuke_resplit is None:
            continue
        resplit_topic, resplit_positive = tsuke_resplit
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
