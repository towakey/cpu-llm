from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            clause_fragment = re.search(re.escape(topic) + r"を(?:" + r"[^をはがにへでとて、。]{1,10}(?:に|で|と|へ)" + r")*([^を、。]{1,15})", positive_rest)
            if clause_fragment and correction_action_matches(negative_object[1], clause_fragment.group(1)):
                return True'''
new='''            clause_fragment = re.search(re.escape(topic) + r"を(?:" + r"[^をはがにへでとて、。]{1,10}(?:に|で|と|へ)" + r")*([^を、。]{1,15})", positive_rest)
            if clause_fragment and correction_action_matches(negative_object[1], clause_fragment.group(1)):
                return True
            if clause_fragment:
                # adjunct-carrying chain surfaces (`映画を見て母と本を読んだ`): the fragment
                # charset cannot exclude と/に/へ (valid noun characters), so the capture
                # spills across the clause boundary (`見て母と本`) and the lenient matcher —
                # which expects something close to one verb form — rejects it. the matcher's
                # core is a first-char verb-identity comparison anyway (#1116b), so fall back
                # to it directly on the raw fragment, same leniency envelope
                _cfq, _cfa, cf_neg_bare = split_event_action_quantity(negative_object[1])
                if cf_neg_bare and clause_fragment.group(1) and clause_fragment.group(1)[0] == cf_neg_bare[0]:
                    return True'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1129b applied')
