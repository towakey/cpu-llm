from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# 1. multi-を guard: nagara surfaces are chain-shaped but single-を
old='''            if chain_pre_rest.count("を") >= 2:'''
new='''            if chain_pre_rest.count("を") >= 2 or "ながら" in chain_pre_rest:'''
assert s.count(old)==1
s=s.replace(old,new,1)
# 2. rekey: nagara main-clause object is always the surface primary regardless of position
old='''                        rekey = vo_topic if cm.start(1) == 0 else None'''
new='''                        rekey = vo_topic if cm.start(1) == 0 or "ながら" in chain_rest else None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1115b applied')
