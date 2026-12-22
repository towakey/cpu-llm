src = open('memory_server.py').read()
wave = '''    # #1736: pet-ownership fact forms — 猫を飼っている is a core memory-domain fact;
    # かう here is unambiguously 飼う (買う takes no ている ownership reading for pets
    # in practice — 買っている is rare and semantically close anyway)
    for pet_hh, pet_kanji in (("ねこかって", "猫を飼って"), ("いぬかって", "犬を飼って"),
                              ("ねこをかって", "猫を飼って"), ("いぬをかって", "犬を飼って")):
        content = content.replace(pet_hh, pet_kanji)
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1736 applied')
