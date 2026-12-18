from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    split_text = re.sub(r"(?:なんだけど|なんですけど|んだけど|んですけど|だけれども|だけれど|だけど|けれども|けれど|けど)(?=.)", "。", content)'''
new='''    split_text = re.sub(r"(?:なんだけど|なんですけど|んだけど|んですけど|だけれども|だけれど|だけど|けれども|けれど|けど)(?=.)", "。", content)
    # past-causal clause split (`昨日疲れたから寝た`/`本を読んだので寝た`): both clauses are
    # true events but the single-write path either dropped the cause clause entirely
    # (`疲れた` unindexed — write-ack lying) or fused the whole surface under junk keys
    # (`読んだ` as a fake topic). `たから`/`たので` match only past-tense causal endings:
    # てから (temporal sequence) follows て, んだから (explanatory) follows だ, and
    # source-movement から follows a noun — none collide
    split_text = re.sub(r"(?<=た)(?:から|ので)(?=.)", "。", split_text)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1152 applied')
