from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    content = content.replace("ごはん", "ご飯")
    # っけ recall ending must go first'''
new='''    content = content.replace("ごはん", "ご飯")
    # event-topic は before a destination (`2次会はカラオケに行った？`): mirror the write-side
    # occasion conversion. without it the query parses the occasion noun as a fake object —
    # pre-compound-index that miss fell through to the movement fallback, but once the
    # occasion noun is itself an index key the object-frame mismatch shadows the memory
    content = re.sub(r"^(" + EVENT_TIME_PATTERN + r"の?)?(2次会|二次会|3次会|三次会|飲み会|忘年会|新年会|同窓会|打ち上げ|歓迎会|送別会)は(?=[^をはがにへ？\\s、。]{1,15}に)", lambda match: (match.group(1) or "") + match.group(2) + "で", content, count=1)
    # っけ recall ending must go first'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1076e applied')
