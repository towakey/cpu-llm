from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# 1. object correction arm: drop ながら from the exclusion, add boundary
old='''                    if "ながら" in chain_rest or "ずに" in chain_rest:'''
new='''                    # ながら is a clause boundary for the main-clause object: the anchored
                    # capture can no longer eat the marker the way the unanchored charset
                    # match did (#1098), so nagara object correction is truthful substitution
                    if "ずに" in chain_rest:'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''                        clause_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り)([^をはがにへでとて、。]{1,15})を" + stem_esc + r"(?=[てでただ])", chain_rest))'''
new='''                        clause_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り|ながら)([^をはがにへでとて、。]{1,15})を" + stem_esc + r"(?=[てでただ])", chain_rest))'''
assert s.count(old)==1
s=s.replace(old,new,1)
# 2. adjunct arm guard
old='''and "ながら" not in chain_pre_rest and "ずに" not in chain_pre_rest:'''
new='''and "ずに" not in chain_pre_rest:'''
assert s.count(old)==1
s=s.replace(old,new,1)
# 3. adjunct regex boundaries
old='''                    cl_adj_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り)(" + re.escape(vo_topic) + r")を((?:" + adjslot_re + r")+)" + re.escape(cstem_adj) + r"(?=[てでただ])", chain_pre_rest))'''
new='''                    cl_adj_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り|ながら)(" + re.escape(vo_topic) + r")を((?:" + adjslot_re + r")+)" + re.escape(cstem_adj) + r"(?=[てでただ])", chain_pre_rest))'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''                    pre_adj_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り)((?:" + adjslot_re + r")+)(" + re.escape(vo_topic) + r")を" + re.escape(cstem_adj) + r"(?=[てでただ])", chain_pre_rest))'''
new='''                    pre_adj_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り|ながら)((?:" + adjslot_re + r")+)(" + re.escape(vo_topic) + r")を" + re.escape(cstem_adj) + r"(?=[てでただ])", chain_pre_rest))'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1115 applied')
