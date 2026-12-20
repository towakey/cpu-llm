from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    return re.sub(
        r"(?P<topic>[^をはがにへでと、。]{1,15})(?P<quantity>" + quantity_core + r")" + verb_lookahead,
        r"\\g<quantity>\\g<topic>に",
        text,
    )'''
new='''    # the topic must not end in a numeral: greedy matching otherwise splits the quantity's
    # own leading digits into the topic (`測時台25メートル` -> topic `測時台2` + `5メートル`)
    return re.sub(
        r"(?P<topic>[^をはがにへでと、。]{1,15})(?<![0-9０-９一二三四五六七八九十百千万])(?P<quantity>" + quantity_core + r")" + verb_lookahead,
        r"\\g<quantity>\\g<topic>に",
        text,
    )'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1071b applied')
