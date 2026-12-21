src = open('memory_server.py').read()

old1 = '''    inverted = WHEN_QUERY_INVERTED_RE.fullmatch(content.strip())
    if inverted:
        body = inverted.group("body")
        parsed_body = parse_event_write(body)
        if parsed_body:
            body = parsed_body[1]
        return parse_experience_casual_query(body + "？")'''
assert src.count(old1) == 1, "site1"
new1 = '''    inverted = WHEN_QUERY_INVERTED_RE.fullmatch(content.strip())
    if inverted:
        body = inverted.group("body")
        parsed_body = parse_event_write(body)
        if parsed_body:
            body = parsed_body[1]
        rewritten = parse_experience_casual_query(body + "？")
        if rewritten:
            return rewritten
        # non-past inverted when-queries (`映画を見るのはいつ？`) ask about PLANS: the write
        # parser rejects bare dictionary forms (pin #181) and the recursion strands, so the
        # query fell into fact-machinery can't-answer despite the plan memory existing.
        # the bare-topic retrieval answers truthfully with the plan's dated surface
        wo_split = re.fullmatch(r"(?P<topic>[^をはがにへ？\\s、。]{1,15})を(?P<verb>[^をはがにへ？\\s、。]{1,12})", body)
        if wo_split and not wo_split.group("verb").endswith(("た", "ました", "だ")) and not wo_split.group("topic").endswith("日"):
            return wo_split.group("topic")
        return rewritten'''
src = src.replace(old1, new1)

old2 = '''    inverted = WHEN_QUERY_INVERTED_RE.fullmatch(content.strip())
    if inverted:
        body = inverted.group("body")
        parsed_body = parse_event_write(body)
        return (parsed_body[1] if parsed_body else body) + "？"'''
assert src.count(old2) == 1, "site2"
new2 = '''    inverted = WHEN_QUERY_INVERTED_RE.fullmatch(content.strip())
    if inverted:
        body = inverted.group("body")
        parsed_body = parse_event_write(body)
        if parsed_body:
            return parsed_body[1] + "？"
        # same plan-truthful treatment as the casual-query site above
        wo_split = re.fullmatch(r"(?P<topic>[^をはがにへ？\\s、。]{1,15})を(?P<verb>[^をはがにへ？\\s、。]{1,12})", body)
        if wo_split and not wo_split.group("verb").endswith(("た", "ました", "だ")) and not wo_split.group("topic").endswith("日"):
            return wo_split.group("topic") + "？"
        return body + "？"'''
src = src.replace(old2, new2)
open('memory_server.py','w').write(src)
print('applied1557')
