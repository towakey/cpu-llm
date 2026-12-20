from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    # count (`3回`) is included too: `測時台に3回行った` is unambiguous occurrence count and
    # the canonical pre-position path re-renders it post-position verbatim either way.
    # must run after the time word is stripped — otherwise the greedy topic eats `昨日`
    movement_negative_actions = "|".join(sorted(MOVEMENT_NEGATIVE_TO_POSITIVE, key=len, reverse=True))
    return re.sub(
        r"(?P<topic>[^をはがにへでと、。]{1,15})(?P<particle>に|へ)(?P<quantity>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分|回|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m))(?=(?:" + MOVEMENT_VERB_PAST + r"|" + MOVEMENT_VERB_FUTURE + r"|" + movement_negative_actions + r"))",
        r"\\g<quantity>\\g<topic>\\g<particle>",
        text,
    )'''
new='''    # count (`3回`) is included too: `測時台に3回行った` is unambiguous occurrence count and
    # the canonical pre-position path re-renders it post-position verbatim either way.
    # must run after the time word is stripped — otherwise the greedy topic eats `昨日`
    movement_negative_actions = "|".join(sorted(MOVEMENT_NEGATIVE_TO_POSITIVE, key=len, reverse=True))
    quantity_core = r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分|回|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)"
    verb_lookahead = r"(?=(?:" + MOVEMENT_VERB_PAST + r"|" + MOVEMENT_VERB_FUTURE + r"|" + movement_negative_actions + r"))"
    text = re.sub(
        r"(?P<topic>[^をはがにへでと、。]{1,15})(?P<particle>に|へ)(?P<quantity>" + quantity_core + r")" + verb_lookahead,
        r"\\g<quantity>\\g<topic>\\g<particle>",
        text,
    )
    # ni-drop topic-quantity fusion (`測時台2時間行った`): without the particle the write
    # fuses topic+quantity into a fake destination noun (`測時台2時間に行った` under key
    # `測時台2時間`) that no canonical query or recall can reach — write-ack lying.
    # hoisting the quantity and restoring the particle converges onto the canonical path
    return re.sub(
        r"(?P<topic>[^をはがにへでと、。]{1,15})(?P<quantity>" + quantity_core + r")" + verb_lookahead,
        r"\\g<quantity>\\g<topic>に",
        text,
    )'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1071 applied')
