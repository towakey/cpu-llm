from pathlib import Path
log = Path("docs/research-log.md")
text = log.read_text()
entry = """## 2026-12-20 実験#1414/#1415: movement-compound garbling guard + vocative opener strip

#1414: scan 905で発見——`立ち寄った`→`立ちに寄った`、`立ち止まった`→`立ちが止まった`、
`思い返した`→`思いを返した`のgarbled surface write-ack lying class。ni-drop movement frame
(寄った/乗った)とoccurrence frame(止まった)がmasu-stem+verb compoundをsubject captureし、
ユーザーが書いていないparticleを挿入したnonsense surfaceを生成していた。

ni-drop/drop-wo frameはexact-concat guardを既に持つが、**occurrence frameにはguard自体が
欠落**していた——frame自体にguard追加+登録(立ち寄り/近寄り/駆け寄り/走り寄り/歩き寄り/
飛び寄り/這い寄り/飛び乗り/立ち止まり/立ちどまり/思い返し)でuniform honest-None化。
実place drop(駅/台所/コンビニ寄った)はexact-concat原則で無傷(masu-stem homographの
place名は実在しない)。

#1415: scan 906-907で発見——comma-less vocative opener(`ねえ映画見た？`/`あのね`/`なあ`)が
topicにfusionしmemory存在下でdenial。comma版はgame723で対応済みだがcomma-less版は
未対応だった。game723 pin(comma必須)はsingle-char え/あ family向けの設計で、multi-char
vocativeは名詞衝突リスクが実質ゼロ(ねえ/なあ始まりの名詞非存在)——longest-first
alternationで拡張。query-pathのみ、write非接触。

coverage conversion(立ち寄りのintransitive登録)は低頻度のためskip——honest-None化で
truthfulness closure優先のlazy判断。
"""
anchor = "## 2026-12-20"
idx = text.find(anchor)
text = text[:idx] + entry + "\n" + text[idx:]
log.write_text(text)

ho = Path("docs/handover.md")
htext = ho.read_text()
bullet = "- #1414: X-movement/occurrence compound garbling guard——`立ち寄った`→`立ちに寄った`nonsense class。occurrence frameにguard欠落を発見しframe追加+登録でuniform honest-None化。\n- #1415: comma-less vocative opener strip(`ねえ`/`あのね`/`なあ`)——query topic fusion denial closure。game723 comma-pinはsingle-char family向けで無衝突。\n"
lines = htext.splitlines(keepends=True)
for i, l in enumerate(lines):
    if l.startswith("- #1413:"):
        lines.insert(i, bullet)
        break
ho.write_text("".join(lines))
print("docs ok")
