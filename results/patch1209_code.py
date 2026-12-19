from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
anchor='''    # counterfactual/past-plan forms (`泳ぐべきだった`/`泳ぐ予定だった`/`映画を見るべきだった`):'''
assert s.count(anchor)==1
guard='''    # duration+count double quantity (`2時間3回泳いだ`): no frame can host both quantities —
    # intransitive corrupts into a fake count topic key with nonsense を-insertion
    # (`3回を2時間泳いだ`), suru fuses count+stem into junk keys (`3回勉強`), and the object
    # surface reorder loses count-correction machinery. count-first order already rejects
    # honestly — uniform honest-None beats inconsistent marginal coverage
    if re.search(r"(?:[0-9０-９]+|[一二三四五六七八九十]{1,3})(?:時間半|時間|分間|分)(?:[0-9０-９]+|[一二三四五六七八九十]{1,3})(?:回|度)", content.strip()):
        return None
'''
s=s.replace(anchor,guard+anchor,1)
p.write_text(s)
print('code1209 applied')
