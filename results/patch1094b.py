from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if re.search(r"(?:ん|い|び|ぎ)だ(?:の)?。?$", rest):
            bare_object = None'''
new='''        if re.search(r"(?:ん|い|び|ぎ)だ(?:の)?。?$", rest) and not re.search(r"(?:さん|くん|君|ちゃん)だ(?:の)?。?$", rest):
            # person-honorific nouns also end in ん (`伊藤さんだ`): the pipeline normalizes
            # だった→だ before this point, so without the exclusion every bare recipient/
            # companion correction by name is rejected as a phantom verb
            bare_object = None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1094b applied')
