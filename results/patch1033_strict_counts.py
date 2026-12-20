from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    total = 0
    section = 0
    digit = 0
    small_units = {"十": 10, "百": 100, "千": 1000}
    for char in count_text:
        if char in COUNT_WORDS and char != "十":
            digit = COUNT_WORDS[char]
        elif char in small_units:
            section += (digit or 1) * small_units[char]
            digit = 0
        elif char == "万":
            section += digit
            total += (section or 1) * 10000
            section = digit = 0
        else:
            return 0
    return total + section + digit
'''
new='''    total = 0
    section = 0
    digit = 0
    small_units = {"十": 10, "百": 100, "千": 1000}
    last_unit = 10000
    used_man = False
    for char in count_text:
        if char in COUNT_WORDS and char != "十":
            if digit:
                return 0
            digit = COUNT_WORDS[char]
        elif char in small_units:
            unit = small_units[char]
            if unit >= last_unit:
                return 0
            section += (digit or 1) * unit
            digit = 0
            last_unit = unit
        elif char == "万":
            if used_man:
                return 0
            used_man = True
            section += digit
            total += (section or 1) * 10000
            section = digit = 0
            last_unit = 10000
        else:
            return 0
    return total + section + digit
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    count_match = re.match(EVENT_NUMERIC_QUANTITY_CORE, action) or re.match(r"(?:[0-9]+|[一二三四五六七八九十])(?:万)?円", action)
    if not quantity and count_match:
        quantity = count_match.group(0)
        action = action[count_match.end():]
'''
new='''    count_match = re.match(EVENT_NUMERIC_QUANTITY_CORE, action) or re.match(r"(?:[0-9]+|[一二三四五六七八九十])(?:万)?円", action)
    if count_match and count_match.group(0).endswith("回") and not (count_quantity_value(count_match.group(0)) or 0) > 0:
        count_match = None
    if not quantity and count_match:
        quantity = count_match.group(0)
        action = action[count_match.end():]
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        count_match = re.match(EVENT_NUMERIC_QUANTITY_CORE, bare) or re.match(r"(?:[0-9]+|[一二三四五六七八九十])(?:万)?円", bare)
        if not quantity and count_match:
            quantity = count_match.group(0)
            bare = bare[count_match.end():]
'''
new='''        count_match = re.match(EVENT_NUMERIC_QUANTITY_CORE, bare) or re.match(r"(?:[0-9]+|[一二三四五六七八九十])(?:万)?円", bare)
        if count_match and count_match.group(0).endswith("回") and not (count_quantity_value(count_match.group(0)) or 0) > 0:
            count_match = None
        if not quantity and count_match:
            quantity = count_match.group(0)
            bare = bare[count_match.end():]
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('strict counts patched')
