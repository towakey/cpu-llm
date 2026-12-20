from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
helpers='''def wellformed_count_text(count_text):
    return bool(count_text) and (count_text.isdigit() or parse_count_text(count_text) > 0)


def malformed_quantity_numeral(quantity):
    number = re.match(EVENT_COUNT_NUMBER_CORE, quantity or "")
    return bool(number and not wellformed_count_text(number.group(0)))


'''
assert s.count(helpers)==1
s=s.replace(helpers,'',1)
marker='''    return total + section + digit


'''
assert s.count(marker)==1
s=s.replace(marker,marker+helpers,1)
old='''    if match.group("name").endswith("の") and re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)回(?:だけ|のみ)?", value):
        return None
'''
new='''    # count clefts (`泳いだのは5回だけ`) are occurrence claims/corrections, never noun aspects
    if match.group("name").endswith("の") and re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)回(?:だけ|のみ)?", value):
        return None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('cleanup applied')
