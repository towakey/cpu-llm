from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# 1. move recipient extraction BEFORE the chain-skip, with te/de rejection guard;
#    first re-locate: remove the existing recipient block
old_rcp='''    # transfer recipients (`手紙を母に送った`/`土産を友達にあげた`): the surface asserts the
    # recipient's involvement, so the recipient is a truthful retrieval key — `母の経験は？`
    # denying the memory is write-ack lying. the lookahead restricts to transfer verb stems
    # (送/あげ/渡/伝え/届け/貸/売/教え/見せ), so movement destinations (`計測館に行った`) and
    # meeting targets (`母に会った`) never fire here
    for recipient in re.findall(r"([^をはがにへでと、。]{1,15})に(?=送|あげ|渡|伝え|届け|貸|売っ|教え|見せ)", event):
        recipient = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", recipient)
        if recipient and recipient not in topics:
            topics.append(recipient)
'''
assert s.count(old_rcp)==1
s=s.replace(old_rcp,'',1)
# insert before the chain-skip
old_skip='''    if re.search(r"(?:[てで](?:から)?|後(?:で)?|あと(?:で)?)、?[^を、。]{1,15}を", event):
        return topics'''
new_skip='''    # transfer recipients (`手紙を母に送った`/`土産を友達にあげた`): the surface asserts the
    # recipient's involvement, so the recipient is a truthful retrieval key — `母の経験は？`
    # denying the memory is write-ack lying. the lookahead restricts to transfer verb stems
    # (送/あげ/渡/伝え/届け/貸/売/教え/見せ), so movement destinations (`計測館に行った`) and
    # meeting targets (`母に会った`) never fire here. extraction is verb-anchored and precise,
    # so it runs BEFORE the chain skip — chained transfer surfaces (`手紙を母に送って映画を
    # 見た`) assert the recipient in their first clause as strongly as standalone ones.
    # captures still reject te/de fragments (`見て母`) since the charset cannot tell a chain
    # verb boundary from the noun
    for recipient in re.findall(r"([^をはがにへでと、。]{1,15})に(?=送|あげ|渡|伝え|届け|貸|売っ|教え|見せ)", event):
        recipient = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", recipient)
        if "て" in recipient or "で" in recipient:
            continue
        if recipient and recipient not in topics:
            topics.append(recipient)
    # nagara/zuni chains (`計測館で走りながら音楽を聞いた`) carry their place adjunct in the
    # same pre-stem slot as standalone events — the chain skip false-matches them because
    # `で+stem+ながら+object+を` fits the skip's loose shape, and the place is then never
    # extracted (write-ack lying). these surfaces are single-occurrence with one adjunct
    # zone, so location extraction is safe for them
    chain_parseable = EVENT_NAGARA_CHAIN_RE.fullmatch(event) or EVENT_ZUNI_CHAIN_RE.fullmatch(event)
    if not chain_parseable and re.search(r"(?:[てで](?:から)?|後(?:で)?|あと(?:で)?)、?[^を、。]{1,15}を", event):
        return topics'''
assert s.count(old_skip)==1
s=s.replace(old_skip,new_skip,1)
p.write_text(s)
print('patch1085 applied')
