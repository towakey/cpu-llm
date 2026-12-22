src = open('memory_server.py').read()

# part 1: negative verb-form hh conversions in the write pre-pass
anchor = '''        content = content.replace(obj_hh + verb_hh + "よてい", obj_kanji + "を" + verb_kanji + "予定")
        content = content.replace(obj_hh + "を" + verb_hh + "よてい", obj_kanji + "を" + verb_kanji + "予定")'''
assert src.count(anchor) == 1
addition = anchor + '''
    # #1718: negative verb-form hh — same keyed discipline. opens hh negative verification
    # (`なべたべなかった？` echoes negative memory)
    for obj_hh, obj_kanji, neg_hh, neg_kanji in (
        ("えいが", "映画", "みなかった", "見なかった"), ("えいが", "映画", "みない", "見ない"),
        ("なべ", "鍋", "たべなかった", "食べなかった"), ("なべ", "鍋", "たべない", "食べない"),
        ("ごはん", "ご飯", "たべなかった", "食べなかった"), ("ごはん", "ご飯", "たべない", "食べない"),
        ("すし", "寿司", "たべなかった", "食べなかった"), ("すし", "寿司", "たべない", "食べない"),
        ("みず", "水", "のまなかった", "飲まなかった"), ("おちゃ", "お茶", "のまなかった", "飲まなかった"),
        ("ほん", "本", "よまなかった", "読まなかった"), ("まんが", "漫画", "よまなかった", "読まなかった"),
    ):
        content = content.replace(obj_hh + neg_hh, obj_kanji + "を" + neg_kanji)
        content = content.replace(obj_hh + "を" + neg_hh, obj_kanji + "を" + neg_kanji)'''
src = src.replace(anchor, addition, 1)

# part 2: memory-text extraction path canonicalize — this parallel path runs
# cancellation/correction detection on the raw message, bypassing the main loop's
# canonicalize (#1717). without this, hh cancellation never executes even though the
# canonicalized string is byte-identical to the kanji input that works
old = '''    for message in reversed(messages):
        if message.get("role", "user") == "user":
            content = message_content(message)
            content = unwrap_remember_command(content)
            event_cancellation = parse_event_cancellation(content)'''
assert src.count(old) == 1
new = '''    for message in reversed(messages):
        if message.get("role", "user") == "user":
            content = message_content(message)
            # uniform canonicalization here too (#1718): this parallel extraction path runs
            # cancellation/correction detection on the raw message, bypassing the main loop's
            # canonicalize (#1717). idempotent so kanji input is unaffected
            content = canonicalize_hh_event_input(content)
            content = unwrap_remember_command(content)
            event_cancellation = parse_event_cancellation(content)'''
src = src.replace(old, new, 1)
open('memory_server.py','w').write(src)
print('patch1718 applied (negative conversions + memory-text canonicalize)')
