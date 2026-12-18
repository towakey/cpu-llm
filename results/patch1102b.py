from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        # second-clause adjunct prefixes (`母に手紙`/`計測館で本`): the particle-marked prefix is'''
new='''        # place-で fusion (`計測館で見て本を読んだ`): the extraction regex matches at the place
        # particle too, so the candidate starts with the first clause's te-form verb (`見て本`)
        # and the true object is never indexed. objects never contain て — strip the leading
        # te-form fragment so the object behind it is recovered
        while True:
            te_prefix = re.match(r"^[^をはがにへでと、。]{1,10}て(?=[^をはがにへでと、。])", topic)
            if not te_prefix:
                break
            topic = topic[te_prefix.end():]
        # second-clause adjunct prefixes (`母に手紙`/`計測館で本`): the particle-marked prefix is'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1102b applied')
