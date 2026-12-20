from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    content = re.sub(
        r"(?P<dur>(?:[0-9０-９一二三四五六七八九十]+(?:年|ヶ月|か月|週間|日|時間)|久し)ぶりに)(?P<obj>[^をはがにへ、。]{1,15}を)",
        r"\\g<obj>\\g<dur>",
        content,
    )
'''
assert s.count(old)==1
new='''    content = re.sub(
        r"(?P<dur>(?:[0-9０-９一二三四五六七八九十]+(?:年|ヶ月|か月|週間|日|時間)|久し)ぶりに)(?P<obj>[^をはがにへ、。]{1,15}を)",
        r"\\g<obj>\\g<dur>",
        content,
    )
    # after-particle movement quantity (`測時台に2時間行った`): without reordering the write
    # corrupts — positive/negative forms index under the verb stem `行き` where no canonical
    # query or recall can reach them (write-ack lying; `測時台の経験は？` actively denies).
    # duration/length quantities float freely in japanese, so hoisting the quantity before
    # the topic is meaning-preserving and converges onto the proven pre-particle path.
    # the topic charset excludes companion/particle characters, so the match can never eat
    # adjuncts — `母と測時台に2時間行った` correctly yields `母と2時間測時台に行った`.
    # count (`3回`) is excluded: occurrence count has separate metadata semantics
    movement_negative_actions = "|".join(sorted(MOVEMENT_NEGATIVE_TO_POSITIVE, key=len, reverse=True))
    content = re.sub(
        r"(?P<topic>[^をはがにへでと、。]{1,15})(?P<particle>に|へ)(?P<quantity>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m))(?=(?:" + MOVEMENT_VERB_PAST + r"|" + MOVEMENT_VERB_FUTURE + r"|" + movement_negative_actions + r"))",
        r"\\g<quantity>\\g<topic>\\g<particle>",
        content,
    )
'''
s=s.replace(old,new,1)
p.write_text(s)
print('patch1067 applied')
