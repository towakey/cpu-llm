from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] != vo_parts[0]:
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"'''
new='''                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] == vo_parts[0] and not event_time_prefix(vo_event):
                    # exact restatement correction (`いや、母に手紙を送った` after the same event):
                    # nothing is being corrected — the independent-write fallthrough stores a
                    # timeless duplicate of the same claim beside the dated original
                    return "noop", None, None, None, None
                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] != vo_parts[0]:
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1095 applied')
