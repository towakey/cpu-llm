from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                        clause_matches = list(re.finditer(r"([^をはがにへでとて、。]{1,15})を" + action_esc, chain_rest))'''
new='''                        # the object capture must start at a clause boundary (string start or
                        # right after a te/de/たり connective): without the anchor the greedy
                        # capture crosses the connective in tari chains (`見たり本` captured as
                        # the object) and the substitution deletes the first clause while
                        # doubling the を (`映画を雑誌を読んだりした`) — semantic corruption
                        clause_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り)([^をはがにへでとて、。]{1,15})を" + action_esc, chain_rest))'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1107 applied')
