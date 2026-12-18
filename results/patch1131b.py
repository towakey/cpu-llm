from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    movement_chain = re.match(r"^([^をはがにへでとて、。]{1,15})に((?:行|来|帰|入|出|向か|向)っ?(?:いて|いで|って|って|きて|んで)?)(て|で)([^を].*)$", rest)
    if movement_chain and "を" in movement_chain.group(4) and rest.count("を") == 1:
        object_tail = movement_chain.group(4)
        tail_object = re.match(r"([^をはがにへでとて、。]{1,15})を", object_tail)
        if tail_object and chain_piece_strip_quantity(tail_object.group(1)) == topic:
            movement_head = movement_chain.group(1) + "に" + movement_chain.group(2)
            if movement_head.endswith("て"):
                movement_head = movement_head[:-1] + "た"
            elif movement_head.endswith("で"):
                movement_head = movement_head[:-1] + "だ"
            if re.search(r"(?:た|だ)$", movement_head):
                return prefix + movement_head
        return None'''
new='''    movement_chain = re.match(r"^([^を]{1,20}に[^を]{1,8}?[てで])([^を]{1,15}を.+)$", rest)
    if movement_chain and rest.count("を") == 1:
        tail_object = re.match(r"([^をはがにへでとて、。]{1,15})を", movement_chain.group(2))
        if tail_object and chain_piece_strip_quantity(tail_object.group(1)) == topic:
            movement_head = movement_chain.group(1)
            if movement_head.endswith("て"):
                movement_head = movement_head[:-1] + "た"
            elif movement_head.endswith("で"):
                movement_head = movement_head[:-1] + "だ"
            if re.search(r"(?:た|だ)$", movement_head):
                return prefix + movement_head
        return None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1131b applied')
