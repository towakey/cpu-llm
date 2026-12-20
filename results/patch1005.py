from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''def parse_experience_casual_query(content):
'''
new = '''def future_time_past_tense_query(content):
    time_lead = re.match(EVENT_TIME_PATTERN, content.strip())
    if not time_lead or not is_strictly_future_write_time(time_lead.group(0)):
        return False
    probe = content.strip()
    probe = re.sub(r"(?:か覚えて(?:る|いる|います)(?:か)?|かどうか(?:教えて|おしえて)(?:ください|ほしい|くれる)?|かどうか)[?？]?$", "", probe)
    probe = re.sub(r"(?:んですか|よね(?:か)?|でしょ(?:う)?|じゃん|っけ(?:か)?|かな|かしら|の)(?:か)?[?？]?$", "", probe)
    probe = probe.rstrip("?？")
    probe = re.sub(r"(?:ことある|か)$", "", probe)
    return bool(re.search(r"(?:ました|た|んだ|いだ)$", probe))


def parse_experience_casual_query(content):
'''
assert text.count(old) == 1
text = text.replace(old, new, 1)
old = '''    content = re.sub(r"(?<=[ただ])の覚えて", "覚えて", content)
    # bare interrogatives are never real topics: without this guard `何を見たっけ？` fabricates
'''
new = '''    content = re.sub(r"(?<=[ただ])の覚えて", "覚えて", content)
    # strict-future time + past tense is incoherent as an episodic query (`明日飲んだ？`).
    # parse rejection must not fall through to generic topic extraction: that would enumerate
    # a same-topic past memory whose date contradicts the asked time
    if future_time_past_tense_query(content):
        return None
    # bare interrogatives are never real topics: without this guard `何を見たっけ？` fabricates
'''
assert text.count(old) == 1
text = text.replace(old, new, 1)
old = '''def parse_temporal_experience_query(content):
    # `いつ映画を見た？` asks when; the answer is the topic's events, which already carry
'''
new = '''def parse_temporal_experience_query(content):
    if future_time_past_tense_query(content):
        return None
    # `いつ映画を見た？` asks when; the answer is the topic's events, which already carry
'''
assert text.count(old) == 1
text = text.replace(old, new, 1)
path.write_text(text)
print('patched')
