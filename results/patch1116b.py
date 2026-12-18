from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            raw_fragment = re.search(re.escape(topic) + r"を([^を、。]{1,15})", positive_rest)
            if raw_fragment and correction_action_matches(negative_object[1], raw_fragment.group(1)):
                return True'''
new='''            raw_fragment = re.search(re.escape(topic) + r"を([^を、。]{1,15})", positive_rest)
            if raw_fragment:
                # correction_action_matches can't chew chain fragments: split_event_action_quantity
                # treats the leading te-form action as an adjunct (`読んで手紙` → bare `手紙`). the
                # matcher's core is a first-char verb-identity comparison anyway — run it on the
                # raw fragment directly, same leniency envelope as the single-event path
                _nq, _na, neg_bare = split_event_action_quantity(negative_object[1])
                if neg_bare and raw_fragment.group(1) and raw_fragment.group(1)[0] == neg_bare[0]:
                    return True'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1116b applied')
