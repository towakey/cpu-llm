from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# helper before the correction application dispatch — insert near delete_experience_event helpers.
# simplest anchor: before positive_correction_negative_candidate
old='''def positive_correction_negative_candidate(topic, positive_event, use_dates=True):'''
new='''def chain_cancel_remaining_surface(topic, event):
    # cancelling one clause of a te-chain (`昨日映画を見て本を読んだ` + `いや、本を読まなかった`):
    # deleting the whole chain surface loses the OTHER clauses' assertions with it — data loss
    # behind a correction ack. the truthful memory effect is the chain minus the cancelled
    # clause: the remaining clauses keep their verbatim text, and when the cancelled clause was
    # final the new last clause closes with the past form — te-form and past share the euphonic
    # stem exactly (#1099), so て→た/で→だ is mechanical
    prefix = event_time_prefix(event)
    rest = event[len(prefix):] if prefix else event
    if "ながら" in rest or "ずに" in rest or "ないで" in rest or "たり" in rest or "だり" in rest:
        return None
    starts = []
    for m in re.finditer(r"[^をはがにへでとて、。]{1,15}を", rest):
        pos = m.start()
        if pos == 0 or rest[pos - 1] in "てで":
            starts.append((pos, m.end()))
    if len(starts) < 2:
        return None
    spans = []
    for i, (start, obj_end) in enumerate(starts):
        end = starts[i + 1][0] - 1 if i + 1 < len(starts) else len(rest)
        obj = rest[start:obj_end - 1]
        spans.append((start, end, obj))
    hit = [i for i, (_st, _en, obj) in enumerate(spans) if obj == topic]
    if len(hit) != 1:
        return None
    idx = hit[0]
    pieces = []
    for i, (start, end, obj) in enumerate(spans):
        if i != idx:
            pieces.append(rest[start:end])
    if not pieces:
        return None
    remaining = "".join(pieces)
    # the dropped final clause leaves the new last clause in te-form — close it with past.
    # only convert when the cancelled clause was final; a leading/middle drop needs none
    if idx == len(spans) - 1 and remaining and remaining[-1] in "てで":
        remaining = remaining[:-1] + ("た" if remaining[-1] == "て" else "だ")
    if not re.search(r"(?:た|だ|ました)$", remaining):
        return None
    return prefix + remaining


def positive_correction_negative_candidate(topic, positive_event, use_dates=True):'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''                elif kind == "delete_negative":
                    _, topic, event, negative_event, target_date = event_correction
                    delete_experience_event(topic, event, target_date)
                    write_experience_event(topic, negative_event)'''
new2='''                elif kind == "delete_negative":
                    _, topic, event, negative_event, target_date = event_correction
                    # chain cancellation recomposition: dropping the whole chain surface loses
                    # the non-cancelled clauses with it — rewrite to the remainder when the
                    # cancelled clause isolates cleanly, delete only when it does not
                    remaining_surface = chain_cancel_remaining_surface(topic, event)
                    if remaining_surface:
                        replace_experience_event_surface(topic, event, remaining_surface)
                    else:
                        delete_experience_event(topic, event, target_date)
                    write_experience_event(topic, negative_event)'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1124 applied')
