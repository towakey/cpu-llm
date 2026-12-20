from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        dest = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", dest_match.group(1))
        if dest and dest not in topics:
            topics.append(dest)'''
new='''        # strip the transport te-form prefix — `連れて計測館`/`持って計測館` fuse into the capture
        # because the charset cannot tell verb boundary from noun
        dest = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", dest_match.group(1))
        dest = re.sub(r"^(?:連れて|つれて|持って|もって|乗って|押して|引いて)", "", dest)
        if dest and dest not in topics:
            topics.append(dest)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1080b applied')
