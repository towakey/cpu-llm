from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
anchor='''    text = normalize_attributive_object_counter(text)'''
assert s.count(anchor)==1
conv='''    # te-manner movement particle strip (`歩いて学校に行った` → parse shape `歩いて学校行った`):
    # the に/へ-marked movement frame lacks a manner slot so て-ending manner terms fuse into
    # the topic key (`歩いて計測館` junk compound), while the casual ni-drop frame owns a full
    # manner list and canonicalizes correctly — re-inserting に in the surface, making this
    # strip a meaning-preserving round trip. tight movement-verb lookahead keeps genuine
    # destination chains untouched
    movement_te_actions = MOVEMENT_VERB_PAST + "|" + MOVEMENT_VERB_FUTURE[3:-1] + "|" + "|".join(sorted(MOVEMENT_NEGATIVE_TO_POSITIVE, key=len, reverse=True))
    text = re.sub(r"(歩いて|走って)([^をはがにへ？\\s、。]{1,15}?)(?:に|へ)(?=" + movement_te_actions + r")", r"\\1\\2", text)
'''
s=s.replace(anchor,conv+anchor,1)
p.write_text(s)
print('code1211 applied')
