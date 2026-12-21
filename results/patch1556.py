src = open('memory_server.py').read()

old1 = '''    infix_inverted = re.fullmatch(r"(?P<topic>[^をはがにへ？\\s、。]{1,15}?)(?:は|って)?いつ(?:頃|ごろ)?(?P<verb>[^？\\s]{1,12}?)(?:の)?[?？]?", content.strip())
    if infix_inverted and not (infix_inverted.group("verb").rstrip("っけ").endswith(("た", "ました", "だ")) and not infix_inverted.group("topic").endswith("日")):
        # episodic when-queries are past-oriented: non-past verbs (`猫はいつ来る？`) and date-ish
        # fact topics (`入籍日いつだっけ`) belong to other paths — shadowing them is a lying inversion
        infix_inverted = None
    if infix_inverted:
        body = infix_inverted.group("topic") + re.sub(r"っけ$", "", infix_inverted.group("verb"))
        parsed_body = parse_event_write(body)
        if parsed_body:
            body = parsed_body[1]
            return parse_experience_casual_query(body + "？")'''
assert src.count(old1) == 1, "site1"
new1 = '''    infix_inverted = re.fullmatch(r"(?P<topic>[^をはがにへ？\\s、。]{1,15}?)(?:は|って)?いつ(?:頃|ごろ)?(?P<verb>[^？\\s]{1,12}?)(?:の)?[?？]?", content.strip())
    if infix_inverted and not (infix_inverted.group("verb").rstrip("っけ").endswith(("た", "ました", "だ")) and not infix_inverted.group("topic").endswith("日")):
        # episodic when-queries are past-oriented: date-ish fact topics (`入籍日いつだっけ`)
        # belong to other paths — shadowing them is a lying inversion. non-past verbs
        # (`映画いつ見る？`) ask about PLANS: falling through stranded them in a false denial
        # even when the plan memory exists — the bare-topic retrieval answers truthfully
        # with the plan's dated surface. time-word topics stay with the other paths
        if infix_inverted.group("topic").endswith("日") or re.fullmatch(EVENT_TIME_PATTERN, infix_inverted.group("topic")):
            infix_inverted = None
        else:
            return infix_inverted.group("topic")
    if infix_inverted:
        body = infix_inverted.group("topic") + re.sub(r"っけ$", "", infix_inverted.group("verb"))
        parsed_body = parse_event_write(body)
        if parsed_body:
            body = parsed_body[1]
            return parse_experience_casual_query(body + "？")'''
src = src.replace(old1, new1)

old2 = '''    infix_inverted = re.fullmatch(r"(?P<topic>[^をはがにへ？\\s、。]{1,15}?)(?:は|って)?いつ(?:頃|ごろ)?(?P<verb>[^？\\s]{1,12}?)(?:の)?[?？]?", content.strip())
    if infix_inverted and not (infix_inverted.group("verb").rstrip("っけ").endswith(("た", "ました", "だ")) and not infix_inverted.group("topic").endswith("日")):
        # episodic when-queries are past-oriented: non-past verbs (`猫はいつ来る？`) and date-ish
        # fact topics (`入籍日いつだっけ`) belong to other paths — shadowing them is a lying inversion
        infix_inverted = None
    if infix_inverted:
        body = infix_inverted.group("topic") + re.sub(r"っけ$", "", infix_inverted.group("verb"))
        parsed_body = parse_event_write(body)
        if parsed_body:
            return parsed_body[1] + "？"'''
assert src.count(old2) == 1, "site2"
new2 = '''    infix_inverted = re.fullmatch(r"(?P<topic>[^をはがにへ？\\s、。]{1,15}?)(?:は|って)?いつ(?:頃|ごろ)?(?P<verb>[^？\\s]{1,12}?)(?:の)?[?？]?", content.strip())
    if infix_inverted and not (infix_inverted.group("verb").rstrip("っけ").endswith(("た", "ました", "だ")) and not infix_inverted.group("topic").endswith("日")):
        # same plan-truthful treatment as the casual-query site above
        if infix_inverted.group("topic").endswith("日") or re.fullmatch(EVENT_TIME_PATTERN, infix_inverted.group("topic")):
            infix_inverted = None
        else:
            return infix_inverted.group("topic") + "？"
    if infix_inverted:
        body = infix_inverted.group("topic") + re.sub(r"っけ$", "", infix_inverted.group("verb"))
        parsed_body = parse_event_write(body)
        if parsed_body:
            return parsed_body[1] + "？"'''
src = src.replace(old2, new2)
open('memory_server.py','w').write(src)
print('applied1556')
