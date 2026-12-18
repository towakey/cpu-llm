from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            if topic_ok and same_time and same_action and adjunct_ok:
                return "count", topic, old_event, input_count, target_date
        if input_count_parts and not input_count_parts[2] and target_count_parts and target_count_parts[2]:'''
new='''            if topic_ok and same_time and same_action and adjunct_ok:
                return "count", topic, old_event, input_count, target_date
        if input_count_parts and input_count_parts[2] and not target_count_parts and old_event:
            # chain count correction (`いや、映画を5回見た` when the target is a chain surface
            # `昨日映画を3回見て本を読んだ`): occurrence_count_event_parts cannot parse a chain,
            # so the correction fell through to an independent write and the count query echoed
            # both surfaces contradictorily (scan 30-A). the chain write already records
            # EVENT_COUNT_KEY metadata keyed by the whole surface and count queries re-render
            # it — routing is the only gap. an embedded count clause matching the input
            # object+action stem in the adjacent chain is the target.
            input_kind, input_count, _input_had_c, input_adjunct, input_action, _input_p = input_count_parts
            if input_kind == "object" and not input_adjunct:
                chain_cand_rest = old_event[len(event_time_prefix(old_event)):]
                chain_input_stem = re.sub(r"(?:ました|た|だ)$", "", input_action)
                input_time = event_time_prefix(fc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                if (same_time and chain_input_stem and chain_cand_rest.count("を") >= 2
                        and re.search(re.escape(fc_topic) + r"を[0-9０-９一二三四五六七八九十]+回" + re.escape(chain_input_stem), chain_cand_rest)):
                    return "count", fc_topic, old_event, input_count, target_date
        if input_count_parts and not input_count_parts[2] and target_count_parts and target_count_parts[2]:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1138b applied')
