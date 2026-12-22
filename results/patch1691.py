src = open('memory_server.py').read()
# extend the standalone day-state adjective lists — すごかった/やばかった/ひどかった etc are
# high-frequency casual day evaluations; missing entries fall through to junk fallback
# (topic きのう write-ack lying for hh time inputs). write frame + verification mirror
old_w = '忙しかった|楽しかった|嬉しかった|悲しかった|つまらなかった|寂しかった|苦しかった|悔しかった|怖かった|面白かった|暇だった|暑かった|寒かった|涼しかった|暖かかった|温かかった|だるかった|だるい|眠かった|眠い|恥ずかしかった|恥ずかしい|珍しかった|珍しい|うるさかった|うるさい|忙しすぎた'
new_w = '忙しかった|楽しかった|嬉しかった|悲しかった|つまらなかった|寂しかった|苦しかった|悔しかった|怖かった|面白かった|暇だった|暑かった|寒かった|涼しかった|暖かかった|温かかった|だるかった|だるい|眠かった|眠い|恥ずかしかった|恥ずかしい|珍しかった|珍しい|うるさかった|うるさい|すごかった|やばかった|ひどかった|めんどくさかった|めんどかった|むずかしかった|難しかった|忙しすぎた'
count = src.count(old_w)
assert count == 2, f'expected 2 (write+verify), got {count}'
src = src.replace(old_w, new_w)
open('memory_server.py','w').write(src)
print('patch1691 applied, both layers')
