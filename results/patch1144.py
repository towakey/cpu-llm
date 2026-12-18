from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    raw_rest = re.sub(r"^そう(?:なん|ん)?じゃなくて[、]?", "", raw_rest)
    # subject/clock contrastive correction'''
new='''    raw_rest = re.sub(r"^そう(?:なん|ん)?じゃなくて[、]?", "", raw_rest)
    # freq correction (`いや、毎朝走った` after `毎日走った`): the frequency word sits in the
    # time-like leading slot of a habitual surface, so a correction carrying a different
    # freq with an identical body is a freq substitution — without this the input fell
    # through to an independent write and the retracted freq claim survived beside it
    # (correction-ack without effect). adjacency-gated like the other bare corrections
    freq_correction = re.fullmatch(r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<body>[^、。]{2,30}?)(?:の)?。?", raw_rest)
    if freq_correction and DISCOURSE_WRITE_ADJACENT_EVENT:
        freq_adjacent = DISCOURSE_WRITE_ADJACENT_EVENT
        freq_prefix = re.match(r"^(?P<freq>毎日|毎朝|毎晩|毎週|毎月)", freq_adjacent)
        if freq_prefix and freq_prefix.group("freq") != freq_correction.group("freq"):
            freq_target_body = freq_adjacent[len(freq_prefix.group("freq")):]
            if freq_target_body == freq_correction.group("body"):
                freq_topic = topic_for_event(freq_adjacent)
                if freq_topic:
                    return "event_rewrite", freq_topic, freq_adjacent, freq_correction.group("freq") + freq_target_body, None
    # subject/clock contrastive correction'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1144 applied')
