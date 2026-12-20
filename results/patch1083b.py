from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if "ずに" in content:
        zuni_chain = parse_zuni_chain_write(content)
        if zuni_chain:
            return zuni_chain
        if EVENT_ZUNI_CHAIN_RE.fullmatch(content):
            return None'''
new='''    # ずに is strictly a subordinate negative marker — any surface carrying it that the chain
    # parser rejects (future time, quantity-led object, non-intransitive main clause) would
    # only corrupt in the general frames (`明日映画を見ずに寝る` parsed as a plan with the
    # subordinate fused into the topic). route all of them to honest-None instead
    if "ずに" in content:
        zuni_chain = parse_zuni_chain_write(content)
        if zuni_chain:
            return zuni_chain
        return None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1083b applied')
