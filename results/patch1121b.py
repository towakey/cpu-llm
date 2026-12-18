from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if "ずに" in content:
        zuni_chain = parse_zuni_chain_write(content)
        if zuni_chain:
            return zuni_chain
        return None'''
new='''    # the ないで variant gates on the chain SHAPE (object+を+stem+ないで) rather than the
    # literal: bare `ないで` also appears in non-chain positions (progressive negatives,
    # request fragments) that must keep their existing routing, while the chain shape is
    # unambiguous subordinate syntax — and if the parser rejects it (future time,
    # quantity-led object), honest-None is the corruption-preventing design either way
    if "ずに" in content or re.search(r"を[^を、。]{1,10}ないで", content):
        zuni_chain = parse_zuni_chain_write(content)
        if zuni_chain:
            return zuni_chain
        if "ずに" in content or re.search(r"を[^を、。]{1,10}ないで[^を、。]{1,15}(?:た|だ|ました)", content):
            return None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1121b applied')
