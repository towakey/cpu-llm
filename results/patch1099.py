from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''ACTIVITY_TE_ACTIONS = {
    "食べて": ("食べ", "食べた"), "飲んで": ("飲み", "飲んだ"),'''
new='''ACTIVITY_TE_ACTIONS = {
    # intransitive activity te-forms chain into intransitive finals (`泳いで寝た`): without
    # these the first-clause activity is silently unindexed — `泳ぎの経験は？` denying the
    # memory is write-ack lying. the chain regex already composes with the intransitive
    # final-action lexicon and the compound extractor keys the final action topic
    "泳いで": ("泳ぎ", "泳いだ"), "走って": ("走り", "走った"), "歩いて": ("歩き", "歩いた"),
    "食べて": ("食べ", "食べた"), "飲んで": ("飲み", "飲んだ"),'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1099 applied')
