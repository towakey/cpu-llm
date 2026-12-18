from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            return correction_action_matches(negative_action, positive_action)
    negative_intransitive = intransitive_event_action_parts(topic, negative_event)'''
new='''            return correction_action_matches(negative_action, positive_action)
        # chain-clause cancellation pairing (`いや、本を読まなかった` on `映画を見て本を読んだ`,
        # `いや、音楽を聞かなかった` on `走りながら音楽を聞いた`): non-initial chain clauses and
        # nagara main clauses never parse into one object/action pair, so the cancellation fell
        # to honest-None and the positive memory the user just retracted stayed alive — worse
        # than the under-reporting the initial-clause path accepts. anchor the object+を and
        # compare the clause action fragment through the same lenient matcher: the topic
        # bucket plus the object anchor constrain the match the way the single-event path is
        # constrained, and the retraction semantics stay consistent with the initial clause
        # (the whole surface is superseded by the negative write)
        positive_rest = positive_event[len(event_time_prefix(positive_event)):]
        if not event_is_negative(positive_event) and "を" in positive_rest:
            clause_fragment = re.search(re.escape(topic) + r"を(?:" + r"[^をはがにへでとて、。]{1,10}(?:に|で|と|へ)" + r")*([^を、。]{1,15})", positive_rest)
            if clause_fragment and correction_action_matches(negative_object[1], clause_fragment.group(1)):
                return True
    negative_intransitive = intransitive_event_action_parts(topic, negative_event)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1114 applied')
