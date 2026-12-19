from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
anchor='''    # duration+count double quantity (`2時間3回泳いだ`): no frame can host both quantities —'''
assert s.count(anchor)==1
guard='''    # activity+ついで fusion (`買い物ついでに寄った`/`散歩ついでにパンを買った`): the errand
    # noun fuses into junk compound keys (`買い物ついで`) or worse — the object frame drops
    # ついでに and fuses the activity into the verb surface (`パンを散歩買った` nonsense).
    # no frame represents purpose/errand adjuncts — honest-None. bare ついでに (no leading
    # noun) drops cleanly already; time words lead the input so the probe strips them first
    tsuide_probe = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")[、は]?", "", content.strip())
    if re.match(r"[ぁ-ん一-龯ァ-ヶ]{2,10}(?:の)?ついでに", tsuide_probe):
        return None
'''
s=s.replace(anchor,guard+anchor,1)
p.write_text(s)
print('code1212 applied')
