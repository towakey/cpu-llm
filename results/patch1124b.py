from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        end = starts[i + 1][0] - 1 if i + 1 < len(starts) else len(rest)'''
new='''        # the span reaches up to the next clause's object start, so the te/de connective
        # (one char before it) stays inside the piece — dropping it fuses the neighbours
        # (`映画を見`+`手紙を書いた`) and strips the very connective the final-clause
        # conversion needs
        end = starts[i + 1][0] if i + 1 < len(starts) else len(rest)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1124b applied')
