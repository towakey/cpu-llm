from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    for negative_ending in ("ませんでした", "なかった", "ていない", "でいない", "てない", "でない"):
        if action.endswith(negative_ending):
            negative_auxiliary = negative_ending
            action = action[:-len(negative_auxiliary)]
            break
'''
new='''    for negative_ending in ("こなかった", "きませんでした", "ませんでした", "なかった", "ていない", "でいない", "てない", "でない"):
        if action.endswith(negative_ending):
            stem = action[:-len(negative_ending)]
            # `読んでこなかった`/`読んできませんでした`: the compound negative auxiliary
            # must strip together with こ/き, or the te-form itself is misread as a place
            # adjunct. plain godan negatives (`書きませんでした`) do not end in te/で after
            # the strip, so they stay on the ordinary path
            if negative_ending in ("こなかった", "きませんでした") and not stem.endswith(("て", "で")):
                continue
            negative_auxiliary = negative_ending
            action = stem
            break
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
