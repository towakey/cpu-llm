from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if re.search(r"(?:てから|次第|ので|ながら|のに|けど|けれど)", first_object_prefix):
        return None'''
new='''    # nagara chains are supported since #1082 — the subordinate-clause rejection still covers
    # nagara surfaces the chain parser itself rejects (quantity-led stems, future time)
    if re.search(r"(?:てから|次第|ので|のに|けど|けれど)", first_object_prefix):
        return None
    if "ながら" in first_object_prefix and not EVENT_NAGARA_CHAIN_RE.fullmatch(normalized):
        return None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1082b applied')
