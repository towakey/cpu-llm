from pathlib import Path
path=Path('memory_server.py')
text=path.read_text()
old='''        state_surface = re.fullmatch(re.escape(topic) + r"(?:だった|だ|です|じゃなかった|ではなかった)", event_rest)
        if state_surface and event_rest == query_rest:
            return True
'''
new='''        existence_copula_query = re.fullmatch(re.escape(topic) + r"が(?:あった|ありました)", query_rest)
        copula_occurrence = re.fullmatch(re.escape(topic) + r"(?:だった|でした)", event_rest)
        if existence_copula_query and copula_occurrence and explicit_time_date_ok():
            return True
        state_surface = re.fullmatch(re.escape(topic) + r"(?:だった|だ|です|じゃなかった|ではなかった)", event_rest)
        if state_surface and event_rest == query_rest:
            return True
'''
assert text.count(old)==1
path.write_text(text.replace(old,new))
print('patched')
