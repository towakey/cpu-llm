from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if input_count_parts and not input_count_parts[2] and target_count_parts and target_count_parts[2]:
            # count removal correction (`いや、走った` after `昨日3回走った`): the bare'''
new='''        if input_count_parts and not input_count_parts[2] and old_event:
            # chain count removal (`いや、映画を見た` when the target is a counted chain
            # `昨日映画を3回見て本を読んだ`): the plain removal arm compares against the
            # misparsed fused action (`見て本を読んだ`) and never matches, so the bare
            # restatement fell through to a timeless duplicate write beside the counted
            # chain. same justified broadening as the plain arm — the restatement retracts
            # the clause's occurrence count to a single bare occurrence
            input_kind_r, _input_count_r, _input_had_r, input_adjunct_r, input_action_r, _input_p_r = input_count_parts
            chain_rest_r = old_event[len(event_time_prefix(old_event)):]
            chain_stem_r = re.sub(r"(?:ました|た|だ)$", "", input_action_r)
            input_time_r = event_time_prefix(fc_event)
            chain_same_time_r = not input_time_r or input_time_r == event_time_prefix(old_event)
            if (input_kind_r == "object" and not input_adjunct_r and chain_same_time_r and chain_stem_r
                    and chain_rest_r.count("を") >= 2
                    and re.search(re.escape(fc_topic) + r"を[0-9０-９一二三四五六七八九十]+回" + re.escape(chain_stem_r), chain_rest_r)):
                return "count", fc_topic, old_event, 1, target_date
        if input_count_parts and not input_count_parts[2] and target_count_parts and target_count_parts[2]:
            # count removal correction (`いや、走った` after `昨日3回走った`): the bare'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1141b applied')
