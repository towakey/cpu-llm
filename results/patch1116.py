from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            clause_fragment = re.search(re.escape(topic) + r"を(?:" + r"[^をはがにへでとて、。]{1,10}(?:に|で|と|へ)" + r")*([^を、。]{1,15})", positive_rest)
            if clause_fragment and correction_action_matches(negative_object[1], clause_fragment.group(1)):
                return True'''
new='''            clause_fragment = re.search(re.escape(topic) + r"を(?:" + r"[^をはがにへでとて、。]{1,10}(?:に|で|と|へ)" + r")*([^を、。]{1,15})", positive_rest)
            if clause_fragment and correction_action_matches(negative_object[1], clause_fragment.group(1)):
                return True
            # the greedy adjunct skip eats te-form clause actions (`読んで` matches the
            # noun+で slot shape), so a middle-clause cancellation mismatched the fragment
            # tail (`手紙`) instead of the action. test the raw fragment too: genuine adjuncts
            # match through the skip variant above, te-form actions through this one, and the
            # first-char leniency already bounds the over-match risk to the pre-existing design
            raw_fragment = re.search(re.escape(topic) + r"を([^を、。]{1,15})", positive_rest)
            if raw_fragment and correction_action_matches(negative_object[1], raw_fragment.group(1)):
                return True'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1116 applied')
