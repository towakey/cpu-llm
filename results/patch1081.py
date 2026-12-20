from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    # goal/source movement adjuncts (`計測館まで歩いた`/`計測館から歩いた`): the surface asserts'''
new='''    # transfer recipients (`手紙を母に送った`/`土産を友達にあげた`): the surface asserts the
    # recipient's involvement, so the recipient is a truthful retrieval key — `母の経験は？`
    # denying the memory is write-ack lying. the lookahead restricts to transfer verb stems
    # (送/あげ/渡/伝え/届け/貸/売/教え/見せ), so movement destinations (`計測館に行った`) and
    # meeting targets (`母に会った`) never fire here
    for recipient in re.findall(r"([^をはがにへでと、。]{1,15})に(?=送|あげ|渡|伝え|届け|貸|売っ|教え|見せ)", event):
        recipient = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", recipient)
        if recipient and recipient not in topics:
            topics.append(recipient)
    # goal/source movement adjuncts (`計測館まで歩いた`/`計測館から歩いた`): the surface asserts'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1081 applied')
