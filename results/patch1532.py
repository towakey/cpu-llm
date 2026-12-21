src = open('memory_server.py').read()
# pass unstripped normalized so the movement frame can read the plan marker itself
old_call = "        return parse_movement_future_write(future_text)"
assert src.count(old_call) == 1, src.count(old_call)
src = src.replace(old_call, "        return parse_movement_future_write(normalized)", 1)
# movement frame: same timeless explicit-plan exemption as the object frame
old_gate = """    normalized = future_plan_write_text(normalized)
    match = EVENT_MOVEMENT_FUTURE_RE.fullmatch(normalized) or EVENT_MOVEMENT_LATE_COMPANION_FUTURE_RE.fullmatch(normalized) or EVENT_MOVEMENT_SOURCE_FUTURE_RE.fullmatch(normalized)
    if not match or not is_future_write_time(match.group("time") or ""):
        return None"""
assert src.count(old_gate) == 1
new_gate = """    movement_had_plan_marker = bool(re.search(r"(?:予定|つもり|ことにしました|ことにした)(?:だ|です)?。?$", normalized))
    normalized = future_plan_write_text(normalized)
    match = EVENT_MOVEMENT_FUTURE_RE.fullmatch(normalized) or EVENT_MOVEMENT_LATE_COMPANION_FUTURE_RE.fullmatch(normalized) or EVENT_MOVEMENT_SOURCE_FUTURE_RE.fullmatch(normalized)
    # timeless explicit-plan forms (`旅行に行く予定`): same design as the object frame —
    # the explicit 予定 marker IS the plan declaration, so the habitual/future ambiguity
    # that owns bare dictionary forms (#181) does not apply
    timeless_explicit_plan = bool(match) and not (match.group("time") or "") and movement_had_plan_marker
    if not match or (not is_future_write_time(match.group("time") or "") and not timeless_explicit_plan):
        return None"""
src = src.replace(old_gate, new_gate)
open('memory_server.py','w').write(src)
print('applied')
