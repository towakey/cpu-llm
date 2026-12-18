from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    count_correction = EVENT_COUNT_CORRECTION_RE.fullmatch(rest)
    if count_correction:
        if not wellformed_count_text(count_correction.group("count")):
            return None
        old_event = correction_candidates(
            count_correction.group("topic"), count_correction.group("time") or "", correction_input_action(count_correction), event_adjunct_from_match(count_correction), group_semantic=True
        )
        if not old_event:
            return None
        target_date = time_target_date(count_correction.group("time") or "") if count_correction.group("time") else None
        return "count", count_correction.group("topic"), old_event, parse_count_text(count_correction.group("count")), target_date'''
new='''    count_correction = EVENT_COUNT_CORRECTION_RE.fullmatch(rest)
    if count_correction:
        if not wellformed_count_text(count_correction.group("count")):
            return None
        old_event = correction_candidates(
            count_correction.group("topic"), count_correction.group("time") or "", correction_input_action(count_correction), event_adjunct_from_match(count_correction), group_semantic=True
        )
        if not old_event and not event_adjunct_from_match(count_correction):
            # chain count correction scan (`いや、5回映画を見た` when the count lives inside a
            # chain clause `昨日映画を3回見て本を読んだ`): plain correction_candidates never
            # matches a chain surface, so the input fell through to an independent write and
            # the count query echoed both surfaces contradictorily (scan 30-A). the chain
            # write already records EVENT_COUNT_KEY metadata keyed by the whole surface and
            # count queries re-render it — routing is the only gap. exactly one chain surface
            # carrying the object's count clause with a matching action stem is unambiguous.
            chain_count_topic = count_correction.group("topic")
            chain_count_input = correction_input_action(count_correction) or ""
            chain_count_stem = re.sub(r"(?:ました|た|だ)$", "", chain_count_input)
            chain_count_time = count_correction.group("time") or ""
            chain_count_hits = []
            seen_chain_count = set()
            if chain_count_stem:
                for chain_count_bucket_topic, chain_count_bucket in experience_index.items():
                    if chain_count_bucket_topic.startswith("__") or not isinstance(chain_count_bucket, list):
                        continue
                    for chain_count_candidate in chain_count_bucket:
                        if chain_count_candidate in seen_chain_count or event_is_negative(chain_count_candidate) or event_is_future(chain_count_candidate):
                            continue
                        seen_chain_count.add(chain_count_candidate)
                        chain_count_cand_rest = chain_count_candidate[len(event_time_prefix(chain_count_candidate)):]
                        if chain_count_cand_rest.count("を") < 2:
                            continue
                        if chain_count_time and event_time_prefix(chain_count_candidate) != canonical_time_word(chain_count_time):
                            continue
                        if re.search(re.escape(chain_count_topic) + r"を[0-9０-９一二三四五六七八九十]+回" + re.escape(chain_count_stem), chain_count_cand_rest):
                            chain_count_hits.append(chain_count_candidate)
            if len(chain_count_hits) == 1:
                old_event = chain_count_hits[0]
        if not old_event:
            return None
        target_date = time_target_date(count_correction.group("time") or "") if count_correction.group("time") else None
        return "count", count_correction.group("topic"), old_event, parse_count_text(count_correction.group("count")), target_date'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1138 applied')
