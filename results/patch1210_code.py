from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
anchor='''    # duration+count double quantity (`2時間3回泳いだ`): no frame can host both quantities —'''
assert s.count(anchor)==1
guard='''    # relative-clause subject inversion (`母が作ったパンを食べた`/`友達に借りた本を読んだ`):
    # the explicit-subject reorder treats the relative-clause が/に as a MAIN-clause subject
    # (`作ったパンを母が食べた` = "mother ate") — complete meaning inversion, the worst
    # write-ack lying class. structurally the が-segment embeds a past verb before noun+を;
    # main-clause subjects (`母がパンを食べた`) have no past verb inside the segment. 私が
    # already drops safely — only third-person inversions corrupt
    if re.search(r"(?<![私僕俺])が[^をはが、。]{1,10}(?:かった|しかった|た|だ)[^をはが、。]{1,10}を", content.strip()) or re.search(r"[にで][^をはがにで、。]{1,10}(?:かった|しかった|た|だ)[^をはが、。]{1,10}を", content.strip()):
        return None
'''
s=s.replace(anchor,guard+anchor,1)
p.write_text(s)
print('code1210 applied')
