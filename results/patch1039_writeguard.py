from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if re.search(r"(?:気がする|きがする)(?:んだけど|んだ|の)?。?$", content.strip()):
        return None
'''
new='''    if re.search(r"(?:気がする|きがする)(?:んだけど|んだ|の)?。?$", content.strip()):
        return None
    # malformed kanji numerals must reject before object/quantity splitting hides the invalid sequence
    if any(not wellformed_count_text(match.group(1)) for match in EVENT_QUANTITY_NUMERAL_RE.finditer(content)):
        return None
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('raw malformed quantity write guard added')
