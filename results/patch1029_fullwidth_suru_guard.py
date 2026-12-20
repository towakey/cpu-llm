from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if suru and not is_future_time_word(suru.group("time") or ""):
            topic = suru.group("topic")
'''
new='''        if suru and not is_future_time_word(suru.group("time") or ""):
            topic = suru.group("topic")
            # fullwidth count-first forms (`２回確認した`) are outside the quantity lexicon;
            # without support the count fuses into the activity topic behind a false ack
            if re.match(r"^[０-９]+回", topic):
                suru = None
                topic = ""
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('suru fullwidth guard patched')
