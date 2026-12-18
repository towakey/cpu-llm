from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# fix gate: fragments parse as objectless writes, so `not verb_object_write` never holds;
# the real discriminator is the absence of を in the correction input
old='''        if not verb_object_write:
            # objectless adjunct correction (`いや、家で見た` after `昨日計測館で映画を見た`):'''
new='''        if "を" not in raw_rest:
            # objectless adjunct correction (`いや、家で見た` after `昨日計測館で映画を見た`):'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1093b applied')
