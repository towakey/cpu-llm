from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                        clause_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り)([^をはがにへでとて、。]{1,15})を" + action_esc, chain_rest))'''
new='''                        # te/past stem sharing: the correction input is past-form (`読んだ`) but
                        # non-final chain clauses are te-form (`読んで`) — the full-action match
                        # only ever reached the final clause, so corrections targeting first/
                        # middle clauses fell to independent writes with the retracted clause
                        # alive (correction-ack without effect). te-form and past share the
                        # euphonic stem exactly (`読ん+で`/`読ん+だ`), so matching the stem with
                        # an inflection-boundary lookahead covers every clause position. the
                        # object substitution itself is position-independent, and uniqueness
                        # still guards homophone stems across clauses
                        clause_stem = re.sub(r"(?:ました|た|だ)$", "", vo_parts[1])
                        stem_esc = re.escape(clause_stem) if clause_stem else action_esc
                        clause_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り)([^をはがにへでとて、。]{1,15})を" + stem_esc + r"(?=[てでただ])", chain_rest))'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1112 applied')
