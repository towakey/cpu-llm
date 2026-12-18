from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                        qty_matches = list(re.finditer(qty_clause_re, chain_rest))
                        qty_matches = [qm for qm in qty_matches if (qm.group(1) or qm.group(3) or "") != vo_qty_in]
                        if len(qty_matches) == 1 and (qty_matches[0].group(1) or qty_matches[0].group(3)):'''
new='''                        qty_matches = list(re.finditer(qty_clause_re, chain_rest))
                        qty_same = [qm for qm in qty_matches if (qm.group(1) or qm.group(3) or "") == vo_qty_in]
                        qty_matches = [qm for qm in qty_matches if (qm.group(1) or qm.group(3) or "") != vo_qty_in]
                        if len(qty_same) == 1 and not qty_matches:
                            # same-quantity restatement — nothing is being corrected; the
                            # fallthrough would store a timeless duplicate of the clause
                            return "noop", None, None, None, None
                        if len(qty_matches) == 1 and (qty_matches[0].group(1) or qty_matches[0].group(3)):'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1132b applied')
