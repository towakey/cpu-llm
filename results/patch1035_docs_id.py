from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''- #1035: multi-kanji/fullwidth length quantity——`二十メートル泳いだ`/`２０メートル泳いだ` を digit split/fake object ではなく length quantity memory へ開通。数値表記 cross-match、positive/negative correction、object/movement lifecycle も closure。non-length quantity、objectless suru length、ni-drop movement length corruption は残る
'''
new='''- #1035: multi-kanji/fullwidth length quantity——`二十メートル泳いだ`/`２０メートル泳いだ` を digit split/fake object ではなく length quantity memory へ開通。数値表記 cross-match、positive/negative correction、object/movement lifecycle も closure。non-length quantity、objectless suru length、ni-drop movement length corruption は残る ai-chat #1035/id947
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
p=Path('docs/research-log.md')
s=p.read_text()
old='''memory scaling 49/49、CPU write avg 7ms/query avg 12ms
- 境界: non-length multi-kanji/fullwidth quantity'''
new='''memory scaling 49/49、CPU write avg 7ms/query avg 12ms、ai-chat #1035/id947
- 境界: non-length multi-kanji/fullwidth quantity'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('docs id patched')
