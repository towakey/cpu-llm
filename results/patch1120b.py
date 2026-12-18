from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                    if zz_target and zz_input and zz_target.group(2) == zz_input.group(2) and zz_target.group(1) != zz_input.group(1):
                        if zz_adj_rest[zz_target.end():] == vo_event[zz_input.end():]:'''
new='''                    if zz_target and zz_input and zz_target.group(2) == zz_input.group(2) and zz_target.group(1) == zz_input.group(1) and zz_adj_rest[zz_target.end():] == vo_event[zz_input.end():]:
                        # exact zuni restatement — nothing is being corrected; the fallthrough
                        # would store a timeless duplicate beside the dated original
                        return "noop", None, None, None, None
                    if zz_target and zz_input and zz_target.group(2) == zz_input.group(2) and zz_target.group(1) != zz_input.group(1):
                        if zz_adj_rest[zz_target.end():] == vo_event[zz_input.end():]:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1120b applied')
