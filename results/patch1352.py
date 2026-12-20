from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()
old = '''    favorite_query = FAVORITE_QUERY_RE.fullmatch(content)
    if favorite_query and content != "好きな" + favorite_query.group(1) + "は？":
        return "好きな" + favorite_query.group(1) + "は？"'''
assert src.count(old) == 1
new = '''    favorite_query = FAVORITE_QUERY_RE.fullmatch(content)
    if favorite_query and content != "好きな" + favorite_query.group(1) + "は？":
        return "好きな" + favorite_query.group(1) + "は？"
    # day-recall imperative (`昨日のこと教えて`): the fact-query path owns `Xのこと教えて`
    # and answers teach-me denial for the time word while the day's events exist — a
    # false denial. the day-recall enumeration path owns `X何した？` — rewrite into it
    day_teach = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")(?:のこと(?:を)?|何したか)(?:詳しく)?教えて(?:ください|ほしい|くれる)?[?？]?", content)
    if day_teach:
        return day_teach.group("time") + "何した？"'''
src = src.replace(old, new, 1)
p.write_text(src)
print('done')
