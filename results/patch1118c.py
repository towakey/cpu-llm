from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    negative_clause = re.search(re.escape(topic) + r"を([^を、。]{1,15})(なかった|ませんでした)$", negative_rest)
    if not negative_clause:
        return None
    head = negative_rest[:negative_clause.start()]
    if not re.search(r"(?:[てで]|ながら)$", head):
        return None'''
new='''    negative_clause = re.search(re.escape(topic) + r"を([^を、。]{1,15})(なかった|ませんでした)$", negative_rest)
    if not negative_clause:
        return None
    head = negative_rest[:negative_clause.start()]
    # chain discrimination by structure, not by the head's trailing character: a place
    # adjunct ends in で too (`家で音楽を聞かなかった` is ONE clause), so a connective
    # test false-positives single-clause adjunct negatives into recomposition. true
    # te-chains carry a second を (the earlier clause's object); nagara surfaces carry
    # the literal marker. everything else is a plain negative for replace_negative
    if "ながら" not in head and negative_rest.count("を") < 2:
        return None
    if not re.search(r"(?:[てで]|ながら)$", head):
        return None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1118c applied')
