from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] != vo_parts[0]:
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    if adj_parts[0] and vo_parts[0] and not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, vo_parts[0]):'''
new='''                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] != vo_parts[0]:
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    # a correction input carrying its own time prefix (`いや、おととい父に…`)
                    # restates the date too; the rewrite keeps the adjacent event's time, so
                    # applying it would silently drop the time correction — skip conservatively
                    if adj_parts[0] and vo_parts[0] and not event_time_prefix(vo_event) and not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, vo_parts[0]):'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1092 applied')
