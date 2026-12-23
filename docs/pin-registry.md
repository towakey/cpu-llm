# pin registry(初版、issue #11 軽量実装)

意図的設計(pinned deliberate design)の索引。executableな正は`test_server_event_memory.py`のfixture——このregistryは変更前preflight用の索引で、期待値の正本ではない。frame変更時はfamilyタグでgrepし、交差するpinを実装前に確認する。

形式: `id | family | 例文/対象 | 期待 | 理由/関連ログ`

## polarity(否定・極性)
- P01 | polarity | negative scope(`泳がなかった`系のscope-limit) | scope-limit維持、緩和禁止 | negative manner false denialはpin(#1460 revert)
- P02 | polarity | `楽しく泳がなかった`≠`泳がなかった` | entailment不成立 | manner_adverb_negative_rejected fixture
- P03 | polarity | hedged-input(`たぶん`/`たしか`) | honest-None、write拒否 | EVENT_UNCERTAIN_LEAD guard、game系
- P04 | polarity | `明日泳がなかった`等incoherent未来否定 | reject | negative_write_time strict gate(#1551でcanonical-aware化)

## time(時間表現・directional)
- P05 | time | bare weekday(`土曜日にゲームした`) | tense-directed——past writeは直近過去 | directional-ambiguity exemption、is_strictly_future_write_time exemption
- P06 | time | 正月/お正月 | bare weekday同型tense-directed、range語でdigit rewrite禁止(strengthening) | #1491、#1485
- P07 | time | bare month(`12月`) | に必須登録、bare`N月`非登録(fusion pin両立) | #1528-#1530、game886系
- P08 | time | game886 `月末払った` | None必須 | pinned
- P09 | time | 年末/年始/年末年始 | **意図的に非登録**、game1402はdrop pinned | pin lesson 28、game1402/1484/1487 matrix
- P10 | time | month-fusion(`12月そば食べた`bare) | None必須 | month-fusion guard
- P11 | time | time+も additive(`昨日も泳いだ`) | additive semantics pin、訂正扱い禁止 | pinned deliberate

## aspect(相・進行)
- P12 | aspect | bare X-終わる(game1256) | 現contract維持 | pinned
- P13 | aspect | habitual訂正lifecycle | 未開通は設計境界 | #1453でcompanion/verbのみ

## quantity(数量)
- P14 | quantity | quantity+adjunct同時変化訂正 | coexistence pin、substitution禁止 | game1091/game1053/1054、#1428/#1429 revert(pin lesson 23)

## correction(訂正)
- P15 | correction | copula companion correction | 現contract | pinned
- P16 | correction | verb+adjunct同時変化 | coexistence | game1091

## query(問い合わせ)
- P17 | query | `猫はいつ来る？`infix non-past | can't-answer exact——episodic routing禁止 | noise_substring_unknown_exact fixture(pin lesson 32、#1556 revert)
- P18 | query | nanika_yotei/bare_yotei | inventory semantics pin | pinned
- P19 | query | future_time_past_tense_query | can't-answer/honest | design
- P25 | query | `先週は何曜日？`(week以上のrange語曜日質問) | can't-answer——span回答は自明tautologyで無意味 | weekday_range_unknown fixture(#1569で検出、<7日spanのみ回答に精緻化)

## write(書き込み)
- P20 | write | #181 timeless bare辞書形(`旅行する`) | reject——`予定`マーカーは除外(#1531-#1533) | pinned
- P21 | write | presence stative existence writes | 現contract | pinned
- P22 | write | `明日年末片付けやる`compound | pin | pinned
- P23 | write | 夜空/夜ご飯compound衝突回避のbare daypart非登録 | 非登録維持 | #1306 revert(pin lesson最大自爆)

## register(文体)
- P24 | register | game1198 focus-particle matrix | 現contract | pinned

## 運用(preflight)
1. frame/分類関数/lexicon変更前: 該当family行を読み、例文をprobe
2. shared分類関数(is_future_time_word等)の拡張は**全family影響**——genitive object形(`来年のX`+past)probe必須(pin lesson 31)
3. exclusion comment内の引用例文はほぼ必ずfixture化されている——test file grep必須(pin lesson 32)
4. lexicon拡張はconsumer pattern全監査(companion/subject混入、pin lesson 12)
5. battery-edit prohibition: battery稼働中はmemory_server.py/test file一切編集禁止、results/patchNNNN.pyにprepare

## homophone context-keying methodology (#1635-#1649, 2026-12-22)

hh conversion of homophone verbs is **context-keyed, never word-level-excluded nor indiscriminate**:
- `([にと])あった`→会った — particle context disambiguates; bare あった stays unconverted; `(?<!こ)と` exclusion protects こと-idiom (battery394 regression catch)
- `にかった`/`がかった`→勝った — reverse-context (買った never takes those particles)
- `いった`(行/言)・`かいた`(書/描/欠) — genuinely ambiguous even in context: stays excluded, deliberate
- ** substring-collision enumeration is mandatory before any hh verb pre-pass conversion** — `かった` collided with every negative form (battery406 false 327 catastrophic regression, reverted); cooking verbs verified zero-collision

## conversion安全性定理 (#1647-fix/#1654-fix確定, 2026-12-22)

**compound-verb語尾となる文字列のpre-pass conversionはguardの如何に関わらず構造的不能** — hh入力はcompound stem自体hh化するため文脈keyingが成立しない:
- `かった` — `なかった`全否定形と衝突(battery406 false 327壊滅、全revert、放棄)
- `つかった` — 見つかった/気づかった衝突。positive-hiragana lookbehindはkanji compoundを守れるが**hh compound入力(かぎみつかった)を区別不能**で新corruption創出(battery413 game827 regression、精緻化試行後に放棄確定)
- `かえった` — ひきかえった等は返であって帰ではない——意味破壊衝突で非変換維持

**安全類型**:
1. 語形が他動詞形の部分文字列にならない(やいた/のった/はらった/あびた——enumeration検証必須)
2. particle/fixed-phrase keyed(にあった/しゃしんとった/おなかいたい——身体部位+痛いは欲望frameとの真homophonyだがphrase keyingで回避可能、#1661)
3. 例外: compound化しても同一語義(きった——食べきった=食べ切った同語)

新規hh動詞conversion追加時の必須probe: 「その文字列を含むcompound動詞のhh入力」での衝突確認。place/noun conversionはparticle-keyed(で/に/へ)なら実質安全(#1658/#1665)、bare形はsubstring riskで避ける(特に短い語——えき等)

## conversion collision enumeration axes (#1791-#1793確立)

conversion追加時の必須衝突監査軸:
1. negative forms(なかった等) 2. compound verbs(〜終わった等——structurally prohibited、game1674 pin) 3. adjective inflections 4. terminal-match 5. intra-batch ordering/post-conversion firing(axis-5 coverで対処) 6. softener なんか+verb 7. same-loop iteration order/longer-first 8. cross-particle-boundary(2-3文字keyは他語末尾+助詞と偶然一致——うに/かに) 9. time-word compound(あした等time語内発火は全plan連鎖崩壊の最高危険度) 10. cross-patch insertion-order(挿入anchor位置が既存conversionとの相対順序を決める——grep -n で包含key位置確認必須)

verb conversion第1軸はcompound-verb-suffix。2-3文字noun conversion第1軸はcross-particle-boundary+time-word internal。

## conversion collision enumeration axes(12軸、#1792-#1799確立)
1. 否定形衝突(なかった内包) 2. 複合動詞suffix(おわった/はじまった) 3. 形容詞活用 4. 終端一致 5. batch内ordering/post-conversion発火 6. なんか+verb softener 7. loop内iteration order(longer-first) 8. cross-particle-boundary(うに inside ちょう+に) 9. time-word compound(あし inside あした——最高危険) 10. cross-patch insertion-order 11. collocate-key internal(いかをたべた inside すいかをたべた) 12. reduplication(たいた inside たたいた)

## negative-form conversion最高危険class(#1799)
negative-form conversion keys(Xなかった)はcompound verb内部にembeddingされやすい(かけなかった inside 出かけなかった)。追加前に出かけ/ひきかえ/のりかえ/おきかえ class compound enumeration必須。

## negative potential scope pinned CLOSED(game1021/1024)
`泳げなかった`は`泳がなかった`へentailmentしない(quantity scope: 25m泳げなかった≠25m泳がなかった——20m泳げた可能性)。positive potential(泳げた→泳いだ)はentailmentするがnegativeは開けない。potential-negative lexicon entries追加禁止——generative/curated両方でpin regression確認済み(#1799 negative result)。

## degree-adverb strip design(adverb_intrans_parse_ok/game753)
lead degree adverb(ちょっと)のstripはpinned design——unmarked echoはdegree-neutralであってdegree-strongではない。EVENT_QUANTITY_COREへのdegree追加はquantity machinery全般に影響しpin regressionする(game753/927/adverb_intrans)——現行設計維持。

## end-placement + post-conversion keying methodology (#1810確立)
conversion追加はcanonicalize末尾(return content直前)に配置し、keyはupstream conversion発火後の**中間形**で書く。probe手順: `srv.canonicalize_hh_event_input(input)`の出力を確認しその形をkeyにする。効果: ①negative-form conversion(やすみなかった等)が先にfireするためpin game1745/game1806を構造的に保護 ②axis-5 upstream破壊を明示的に処理。dedup-checkはkey文字列ではなくfull replace statementで行うこと(key部分文字列は既存keyed loop内に出現しうる——やすむよてい事件)。

## desire-form lookahead guard (#1812)
`(?<!た)たいた(?!い|かった)`——regex conversionのguardはlookbehindだけでなく**活用形lookahead**も必要。語幹末た動詞(歌う)のdesire形 うたいたい/うたいたかった は`たいた`を内包しconversionが発火する。regex conversion追加時のenumeration: そのsubstringを語幹末に持つ動詞の全活用形(たい/たかった/なかった/て/た).

## homophone verb collocation-keying 原則 (#1813再確認)
意味反転するhomophone動詞のbare conversionは禁止——をあげた(揚げた/あげた)、わかした(沸かした/乾かした)で同型再発。collocation keyed必須: お湯/水/風呂をわかした→沸かした、服/洗濯物/手/靴をかわかした→乾かした。判断基準: 「そのhh形が2つの異なる漢字動詞に読め、かつ意味が反転/別物になるか」——yesならbare禁止。

## bare-noun event inputs は principled exclusion (#1813確認)
`きのうなべ`のようなbare-noun time-anchored入力は両scriptでparseしない——これはgapではなく設計原則。object-inference(食べた推定等)はstrengthening lieに該当するためtruthful設計では禁止。verb evidenceのない入力はhonest-Noneが正しい動作。

## collision enumeration 13軸目: time-prefix kanji bleed (#1814)
generic regex conversion `[漢字]{2,}X`はtime prefix(昨日/明日等kanji)がmatch対象に吸収される構造問題を持つ——昨日高かった→昨日高買った事件。kanji形容詞一文字語幹(高/寒/暑/無)も直前kanji classに該当しgeneric不能。**productive patternのgeneric regex化はhh入力のみに限定されるべき**で、kanji混在入力に適用すると形容詞/否定形を破壊する。keyed per-item列挙が唯一の安全method。

## cross-boundary substring guard (#1814 さんた事件)
bare conversionのsubstringは単語境界をまたいで発火しうる——たくさん+たべたの`さん+た`でさんた→サンタが発火し「たくサンタべた」に。高頻度副詞/接続でのcross-boundary enumeration必須: たくさん/さんたん等。guardはlookbehind+lookahead併用 `(?<!たく)さんた(?!ん)`。

## locative-past frame Xにいた (#1820で開通——元uniform boundary)
`昨日家にいた`locative-past frameは全location両script Noneのuniform boundaryだったが、MOVEMENT_PAST_ACTIONS tuple末尾への`いました`/`いた`追加で開通(#1820)。companion(母と)/quantity(2時間)/一人でがcompose、e2e write→verify→wrong-location denial→date-transfer correction全通。開通の構造的理由: movement frameの下流machinery(retrieval/correction/echo)が動詞非依存でgenericに設計されていた。negative `いなかった`はMOVEMENT_NEGATIVE_TO_POSITIVEがpolarity別管理のpin-dense構造のため拡張見送り——honest-None維持を設計境界として記録。`Xにいる`future formも同様に境界。

## homophone exclusion updated list (#1819-#1820確定)
bare conversion恒久除外: かいた/かかなかった(書/描/掻/欠)、かって/かわなかった(買/勝/飼)、みた/みなかったbare(見/観/診)、おくって/おくったbare(送/贈——collocate keyedは存在)、あわなかったbare(会/逢/遭)、したbare、きたbare(来/着)。collocate-keyed対象なら開通可能(手紙を書かなかった等)。

## desire-past forms — design closed uniform boundary (#1819確認)
寝たかった/行きたかった/会いたかった等のdesire-pastは両script Noneのuniform boundary。parser frame未実装でconversionでは開けない領域。positive supersede/Xがあった existential/locative-negativeと並ぶ残deep arc。

## object-inference prohibition reaffirmed (#1820 Xにあった/でであった系)
conversionによる動詞補完はstrengthening lie——uniform boundaryは正直維持が設計原則。

## additions (2026-12-23 arc)

- **eval-adjective conversion prohibition** (pin1692/596): conversions of eval adjectives (おもしろかった etc) prohibited — Xが+adj inputs convert then parse with junk topic. caught in production 2026-12-23, reverted. family: conversion-safety
- **bare Xの前であった homophone** (documented boundary): 会った/あった genuine ambiguity — bare locative+であった cannot be truthfully converted; companion form resolves. family: homophone-exclusion
- **うちに帰った collision** (rejected pre-apply): 若いうちに temporal-adjunct collision — conversion keys must enumerate noun-class AND adjunct-class collisions. family: collision-enumeration

## eval-frame hh parity (closed arc — patch1832-1835)
- pin1692/596/1825 migrated: きのうえいがおもしろかった now parses correctly via collocate keys. The prohibition on eval-adjective bare conversions STANDS — bare adj conversions remain unsafe for が-final nouns not covered by collocate keys. New keys must be collocate-form (noun+adj atomic) or noun-keyed.
- 簡単だった in EVAL_ADJ_LEXICON (na-adj eval).

## cross-boundary corruption (axis 12)
- bare short-hh noun conversions (≤4 chars) are highest-risk: can fire across word boundary when noun-tail + next-word-head forms the key. Fixed: けんか/しゃつ narrowed to collocates. Prefer particle-collocate or verb-collocate forms for any new short noun conversion. Static audit: suffix+prefix cross-product scan.

## repair-key pattern (patch1842)
- When upstream conversion corrupts a compound (bare けした inside 雑巾がけ), and narrowing the upstream key is impossible (legitimate uses exist), use post-form repair keys: 雑巾が消した→雑巾がけをした. Constraint: corrupted form must be semantically bizarre as legitimate input (else ambiguity).
- Always verify the legitimate conversion path survives: でんきけした→電気消した intact-check in fixture.

## destination coverage inventory (closed)
いった-conversion destinations now comprehensive: transport hubs (駅/空港/渋谷), culture (動物園/水族館/遊園地/博物館/美術館/球場/競馬/パチンコ屋), services (塾/図書館/保育園/ペットショップ/獣医), ceremonies (卒業式/入学式/初詣/新年会/忘年会). Negative-plan mirrors required for any new destination (cancel-symmetry rule).
