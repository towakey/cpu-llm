"""#1431: degree-word reclassification in quantity correction arms.

`昨日ゆっくり泳いだ` + `いや、2時間泳いだ` was ack-without-effect + junk write: degree
words (ゆっくり etc) land in split_event_quantity_prefix's QUANTITY slot, so the target
looked quantity-occupied — but the replacement branch requires a real-quantity regex
fullmatch, which degree words fail: dead zone. numeral-less "quantities" are manner —
reclassify them into the adjunct slot so the addition logic composes them exactly like
manner-position adverbs (game1410 philosophy: manner is not what a quantity correction
addresses — preserve it).
"""
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
helper = '''                input_quantity, input_adjunct, input_bare = split_event_quantity_prefix(qc_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_quantity_prefix(old_parts[0])'''
new = '''                input_quantity, input_adjunct, input_bare = split_event_quantity_prefix(qc_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_quantity_prefix(old_parts[0])
                # numeral-less degree words in the quantity slot are manner, not quantity
                # (#1431): reclassify or the replacement regex fullmatch dead-ends them
                if old_quantity and not re.search(r"[0-9０-９一二三四五六七八九十]", old_quantity):
                    old_adjunct = old_quantity + old_adjunct
                    old_quantity = ""'''
count = 0
idx = 0
while True:
    pos = text.find(helper, idx)
    if pos == -1:
        break
    text = text[:pos] + new + text[pos+len(helper):]
    count += 1
    idx = pos + len(new)
# suru arm
helper2 = '''                input_quantity, input_adjunct, input_bare = split_event_quantity_prefix(qc_suru_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_quantity_prefix(old_suru_parts[0])'''
new2 = helper2 + '''
                if old_quantity and not re.search(r"[0-9０-９一二三四五六七八九十]", old_quantity):
                    old_adjunct = old_quantity + old_adjunct
                    old_quantity = ""'''
if helper2 in text:
    text = text.replace(helper2, new2, 1)
    count += 1
# movement arm
helper3 = '''                input_quantity, input_adjunct, input_bare = split_event_quantity_prefix(qc_movement_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_quantity_prefix(old_movement_parts[0])'''
new3 = helper3 + '''
                if old_quantity and not re.search(r"[0-9０-９一二三四五六七八九十]", old_quantity):
                    old_adjunct = old_quantity + old_adjunct
                    old_quantity = ""'''
if helper3 in text:
    text = text.replace(helper3, new3, 1)
    count += 1
p.write_text(text)
print(f"patch applied to {count} sites")
