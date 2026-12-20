from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# early nagara routing right after the tari block, before any reorder frames
old='''    # 見/観 orthographic variant unification: the variants are semantically identical for'''
new='''    # nagara simultaneous-activity chains are self-contained: parse them here or reject into
    # honest-None. leaving a chain-parse-rejected nagara surface (quantity-led stems/objects)
    # to the later frames corrupts — the quantity reorder moves the count onto the main verb
    # (meaning change) or the surface fuses into a fake topic, both behind a false ack
    nagara_prefix = content.split("を", 1)[0] if "を" in content else content
    if "ながら" in nagara_prefix:
        return parse_nagara_chain_write(content)
    # 見/観 orthographic variant unification: the variants are semantically identical for'''
assert s.count(old)==1
s=s.replace(old,new,1)
# remove now-dead wiring
old2='''    nagara_chain = parse_nagara_chain_write(normalized)
    if nagara_chain:
        return nagara_chain
'''
assert s.count(old2)==1
s=s.replace(old2,'',1)
# remove now-dead guard
old3='''    # parse-success, not regex match: quantity-led stems/objects fail the chain parse and must
    # fall back to honest-None here — otherwise they leak into the general object frame and
    # index the fused `ながら`-containing surface as a fake topic behind a false ack
    if "ながら" in first_object_prefix and not parse_nagara_chain_write(normalized):
        return None
'''
assert s.count(old3)==1
s=s.replace(old3,'',1)
# restore original guard comment shape (the てから guard lost its nagara sibling context)
old4='''    # nagara chains are supported since #1082 — the subordinate-clause rejection still covers
    # nagara surfaces the chain parser itself rejects (quantity-led stems, future time)
    if re.search(r"(?:てから|次第|ので|のに|けど|けれど)", first_object_prefix):
        return None'''
new4='''    if re.search(r"(?:てから|次第|ので|のに|けど|けれど)", first_object_prefix):
        return None'''
assert s.count(old4)==1
s=s.replace(old4,new4,1)
p.write_text(s)
print('patch1082d applied')
