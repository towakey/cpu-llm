from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    bare_object = re.fullmatch(r"(?P<object>[^をはがにへ？\\s、。]{1,10}?)(?:だった|だ|です)(?:の)?。?", rest)'''
new='''    bare_object = re.fullmatch(r"(?P<object>[^をはがにへ？\\s、。]{1,10}?)(?:だった|だ|です)(?:の)?。?", rest)
    if bare_object and re.search(r"(?<!な)(?<!に)(?<!する)(?<!きた)(?<!くる)だ(?:の)?。?$", rest) and not re.search(r"(?:だった|です)(?:の)?。?$", rest):
        # bare `Xだ` is ambiguous with godan verb plain-past (`読んだ`/`泳いだ`/`遊んだ` end in
        # だ): the "object" of `いや、家で読んだ` is the phantom `家で読ん`, and object-replace
        # then rewrites the target into `家で読んを…` garbage. verb-euphonic endings (ん/い/び/ぎ)
        # on the bare-だ shape are verbs, not copula nouns — `だった`/`です` are unambiguous
        # and keep full noun coverage (casual `パンだ` is the documented casualty)
        if re.search(r"(?:ん|い|び|ぎ)だ(?:の)?。?$", rest):
            bare_object = None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1094 applied')
