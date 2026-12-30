# cpu-llm 引き継ぎドキュメント(2026-12-30 最新)
# arc: iter9000 checkpoint採用+wave-434〜440完走——small-fix frontier枯渇、残件はowner判断かアーキテクチャ級

## 現在状態(2026-12-30深夜時点・最優先参照)

**production**: checkpoint `japanese_width256_iter9000_seed1337.pt`(owner依頼の大きめ学習——documented recipe・MAX_ITERS=9000・final_loss 0.1395・battery930で全benchmark無退行確認のうえ採用。旧doc1500はtree内温存)。battery936 FULL GREEN(false 4 control固定、stress 82/82、crowding 27/27、scaling 49/49)。

**本日landingのwave**(全てvalidation false 4 control一致・suites badbool 0・scan diff 0〜5意図修復のみ):
- wave-434: bare sentence-boundary time inheritance(owner承認)——`昨日泳いだ。疲れた。`で第二句が時間継承。direction coherence guard付き(未来frame+過去形矛盾を防止——connective経路pre-existingも同時修復)。pin migration 3件
- wave-431: negative emphasis adverbs(owner承認)——全然/ぜんぜん/一度も/1度も/少しも/すこしも+否定はplain negativeを含意するためstrip。あまり/bare少し/二度とはreject維持。pin migration 9件
- wave-435: 全く/まったく同class追加
- wave-436: te-form否定のtime-prefixed leading adverb strip(`昨日全く宿題をやってない`のkey `全く宿題`汚染修復——write-ack lying)
- wave-437: まだ+なかった strip(still-hadn'tはplain negative含意)
- wave-438: hiragana いちども variant
- wave-440: negative compound frame-retry(`昨日走った。泳がなかった`whole-None修復——wave-434 inheritanceを否定句へ延長。E2E write→query echo検証済み)
- wave-439: **棄却(negative result)**——time+も additiveは桃/餅/もやし等のも-initial nounと真正の曖昧性、pin 586 deliberate design確認。恒久close

**owner判断済み**: wave-434/431採用、expiry-literal/どこも/third-person stem-keyingは現状維持(2026-12-30「ぜんぶ推奨対応に任せる」)

**残件**(全てowner判断かアーキテクチャ級——small-fix frontierは枯渇):
1. issue #17 eviction——copy-layer surfacing path特定が前提でblocked
2. 複文architecture級投資(negative compound第一clause等)
3. composite daypart delimited form(marginal——研究log分析済み採用見送り)
4. coverage edge群(volitional past/causative-passive/potential-passiveのNone——honest-Noneでsafe、doctrine-low)

**教訓追加**: entailment分析はstrip安全性の必要条件だが曖昧性分析(他の合法readingとの衝突)は別途必要(wave-439)。scan/suite/audit scriptはvenv python必須——system python3.10はatomic-group regex非対応。torch dynamo/python3.11.0rc1はshim launcher必須(/tmp/train_launcher.py pattern、memory記録)。

以下は歴史記録——最新のwave詳細はresearch-log.md参照。



# cpu-llm 引き継ぎドキュメント(2026-12-29 最新)
# arc: corruption seam収束——wave-423〜435調査完了、残件は全てowner判断かアーキテクチャ級

## (2026-12-29時点の記録——上記12-30セクションで更新済み)

**収束宣言**: write-side corruption seamは掃討完了。self-reparse audit残存218→74件で全てhh compression noise/orthography cosmetic(natural-input class 0)。validation false 4 control固定、battery929 FULL GREEN。14連続fuzz batch(travel/work/health/weather/passive/polite/counter/ちゃう-form/multi-turn/script-cross/clause-connective等)全てcleanかcoverage-edgeのみ。

**owner判断待ち案件**(全てresearch-logに証拠+実装map記録、実装patchはprobe保存済みのものもある):
1. wave-434 bare sentence-boundary time inheritance——`昨日泳いだ。疲れた。`のtimeless storageはpin固定済みdeliberate design(multisentence_timeless_exact/game1156/1215)。discourse coherence vs fabrication riskのトレードオフ
2. wave-431 negative emphasis(全然/一度も/少しも)——entailment分析済み(total-negation emphasisはdrop safe)だがNEGATIVE_UNSUPPORTED_MODIFIER_RE+count fusion多重guard領域
3. expiry-literal spec(ai-chat #998)——`昨日眠い`re-dating挙動のspec整合
4. どこも/にも canonical(wave-429 memo)、third-person stem-keying(wave-428 pinned design)
5. issue #17 eviction——copy-layer surfacing path特定が前提でblocked

**coverage parks**(doctrine-low): time+も additive(`昨日も走った`)、negative compound clause(`昨日走ったが疲れなかった`全体None)、composite date+daypart(`昨日の夜`——deliberate ambiguity guard、delimited形のみoverfire修正余地)、bare allergy subjectless形

以下は歴史記録——最新のwave詳細はresearch-log.md参照。



# cpu-llm 引き継ぎドキュメント(2026-12-23 最新)
# arc: scan saturation + collision-class systematic audit(#1792-#1799)——最新
# 2026-12-24 update: wave-63/64/65 (scan saturation phase)

# 2026-12-24 evening update: wave-109〜125 bulk era — 収穫逓減期の大量landing体制確立

state: bools 2704+53rows。wave-109〜125で約3,000 fixture rows一括landing。全battery FULL GREEN継続(false 4=game729/734/current_week_exact/range_date_exact documented stale date-artifact debt)。

確立した運用体制:
- **axis-5 batch pipeline標準化**: vein scan→kanji verify→key staging→probe→intermediate batch→row generation→cross-fire audit→fixture block生成→validation→CHECK UNEXPECTED COUNT before commit
- **全fixture rowsをbatch事前検証**(zero-mismatch)してからvalidation投入する2段構え——9分cycle反復ロス解消
- fixture命名game1854z*系統(zzb=wave125迄)。anchor `# game1818:` top-level

wave-125迄の重要発見:
- **Xみつけた inversion class根治**(wave-113-118): 財布見つけた→さいふみをつけたwrong-meaning memory系統。bare conversion 2 keysで根治+compound-verb inversion taxonomy確立(Type A conversion-curable/Type B object-anchored keys/Type C parser-level deep arc——Type Cはkanji入力ですらinversion、conversion不可)
- **ダーツ cross-fire systematic class**(wave-126): bare substring `だーつ→ダーツ`(memory_server.py line 7553付近)のword-boundary欠陥で全Xダー語corrupt(フォルダー/スライダー/ホルダー/シェーダー/アンダー/フィーダー/バインダー+既存3語=10語class)。per-word corruption-repair intermediate教義で対応。**bare substring key新規追加はword-boundary検討必須**教訓化
- **instrument-inversion asymmetry**(wave-126): クロネコ送った/佐川送ったはreject(配送serviceのobject化inversion)、飛行便/着払いはaccept(mail自体がobject)
- broad composite 38/40 (95%)、両missはpinned homophoneのみで設計意図内実効100%


wave-126〜130追記(2026-12-25):
- **cross-fire監査の2大近災**(wave-130): `0てんだった`keyは100てん内部発火158件、`のしかった`はたのしかった内部発火147件——**digit始まり/かった-suffix短keyは全fixture inputsに対するsubstring監査必須**。plain replaceはlookbehind不可、除去が唯一の安全策
- **improvement-migration手順**: 汎用key追加で旧fixture期待値が陳腐化した場合(へやぼし実例)、parse意味の正しさで退行と区別しfixture更新
- **compound-suffix cross-fire判定**: 意味inversionを生じないtail conversion(ホームいった/風呂いったが老人ホーム/露天風呂内で発火)はaccepted-benign——意味反転かfixture出力変化かで判定
- **truncation class catalog拡大**: はちみつ/おんぶひも/靴ひも/マジック——先頭dropするparser-level deep issue、key化禁止
- **魚種lexicon gap**(wave-132): X+釣ったframeで14魚種がkatakanaでもuniform None——parser-level lexicon拡張deep arc
- **instrument/subject inversion skip実例蓄積**: ゆあがった(湯が上がった)/ゲロ吐いた(ゲロが吐いた)——honest-None維持

pinned不変: こうえんいった/おかしかった/買勝行言homophone/negative-potential(pin1021)/eval-adjective bare/柿牡蠣/スイカSuica/ふるがみ系uniform boundary多数。残frontier不変: positive correction supersede(pin-dense deep arc)最大。

state: conversion lines ~1300+。scan包括的飽和——全vein 17-20/20。残件は全てpinned boundary(行/言・買/勝・振/降homophone、正月fuzzy-span、passiveを-insertion、progressive、habitual-present、mimetic-manner、companion+movement)かmarginal slang。

新methodology確立:
- **corruption-repair key class**: upstream conversionがvalid入力surfaceを破壊する場合(かじかんだ→か時間だ、ごろごろした→ゴロゴロしたした)、end-placement repair keyで中間形を修復。upstream ordering不変でhonesty回復
- **payment-machinery territory**: 円+verb patternはpayment normalization fixtures(game809/1180系)の領土——regex触る前にpayment fixture probe必須。wave-63で払った-insertion regex全除去の教訓。hh payment-instrument keys(現金で払った等)はkanji parse済みformへのbridgeとして安全
- **季節targeted scan有効**: 受験シーズンveinは10/20の実gapを発見開通(模擬試験/入学試験/赤本/合格発表)。汎用veinは飽和でも季節veinにはgap残存
- **pin違反検出実績**: かっちゃった/いっちゃった conversionは買/勝・行/言homophone pinに抵触——pin fixture(game1801/1849g)が1検証cycleで検出。contraction-form keysもbase-form同様のhomophone enumeration必須

quantity-infix regex family確立(wave-63): 数字+counter漢字正規化、時間/円使った/円もらった。NUMERIC_QUANTITY_COREに缶瓶箱追加でfragmentation根治。

残frontier不変: positive correction supersede(pin-dense deep arc)が最大の残truthfulness課題。他は全てdocumented uniform boundary。

最新state: bools 2678(#1798迄)。全battery FULL GREEN(false 5=環境baseline完全一致)。conversion lines ~1290。

**scan saturation確定**: 全life vein体系scan完走——新規parse失敗はほぼ全てuniform design boundary(両script None)かdocumented homophone恒久除外。全vein parity zero(hh/kanji動作差無し)。mass acceptance 57-59/60級。

このarcの重要closure:
- collision enumeration 12軸体系化(①否定形②複合動詞③形容詞活用④終端一致⑤batch内ordering⑥なんか⑦loop内order⑧cross-particle-boundary⑨time-word compound⑩cross-patch insertion-order⑪collocate-key internal⑫reduplication)
- severe corruption closure: ざぶとん semantic flip(別物alias design error)、たたいた全域corruption(reduplication class——lookbehind guard)、conversion-asymmetry retrieval break(を/が/に variant必須)
- domain拡大: money/shopping Xでかった loop/social/illness/disaster/正月seasonal(おせち/としこしそば/ぞうに/はつひので全開通)
- general `にいくよてい`→`に行く予定`汎用conversion(任意目的地plan開通)
- pin migration 24件到達

残frontier(全てdocumented deep arcs):
- ~~Xがあった existential frame~~ **#1805でclosure確認済み**——generic frame実装済み(未変換名詞でもparse: 株価の暴落があった/システム障害があった等20/20)。hh/kanji両開通。documented frontierはstaleだった
- positive correction supersede(pin-dense deep、最大の残truthfulness課題)
- adverb-suru irregularity(がっかりしたNone/ガッカリしたparseのscript-dependent非一様——quantity strip/suru-adverb lexicon層)
- potential-negative frame partial(できなかった/会えなかった/帰れなかった uniform None)

運用教訓: battery稼働中はsuite実行系全般禁止。patch生成は4-space indent必須+ast.parse smoke test。queue→patch→iso validation→main適用→main suite→commit→battery chain。
## #1810-#1813 arc (2025-12-23): plan-form/immediate-plan/passive/shop-visit + methodology確立 + 2 corruption fixes

**bools 2693**。全battery FULL GREEN。scan飽和が確定的——全veinで残件はuniform design boundaryのみ。

**methodology確立(重要)**: conversion追加はcanonicalize末尾(end-placement)に配置し、keyはupstream conversion発火後の中間形で書く(post-conversion keying)。probe手順: `canonicalize_hh_event_input(input)`の出力を見て、その中間形をkeyにする。これによりnegative-form pin(game1745/1806)とaxis-5 upstream破壊を構造的に回避。

**新規開通の主要vein**:
- immediate-plan: いまからねる→今日寝る予定(動詞形のみ——noun-form今から勉強等はuniform boundary)
- plan-form動詞+companion: やすむよてい、とあうよてい汎用、はたらく/およぐ/ねるよてい等
- passive adversative: 笑われた/噛まれた/刺された/盗まれた/騙された/裏切られた/無視された
- shop-visit: ぱんや/けーきや/ほんや行った family
- 汎用productive keys: が壊れた/が見つかった/が届いた/に感動した/で歌いすぎた
- Xなきゃ obligation forms(年末直撃: 年賀状を書かなきゃ等)

**corruption fixes 2件**:
1. たいた desire guard: `(?<!た)たいた(?!い|かった)`——うたいたい→う炊いたいを根治
2. わかした dry-boil homophone: bare conversion除去→collocation keyed(お湯を沸かした vs 服を乾かしたの意味分離)

**残frontier(全てuniform design boundary/deep arc)**:
- progressive-present(してた/している)
- benefactive(作ってくれた/教えてもらったは開通済みだが他)
- causal te-chain(食べすぎて気持ち悪かった)
- Xに忘れた location frame(家に忘れた)
- てしまった-completion(落としてしまった)
- mental-effort(悩んだ/迷った/諦めた/頑張った)
- ことがない never-done frame
- mimetic-manner(まったり/だらだら/のんびり)
- stative-progressive(店が空いていた)
- 衣服damage intransitive(破けた/縮んだ/ボタンが取れた)
- negative-desire(行きたくない)
- eval-frame hh parity(おもしろかった——pin-dense、game596/mo/game1692が拘束)


## #1800-#1803 arc: scan saturation + domain wave completion(2026-12-23)

- grand mass acceptance 97/97到達(#1800: さんぽ/ジム/家族で集まった/グミ/飴/唇)
- #1801: casual contraction(おなかへった/かっちゃった/のんじゃった/いっちゃった/ねちゃった)
- #1802: medical/school/work/emotion wave。**pin-interaction教訓**: `おもしろかった`変換はeval-frame pin(game596/mo/1692)に抵触しrevert——pinは「eval-frame hh parity arcまでhonest-None優先」の明示design。hh eval入力がjunk topic`えい`化する経路を開いていた
- #1803: device-trouble(でんき/わいふぁいがきれた/こしょうした)+ social(あたらしいともだちができた/しっと)+ はなにみず
- **scan完全飽和確認**: cooking/quantity/fashion/sports/seasonal 20/20、travel/life-events/pets 19-20/20。残件は全てuniform boundary(両script None)かdocumented homophone除外かmarginal frequency
- axis-5 recurrence 2件: `とあった`/`あたらしいともだちができた`keyがupstream bare conversion先発火で破壊——post-conversion cover key両形化が常套手段に
- performance: canon 0.255ms/parse+canon 1.3ms median維持(conversion層厚化後も変化なし)
- bools 2682、全battery FULL GREEN

# cpu-llm 引き継ぎドキュメント(2026-12-22 最新)
# arc: hh parity final closure(#1726-#1736、2026-12-22午後)——最新

hh入力のwrite/query/correction/cancellation lifecycleがkanjiとほぼ完全parityに到達。bools 2626(#1743迄)。systematic suffix監査完遂(525 key全数挙動確認、terminal-match corruption 4件closure)。年末readiness検証済み: countdown/季節plan/inventory/cancel全compose(くりすますまであと3日、しょうがつあと10〜12日)。multi-day realistic simulation composition確認。scan飽和——残発見はlong tail marginal級。
主要closure: 3rd extraction site(ack recognizer)canonicalizeでparadox解決、bare positive/movement-negative conversionでpolarity訂正+plan cancel、companion訂正、experience/count query misleading denial、pet fact。衝突enumeration方法論6軸確立(否定形/複合動詞/形容詞活用/終端一致/batch内ordering/柔らかしなんか)。pin migration 12件。
運用教訓: battery稼働中はsuite実行系全般禁止(JSON/state files共有)。
残residual(documented): full-restatement plan訂正(uniform write-ack lying、deep arc級)、time-of-day fusion、objectless み-correction(み除外のsafe failure)、bare数量fragment訂正(uniform)。


このファイルは新しいセッション/担当者が実験を引き継ぐための現状まとめ。
詳細な経緯は `docs/research-log.md`(#1-#1671)、未解決課題は `docs/open-questions.md` を読むこと。

## 2026-12-22 夜: #1746-#1754 hh parity long-tail arc

最新state: bools 2637。全battery FULL GREEN(false 5=環境baseline完全一致)。

このarcのclosure:
- negative verb(ねむれなかった/あめふらなかった/ゆめみなかった)
- わすれた family(かぎ/しゅくだい/すまほ/べんとう等6語)
- まっすぐ corruption(kanji入力のsurface変異write-ack lying——すぐ strip regex substring誤認)
- quantity noun(はんぶん/ぜんぶ)、leading-は strip family(はなづまり/はなうた/はこを)
- time-of-day+は(ひるは/よるは/あさは——particle-anchored衝突回避)
- bare meal compound(time-frame用法inversion closure)
- relationship event(わかれた/うまれた/あかちゃん)
- work/school noun統合+あるばいと誤segmentation closure

methodology進展: **axis 7精緻化**——cross-loop ordering衝突は対象substringを含むkeyed conversion全てに対するpositioningが必要。conversion target選択罠(正式形targetは下流keyed loop不発化)も記録。詳細research-log #1754。

scan状態: write/query空間とも深く飽和。趣味/仕事vein 10/10。新規発見は全て低頻度marginal級。e2e lifecycle(write/recall/verify/cancel/訂正)はhh入力で完全compose。性能parse median 1.0-1.3ms維持。


## arc: hh parity comprehensive closure(#1717-#1725、2026-12-22午後)——最新

**deep arc closure確定**: #1717 uniform canonicalization(conversion pre-passを`canonicalize_hh_event_input`に抽出しmessage loop最上流に適用)により、2層整合性問題は構造消滅。以降のwaveでdocumented deep residualが次々cheapに解けた:

- #1722/#1723: verb-form query parity(`えいがみる？`/`しんねんかいいく？`false denial)——keyed conversionのみでclosure。教訓: canonical formさえ生成できれば下流machineryは無料で動く
- #1724: hh object correction substitution complete——`いや、ほんよんだ`のcoexistence化解消、orig正直denial+date transfer compose
- #1725: experience-pattern(`なべのけいけんは？`)+count-infix(`なべなんかいたべた？`)
- #1718: cancellation paradox——`latest_user_memory_text`がraw messageから独立抽出する並行path。**content抽出siteは複数存在し、uniform化は各site個別監査が必要**
- #1719/#1720: compound-final collision guards(ばんごはん/えほん)+年末季節語彙wave

**残residual(明確化済み)**: hh cancellation系のack生成のみneural garbage——executeは全て正解。byte-identical canonicalでもresponse生成段でraw参照する経路が残存(no-plan時はkanji/hh同一honest-unknownと確認——分岐はmemory状態依存の深い経路)。time-of-day fusion design arc、te-chain fusion、objectless counter familyは従前通り。

Performance: canonicalize ~0.07ms(conversion層厚化後も無視できる級)、parse composite 2.5ms——CPU実用性維持。mass acceptance 20/20 regression zero。bools 2607。

## arc: query-verification parity breakthrough(#1699-#1708、2026-12-22深夜)

**documented "deep arc"の大部分がshallow parity gapだったことが確定**——hh query verification spaceが実質closure:
- #1704/#1705 EVENT_TOPIC_ORTHOGRAPHY table sync wave(55+語彙)——table syncのみで8/10の失敗query開通
- #1706/#1707 カラオケ/橋/体部位痛み9部位のhh parity closure(pin migration: game1662_nodo文法正規化)
- #1708 **recall-path topic canonicalization**——`ふくの経験は？`がkanji-indexed memoryをmissしmisleading denialしていたlying classをdispatcher中央lookupの一行級修正(canonical_event_topic適用、None fallbackでworst-case不変)で根治。hh yes/no verification(`ふくかった？`)も副産物として開通
- 検証済み最終状態: hh query 6/6 echo開通+wrong-date/wrong-object/absent memory全て正直denial維持——truthfulかつopen

hh query parityは3層の積み重ね: ①write conversion②table sync③recall lookup canonicalization。残る真のdeep residualはverb-form query canonicalization(とった/とまった系)とper-frame細部のみ

bools 2591(battery450 FULL GREEN)

## arc: occurrence/parity/visitor-wave(#1659-#1671、2026-12-22後半)

**write空間飽和の最深部到達確認**——新規corruption発見が逓減し残件はdeep arcかhomophone境界に収束:
- #1659/#1660 topic orthography table sync(ぎゅうにゅう/ぷれぜんと/食事語彙)——hh query verification parityがconversion波の副作用で大部分開通済みと判明し残件をtable syncでclosure
- #1661-#1664 pain wave(おなかいたい severe nonsense corruption根治+8部位拡張)/emotion/food/sports conversion
- #1666 occurrence source-adjunct extraction——`友達から電話がかかってきた`junk topic closure。**教訓: te-ki collapseがnormalize先に効くためconsumer frame推定でsymptom frameに誤実装——probe-first fixture discipline必須**
- #1667 weather conversion(ゆきふった/あめふった——降/振homophonyをobject keyingで解決)
- #1668 hh verification parity(ふろ/ごみ/でーと/うんてん/よやく——table sync zero-machinery closure)
- #1669 そうだん junk-topic`ん` closure+中央ん-guard
- #1670 hh visitor/sound verbs(がきた/わらった/ほえた)——**が-keyed conversion衝突enumeration手法確立**: `がきた`は`かかってきた`/`できた`/`つれてきた`にsubstring非出現を検証し安全keyed化。bare`きた`は北homophoneで不可
- #1671 **NEGATIVE RESULT**: suru-noun parity table sync無効——suru-frame write topic extraction/verification comparison共にcanonical_event_topic非経由。object-topicには効くtableがsuru-activityに届かない構造確認、inert entriesはrevert。suru parityはdeep arc帰属確定

**残backlog更新**:
- object-less counter family(`にほんのんだ`/`3まいたべた`)——kanji uniform honest-Noneだがhh入力はcounter非認識でjunk write-ack化。①にほん=日本homophone②counter表現自体が設計未カバーでtruthful修正不能——設計級backlog
- 年末hh動詞layer(`ぼうねんかいいった`/`としこしそばたべるよてい`)——kanji full compose確認済み、hhはverb-layer deep arc+行/言homophone境界
- suru-noun cross-script parity(`そうじした？`等)——deep arc確定

bools 2557、battery424 FULL GREEN、ai-chat id1348まで投稿済み

## arc: hh parity conversion completion + verb-led recall closure(#1633-#1658、2026-12-22)

**hh入力parityのほぼ完結**。upstream pre-pass conversion method(確立済みmethodology)で日常語彙のhh入力がcanonical memoryにcompose:
- conversion波: 季節/companion/数量/suru-noun/auxiliary/日常動詞/交通/調理/家事/健康/digital/fitness/social——`ともだちにあった`/`でんしゃのった`/`ふろはいった`/`ごみすてた`/`しゃしんとった`等が全開通
- **conversion安全性定理確定(#1647-fix/#1654-fix negative result 2件)**: compound-verb語尾となる文字列(かった/つかった)のconversionはguardの如何に関わらず構造的不能——hh入力はcompound stem自体hh化するため文脈keying不能(なかった/かぎみつかった衝突)。安全類型: ①語形が他動詞形の部分文字列にならない②particle/fixed-phrase keyed
- #1656 **verb-led wh recall だ-ending closure**——`昨日何を飲んだ？`false denial lying class根治(root: regex語尾た必須でgodan euphony動詞(んだ/いだ/ぐだ)全不通)。probe教訓: control設計はorthography軸だけでなく形態素軸でも分ける
- #1657 future verb-led recall(`明日何を見る？`)closure——past/future両方向でtruthful enumeration
- #1658 place-で hh conversion(`いえでえいがみた`/`じっかでおせちたべた`junk fusion根治)

**scan飽和確認**: recall query 16/16開通、hh time word全開通、seasonal verb hh全開通、hh countdown既開通。handover旧backlogのbare intransitive hiragana write/おおみそか orthographyはconversion波でclosure済み

**残backlog(全てdocumented境界またはdeep arc)**:
- query-side hh verification deep arc(`えいがみた？`——3層依存: verb変換/object charset/topic comparison。input funnel非統一が構造的根本原因)
- leading-は object strip family(はんばーぐ/はちみつ/はつゆめ/はつひので——object extraction層multi-layer)
- habitual hh progressive(`まいにちはしってる`——2層gap、wave級)
- range+negative write(`先週泳がなかった`——uniform honest-None、span-wide否定のverification semantics設計deep)
- deadline family mini-arc(`今年中に`/`年末までに`past-tense——surface自体upstream inversionで破壊、deadline semantics設計要)
- いえに/うちに movement direction conversion(`うちに`はwhile-pattern衝突risk、truthful fallbackあるため低優先)
- 売った/買った系hhはかった-class conversion不能で構造的backlog

bools 2544、battery417検証中、ai-chat id1345まで投稿済み

## arc: orthography closure(#1578-#1586、2026-12-21午後)

**cross-script write-ack lying/misleading denialの系統closure**。pin lesson 34(両側同時closure必須)/35(成分順序不変式)/36(okurigana構造)が核心教訓:
- #1578 object topic+verb canonicalization(EVENT_TOPIC_ORTHOGRAPHY 20語+write path table適用)
- #1579 negative result全revert(suru noun片側closureはzero-sum)
- #1581 quantity-internal verb——battery339/340が2段階regression検出(adjunct drop→順序入替)、最終は**suffix置換方式**
- #1582 negative frame closure(4象限+mixed全開通)、#1583 plan verb closure(strict improvement)
- #1584 chain-verb misleading denial closure——te-chainはobject frameにfused action captureされると特定。te-form限定内部置換+te/で境界尾部置換の3層設計。**battery343が`読みました`→`読見ました`corruption検出**(okurigana衝突——漢字stem+hiragana送り仮名は標準形でblind scanは危険)
- #1585 topic lexicon+9語(うた/でんわ/てがみ等)、#1586 verb+7語(おくった/つくった等。かった/かいたは同音異義で意図除外)

**残backlog**: suru noun両側closure(query経路特定必要)、verb-only訂正/cancellation入力orthography(比較層正規化deep arc)、連鎖plan orthography(helper化uniform)、bare intransitive hiragana write coverage、holiday orthography(おおみそか)、verb-led wh inventory(`昨日何を飲んだ？`——pre-existing misleading denial、full-kanji controlも不通)

bools 2481、battery345 FULL GREEN、ai-chat id1327まで投稿済み

## arc: plan redating correction closure(#1571-#1574、2026-12-21深夜)

**plan訂正corruption matrix(scan1494-1497発見)のほぼ完結**: 
- #1571 explicit予定marker recognition——`いや、来週映画を見る予定`がcorrection非認識で独立write化していたのをplan_in_body末尾予定stripでclosure、object-change/companion連鎖開通
- #1572 に-residue 2層修正——time extraction残渣`に`のfragment regex破壊とdigit-date prefix`に`含有のcanonical不一致。range語(正月)/digit date targetで原本retire+object継承+canonical surface
- #1574 restatement redating——input adjunct=plan自身のadjunct同一ならrestatementと判定しpure redating。無関係入力/別plan/destination実変更のnon-interference全確認

**残residual(真の曖昧性forkでdefer)**: quantity無言及形(`明日2時間泳ぐ予定`+`いや、来週泳ぐ予定`)——quantity removalかredatingか区別不能、conservative coexistence維持

**#1573 weekday countdown**: `金曜日まであと何日？`next-occurrence arithmetic

**年末年始simulation全検証**: 大晦日当日/元日/leap day(2028-02-29)のcountdown/write/echo/inventory/year-aware validation全compose。chain訂正(redating×2→cancellation)全compose

bools 2473、全battery FULL GREEN、fallback audit 0/36 battery gate稼働中


## 2026-12-21 session arc #1575-#1576(冬至 write closure/verb-phrase countdown)

- **#1575 冬至 write-side registration(partial)**: `冬至にかぼちゃを食べた`inversion corruption closure。EVENT_TIME_WORDS+seasonal compound guard+冬(?!至)lookahead+year+holiday compound alternation。canonical verbatim(table無しdigit fabrication回避)。**plan-side honest-None維持は意図的**: astronomical変動でtable無しresolution=strengthening禁止。preflightで相互作用2件をbattery前検出(pin lesson 29/30運用実績)
- **#1576 verb-phrase countdown**: `映画を見るまであと何日？`coverage closure——object-topic-led lookupにを-marked verb phrase regex前置のみ。drop-wo形は境界曖昧で非対応維持
- **scan1540-1542 range-timed negative correction coexistence**: `先週/正月/冬至`timed memory+`やっぱり食べてない`でpositive原本生存+negative併存。correction pairing gateの`len(dates)==1/<=1`要件をmulti-date range eventが通過不能——3017のrange保守的設計直系。coexistence出力は矛盾expose=partial-truthfulでsilent誤resolutionより劣悪ではないと判断し**現状維持正直記録**。backlog: uniqueness-based gate再設計
- **issue #12 close**: fallback audit 0/36がbattery常設gate化完了。#11は軽量運用継続コメント
- battery333 FULL GREEN(bools 2474 false 4=環境baseline、fallback audit 0/36)

## arc: malformed-input validation + calendar computation closure(#1562-#1570、2026-12-21夜)

**malformed-input validation系列(#1562-#1564, #1566, #1570)**: write-ack lying prevention guard群——月1-12/doubledの/day-of-month validity(leap-aware)/hour 0-23/bare day 1-31/`だ`-euphony reduplicated verb(泳いだ泳いだ)/year-aware leap validation(2025年2月29日はnonexistentでreject)。全て「意味を持たない日付のverbatim storeはdateless noise memory化」の同class

**full-width digit scope-limited canonicalization(#1567)**: calendar position(月日年時、`時間`の時除く)のみtranslate——`１２月２５日に`inversion corruption closure。quantity(２時間等)のfull-width verbatim echoはdeliberate designと判明しblanket translateはmass echo migrationでcost過大——scope限定で両立(pin lesson 33)

**calendar computation closure(#1568/#1569)**: `クリスマスは何曜日？`が去年の曜日を答えるcalendar lie修正(bare holiday質問はfuture-directed)。`正月は何曜日？`range-span回答(金曜〜日曜)——ただし**>=7日spanは自明tautologyなのでcan't-answer pin維持**(battery328が`先週は何曜日？`pin衝突検出、revertではなく精緻化で両立)

**issue対応(towakey #11/#12)**: pin registry初版(`docs/pin-registry.md`、family別索引)とneural fallback audit(`results/fallback_audit.py`、memory-domain 36入力baseline 0件)を実装しbattery chainに組込み。preflight運用は#1569で初実践

**重要defer(scan1494-1497)**: plan redating訂正のfallback coexistence matrix——explicit予定marker入力(`いや、来週映画を見る予定`)とrange語target(`いや、正月に見る`)でcorrection認識不発→独立write化し原本残存+object喪失。verb-only非range形(`いや、来週見る`)は正解。pin-dense correction machineryのため専arc必要

bools 2469、全battery FULL GREEN(環境baseline false 4のみ)、fallback audit 0/36。


## arc: year+holiday/tense-gate/when-query/cancellation closure(#1545-#1560、2026-12-21後半)

**year+holiday compound closure(#1553)**: `去年のクリスマスにケーキを食べた`のinversion corruption(write-ack lying)をexact digit-date canonicalizationで根治——year word明示でdirectional ambiguity不在。write/echo/verification/inventory/redating訂正全compose

**explicit-future past-tense write gate(#1554/#1555)**: `来年ケーキを食べた`等のtense-lie writeがis_future_time_word lexical gateのdigit-date/year複合blind spotで素通りしていたsystematic holeをsemantic拡張でclosure。battery315がgame1486 regression(`来年の抱負決めた`genitive object)検出——time extraction誤抽出のlatent無害化(concat再構成)がgate強化でfatal化した典型。topic`の`始まりgenitive signature exemptionを9 gate site uniform適用で両立(pin lesson 31: shared分類関数拡張はgenitive probe必須)

**plan when-query(#1556 negative result+#1557)**: infix non-past(`映画いつ見る？`)は`猫はいつ来る？`pinned deliberate can't-answerと構造識別不能で全revert(pin lesson 32: exclusion comment引用例はfixture化されている)。inverted object-marked形(`映画を見るのはいつ？`)はgeneric non-interferenceでpin無傷開通——bare-topic fallbackがplan dated surfaceをtruthful echo

**cancellation matrix uniform closure(#1558-#1560)**: は-insertion negative cancellation(`いや、実家には帰らない`)——①particle後optionalは非対応 ②greedy topic capture誤partition(`実家に`+`は`)の二重bugをlazy化で修正。nominal cancel`のは`variantをintransitive/suru/movement frameにuniform追加(drop-wo既対応)。bare negativeのprefix要求はconservative pinned designと確認

**seasonal edge verification**: 正月当日`正月まであと何日？`→「正月は今です」、クリスマス当日→「クリスマスは今日です」、Jan2 simulation正月span containment全正解

**残defer**: infixは無しplan when-query(dispatcher interception層)、`のはいつ？`wo-drop inverted、`来年のクリスマスまであと何日？`countdown(marginal)、`12月31日そばを食べる予定でした`のfuture-plan-in-past-span rendering(既知design tension)、`来週のはやめた`time-qualified marginal shapes

bools 2459、全battery FULL GREEN(環境baseline false 4のみ)、parse速度0.4-1.4ms CPU実用性維持。

## arc: month/holiday/directional closure(#1521-#1544、2026-12-21)

**month arc完結(#1522-#1530, #1534)**: store-time month range assignment(`3月に映画を見た`→month span)、containment semantics(memory range⊆query spanのみverify——overlapはstrengtheningで禁止)、月inventory(`12月に何した？`)、bare`N月に`plan登録(に必須でfusion pin両立)、year-qualified month(`2025年5月`)。countdown完成(`正月まであと11〜13日`range-span回答)

**timeless plan closure(#1531-#1533)**: pin#181はbare辞書形のみ対象——`予定`マーカーはplan宣言そのもので曖昧性不在。write/verification/inventory/cancellation/訂正/multi-plan coexistence全compose

**fixed-holiday canonicalization uniform closure(#1537-#1540)**: 元日/元旦/バレンタイン/ホワイトデー/ハロウィンをdigit-date rewrite uniform design(canonical_time_word)に登録——に-marked writeのdate格納全死亡latent bug(canonical に-dropとcompound guard衝突)をuniform化で根治。pin lesson 30: 局所hack前に既存class全例のcanonicalize経路をprobe

**directional month closure(#1542-#1544)**: future month query forward shift(`1月に何する？`→next January)、year-word+month compound(`来年の5月に`)月精度、write-side future range direction。**最重要lesson**: directional inference変更はwrite/read両側同時監査必須——#1542(query側のみ)でgame1528/1529即検出、batteryの防御価値実証

**residue corruption closure(#1535/#1536)**: 月登録の副作用——`12月ごろに/の初めに/半ばに/すぎに/末ごろに`がjunk topic write-ack lying化。pin lesson 29連鎖: time word登録後は月+全suffix形probe必須

**残defer(scan1373/1380記録)**: `去年の正月`複合prefix(年精度のみ)、年明け/新年/年始 vague span非登録、future/month count query filter未適用(extra-info非lying)、timeless writeのweek inventory非到達(design通り)、曜日query coverage(`Xたの何曜日？`honest gap)

bools 2444、全battery FULL GREEN(環境baseline false 4のみ: current_week_exact/range_date_exact/game717/game797)、parse速度CPU実用性維持。


## arc: meta-conversation/calendar/seasonal closure(#1497-#1512、2026-12-21)

scan 1289-1316に基づく4系統のclosure:

**meta-conversation(#1497-#1499, #1504)**: discourse confirmation(`本当？`/`マジ？`/`そうなの？`/`覚えてる？`)とrepeat request(`もう一回`)をwrite-adjacent memory re-echoで truthful応答化。quotative confirmation(`泳いだって本当？`/`んだって？`)もrewriteでverification routing。hearsay writeはpin整合で正しくno-store。

**calendar/clock self-knowledge(#1500-#1502)**: `今日何日？`/`今年何年？`/`今何時？`等systemが構造上知っている情報のfactual lying-by-denialをpure calendar arithmeticでclosure。fixed-holiday countdown(`クリスマスまであと何日？`)はabsolute_date_for_time中央resolverのholiday map。naninichi rewrite誤捕捉の2層root発見。

**time+に scramble root fix(#1503/#1506)**: `週末にそば食べた`→`先週そばを末に食べた`garbage corruption(日本語最頻度形)をguardからroot fixへ。機構: digit-dateはtime pattern内でtrailingに消費、EVENT_TIME_WORDSは非消費——hiragana objectのstrandedに mis-segment。wrapper retry(original優先)でsurface churn皆無coverage化。pin lesson 26(canonical orderはframe非一様)/27(retryはpinned rejectionをresurrectしうる)。

**seasonal closure(#1507-#1510)**: クリスマス/イブ registration(大晦日pattern——backward year inference`361日前`正解)+canonicalized-holiday verification(pre-existing uniform class)+query-side time+に strip+bare-週末 query resolution(`週末何した？`開通)。

**month arc backlog**: year/month-scope inventory集約(`今年何した？`)、bare month登録、wh-inventory by month——coverage級。#1511でmonth-fusion junk topic(`12月そば`)はguard済み。
- #1513-#1519: read-path guard+#1514 rewrite ordering+#1515正月横展開+#1516来年plan+#1517来年こそ+#1519年末negative result(revert——pin-dense deliberate非登録、memory lesson記録)。**query-parity arc次回候補**: christmas-compound exact verification不到達はtopic extraction chainがleading time wordをraw regexでstripするdispatcher interceptionが有力——ハロウィンcompoundは完璧に動くためchristmas固有はcanonicalization絡みで確定。parse/indexing/flat comparison全て正解確認済み、残りはdispatcher routing層のみ
- #1512 christmas-compound guard: `クリスマスプレゼント/ケーキ/ツリー`等のlexicalized compoundがtime extractionでstrengthening corruption化していたのをsentinel mask parseでclosure。query側exact verification parityは深arc backlog(scan 1318で正月/年末compoundにも同class横展開確認——#1513候補)

bools 2411+、全battery FULL GREEN(環境baseline false 4のみ)、parse速度0.4-4.8ms CPU実用性維持。


## 2026-12-21 arc2 (#1491-#1495): fuzzy-range computation query完結

- #1491 正月 verbatim fuzzy plan——time_range三が日+future classification+directional ambiguity exemption(bare weekday同型)。surfaceはverbatim、strengthening無し
- #1492 fuzzy-plan range countdown——`実家まであと11〜13日です`range-span回答(vagueness保持、collapseはstrengtheningで却下)
- #1493 fuzzy-past range days-since mirror——`1〜2日ぶりです`。inherently-past words のみscope
- #1494 fuzzy-range weekday span——`金曜〜日曜日です`。computation query家族(countdown/days-since/weekday)のfuzzy-range対応完結、全てrange-span truthful design統一
- #1495 ultra-casual contraction`泳いだん？`rewrite

設計検証: hedged入力(気がする/かも等)は全honest-None——strengthening拒否の正しいtruthful動作。残defer: 年末/年始bare plan(pin-dense)、ごろ-family range(range恣意性でtruthful精度劣化)、copula companion(#1419 pinned)、backward year inference(正月past days-since)

## 2026-12-21 arc (#1484-#1490): 年末seasonal+marginal queue closure

- #1485 正月/お正月 EVENT_TIME_WORDS登録——`正月に実家に帰った`truthful verbatim開通。**重要設計判断**: `正月→1月1日`resolutionはstrengthening(user発言より強い主張)でtruthful echo違反——canonicalization全revert。fuzzy timeはverbatim保持が設計(週末precedent)。game559 holiday pin flip——stripの目的はgarbage防止で手段に過ぎず、registrationは厳密に上位のtruthful実現
- #1486 genitive future-time arrangement capture修正——`来年の抱負決めた`が`決める予定`に意味反転していた。arranged-future frameでtopic`の`始まりはconversion不発
- #1487 amount+object no-の fusion write-ack lying——`10万円ボーナスもらった`がtopic融合でquery到達不能。digit amount+katakana followerにの挿入。pin自爆2件記録: kanji-leading動詞(払)衝突、混合script(ガス代)lookahead罠——**pin lesson 25: 金額挿入系はpayment家族probe必須、和文compoundは漢字込みcharset**
- #1488 vague/zero-date time redating——`正月`+`いや、おととい`でduplication corruption。redating両arm`==1`→`<=1`緩和(#1400同型残件)
- #1489 countdown variants——`あと何日ぐらい/くらい/どれくらい`regex widening
- #1490 `Xた日いつ？`day-nominalized when-query rewrite(た|だ両対応——euphony-class probe教訓再確認)

残defer: 正月plan coverage(strict-future pin-dense)、冬休みは-form(pin2件)、past clock query(honest can't-answer)、`Xたの何曜日？`composition、漢字object金額fusion(円年賀状——動詞衝突回避優先)

## 最新状態(2026-12-20、#1404時点)

**scan飽和状態**: write/query/correction空間のcorruption scanは事実上飽和——daily-routine/transportation/modern-work/social/household/emotion/health/seasonal/time-expressionの全veinでcorrectかhonest-None。時制表現arc(#1394-#1402)でago-time/vague-era/nostalgic anchor全family closure。残件は全てdesign級(下記backlog)かmarginal(`買い出しに行った`等の稀shape)。CPU性能: parse 0.5ms/input、wh-query 68ms/120 events維持。environmental test artifact: 日曜/年末はsuruneg×2/game717/game1019/game1020のfalse 5がbaseline(日付依存、regressionではない)

以下backlogは#990時点のもの——その後のclosure状況は箇条書き(#1391以降)を参照


- ~~manner/counter correction lifecycle~~ **#1410/#1411でclosure済み**(残: write側manner+quantity composite honest-None、回correction)
- 忘れ/間違え bare compound: `やり忘れた`→`やりを忘れた`broken surfaceは残存corruptionだが、bare registrationはnon-occurrence polarity設計(game838/839pin: plain queryはtruthfulに否定する必要——intransitive登録経路はpolarity非対応)と衝突するため単純flip不可。修正はpolarity-aware query設計込みのdesign級
- third-person subject person-indexing gap: `母が泳いだ`/`彼が読んだ`は泳ぎ/漫画keyのみで`母の経験は？`が届かない(pre-existing systematic、object/intransitive両方)。first-person中心memoryの設計的境界の可能性もあるがwrite-ack lying判定は未整理(scan 330)
- や/とか companion-fusion corruption: `母や父と泳いだ`→`母やを父と泳いだ`、`母とか泳いだ`→`かを母と泳いだ`nonsense(scan 324)。稀shapeで優先度低だがdrop-wo companion/topic分割のparticle終端guard未カバーが構造原因——`母とか行った`はkey`か`junkのwrite-ack lying
- ~~verb-change correction corruption~~ **#1276/#1405/#1406でclosure済み**(same-object/vague-time含む)。残: composite original+full-form companion訂正(scan 1151発見——fragment形は動作、design級)
- companion-led pinned-compound residual: 登録済みcompound(`母と食べ切った`/`母と見直した`等)はintransitive+adjunct extractionで正解parse開通済み(#1258時点probe確認)。残件はpin非登録compoundのみ——`母と泳ぎ切った`→`泳ぎを母と切った`ren'yo mangle(bare`泳ぎ切った`はpinned rejectionなのでcompanion-ledもhonest-None化が望ましいが稀shape)。companion group発火時のguard design級
- registered stem-compound correction lifecycle: 検証済み開通(#1229 scan 307)——`昨日読み直した`+`いや、見直した`でkey`見`にreplace・query正答。cancellation(`いや、読み続けていない`)はhonest-None coverage gap
- (partial-resolved #1325) ongoing-state coverage gap: stable-state verb(飼/住/働/通/持/知)のwrite coverageは#1325で開通。残件: open-class progressive(`映画を見てる`等transient——stale echo truthfulness設計で意図的closedのまま)、state終了訂正(`いや、もう飼ってない`——correction machineryにstate支持なし)、state query variants
- backlog: duplicate-write count inflation——同一 canonical の再 write は write_experience_event で count increment される設計(repetition counting、count suite が依存)だが、casual variant 再報告(`見たわ`/`見たの`/`見たんだ` で4回 inflate 実証)は re-report であり repetition ではない——discourse-aware re-report detection(近接再言及は強調)が必要な design-level。`3時間2回` duration+count fusion surface の nonsense 化も同根
- backlog: arrangement write semantics——`明日美容院予約入れた` は composite topic `美容院予約` 融合+canonical `を入れる予定` plan-inversion(past completion の arrangement が plan-to-book 化)。真の意味は「明日美容院の予定がある」だが arrangement frame の設計限界。`明日映画見た` 等の一般 future+past mismatch は guard 済みで本件は arrangement 動詞のみ——design-level
- backlog: desire/nakya correction residual——`いや、パンを食べたい`/`いや、泳がなきゃ`で新規writeは保存されるが撤回対象desire/nakya writeが生存するack-without-effect残件(time prefix無しsurfaceにevent retraction machineryが届かない、scan 145確認、設計級)
- backlog: zuni訂正のverb変更変種(`いや、雑誌を読まずに寝た`で原本生存+独立write併存のcorrection-ack without effect)——same-verb object substitutionは#1120 closure、verb変更は全撤去+再write設計が必要
- note: 三人称 subject object-write(`母がカレー作った`→`カレーを母が作った`)は文法的に valid で truthfulness 維持と判定し非 corruption。excess-form plain entailment は #1006 で closure
- backlog: te-ki positive exact は `買ってきた`→`買った` collapse により plain positive と区別できない。objectless non-motion te-ki(`読んできませんでした` 等)は honest fallback、activity noun/object-purpose ambiguity の closed guard 外 residual。potential は short positive achievement forms のみ closure で、negative potential/full `られる`/取れた・入れた lexical ambiguity は残る。length quantity unit は #1022 closure、positive-to-positive quantity correction は intransitive full-action+bare replacement closure、negative length quantity exact/correction は intransitive closure。object full-action quantity correction は #1026 closure、movement quantity は intransitive frame 経由で既存 closure、objectless suru full-action quantity correction は #1027 closure、full-action occurrence-count correction は #1028 closure、count-first dual-suru corruption は #1029 closure、objectless count+する/やった correction/standalone corruption は #1030-#1031 closure、time/adjunct付き objectless count correction は #1032 closure、multi-kanji count は #1033 closure、fullwidth occurrence count は #1034 closure、multi-kanji/fullwidth length quantity は #1035 closure、objectless suru length quantity/full-action correction は #1036 closure。person recall truncation設計、chain surface内のloc抽出(要clause分割)、chain second-clause volitional/negativeのcount/date semantics、夕方/夜時間語reject、たり memoryへのplain query entailment(object frame共通)、count lifecycle根本(surface化石count rewrite設計——#1072で実害解消済み)、intransitive/suru positive query quantity leniency再評価、pre-object counter ambiguity は残る。negative count correction/count inverse/object negative adjunct entailmentは#1071でclosure確認済み
- #1416: counter registration batch(セット/ラウンド/周回/ゲーム)+強 approximant strip——`2セット泳いだ`inversion nonsense closure。
- #1473: person-listing particle corruption closure——`母とか泳いだ`/`母や父と泳いだ`junk topic write-ack lying。companion lookahead+entry guard。pin lesson 27: particle-adjacency lookaheadはhiragana-leading verb stem(やり直す等)と衝突——`や`側除外で両立
- #1474: countdown query reachability——`Xは何日？`normalization(naninichi)がcountdown形をmangleしexplicit-date countdownすらdead codeだった(probe-coverage trap)。`あと`guard+topic-led memory countdown新設——純粋算術でtruthful by construction
- #1475/#1476/#1477: memory-led computation family——weekday query(`遠征は何曜日？`)、recency-superlative when-query(`最後に泳いだのいつ？`)、days-since(`泳いだのいつぶり？`)——全てmemory lookup+純粋算術でtruthful by construction。perf無退行(5.8-6.9ms/query@120events)
- #1478: date-specified cancellation closure——`12月24日の遠征はやめた`がwrite path落下でpseudo-event fabricationしていたcorrection。date strip+filterでdisambiguation無償開通、wrong-dateはentry guardでhonest-None。fixture design lesson: 一意topic+動的date(today+N)必須——game1474/1475/1478 dynamic化済み
- #1479-#1483: redating casual ellipsis(`いや、30日に変更`)、filler拡張(あのさ/あのね——pin lesson 28: demonstrative filler stripはcomma mandatory)、inventory particle-less query、indefinite-companion(`誰かと泳いだ？`echo philosophy strip)、**fact-valued countdown**(`誕生日まであと何日？`——fact annual recurrence計算、computation family最大のcoverage gap closure)、days-since variants(何日ぶり/どれくらいぶり)
- #1432-#1440: plan訂正空間closure——future target correction arm(adjunct substitution composite segment-wise/object replacement/time redating/movement rekey)、verb/quantity change、polite masu入力、は-topic particle、実は filler(write-ack lying corruption)、bare weekend cancellation resolution
- #1435/#1439: timeless future wh queries(`誰と泳ぐ？`)——pin lesson 24: `parse_X is None` assertはownership routing設計そのもの。parse_time_query scan-all sentinel設計
- 残design級: composite future verification leniency(#1441 patch ready)、exact-composite verification、time-carrying cancellation(timeless動作)、obj-plan verb-change
- #1425-#1431: manner correction closure — particle-less manner substitution/addition/object extension/degree reclassification; #1428/#1429 negative result reverted (pin lesson 23: quantity+adjunct simultaneous change is pinned coexistence)
- #1427: solo correction — anti-companion alignment semantics
- correction空間closure: 自然言語入力でcompanion/place/destination/means/manner/quantity/time訂正が全compose——残件はpinned coexistence(quantity+adjunct同時変化)/honest-None(plan/negative target)のみ
- #1418: count-unit correction dead zone closure (セット/ラウンド/周回/ゲーム) + latent 回-guard narrowing
- #1419: companion-fragment object-replace guard — `いや、父とだった` nonsense corruption closure
- #1420/#1421/#1422/#1423: composite-adjunct correction corruption closure — segment-wise substitution family (bare companion fusion + restate destination/place drop × 3 arms)
- #1417: eval boundary fusion closure——かった-family compound eval lexicon登録+copula_state na-eval re-splitに大変追加。
- #1414: X-movement/occurrence compound garbling guard——`立ち寄った`→`立ちに寄った`nonsense class。occurrence frameにguard欠落を発見しframe追加+登録でuniform honest-None化。
- #1415: comma-less vocative opener strip(`ねえ`/`あのね`/`なあ`)——query topic fusion denial closure。game723 comma-pinはsingle-char family向けで無衝突。
- #1413: try-form てみた/でみた strip——write gap+correction pairing corruption+query denialを1 normalizationでclosure。teきた/teおいたと同じentailment contract。negative/future/conditional非strip維持。
- #1412: game1035 pin deliberate flip——battery186 regressionのrootは`二十個`non-match static assertion only。#1411 count machineryは全正解、旧pin(count未対応時代の設計)を意図的flip。
- #1411: **count-class correction closure——manner/counter backlog完全closure**。strict same-unit、回除外、cross-class rewriteは`いや`licenseで受容
- #1410: **manner quantity correction lifecycle closure**(split_event_action_quantity manner peel——design級backlog半分)。write側compositeは単一slot構造でhonest-None維持(別item)
- #1409: composite-adjunct destination rekey——#1408 gateの一般化(末尾に/へ noun抽出)
- #1408: movement destination restatement rekey——統合simulation発見のquery-side lying closure
- #1407: pure-surface extraction memoizeでcorrection parse 16.6→6.2ms(63%削減)。stateful関数は意図的除外
- #1406: vague-time mv/xo verb-change closure(#1400 class完結——`==1`残存2箇所緩和)。time-carrying verb-change input(`いや、昨日走った`)併存は曖昧性defer
- #1405: **same-object verb-change closure——episodic verb-change space完全closure**。game1300 deferral noteは#1276 license以前のものでestablished designと整合。残correction design級はeval-intervened companion(structural)のみ
- #1401: nostalgic composite anchors(`去年の今ごろ`等)——pattern-shaped composite追加。alternation ordering教訓(compositeはbare wordより前)+wrong-site anchor教訓
- #1402: `年末年始に`strip半分drop corruption——longest-first+`年末(?!年始)`backtrack guard
- #1400: vague-time verb-change correction closure——`子供の頃泳いだ`+`いや、走った`のack-without-effect closure。correction pairing gate `==1`→`<=1`(zero dates=unambiguous undated instance)。bonus: bare timeless write訂正も開通。redate armsは`==1`維持
- #1399: 昼間/夜間 bare lead+holiday`〜中に` corruption closure——daypart canonicalization乗せ+中にstrip。`昼間に` delimited formはhonest-None documented gap
- #1397: approximate ago-forms(`くらい前`/`ほど前`/`ぐらい前`)——game753 pinned strip哲学でclosure、kanji numeral compose(battery173 false5=日曜baseline完全一致で実質green)
- #1398: vague/era time words(昔々/大昔/子供の頃/若い頃/学生時代/少し前等9語)——nostalgic高頻度語彙のinversion/fused-key corruptionをregistration-only closure。bare昔はcompound collisionで意図除外
- #1391: bare stem-compound corruption closure(やり/食べ/見/寝/買い/作り/使い+間違えtail)——guard stem/tail拡張(battery167 green)
- #1394: ago-duration time words(週間前/ヶ月前/年前/半年前)——inversion corruption closure、calendar-exact resolution。注: 日曜/年末は追加環境artifact(明日=来週ISO週崩壊、15日後=1/4雪衝突)で false set変動するが regressionではない
- #1396: chain restatement correction closure——design級backlog解消(same-final-clause full replacement、object-led chainも開通、battery172 green)
- #1395: intra-day ago(時間前/分前)datetime-exact resolution(battery171 false5=日曜環境artifact baseline完全一致で実質green)
- #1393: wh-query CPU-practicality修正——120events 8057ms→68ms(100x)extraction memoize。残topic_for_event O(n²)はindex依存でcache不可
- #1392: stem-compound tail guard extension(逃し/かけ/残し)——同型systematic corruption 26件closure、object idiom無傷(battery168 green)
- #1390: future movement-object chain corruption closure——`明日計測館に行って映画を見る`がchain parser future reject後にfallthrough mangling(`行って映画`junk key+nonsense surface)していたcorruption closure。regex future拡張+予定canonical+final-clause plan entailment(をboundary、pin lesson 21)。intransitive final future chain(`行って泳ぐ`)はhonest-None維持(reverse-derivation不可能で設計級)。battery165 green
- #1389: bare progressive query scan——`見ていた？`/`泳いでた？`same-aspect queryがprogressive memoryに届かなかったgap closure(query progressive形時のみte-variant+progressive tail scan、plain query aspect pin無傷)。contracted/uncontracted cross-formはte-stem homograph真ambiguityで境界
- #1387: chain-initial movement where-query——`計測館に行って泳いだ`の`どこに行った？`denial closure(scan-all regex終端anchor拡張+tense-safe future exclude)。#1388: scan prefix prefilter(性能——variant拡大の3倍cost抑制、mixed data 12.6ms/120events)
- #1383: negative-chain verification entailment——`見なくて寝た`の`見なかった？`verification全register開通(a-stem規則生成、negative marker自体がpolarity self-evidentでgate不要)
- #1384: negative write year-less absolute date——`12月15日に見なかった`write gate past-directed受入(pinned weekday armのbenefit-of-doubtと同設計)
- #1385: contraction canonicalization(`見ちゃって`→te-form normalize、write側正規化でdownstream全無償compose)
- #1386: aspectual compound entailment——`見始めた`/`見終わった`/`泳ぎ続けた`のplain query misleading denial closure(終わるgodan両base overgenerate)。bare intransitive aspectual writeはhonest-None境界。fixture assertion bug(denial文含有char判定)をbattery160検出修正
- #1382: year-less absolute-date yes/no query——`12月15日に見た？`がfuture-past guardに食われverbatim repeatすらdenialしていた構造gap closure(weekday pinned arm同様のbenefit-of-doubt、year指定はstrict維持)。time-frame listingは旧来開通、yes/noのみのgapだった。battery155検証中。
- #1381: future te-chain plan entailment——`明日映画を見て寝る`→`見る？`/`寝る？`のplan false denial closure。te-variant scan(query verb stem逆生成)+object branch endswith acceptance(clause boundary guard——思い出すcompound collision、pin lesson 21)。polite-masu stem strip含む。battery154 green。
- #1380: negative-chain first-clause echo parity——`映画を見なくて寝た`→`見た？`のno-memory lying closure(a-stem規則生成、#1370 principle 6連鎖応用)。objectless intransitive negative chain writeはhonest-None境界。fixture事故(save/restore pattern違反でbattery150/152無効化)を検出修復しbattery154で正式validate。
- #1379-fix: roundtrip-compound guard——battery148がgame1020 regression検出（te-ki roundtripはpinned #1019 exact compound design）。TE_CHAIN_PROGRESSIVE_TAILSにroundtrip開始子こ/き/く/行追加で両立、scan側inline literalをconstant参照に同期。pin lesson 20。
- #1379: explicit-time chain query date verification——`一昨日見た？`がdated chain memoryにhonest-unknownだったscan 822 gap closure。bare_time_ok date intersection検証をte-chain/nagara両pathに追加。
- #1378: nagara従属節entailment——`走りながら聞いた`→`走った？`開通。#1370 forward-generation principleの5連鎖応用。euphonic baseからの逆向きstem推定（っ/ん/い尾）+stemそのもののovergenerate。
- #1377: te-chain第一clause entailment——`映画を見て寝た`→`見た？`のsystematic misleading denialをclosure。た-form capture（読ん/見）とte-formのeuphonic base共有でcapture直接生成、い-final voicing曖昧はovergenerate。3-clause/companion/place/duration chain全compose。
- #1375-#1376: negative echo parity closure——generative negative/positive pairs(第4のclosed-lexicon病、EVENT_INTRANSITIVE全1570keys導出)+ichidan overgeneration+compound guard。`釣った？`post-cancel negative echo達成、全動詞parity。object/intransitive/movement全frame negative echo compose。残境界は全てhonest設計(occurrence negative machinery不存在、range-time cancellation day-precision)。battery144/145 green。ai-chat id1221。
- #1373-#1374: colloquial te-negative cancellation closure(`いや、釣ってない`のcorrupted stem corruption——って/んで30動詞table+いて/いでdeterministic regex、してはsuru衝突pin)+scan fallback negative-stem variants(misleading denial→honest unknown化、negative echo理想はmatcher設計級backlog)。battery142 green。polarity flip chain双方向compose確認。ai-chat id1220。
- #1371-#1372: bare-query reverse extraction——EVENT_INTRANSITIVE_ACTION_TOPICSはquery逆引き表。#1371で会った/撮った/開けた、#1372で38動詞76 forms bulk追加(scan 783のextraction gap 16/20をclosure)。scan fallbackがfragment-key lying classを無償治癒しているarchitectural観察。battery140/141 green。ai-chat id1219。
- #1370: godan bare-verb query coverage——forward euphony生成scanで`読んだ？`/`書いた？`/`帰った？`/`買った？`/`行った？`開通(reverse-mapping不可能はindex keyの話でforward generationはdeterministicと判明)。battery138 green(#1369 validated)。ai-chat id1217。
- #1369: desire wh-query variants(`何かしたい`/`明日何したい`)。battery137 green(#1368 validated——TOP backlog closure)。ai-chat id1216。
- #1368: **TOP design backlog closure**——bare-verb object query(`食べた？`/`見た？`)false denialをsurface substring scan fallbackで解消(ichidan/す-godan coverage、godan zero regression)。#1367 regressionはbattery135検出→曜日除外修正→battery136 green。ai-chat id1215。
- #1367: what-day fact query(`誕生日は何日？`)closure。battery134 green(#1366 validated)。scan 752-756 clean確認——query interface深く飽和、残件は全てdesign級/pinned zone。
- #1366: 平仮名time variant systematic junk-key corruption closure(こんや/せんげつ/せんしゅう/きょねん/ことし等——extraction+canonical_time_word mapping)+じゃなくて訂正prefix。battery133 green(#1365 validated)。
- #1365: ゆうべ time word登録(write-ack lying junk key corruption——#1189漢字のみで平仮名漏れ)+query emphasis endings(わよね)+formal のですか。battery132 green(#1364 validated)。
- #1363-#1364: explanatory/emphasis strip だ-ending pasts拡張+inverted 何時/何時ごろ+past-attributive experience query lying denial closure(`泳いだの経験は？`——canonical mirror false denial最悪形)。battery131 green。memory: input normalizationはquery-dispatch専用(write pathsは別変数)lesson記録。
- #1306: daypart connector形——`昨日の夜映画を見た`coverage化(day-scope canonical化設計に整合)。ai-chat #1306/id1191
- backlog: ASCII二重感嘆符`見た!!`honest-None——fullwidth`！！`はparseするがASCII double/mixedはwrapper何処かでreject。impl単体はparseするのでwrapper guard依存。honest-Noneでcorruptionではない(scan 576)
- (resolved scan 878): week-scope plan query partial recall——scan 571-w1のbacklogだが現行codeで再現せず(4件/chain混合共に全件正解)——plan path一連の修正で無償治癒。検証済みのため除去
- backlog: future-plan when-query false denial——`映画いつ見るの？`(non-past infix when-query)はline 14464/14530で"episodic when-queries are past-oriented"と意図的shadowingされるが、受け皿の"other paths"が実在せずplan存在時にfalse denial(scan 571-pq3)。timeless future parse(`映画を見る`)自体もunsupportedで、解決はfuture-plan query machinery設計込みのdesign級。pin`noise_substring_unknown_answer`(猫はいつ来る？unknown時honest)と整合する拡張は可能
- #1362: って-いつ strip+hiragana eval variants。#1361修正(battery127/128 regression経てlookbehind確定)。ai-chat id1214
- #1361: input-level confirmation strip(plan query `泳ぐよね/かな/っけ/でしょ？` closure)。ai-chat id1214
- #1360: movement verb batch(戻る/通う/登る/出掛ける)+inverted-wh(`Xのどこ/誰と/何回`)+何日に when-query。ai-chat id1214
- #1359: query confirmation/emphasis/tari closure(`だろ？`/`んか？`/`本当に`/`たりした？`等8形)。ai-chat id1214
- #1358: shimau voiced/polite contraction closure(write `でしまいました`系+query `泳いじゃった？`系)。ai-chat id1214
- #1357: query noise normalization(`っけ〜？`/double punctuation等4形closure)。ai-chat id1213
- #1356: wo-drop object interrogative(`何見た？`高頻度casual shape closure)。ai-chat id1212
- #1355: 何度 count interrogative normalization(`何度泳いだ？`closure)。ai-chat id1212
- #1354: eval-intervened verb-change correction(parallel verb-write pointer、scan 685三重corruption closure)。ai-chat id1211
- #1353: negative result全revert(infix when-query subject/destination ambiguity、pin lesson 15)
- #1352: day-recall imperative rewrite(`昨日のこと教えて`false denial closure、parse_time_query層)。ai-chat id1210
- #1351: verification confirmation-particle strip(`Xかな？`false denial closure、両極正解)。ai-chat id1210
- #1350: favorite を教えて query variant(FAVORITE_QUERY_RE拡張)。ai-chat id1210
- #1349: leading adjunct-wh future query strip(particle条件付き、game741 pin両立)。ai-chat id1209
- #1348: leading-いつ future when-query strip(false denial closure)。ai-chat id1209
- #1347: katakana time word canonicalization(`キノウ泳いだ`nonsense corruption closure)。ai-chat id1208
- #1346: imperative-request question mark normalization(`犬を教えて？`false denial closure)。ai-chat id1208
- #1345: clock suffix整合(`5時前に帰った`garbage key corruption closure——16箇所guard suffix統一)。ai-chat id1207
- #1343/#1344: solo-marker correction strip(`母と一人で`矛盾surface修正)+clock destinationless movement(`5時に帰った`coverage化、game698 pin維持)。ai-chat id1207
- #1342: multi-companion emission(write-ack lying by omission——`母と犬と`第二companion dropを全frame修正)。ai-chat id1207
- #1341: っぱなし activity-stem key化+ようになった fragment honest-None化(write-ack lying 2件closure)。ai-chat id1206
- #1340: explicit-topic eval verification query(`泳ぎは楽しかった？`fallback落下gap closure)+subject core pin化。polarity mismatch evasive fallbackはdesign backlog。ai-chat id1206
- #1339: pet companion(`犬と散歩した`coverage化)+subject core person-only分離(battery102 regression修正——animal companion≠animal subject)。ai-chat id1205
- #1338: progressive-polite future misclassification(`飼っています`plan echo化——event_is_futureのblanket ますtest修正)。ai-chat id1204
- #1337: eval query confirmation endings(`面白かったよね？`——scan 606統合simulation 16/16化)。ai-chat id1204
- #1336: よな confirmation particle(4 strip site一貫拡張)。ai-chat id1203
- #1335: emotion adjective lexicon拡張(寂/苦/悔/怖/面白——write+query mirror同期)。ai-chat id1203
- #1334: 何度も lead adverb strip(interrogative guard collateral修正)。ai-chat id1202
- #1333: timeless plan verification query(`歯医者の予定ある？`coverage化)。ai-chat id1202
- #1332: progressive verification query(partial——`飼ってる？`/`住んでる？`開通、`働いてる？`はdispatcher interception残件)。ai-chat id1202
- habitual-past progressive(`昔は泳いでいた`/`子供のころ`/`以前は`)はtime word未対応+habitual-past設計級でhonest-None(scan 615)
- #1331: eval reversal softening adverb(`いや、実はつまらなかった`coverage化)。ai-chat id1202
- #1330: bare eval verification query——write-side adjacencyのquery対称化(`面白かった？`→event+eval echo)。ai-chat id1202
- #1329: transfer/oversleep compound intransitive登録——`乗り過ご`fragment key corruption closure+5 shape coverage化。ai-chat id1201
- #1328: verb-only sky states(`昨日晴れた`/`曇った`)weather coverage。ai-chat id1201
- #1327: tense-coherence guard——future plan+past-tense訂正のincoherent rewrite遮断。ai-chat id1200
- #1326: bare cancellation write-ack lying closure。ai-chat id1200
- #1325: stable-state progressive write coverage化(curated state verb)。transient activity progressiveはstale echo truthfulness設計で意図的closed。ai-chat id1200
- #1324: degree adverb`一番`——`昨日一番泳いだ`のjunk surface corruptionをlexicon拡張でclosure(backlog消化)。ai-chat id1199
- #1323: demonstrative deletion——`あれは嘘`/`それ違う`の撤回形非対称をclosure。ai-chat id1199
- #1322: generic obligation verb-change訂正——#1321と同型のobligation空間closure。ai-chat #1321/#1322/id1198
- #1321: generic desire verb-change訂正——verb変更/frame跨ぎのdesire併存corruptionをgeneric armでclosure。ai-chat #1321/#1322/id1198
- #1320: cross-frame verb-change matrix completion——movement絡み全方向(m1/m2/m3)closureでverb-change matrix全frame pair完結。#1230 defer最終残件。ai-chat #1319/#1320/id1197
- #1319: object→intransitive verb-change訂正——#1318逆方向の対称closure。counter unit list不足で2 pin regressし拡張で両立(unit list中央化がbacklog)。ai-chat #1319/#1320/id1197
- #1318: cross-object verb-change訂正——#1230 deferの最後のsystematic corruption classをclosure(三重corruption——原本生存+date喪失+retract済み回答)。quantity/chain pin両立。ai-chat #1314-1318/id1196
- #1317: `何時に？`verb-less followup追加(1行lexicon)。ai-chat #1314-1318/id1196
- #1316: wh-object followup——`何を見たの？`がfallbackだった非対称をclosure(何を/なにを/何回/何時追加+suru guard)。ai-chat #1314-1318/id1196
- #1315: bare adjunct-only訂正——`いや、父と`が無効だった高頻度gapをclosure(replacement/intransitive/composite chain保持)。ai-chat #1314-1318/id1196
- #1314: scalar-fact-key restatement——`名前はタロウ`→`名前はジロウ`がadditive echo化していた意味論誤りをscalar key classで修正。ai-chat #1314-1318/id1196
- #1313: generic-fact bare-value訂正——`いや、58kg`/`いや、5月4日`が無効だった2層bug(tracking rot第3instance+date guard blanket reject)をclosure。ai-chat #1312/#1313/id1195
- #1312: superlative-lead favorite key——`一番好きな食べ物は寿司`のjunk key write-ack lying closure。ai-chat #1312/#1313/id1195
- backlog: topic-led訂正routing——`昨日の映画、本当は見てない`が無効(scan 549 y1)。bare形は開通済みだがtopic指定でmulti-event contextのdiscriminationができる高価値shape。設計級
- backlog: quantity/counter unit list中央化——correction guard各所が個別listを持ち部分一致が横断regression源(#1319で実害)。constant化refactoring級
- backlog: solo訂正`いや、一人で`——companion削除意味論でquantity guard(一人=数量)と衝突しhonest-None(scan 542 i2)。companion deletion型の新correction kind設計が必要でminor
- backlog: synonym fragmentation——objectless`買った`はkey`買い`で`買い物の経験は？`にdeny(scan 540)。surface-stem keyingの構造的制限(泳ぎ/水泳等同義語全般)。synonym normalizationはpiecemeal修正不可でdesign級
- backlog: uncertainty-qualified memory——`明日雨かもしれない`/`らしい`/`と思う`/`みたい`が全てhonest-None(scan 537/538)。epistemic qualifier付き保存+query surface設計が必要。天気/予定は高頻度で最大級のcoverage gap。truthfulだが無力
- backlog: stative ongoing facts——`猫を飼ってる`/`車を持ってる`/`東京に住んでる`がhonest-None(scan 535)。durable stateはepisodic frameに乗らずfact systemにもkey設計が無い。高頻度classでdesign級
- (resolved #1324) `一番泳いだ`degree adverb——lexicon拡張でclosure。tradeoff: `一番を取った`legit object useはhonest-None化(元defer判断通りrareで許容、corruptionではない)
- #1311: scalar measurement restatement——`体重は60kg`+`58kg`併存をreplacement化(measurementはscalar、favorites additive無傷)。ai-chat #1311/id1194
- #1310: obligation register variants——`ないとダメ`/`ねば(ならない)`のhonest-None coverage gapを意味同一collapseでclosure。ai-chat #1310/id1194
- #1309: godan ぐ-verb contraction——`泳いじゃった`のhonest-None coverage gap(intransitive側のみinconsistency)を正規化1行でclosure。ai-chat #1309/id1193
- #1308: time+verb-only訂正——`いや、先週見た`/`いや、12月11日に見た`のobject暗黒省略形が原本生存+junk write化していたcorrection-ack without effect closure(scan 489/500で2度観測の高頻度形)。ai-chat #1308/id1192
- backlog: meeting-verb ni-drop`友達会った`——ni-drop frame action list(行く/来る/帰る等)に会うが無い構造。追加は`出会った`inversion(`出に会った`)と衝突しguard登録も必要で中complexity。honest-Noneでcorruptionではない(scan 555)
- backlog: desire completion supersede——`映画を見たい`+`映画を見た`でdesire/event併存。obligation(#1288/1289)はsupersede済みだが、desireは完了後も持続しうる(再視聴可能な欲求)ため意味論暧昧性でdefer。scan 511で両variant確認
- backlog: mixed-time te-chain——`昨日泳いで今日走った`のper-clause time chainはhonest-None non-storage。clause分割+個別time付与のmulti-write設計が必要。scan 497で発見
- #1307: date-noun object-replace guard——`いや、11日だった`でmemory全corruption(`12月10日11日を見た` junk)をhonest-None化。同時にgame1302長期失敗がfixture aliasing artifactと判明し解決(サーバーは正しかった)。ai-chat #1307/id1191
- #1306: daypart-connector形——**negative result全revert**。pinned bare daypart rejectionの直接違反だった(夜空/夜ご飯 compound衝突、battery78がpin flip+meal regression検出)。pin lesson 11回目。ai-chat #1306/id1191+訂正id1192
- #1305: write-turn canonical tracking——eval polarity inversion(`いや、つまらなかった`)開通。raw input再parse依存のcross-request trackingは全て腐る構造教訓。ai-chat #1305/id1190
- #1304: correction chain write-turn tracking——query介在verb-change chainの原本生存closure(rewritten surfaceをwrite-turn pointer化)。ai-chat #1304/id1190
- #1303: bare plan object訂正——`いや、ドラマを見る予定`(time無し)が原本生存するcorrection-ack without effect closure。ai-chat #1303/id1190
- #1302: bare weekday deadline——`金曜までに出さなきゃ`の`金曜にまでに`corrupt echo closure(3層: insertion guard+frame-local受理+stem extraction mirror)。ai-chat #1302/id1189
- #1301: fact forgetting repair——`を忘れて`の三重corruption(嘘応答+junk key write+connector吞み込み)closure。ai-chat #1301/id1188
- #1300: object nakya verb-change訂正——`いや、レポートを読まなきゃ`開通(episodic verb-changeは両立し得るためdefer維持、obligationはreplacement)。ai-chat #1300/id1188
- #1299: object desire訂正revival——#1284 armがintransitive gate内でdead machineryだったのをobject path移設+adjunct variant(`いや、映画館で見たい`)開通。ai-chat #1299/id1187
- #1298: deadline obligation supersede——`明日までに`付きobligationがcompletion後も生存するstale lying closure(までにresidue strip)。ai-chat #1298/id1187
- #1297: fact replacement preemption——`いや、寿司じゃなくてうどん`のgarbage value corruption修正(reorder: specific before general)。ai-chat #1297/id1186
- #1296: copula-less bare fact訂正——`いや、赤`のcorrection-ack-without-effect closure(verb-ending除外でevent訂正と両立)。ai-chat #1296/id1186
- #1295: fact verification repair——`XはYだっけ？`の二重corruption(正しい値でいいえと答えるlying inversion+favorite key全unanswered+user:prefix surface leak)をclosure。ai-chat #1295/id1186
- #1294: obligation release bare+variant——`歩かなくてよくなった`開通でobligation lifecycle全方向closure(bare releaseはpre-existingで全deadだった)。ai-chat #1294/id1186
- #1293: timed desire cancellation——`明日泳ぎたい`+`泳ぎたくない`開通。obligation release(`なくてよくなった`)は残件。ai-chat #1293/id1186
- #1292: desire listing query variant——`何したい？`のgarbage fallback closure。ai-chat #1292/id1186
- #1291: obligation stem correction——`いや、走らなきゃ`開通でdesire/obligation correction lifecycle全方向closure。ai-chat #1291/id1186
- #1289/#1290: ichidan obligation completion supersede+たくなくなった cancellation variant。ai-chat #1289/idXXX
- #1287/#1288: nakya stem lexicon拡張+bare intransitive obligation completion supersede——`泳がなきゃ`+`泳いだ`のstale-obligation lying closure。ai-chat #1287/idXXX
- #1286: desire stem lexicon拡張——歩き/休み/笑い等9 stem追加でdesire write coverage closure、chain訂正e2e開通。ai-chat #1286/id1186
- #1285: correction-ecosystem preemption repairs——#1278 bridgeが暴露したlatent 4件(bare eval誤帰属/いやー間投詞/contraction object_replace/verb-change preemption)をclosure。全pin回復。ai-chat #1285/id1185
- #1284: object desire object correction——same-verb object変更開通でdesire correction space全方向closure。ai-chat #1284/id1185
- #1283: movement desire destination correction——`沖縄に行きたい`+`いや、京都に行きたい`の両方併存closure。object desire同時変更はdefer backlog。ai-chat #1283/id1185
- #1282: desire cancellation——`やっぱり泳ぎたくない`でwish retract開通。desire lifecycle(write/query/correction/cancellation)closure。ai-chat #1282/id1185
- #1281: obligation completion supersede revival——canonical`を`残留でstem`を買`抽出になりsupersede全体deadだったlatent bugを1行修正で復活。scan453残件全closure。ai-chat #1281/id1185
- #1280: desire correction pairing——scan453残件`泳ぎたい`+`いや、走りたい`両方併存をclosure(#1276同型構造)。obligation訂正は次段backlog。ai-chat #1280/id1185
- #1279: verb-change adjunct carry-over——`母と泳いだ`+`いや、走った`でcompanion/quantityを保持した置換に拡張(userが撤回していない事実のsilent rewrite防止)。inverse polarity非干渉。ai-chat #1279/id1185
- #1278: write-adjacency query bridge——query 1件でwrite-adjacencyが死ぬlatent bug(eval/cancel/adjunct/verb-change全anaphoraに影響)をwrite-turn trackingでclosure。real usage最大筋のquery-then-correct flow開通。ai-chat #1276-78まとめ/id1184
- #1277: time-adjacent approximator guard——`昨日ぐらい泳いだ`のcatastrophic inversion(`ぐらいを泳いだ`)遮断、quantity正当用法無傷。focus particle変種は設計級backlog。ai-chat #1276-78まとめ/id1184
- #1276: intransitive verb-change correction——design級最大残件closure。`昨日泳いだ`+`いや、走った`の三重corruption(原本生存+date喪失)をbare-scope event_rewrite+rekeyで修正。adjunct付きは次段backlog。ai-chat #1276-78まとめ/id1184
- #1275: change-announcement fact update——`好きな食べ物は寿司に変わった`がverbatim aspect保存でfact corruption化していたのをreplacement semanticsでclosure。fact verification query(`Xだっけ？`)はhonest-None backlog。ai-chat #1274-75まとめ/id1183
- #1274: count+しか negative guard——`3回しか泳がなかった`のfake topic write-ack lying closure、count-negative設計にuniform honest-None整合。ai-chat #1274-75まとめ/id1183
- scan453 backlog closure済み: desire訂正は#1280、obligation completionは#1281でclosure
- #1273: experience-existence plan preemption guard——`泳いだ経験ある？`(#1262残件)closure。`明日会議ある？`legitimate queryとの両立が設計要点、preemption class第四弾。ai-chat #1268-73まとめ/id1182
- #1272: desire/obligation yes/no denial ownership——memory無しqueryがneural fallbackに落下しgarbage生成していた最悪lying形closure、truthful denial両branch追加+`たいの？`開通。ai-chat #1268-73まとめ/id1182
- #1271: duration-interrogative count ownership——`何時間泳いだ？`がverb-clock frameに誤捕捉され無関係memory false echo+`合計`lead fake topic denialの二層misrouting closure。clock query無退行。ai-chat #1268-73まとめ/id1182
- #1270: progressive-query plan preemption guard——`泳いでる？`がplan matcherに捕捉され`その予定`denialしていたlying class closure(#1265と同preemption構造)。full-form ている retrievalはhonest-None残件。ai-chat #1268-73まとめ/id1182
- #1269: adjunct-subset query leniency——`母と泳いだっけ？`partial adjunct query(event`母と計測館で`)がstrict比較でdenialしていた高頻度lying classをchunk subset matchでclosure。逆方向reject維持。ai-chat #1268-73まとめ/id1182
- #1268: temporal-scope positive-parse strip——#1266 residual完全closure。dispatcher仮説は不正確で真のrootはpositive parse fabrication corruption(`昨日前に泳いだ`)——query pipeline正規化はextraction/retrieval両層必要の一般構造。ai-chat #1268-73まとめ/id1182
- #1267: verb-less bare followup coverage——`誰と？`/`どこで？`最高頻度followupのfalse denialをexactly-one primed resolutionでclosure。ai-chat #1267/id1181
- #1266: temporal-scope query strip(partial)——`昔泳いだ？`開通。残余は#1268でroot解明・完全closure。ai-chat #1266/id1180
- #1265: ことある variant normalization——polite/explanatory/negative全開通。battery58 regression検出からroot解明(query側frame preemption: yes/no plan queryがXたことありますを捕捉)+positive parser verb-match tailの二層修正。ai-chat #1265/id1179
- #1264: when-query fact fallback——`誕生日いつ？`bare形がdate fact存在時に経験denialしていたvariant潜伏classを#1263 fallback拡張でclosure。ai-chat #1264/id1178
- #1263: fact recall-confirmation fallback——`誕生日覚えてる？`がfact存在時に経験denialしていたquery面lying classをrecall-scoped fact fallbackでclosure。ai-chat #1263/id1178
- #1262: verb-た recall query coverage——`泳いだの覚えてる？`がsurface/stem mismatchでmemory存在時denyしていたquery面lying classをwrite parser canonicalizeでclosure。経験あるobject開通。ai-chat #1262/id1177
- #1261: どのくらい/どれくらい query coverage——最頻繁量疑問形がgarbage-topic false-denial化していたquery面gapをcount query pipeline拡張でclosure(truthful delegation、数値集約不要)。ai-chat #1261/id1176
- #1260: minimizer lead-adverb strip——`たった10分泳いだ`junk key corruption修正(EVENT_LEAD_ADVERB_RE追加のみ、duration/count truthful保持)。ai-chat #1260/id1175
- #1259: positive negative-polarity adverb strip——`昨日全然泳いだ`junk key corruption修正(全然/あまり/全く等positive意味なし、strip非inverting)。pinned negative scoped rejection全維持。ai-chat #1259/id1174
- #1258: redo activity-stem pin-flip——design級backlog closure。game1178 pin(を-insertion時代のcorruption対策)を登録conditional exemption化しactivity 12 stem全開通(泳ぎ/走り/読み/書き/歌い直した等coverage)。忘れ/抜き/切りpin維持。game1178_c意図的flip。ai-chat #1258/id1173
- #1257: す-verb fragment-key coverage——`過ごした`(最高頻度)/`引っ越した`のnon-word key write-ack lyingをintransitive登録でcoverage化。adjunct無償compose。ai-chat #1257/id1172
- #1256: X-終わる unregistered stems+post-extraction re-guard——bare`泳ぎ終わった`occurrence nonsense+`家で読み終わった`scrambled surfaceをhonest-None化、`家で炊き上がった`はcoverage transformation正解開通(3例目)。ai-chat #1256/id1171
- #1255: adjunct-led compound fusion guard——`母と読み終わった`junk key corruption(write-space最後のsystematic class)をcompanion-prefix guardで修正。`母と炊き上がった`はcoverage transformationで正解parse開通。ai-chat #1255/id1170
- #1254: companion-particle fusion guard——`母とやり直した`→`母とをやり直した` nonsense corruption(companion×compound全cross product)をlexicon判別guardで修正。fake topic rejectがcompanion frame fallthroughを開き**coverage transformation化**(正直parse開通)。ai-chat #1254/id1169
- #1253: 見逃/寝過ご fragment-key capture+出遅れ/道迷う occurrence guard——non-word key write-ack lying+occurrence split nonsenseをhonest-None化。occurrence guardをparticle-aware化(`道に迷った`誤reject regression検出修正——pin lesson 10)。ai-chat #1253/id1168
- #1252: X-回る/抜く/止める/追いかけ/逃す inversion batch——`歩き回った`/`考え抜いた`/`呼び止めた`/`追いかけた`のを-insertion nonsense化をexact-concat composite登録28stemでhonest-None化。昼飯抜いたpin無傷。ai-chat #1252/id1167
- #1251: む/ぐ-verb masu-stem collision guard——**open class最大corruption**: `楽しみました`/`悩みました`/`飛び込みました`等み-ending stem全てが`Xを見ました`nonsense write-ack lying化。exact-concat guard 39stem×2formでhonest-None化、genuine`映画みた`無傷。ai-chat #1251/id1166
- #1250: daypart-fusion topic guard——`昨日未明パンを食べた`junk key write-ack lyingをcanonical guardでhonest-None化(に-marked形無傷)。ai-chat #1250/id1165
- #1249: X-当たる occurrence guard+思い直し composite guard——`思い当たった`→`思いが当たった`/`思い直した`→`思いを直した`inversionをhonest-None化。redo登録のactivity-noun stem dead問題発覚し#1236 log事後修正。ai-chat #1249/id1164
- #1248: X-着く ni-drop inversion guard+登録——`落ち着いた`→`落ちに着いた`(高頻度)をni-drop concatenation guard+intransitive登録でcoverage化。ai-chat #1248/id1163
- #1247: X-通す/戻す/果たす suru-capture batch——`読み通した`→key`読み通`のpurest write-ack lying(全query到達不能)をcomposite registration連鎖でhonest-None化。ai-chat #1247/id1162
- #1246: X-届け/入れ/盛りつけ batch——`聞き届けた`/`仕入れた` inversionをhonest-None化(`荷物届けた`object parse無傷)。ai-chat #1246/id1161
- #1245: X-落とす+間違え residual batch——`見落とした`→`見を落とした` inversion 10+4 stemをhonest-None化(`財布落とした`object parse無傷)。ai-chat #1245/id1160
- #1244: X-かけ compound batch——`話しかけた`→`話しをかけた` inversionをhonest-None化(object idioms`声をかけた`無傷)+乗り間違え。ai-chat #1244/id1159
- #1243: X-出す creation/extraction batch——`生み出した`→`生みを出した`等12 stemのinversionをuniform honest-None化。ai-chat #1243/id1158
- #1242: X-返す open class batch——`取り返した`/`見返した`/`引き返した`等13 stemのinversionをuniform honest-None化+食べ抜き。ai-chat #1242/id1157
- #1241: X-上がる completion registration——`炊き上がった`→`炊きが上がった` nonsense splitをintransitive登録+occurrence guardでcoverage化(11 stems、煙無傷)。ai-chat #1241/id1156
- #1240: X-残す leftover compound batch——`飲み残した`→`飲みを残した`等11 stemのinversion clusterをuniform honest-None化。ai-chat #1240/id1155
- #1239: X-つけ composite+suffix split guard——`寝かしつけた`→`寝かしをつけた`inversion+`子供寝かしつけた`object+compound-verb split(exact testすり抜け)をsuffix testでhonest-None化。ai-chat #1239/id1154
- #1238: collective-manner adjunct peel guard——`みんなで映画を見た`junk key corruption(write-ack lying)+`家族みんなで`二重adjunct manglingをpeel除外で修正。ai-chat #1238/id1153
- #1237: 再/再度 drop-wo steal guard——`再確認した`→`再を確認した`inversionをwhole-topic exclusionで修正、suru fallthroughでcoverage転換。ai-chat #1237/id1152
- #1236: redo stem拡張(張り/結び/寝/編み/織り/縫い直し——#1223と同semanticsでcoverage化)+焼きつけ/引き下ろしsplit guard。ai-chat #1236/id1151
- 未登録X-直す/X-compound stem残件: open classのため未登録stem(例:育て直し/磨き直し)はsplit corruptionが残存——scan検出次第の列挙追加運用か、stem切り出し中央構造化のdesign級
- #1235: X-出す/見送る bare-compound split guard batch——`乗り出した`→`乗りを出した`等8+動詞のsystematic inversionをcomposite guard列挙でhonest-None化(object form無傷)。ai-chat #1235/id1150
- #1234: kanji出来 split corruption guard——`出来た`→`出に来た`/`出来てない`→`出が来てない`の意味inversion(ni-drop movement+occurrence二frame、日常高頻度語)をexact-concatenation guardでhonest-None化。ai-chat #1234/id1149
- #1233: additive-も person-subject corruption修正——`母も泳いだ`→`母を泳いだ`の意味inversionをperson lexicon判別+subject-が reparseで修正(`私も泳いだ`最高頻度case含む、object additive無傷)。ai-chat #1233/id1148
- #1232: personal intransitive登録(眠った/喜んだ/遅れた/間に合った)+occurrence companion-fusion guard——`母と混んだ`→`母とが混んだ`のpre-existing横断corruptionをhonest-None化しcompanion+personalはintransitive fallthroughで正解化。ai-chat #1232/id1147
- #1231: te/de-comma chain strip——`映画を見て、本を読んだ`のcomma honest-None gapをentry stripでcoverage化(chain machinery無償compose、3-clause/companionも開通)。ai-chat #1231/id1146
- #1230: correction-space final scan——verb-change訂正(`いや、走った`)が最後のsystematic corruption classと特定しdesign backlog化(曖昧性リスクでrush実装回避)。quantity leniency/query gapsは全てhonest failure確認。ai-chat #1230/id1145
- #1229: continuation/completion compound stem registration——`読み続けた`/`泳ぎ終えた`dead zoneをpositive-occurrence aspect登録でcoverage化(duration/manner無償compose、忘れ/抜き/通しはpin設計維持)。ai-chat #1229/id1144
- #1228: hearsay souda guard——`映画を見たそうだ`のspeaker event化truthfulness violationをobject frame alignmentでuniform honest-None化。ai-chat #1228/id1143
- #1227: clause-connective inversion guard family——`泳いだ上に/せいで/うえで`+`泳ぐべく/なり`/`んばかりに`のsystematic mangle家族を2 shape guardでuniform honest-None化。ai-chat #1227/id1142
- #1226: substitution-clause inversion guard——`泳ぐかわりに映画を見た`catastrophic mangle(両動詞split、最悪class)をgodan語尾charset guardでuniform honest-None化。ai-chat #1226/id1141
- #1225: negative-expectation hazu guard——`泳ぐはずがなかった`catastrophic mangle+object input設計不整合をuniform honest-None化(はず/かもinference設計alignment)。ai-chat #1225/id1140
- #1224: epistemic/manner lead-adverb strip extension——`確か/まさか/無理やり泳いだ`junk key corruptionをcentral lexicon追加でclosure(全frame無償compose)。ai-chat #1224/id1139
- #1223: redo/reread-compound stem registration——`読み返した`/`やり直した`bare dead zoneをintransitive登録でcoverage化(manner-led無償compose)。ai-chat #1223/id1138
- #1222: kiru-compound stem registration——`食べ切った`→`食べを切った`の意味inversion corruption(切った standalone衝突)をintransitive stem登録でcoverage化、manner-led mangling無償closure+drop-wo guard hard reject化。ai-chat #1222/id1137
- #1221: completion-compound extent+manner guards——`3ページ読み終わった`junk key+nonsense surface、`漫画3冊`trailing count、`強く泳ぎ`manner fusion(composite/occurrence二層)をstrip+honest-None化でclosure。ai-chat #1221/id1136
- #1220: desire/nakya-frame topic strip extension——`強く/楽しく/3ページ/2杯`junk key write-ack lyingをstrip list拡張+numeric strip新設でclosure(#1213/#1216 lexicon拡張の下流波及、無償compose)。ai-chat #1220/id1135
- #1219: さくじつ/ほんじつ canonicalization——`さくじつを泳いだ`corruptionをtime word登録+canonical写像でcoverage化(#1187経路、無償compose)。ai-chat #1219/id1134
- #1218: money-amount guard——**negative result全revert**。bare-position moneyを-insertionはpinned cost subsystem deliberate design(game925/807/800/810/888/846)とbattery検出で判明。scan 261のcorruption判断はfalse positive。ai-chat #1218/id1133
- #1217: place+quantity+companion ordering guard——`計測館で2時間母とパンを食べた`のjunk key`母とパン`corruptionをhonest-None化(他6語順は全開通、pin無衝突)。ai-chat #1217/id1132
- #1216: reading-counter coverage+negative numeric steal guard——`3ページを読んだ`nonsense corruptionをquantity core追加(ページ/章/巻/行、杯precedent)でtruthful coverage化、negative側の全counter共通corruption(`3杯を飲まなかった`)はdrop-wo guardでuniform honest-None化。ai-chat #1216/id1131
- #1215: punctuation-less connective chain guard——`泳いだでも映画を見た`catastrophic mangle(`泳見た`破壊)/`映画を泳いだそれから見た`adjunct吞み込みcorruptionをuniform honest-None化。#995 んだけどsplit/sentence-initial connective pinは保護。ai-chat #1215/id1130
- #1214: 後/あと/のち・たり inversion guard——`走った後を泳いだ`nonsense insertion/fused key`泳いだり映画`corruptionをinput guardでuniform honest-None化。object-led chainと#1205 mimetic pinは`を`要件で両立(pin lesson 6回目——初版はgame1205 regress)。ai-chat #1214/id1129
- #1213: ku-adverb steal batch——`楽しく泳いだ`nonsense surface/`楽しく映画`fusion corruptionをquantity lexicon拡張でcoverage化、negative側はmanner scope設計でuniform honest-None化。ai-chat #1213/id1128
- #1212: activity+ついで fusion guard——`散歩ついでにパンを買った`→`パンを散歩買った` nonsense surface corruption等をhonest-None化。ai-chat #1212/id1127
- #1211: te-manner movement particle strip——`歩いて学校に行った`junk key fusionをni-drop frame乗せ換え変換でcoverage化(past/future/negative開通)。ai-chat #1211/id1126
- #1210: relative-clause subject inversion guard——`母が作ったパンを食べた`→`母が食べた`意味inversion(write-ack lying最悪class)を構造判別でhonest-None化。ai-chat #1210/id1125
- #1209: duration+count double quantity guard——`2時間3回泳いだ`→fake count key`3回`+nonsense insertion/`3回確認` junk key corruptionをuniform honest-None化。ai-chat #1209/id1124
- #1208: list-etc/until-clause/tsutsu fusion guard——`パンなどを食べた`/`ぐまでパン`/`泳ぎつつを走った` corruption clusterをinput guard honest-None化。ai-chat #1208/id1123

- #1207: concessive/cause adjunct fusion guard——`かかわらずを雨に泳いだ`/`雨のためを泳いだ`/`泳ぐよりを走った` corruption clusterをinput guard honest-None化+`疲れて泳` stem fusionをexistence guard charset拡張でroot fix(te-causal pin regression検出によるrevert→root調査の経緯)。ai-chat #1207/id1122
- #1206: かけて duration conversion——`2時間かけて泳いだ`coverage化+`かけて計測館`fusion corruption closure。量詞条件でverb-useと構造判別。ai-chat #1206/id1121

- #1205: mimetic adverb steal batch——`ふらふらを泳いだ`系reduplication corruptionをlead strip化(manner drop哲学)でclosure+coverage化。ai-chat #1205/id1120

- #1204: count-度 fusion guard——`一度泳`junk key+`3度を泳いだ`nonsense insertion corruptionをhonest-None化。strip初版はnegative scope pin設計矛盾でrevertしreject list拡張へ(pin rationale教訓)。ai-chat #1204/id1119

- #1203: object-first topicalization guard——`映画昨日見た`のfusion corruption(`映画昨日を見た`write-ack lying)をtopic guardでhonest-None化。reorder coverage化はbacklog。ai-chat #1203/id1118

- #1202: frequency adverb steal——`ときどきを泳いだ`corruptionを、初版stripはfrequency rejection pin矛盾でrevertし、ときどきをfrequency rejection family追加でhonest-None整合(pin rationale教訓)。ai-chat #1202/id1117

- #1201: date+daypart composite(**negative result**)——bare daypart rejectionはpinned deliberate design(夜空/夜ご飯 compound collision)とbattery検出で完全revert。は-variantが正規経路。ai-chat #1201/id1116

- #1200: composite/decimal duration——`1時間45分`のdigit-split corruption(`45分1時間見た`等)を意味保存minute conversion(`105分`)でclosure、correction/negative/futureに無償compose。`.5時間`→`時間半`正確変換、他decimal honest-None guard。境界: 歩counter/ページcounter未対応。ai-chat #1200/id1115

- #1199: manner/degree adverb steal——`昨日超泳いだ`→`超を泳いだ`nonsense cluster修正、lead adverb拡張でcoverage化。ai-chat #1199/id1114
- #1198: focus particle fusion——`昨日こそ泳いだ`nonsense surface+`昨日こそ映画を見た`junk key cluster修正。ai-chat #1198/id1113
- #1197: counterfactual regret guard——`映画を見ればよかった`のnon-occurrence event化遮断、#1176同class。ai-chat #1197/id1112
- #1196: opener batch extension——さすがに/まず/とにかく/なんとか/案外/意外と/結局のところ/まずはの同class junk key一括closure。ai-chat #1196/id1111
- #1195: opener fusion strip——`やっぱり映画を見た`junk key+`確かに`reorder mangling修正、2層strip。ai-chat #1195/id1110
- #1194: purpose subordinate inversion——`映画を見るために測時台に行った`のdestination無索引write-ack lying修正、#1193strip拡張。ai-chat #1194/id1109
- #1193: temporal subordinate inversion——`映画を見る前にパンを食べた`のmain clause無索引write-ack lying修正。うちに/後ではmulti-path split拡張で両event記録、前にのみstrip。ai-chat #1193/id1108
- #1192: counter list unification——`3匹の猫`correction 3形corruption修正、canonical統一で全compose。ai-chat #1192/id1107
- #1191: counter batch registration——羽/頭/台/軒/隻/足/話のfusion junk key修正。ai-chat #1191/id1106
- #1190: counter 匹 registration——`2匹の猫`/`1匹猫`fusion junk key修正、1語で両機械無償乗せ。ai-chat #1190/id1105
- #1189: recipient-attributive stranding——`の手紙を母へ書いた`broken surface修正、canonical `手紙を母へ書いた`化。ai-chat #1189/id1104
- #1188: clock-until guard——`まで映画`junk key corruption修正、設計意図honest-Noneに実装整合。ai-chat #1188/id1103
- #1187: time word variant canonicalization——`夕べ`/`さきほど`/`このあいだ`のtopic fusion corruption修正、canonical乗せ。ai-chat #1187/id1102
- #1186(negative result): leading-particle guard不採用——particle始まり正当名詞(もも/もち/にんじん/でんき/とうふ)と判別不可能でrevert。ai-chat #1186/id1101
- #1185: single-kanji adjective restore——#1181誤爆の強い/弱い/速い等をpre-strip evidence判別で復旧。ai-chat #1185/id1100
- #1184: modal/imperative auxiliary fragment guard——`読んでほしい`/`読んでください`/`読むべき`/`読むつもり`のgarbage fact修正。ai-chat #1184/id1099
- #1183: desire/conditional fragment guard——`母は読みたい`/`母は読めば`のgarbage fact修正、正当fact無退行。ai-chat #1183/id1098
- #1182: nasal-stem copula steal——`母は読んだ(って)`のgarbage fact`母=読ん` systematic class修正(endings 1行)。ai-chat #1182/id1097
- #1181: hearsay quotative subject guard+ぐ-verb copula steal 2件——`母は映画を見たって`flatten violation修正、`母は泳いだ`garbage fact遮断、emphatic無退行。ai-chat #1181/id1096
- #1180: chained payment te-form guard——`買ってを100円払った`garbage surface corruption修正、canonical reorder無退行。ai-chat #1180/id1095
- #1179: disjunctive suru guard——`泳ぐか走るかした`のnon-word key+選択不明event化をhonest-None化。ai-chat #1179/id1094
- #1178: non-aspectual compound guard——`泳ぎ忘れた`未発生violationと`を直した/抜いた`意味変更rewriteをhonest-None化。ai-chat #1178/id1093
- #1177: unrealized/clause-nominalized guard——`そうになった`/`ところだった`未発生event化と`Xところを`non-word key三重corruptionをhonest-None化。ai-chat #1177/id1092
- #1176: counterfactual/past-plan guard——`泳ぐべきだった`等のnon-word key+反実仮想event化をhonest-None化。ai-chat #1176/id1091
- #1175: adverb-morphology drop-wo guard——open classの未収録adverb corruptionを構造判別でhonest-None化。ai-chat #1175/id1090
- #1174: mimetic/adverb manner slot拡張——`ばたばた`/`のんびり`/`軽く`のfake object/non-word key corruption修正。ai-chat #1174/id1089
- #1173: passive agent extraction——`母に褒められた`のagent無索引write-ack lying修正(godan `れた`末尾もcover)。ai-chat #1173/id1088
- #1172: quantity-led chain early parse——`2時間泳いで寝た`の意味変更relocationと`3回を`garbage化をverbatim early parseで修正。ai-chat #1172/id1087
- #1171: mid-chain movement destination extraction——`見て計測館に行って読んだ`のdestination無索引修正(movement_object early-return bypass)。ai-chat #1171/id1086
- #1170: multi-clause intransitive chain extraction+te-form steal guard——3-clause第一clause無索引とintransitive garbage fact variant修正。ai-chat #1170/id1085
- #1169: verb-clause fact guard——3-clause chainのgarbage fact化+false ack三重corruption修正、event索引自体はdesign backlog。ai-chat #1169/id1084
- #1168: chained movement destination extraction——`映画を見て計測館に行った`のdestination無索引write-ack lying修正。ai-chat #1168/id1083
- #1167: nakya place/quantity fusion strip——desire同class横展開、`家で寝なきゃ`coverage gain。ai-chat #1167/id1082
- #1166: desire place/quantity fusion strip——`計測館で`/`3時間`fake key corruption修正。ai-chat #1166/id1081
- #1165: bare godan nakya stem topic化——`泳が`non-word fake key corruptionを連用形mappingで修正。ai-chat #1165/id1080
- backlog: clock付きmemoryのcancel fragment gap——`いや、見ていない`がobject frameで不通(intransitiveは開通、past-form`見なかった`は開通)。objectless te-negative inheritance未対応
- #1164: object frame clock-suffix fusion修正——`すぎに映画`fake object corruptionをpeel guard+半ごろstack regexで修正。ai-chat #1164/id1079
- #1163: particle-less suffixed clockのに復元——`9時半ごろを泳いだ`nonsense corruption修正+atomic group。ai-chat #1163/id1078
- #1162: zuni verb-change訂正——backlog最後のcorrection-ack without effect closure。ai-chat #1162/id1077
- #1161: intransitive time+adjunct同時訂正——`いや、おととい父と泳いだ`開通+event_rewrite date rebuild追加。ai-chat #1161/id1076
- #1160: intransitive adjunct substitution訂正——`いや、父と泳いだ`のcorrection-ack without effect修正、companion/place開通。ai-chat #1160/id1075
- #1159: wo-drop chain rewrite companion guard——`母とを泳いで寝た`nonsense surface corruption修正+companion chain coverage化。ai-chat #1159/id1074
- #1158: frequency/modal lead guard hole補修——`よくを泳いだ`nonsense surface corruption遮断、だ語尾lookahead+modal追加。ai-chat #1158/id1073
- #1157: plain-negative degree/scope adverb guard——`あまり泳`/`全然泳`fake topic write-ack lying修正。ai-chat #1157/id1072
- #1156: connector-linked time inheritance——connector句第二句のtimeless precision gapをinheritanceで解消。ai-chat #1156/id1071
- #1155: past-sequential たら split——`見たら寝た`のmain clause吞み込みwrite-ack lyingをremainder-past限定splitで修正。ai-chat #1155/id1070
- #1154: concessive connector split——`疲れたのに/が`をsplitで両句正索引化(listing`し`は副詞衝突で除外)。ai-chat #1154/id1068(id1069重複)
- #1153: temporal-subordinate clause split——`見た時に`/`見ている間に`のmain clause吞み込みwrite-ack lyingをsplit+te-to-past変換で両句正索引化。ai-chat #1153/id1067
- #1152: past-causal clause split——`疲れたから寝た`cause句drop/`読んだから`junk key corruptionをmulti-write splitで両句正索引化。ai-chat #1152/id1066
- #1151: bare eval adjective adjacent帰属——`つまらなかった`のfake event corruption(write-ack lying)をeval帰属で両極開通。けど複文も同時closure。ai-chat #1151/id1065
- #1150: negative長期duration guard——`昨日3日間走らなかった`fake object corruptionをhonest-None化。unit list統一はdesign級backlog。ai-chat #1150/id1064
- #1149: 日間/週間 duration unit+bare N日 guard——`3日間走った`fake object corruption修正、bare`3日`honest-None化。ai-chat #1149/id1063
- #1148: multi-write eval訂正adjacency——`見た！面白かった！`後のbare訂正をmulti-write末尾adjacencyで開通。ai-chat #1148/id1062
- #1147: movement/suru past habitual——`毎日計測館に行った`/`毎日確認した`をframe追加。ai-chat #1147/id1061
- #1146: habitual chain第一clause索引——extraction両topic返しでwrite-ack lying修正。ai-chat #1146/id1060
- #1145: habitual adjunct indexing——place slot追加+extraction freq strip+canonical reorder。fake object/junk key corruption修正。ai-chat #1145/id1059
- #1144: freq訂正——`いや、毎朝走った`のcorrection-ack without effectをfreq substitution rewriteでclosure。ai-chat #1144/id1058
- #1143: past habitual frame——`毎日走った`/`毎日映画を見た`をverbatim保存+exact query開通。#1142 guardのcoverage化。ai-chat #1143/id1057
- #1142: freq episodic write guard——`毎日走った`のfake object corruption(`毎日を走った`)をhonest-None化。past habitual frameは未対応。ai-chat #1142/id1056
- #1141: chain count removal——bare restatementがtimeless duplicate化していたのをcount=1 retractへ。#1070をchain awareに。ai-chat #1141/id1055
- #1140: movement count+adjunct同時訂正+write-time count抽出修正——adjunct-first movement writeでcount metadataがdropするwrite-ack lying root fix。ai-chat #1140/id1054
- #1139: count+adjunct/time同時訂正——retract+write再構成でcanonical化無償compose。count系design級残件closure。ai-chat #1139/id1053
- #1138: chain count訂正routing——misparse leniencyで独立write化していたcorruptionをmetadata更新へ。count query矛盾echo解消。ai-chat #1138/id1052
- #1137: mixed-polarity chain inverse guard——final clause object照合でinverse誤発火data loss修正+positive clause restatement noop化。CPU実用性測定: scan補正~6msで実用範囲。ai-chat #1137/id1051
- #1136: quantity correction candidate scan——positive訂正系のadjacency依存がtime/object/adjunct/quantity全方向closure。count non-adjacentはcount機械が元々scan型で対応済み。ai-chat #1136/id1050
- #1135: adjunct correction candidate scan——adjunct訂正の連鎖穴closure。positive訂正系のadjacency依存はtime/object/adjunctでclosure、quantityのみ残件。ai-chat #1135/id1049
- #1134: object correction candidate scan——adjacency非依存のcross-topic scanでobject訂正の連鎖穴closure。初版6件regressionをguard tightenで全回復。count+adjunct同時訂正は設計級残件と確定。ai-chat #1134/id1048
- #1133: chain quantity addition——bare clauseへの量挿入。#1132でsubstitution/addition/noop 3分岐完結。ai-chat #1133/id1047
- #1132: chain quantity correction——same-object+same-stem+quantity差のclause内rewrite(canonical位置統一)でchain space最後のcorrection-integrity gap closure。count(回)のchain訂正はmetadata連携で残件。ai-chat #1132/id1046
- #1131: movement-chain cancellation recomposition——movement clause(`を`無し)のte→past再構成でdata loss closure。movement chainはwrite/query/entailment/cancellation全方向closure。ai-chat #1131/id1045
- #1130: pure time correction candidate scan——adjacency非依存のbucket-scan redateでcancellation後連鎖訂正のsystematic穴をclosure、object/intransitive両frame。ai-chat #1130/id1044
- #1129: adjunct-clause cancellation recomposition——walkback(span)+multi-をchain misparse bypass(pairing)+fragment first-char fallbackの3点修正。multi-adjunctは保守的honest-None。ai-chat #1129/id1043
- #1128: quantity-chain cancellation recomposition——piece内canonical reorder+hit検出quantity stripで2層corruption修正。ai-chat #1128/id1042
- #1127: tari cancellation recomposition——connective-based split(charset貪欲fusion回避)でcancelled clause除去、残1clauseはplain past化/複数はたり維持。cancellation recompositionはte-chain/nagara/tari全chain型closure。ai-chat #1127/id1041
- #1126: intransitive pure time correction——`を`gateで機械未到達だったintransitive redateをobjectless並行pathでmirror開通、duplicate併存corruption修正。ai-chat #1126/id1040
- #1125: nagara cancellation recomposition——stem activityの独立assertionをcasual past reverse mapで再構成+rekey汎用化(parse_event_write)。zuni main-clause cancelはfull-delete正当と判断closure。ai-chat #1125/id1039
- #1124: chain cancellation recomposition——長年のdesign backlog closure。chain clause cancellationで他clause assertion消失するdata lossをcancelled clause除去+再構成で修正、全clause位置開通。ai-chat #1124/id1038
- #1123: redated subordinate extraction——`おととい` redateでphantom key`い映画` corruption(latent since #1110)をtime-stripped extractionでclosure。ai-chat #1123/id1037
- #1122: zuni adjunct correction——companion前置canonical shapeで#1120 regexが落空していたのをzuni frame直接parse substitutionでclosure。ai-chat #1122/id1036
- #1121: ないで zuni variant——`見ないで`chain writeをcanonical`ずに`正規化で開通、inverse/object correction無償compose。`ことなく`変種とtransitive main object chainは残件。ai-chat #1121/id1035
- #1120: zuni object correction——zuni surfaceへのobject訂正がrestatement扱いでnegated memory生存だったのをin-place substitutionでclosure、exact restatement noop化。ai-chat #1120/id1034
- #1119: zuni inverse recomposition——zuni negativeへのpositive inverse訂正の矛盾併存をte conversion再構成でclosure(3段階不通: adjunct parse化/enumeration skip/matcher不通を各々修正)。ai-chat #1119/id1033
- #1118: chain inverse recomposition——chain最終clause否定へのinverse訂正がpositive clauseごと消失するdata lossをin-place polarity flipでclosure。副次fix 3件(chain第一clause object extraction/transport誤認/rekey重複)。ai-chat #1118/id1032
- #1117: subordinate negative inverse correction——negative nagaraへのpositive inverse訂正が矛盾併存だったのをfragment fallbackでclosure。ai-chat #1117/id1031
- #1116: mid-chain cancellation fragment——3clause middle cancellation不通(te-form誤食+splitter te-form adjunct化の二重構造)をraw fragment direct first-char比較でclosure。ai-chat #1116/id1030
- #1115: nagara correction boundary——object/adjunct訂正のack-without-effectをながらboundary+rekey条件拡張でclosure。#1098 corruptionは#1107 anchorで構造的解消済みだった。ai-chat #1115/id1029
- #1114: chain-clause cancellation pairing——`いや、本を読まなかった`がchain/nagara non-initial clauseに届かず撤回memory生存のgapをobject anchor+lenient matcherでclosure、長年backlogのnagara cancellation pairing解消。ai-chat #1114/id1028
- #1113: chain adjunct correction——`いや、父と映画を見た`のcorrection-ack without effectをpost-を/pre-object両shape+stem bridgingでclosure、chain target訂正(object/adjunct/time)全開通。ai-chat #1113/id1027
- #1112: chain correction te/past stem bridging+first-clause rekey——非終端clause訂正のcorrection-ack without effectをstem共有でclosure、primary object変更時のrekey追加。ai-chat #1112/id1026
- #1111: zuni main-clause adjunct slot——`映画を見ずに母と寝た`のwrite honest-None coverage gapを#1106同型のadjunct slotでclosure。ai-chat #1111/id1025
- #1110: pure time correction restatement——`いや、おととい映画を見た`の全frame duplicate systematic gapをrest-string equality redateでclosure、chain time訂正も同arm開通。ai-chat #1110/id1024
- #1109: movement-object chain pre-movement adjunct indexing——`母と計測館に行って映画を見た`の母無索引write-ack lyingをpre-movement segment抽出でclosure。ai-chat #1109/id1023
- #1108: quantity-led chained object strip——`見て3時間本を読んだ`のfake topic key`3時間本` corruptionをquantity prefix stripでclosure。ai-chat #1108/id1022
- #1107: tari chain object correction boundary——clause object regexのconnective跨ぎで第一clause消失+二重をcorruptionを境界anchorでclosure。ai-chat #1107/id1021
- #1106: nagara main-clause adjunct slot——`走りながら家で音楽を聞いた`のfake topic corruption(`家で音楽`/`ら家`)をadjunct slot+canonical移動でclosure。ai-chat #1106/id1020
- #1105: object multi-tari second-listing indexing——たり connective regex追加でwrite-ack lying closure。intransitive multi-tariは意図的honest-None(#1074設計)確認。ai-chat #1105/id1019
- #1104: chain surface correction first-を split——adjunct/object/add訂正applicationのrsplit corruption(`本を父と読んだ`化)を修正、全battery green。ai-chat #1104/id1018
- #1103: adjunct-tolerant clause entailment——canonical reorderingでadjunctがclause内に入ると#1088 entailmentが全滅していたsystematic穴をclosure、chain wh-query(`誰と`/`どこで`)もstrip+echo設計で無償開通。ai-chat #1103/id1017
- #1102: chain first-clause adjunct extraction+place-で fusion修正(companion/place索引、pre-existing object無索引corruption closure)。ai-chat #1102/id1016
- #1101: chain second-clause companion indexing(`映画を見て母と本を読んだ`のwrite-ack lying closure)。ai-chat #1101/id1015
- #1100: intransitive te-form coverage拡張(遊んで/働いて等7件、#1099パターン踏襲)。ai-chat #1100/id1014
- #1099: intransitive te-chain first-clause indexing(`泳いで寝た`のwrite-ack lying closure、ACTIVITY_TE_ACTIONS拡張)。ai-chat #1099/id1013
- #1098: subordinate-marker chain correction guard(#1097のnagara/zuni corruption自前bug修正)。ai-chat #1098/id1012
- #1097: chain object correction(`いや、雑誌を読んだ`がchain内clauseをsubstitution、design-level closure)。ai-chat #1097/id1011
- #1096: quantity+adjunct simultaneous correction(duration/length系、countはmetadata設計で残件)。ai-chat #1096/id1010
- #1095: exact restatement correction noop(同adjunct restatementのtimeless duplicate防止)。ai-chat #1095/id1009
- #1094: bare-da verb-past ambiguity guard(`いや、家で読んだ`のphantom object corruption closure、person honorific exclusion込み)。ai-chat #1094/id1008
- #1093: objectless adjunct correction(`いや、家で見た`のinput inheritance、fake stem write corruption closure)。ai-chat #1093/id1007
- #1092: time+adjunct simultaneous correction(訂正input time honoring+date metadata再構築)。ai-chat #1092/id1006
- #1091: adjunct substitution correction(recipient/place/companion訂正のrewrite、scan 8のsystematic correction-ack without effect closure)。ai-chat #1091/id1005
- #1090: negative nagara chain write(`聞かなかった`/`聞いていない`開通、cancellation pairingはparts parse設計で残件)。ai-chat #1090/id1004
- #1089: movement clause entailment——`計測館に行って映画を見た`へのdestination query開通 ai-chat #1089/id1003
- #1088: chain plain query entailment——clause-substring照合でchain-wide gap closure、compound claim guardでpurpose/te-ki設計と両立 ai-chat #1088/id1002
- #1087: bare delete-shape routing——`最後のは嘘`がfact-write化するlying-class corruptionを3点修正 ai-chat #1087/id1001
- #1086: chain第二clause adjunct-prefix strip——`映画を見て母に手紙を送った`の手紙/母をstrip抽出、place/recipient keyも開通 ai-chat #1086/id1000
- #1085: chain compound extraction skip修正——nagara/zuni place adjunctとchained transfer recipientのwrite-ack lying 2件 ai-chat #1085/id999
- #1084: adjunct付きたり write——`母と泳いだりした`をadjunct slot追加で開通、companion/place extraction compose ai-chat #1084/id998
- #1083: ずに negative chain write——`映画を見ずに寝た`をintransitive primary+negated object compoundで開通。ずにsurface無条件routing ai-chat #1083/id997
- #1082: ながら chain write——`走りながら音楽を聞いた`をobject primary+stem compoundで開通。quantity leakageはearly routingで防止 ai-chat #1082/id996
- #1081: transfer recipient compound-index——`母に手紙を送った`をrecipient keyへ。lookaheadをtransfer verb stemに限定 ai-chat #1081/id995
- #1080: generalized movement destination——`子供を連れて計測館に行った`をdestination keyへ。primary/compound inversionによるtopic_for_event誤認を`を`判別で修正 ai-chat #1080/id994
- #1079: goal/source movement compound-index——`計測館まで/から歩いた`を場所keyへ。`計測館ま` fusion corruption(#1076自前bug)も修正 ai-chat #1079/id993
- #1078: companion compound-index+single-と list split——`母と映画を見た`をperson keyへ、2-element listのfusion解消。yes/no reverse map primary誤認のroot修正 ai-chat #1078/id992
- #1077: movement-first object chain——`計測館に行って映画を見た`をdestination primary+object compoundで開通。reject pinは意図的flip ai-chat #1077/id991
- #1076: location adjunct compound-index——`計測館で映画を見た`を場所keyへ。correction guard混同/compound leak/topic_for_event primary誤認のroot bug 3件修正 ai-chat #1076/id990
- #1075: purpose-form movement destination compound-index——`映画を見に計測館に行った`をdestination keyにもindex。#1073 scan 3件closure ai-chat #1075/id989
- #1074: intransitive/suru たり-listing write——`泳いだりした`のfake topic corruptionを正しいactivity topic下へ。`りした`形状overreachで`荷造りした`を破壊しかけたのをstem末尾た/だ限定で修正 ai-chat #1074/id988
- #1073: postposed wo-drop suru quantity reorder——`確認3回した`のdigit-split/fake topic corruptionをcanonicalへ。scanでpurpose-form movement destination compound-index欠落とintransitive たり-form corruptionをbacklog発見 ai-chat #1073/id987
- #1072: count query metadata truth照合——訂正後の真count exact queryがdenialされるobject frame inverted truthfulnessを修正。metadata count照合追加 ai-chat #1072/id986
- #1071: ni-drop topic-quantity fusion——`測時台2時間行った`のfake destination corruptionをreorder+particle restoreでcanonicalへ。digit-splitting guard。negative count correction/count inverse/object negative adjunct entailmentは既存開通を確認 ai-chat #1071/id985
- #1070: count removal correction——`いや、走った`でcount=1 reset(bare broadening)。junk duplicate write corruption解消、game1053-57のpin4件を意図的flip ai-chat #1070/id984
- #1069: count after-particle movement reorder＋count correction行き先照合bug修正——`測時台に3回行った`開通。`いや、5回観察小屋に行った`が計測館memoryを書き換えるpre-existing corruptionを root fix ai-chat #1069/id983
- #1068: duration/length unit-equivalent scope key——`1時間`/`60分`、`1m`/`100cm`等をcanonical value keyで同一quantity claimとして照合。object frame/negative exact scope開通 ai-chat #1068/id982
- #1067: after-particle movement quantity reorder——`測時台に2時間行った`のwrite corruptionをmeaning-preserving reorderでcoverage化。negative/future/車に乗ったも開通 ai-chat #1067/id981
- #1066: objectless negative input inheritance——`いや、3時間見なかった`がbare object targetのtopicを引き継いでrewriteへ。game1051 pin flip ai-chat #1066/id980
- #1065: negative write pipeline cost根因修正——regex cache thrash(`re._MAXCACHE=4096`)。negative write 542→50.7ms、correction 132→14ms、query 168→11ms。negative pipeline costのbacklogは解消 ai-chat #1065/id979
- #1064: positive-target polarity+quantity addition——`昨日確認した`→`いや、3時間確認しなかった` を全frameでrewriteへ。game1045/1061 pin flip。quantity correction lifecycle全frame closure。objectless negative input inheritance、negative write pipeline costは残る ai-chat #1064/id978
- #1063: negative drop-wo companion steal修正——`昨日母と確認しなかった`が object `母と`にcorruptionしていたのを topic末尾`と`rejectで suru negative parseへ。positive bare target polarity+quantity addition、negative write pipeline costは残る ai-chat #1063/id977
- #1062: negative quantity addition——`昨日確認しなかった`→`いや、3時間確認しなかった` を全frameでrewriteへ。game1044 pin flip。positive bare target polarity+quantity addition、bare negative suru write adjunct corruption(`母とを`)は残る ai-chat #1062/id976
- #1061: positive suru polarity+quantity simultaneous correction——`昨日2時間確認した`→`いや、3時間確認しなかった` を rewriteへ。suru quantity correction lifecycle双方向closure。bare positive target additionは残る ai-chat #1061/id975
- #1060: negative suru positive inverse——`昨日2時間確認しなかった`→`いや、3時間確認した` の矛盾併存を inverse retractionへ修正。quantity-stripped adjunct比較。positive target polarity+quantity simultaneousは残る ai-chat #1060/id974
- #1059: negative suru quantity correction——`昨日2時間確認しなかった`→`いや、3時間確認しなかった`/`いや、3時間だけ` を target replacementへ開通。polite/notation/30分/adjunct/clock closure。positive inverse矛盾併存と positive target polarity+quantity simultaneousは残る ai-chat #1059/id973
- #1058: negative duration suru write exact scope——`昨日2時間確認しなかった` を narrow exact scopeで開通。notation/polite/clock/timeless/adjunct closure、length/count/counter/malformedは fallback維持。negative suru correction/polarity inverseは残る ai-chat #1058/id971(訂正id972)
- #1057: suru quantity correction lifecycle——`昨日確認した`→`いや、2時間確認した` addition、`昨日2時間確認した`→`いや、確認した` removal、`いや、3時間確認した` duration replacementを開通。#1036 length replacementを吸収し positive quantity correctionは intransitive/object/movement/suru全frame closure。count addition-removal、negative duration suru、objectless やった/編んだ quantity writeは残る ai-chat #1057/id970
- #1056: objectless suru/drop-wo duration write corruption修正——`昨日2時間確認した` の clock steal(`2時`+topic `間`)と quantity fragment stealを root fix。duration全notation/dual stem全般/object wo-drop `2時間映画見た` も開通。suru correction lifecycle、negative duration suru、objectless やった/編んだ quantity writeは残る ai-chat #1056/id969
- #1055: movement positive quantity addition/removal——`昨日測光所に行った`→`いや、2時間測光所に行った` と `昨日2時間測光所に行った`→`いや、測光所に行った` を timeless duplicateではなく target refinement/broadening replacementへ開通。explicit/ni-drop/polite、duration/length、notation/30分/adjunct/clockも closure。objectless input inheritance・canonical after-particle input・suru/count addition-removalは残る ai-chat #1055/id968
- #1054: object positive quantity addition/removal——`昨日長編映画を見た`→`いや、2時間見た` と `昨日長編映画を2時間見た`→`いや、見た` を timeless/cross-topic duplicateではなく target refinement/broadening replacementへ開通。explicit/objectless、duration/length/counter、polite/notation/30分/adjunct/clockも closure。#1055でmovementはclosure、suru/count addition-removalは残る ai-chat #1054/id967
- #1053: intransitive positive quantity addition/removal——`昨日笑った`→`いや、2時間笑った` と `昨日2時間笑った`→`いや、笑った` を timeless duplicateではなく target refinement/broadening replacementへ開通。duration/length、polite/notation/30分/adjunct/clockも closure。#1054でobjectはclosure、movement/suru/count addition-removalは残る ai-chat #1053/id966
- #1052: no-quantity explicit positive inverse——`昨日2時間無声映画を見なかった`→`いや、無声映画を見た` を independent duplicateではなく bare positive retraction replacementへ開通。polite/notation/30分/adjunctも closure。wrong time/object/action/adjunctは独立write維持、clockは保持しない ai-chat #1052/id964
- #1051: positive object polarity+quantity simultaneous correction——`昨日2時間短篇映画を見た`→`いや、3時間短篇映画を見なかった` を target quantity+polarity replacementへ開通。explicit/objectless/canonical、clock/polite/notation/30分/adjunctも closure。wrong time/object/action/adjunct、cross-type、quantity addition、future targetはhonest fallback。no-quantity explicit positive inverseは#1052 closure ai-chat #1051/id963
- #1050: object negative duration correction——`昨日2時間記録映画を見なかった`→`いや、3時間記録映画を見なかった`/`いや、3時間だけ` と positive inverse `いや、3時間見た` を target replacementへ開通。explicit/objectless/canonical、clock/polite/notation/30分/adjunctも closure。guard fail positive quantity correctionの independent writeは抑制。positive target different-quantity negative correctionは#1051 closure、no-quantity explicit positive inverseは#1052 closure ai-chat #1050/id962
- #1049: object negative duration exact scope——`昨日2時間立体映画を見なかった` を object-first canonical exact negative memoryへ開通。leading/canonical/polite/30分/cross-notation/topic`は`/companion adjunct位置違いとsame-quantity positive contradictionも closure。bare/different quantityはhonest fallback。count/malformed/future/attributive/duplicate/wo-drop/suruは残る、negative duration correctionは#1050 closure ai-chat #1049/id961
- #1048: positive intransitive polarity+quantity simultaneous correction——`昨日2時間困った`→`いや、3時間困らなかった` を fallbackではなく quantity+polarity replacementへ開通。explicit time、cross-notation、30分、cross-register、adjunct same/dropも closure。cross-type、count、malformed、time mismatch、future targetはhonest fallback ai-chat #1048/id960
- #1047: negative duration intransitive correction——`昨日2時間困らなかった`→`いや、3時間困らなかった`/`いや、3時間だけ` を fallbackではなく target quantity replacementへ開通。cross-notation、30分、cross-register、adjunct same/dropも closure。cross-type、count、malformed、time mismatch、same-quantity noopはhonest fallback。positive target simultaneous correctionは#1048 closure ai-chat #1047/id959
- #1046: negative duration intransitive exact scope——`昨日2時間困らなかった`/`泳がなかった`/`走らなかった`/`働かなかった` を unsupported modifier fallbackではなく exact negative scopeとして開通。cross-notation、30分、polite、adjunctも closure。bare/different quantityはhonest fallback、same-quantity positiveはcontradiction echo。count/malformed/futureは残る、positive target simultaneous correctionは#1048 closure ai-chat #1046/id958
- #1045: movement polarity+quantity simultaneous correction——positive movement target `昨日2時間否極台行った`→`いや、3時間否極台行かなかった` を fallbackではなく quantity+polarity replacementへ開通。duration+length、explicit/ni-drop、cross-register、adjunct、へ、fullwidth/multi-kanjiも closure。cross-type、quantity addition、count、malformed、time mismatch、future targetはhonest fallback。negative count correction/quantity、object/suru negative durationは残る ai-chat #1045/id957
- #1044: negative movement quantity correction——`昨日2時間否訂台行かなかった`→`いや、3時間否訂台行かなかった` を independent write/fallbackではなく target quantity replacementへ開通。duration+length、explicit/ni-drop、cross-register、adjunct、へ、fullwidth/multi-kanjiも closure。cross-type、quantity addition、count、malformed、time mismatch、same-quantity noopはhonest fallback。movement polarity+quantity simultaneous correctionは#1045 closure、negative count correction/quantity、object/suru negative durationは残る ai-chat #1044/id956
- #1043: negative duration movement exact scope——`昨日2時間否測台行かなかった` を fake stem/fused topic ではなく bare destination index+canonical `に` negative movement として開通。exact negative/positive contradiction、cross-notation、explicit/drop/polite、adjunct/へ/30分も closure。bare/different quantity は scope 拡大せず honest fallback。no-quantity/length ni-drop destination index、bare `行った？` contradiction echoも修復。negative count correction/quantity、object/suru negative durationは残る ai-chat #1043/id955
- #1042: future ni-drop exact quantity query——`明日2時間予測台行く？`/`行きますか？` が fallback/ false denial ではなく exact movement plan へ開通。数値表記 cross-match、length/count、explicit particle、adjunct付きも closure。bare queryは quantity-agnostic、different quantityは truthful denial。negative count correction/quantityは残る ai-chat #1042/id954
- #1041: duration movement quantity——`2時間測時台行った`/`二十`/`２時間` を fused fake topicではなく bare destination topic+canonical `に` movementへ開通。bare/full-action correction、adjunct/へ-particle/future planも closure。negative count correction/quantityは残る ai-chat #1041/id953
- #1040: valid non-length multi-kanji/fullwidth quantity——`二十個`/`２個`/`二十時間`/`２時間`/`二十杯` を digit split/fake object ではなく quantity split へ開通。bare/cross-notation queryとduration/counter correctionも closure。objectless/pre-object counter ambiguityはhonest fallback、unit conversionとnegative count correction/quantityは残る ai-chat #1040/id952
- #1039: malformed quantity numeral guard——`いや、十十メートルだけ` の bare length/count correction、objectless count、movement/topic count、object-counter correction、direct malformed quantity write を memory/fact corruption ではなく honest fallback へ。ASCII/fullwidth numeric zero correction は meaningful deletion として維持。valid non-length multi-kanji/fullwidth quantity corruptionとduration movement quantityは残る ai-chat #1039/id951
- #1038: full-action movement length correction——`いや、25メートル観測台行った`/explicit input を independent writeではなく target quantity replacementへ開通。cross-register/adjunct/へ-particle/multi-fullwidthも closure。malformed full-action correctionは guard。bare malformed correctionとduration movement quantityは残る ai-chat #1038/id950
- #1037: ni-drop movement length quantity——`20メートル観測塔行った`/`二十`/`２０` を fused fake topicではなく bare destination topic+canonical `に` movementへ開通。bare correctionとfuture write/queryも closure。full-action movement correctionと future exact quantity query は残る ai-chat #1037/id949
- #1036: objectless suru length quantity——`20メートル確認した`/`二十メートル確認した` を digit-object corruption ではなく topic `確認` の memory へ開通。`いや、25メートル確認した` の full-action correction も replacement。negative length suruとobjectless `20メートルやった` は honest fallback、duration/counter objectless suru は残る ai-chat #1036/id948
- #1035: multi-kanji/fullwidth length quantity——`二十メートル泳いだ`/`２０メートル泳いだ` を digit split/fake object ではなく length quantity memory へ開通。数値表記 cross-match、positive/negative correction、object/movement lifecycle も closure。non-length quantity、objectless suru length、ni-drop movement length corruption は残る ai-chat #1035/id947
- #1034: fullwidth occurrence count——`２回走った`/`２０回確認した` を fake object/topic fusion ではなく correct count metadata 付き memory へ開通。width-mixed correction、explicit-object、movement/ni-drop も closure。negative countとstandalone count-first やったは honest fallback、fullwidth non-count quantity は残る ai-chat #1034/id946
- #1033: multi-kanji count——`二十回走った`/`百回確認した` を correct count metadata 付き memory へ開通。full-action/objectless correction、explicit-object、movement/ni-drop も closure。malformed countと0回 positive write は honest fallback。fullwidth digit quantityとnon-count multi-kanji quantity corruption は残る ai-chat #1033/id945
- #1032: time/adjunct objectless count correction——`いや、昨日5回やった`/`いや、祖母と5回した` を same-time/exact-adjunct confirmation 付き count retune へ開通。count-less adjunct target も closure。adjunct順序違いと multi-kanji count corruption は残る ai-chat #1032/id944
- #1031: objectless count+やった correction——`いや、5回やった`/`やりました` も bare-count correction へ開通。standalone/multi-digit/fullwidth の count-first やった write は `5回をやった`/`1を0回やりました` corruption なので honest fallback 化。multi-kanji count corruption は残る ai-chat #1031/id943
- #1030: objectless count+する correction——`昨日3回走った`→`いや、5回した`/`しました` を bare-count correction へ開通。standalone `5回した` は `5を回した` corruption なので numeric-object write guard で honest fallback 化。time/adjunct付き objectless count correction は残る ai-chat #1030/id942
- #1029: count-first dual-suru corruption——`5回確認した`/`10回予約しました` が `5回を確認した`/`1を0回確認した` corruption ではなく quantity adjunct 付き suru memory として開通。fullwidth count は unsupported quantity のまま honest fallback 化 ai-chat #1029/id941
- #1028: full-action occurrence-count correction——`昨日3回走った`→`いや、5回走った` を independent write ではなく count metadata retune へ開通。intransitive/suru/explicit-object/movement、implicit count target、cross-register を closure ai-chat #1028/id940
- #1027: objectless suru quantity correction——`昨日確認作業を2時間した`→`いや、3時間した` を conservative replacement へ開通。standalone objectless duration+する write は pseudo-topic corruption なので honest fallback 化 ai-chat #1027/id939
- #1026: object full-action quantity correction——`昨日補修紐を2メートル買った`→`いや、3メートル買った` が independent write になる write-ack lying を closure。objectless/explicit-object input とも conservative replacement ai-chat #1026/id938
- #1025: negative length-quantity correction——`いや、50メートル泳がなかった`/`いや、50メートルだけ` が exact negative surface replacement へ開通。polarity+quantity simultaneous correction も replacement。duration/count negative quantity は残件 ai-chat #1025/id937
- #1024: negative length-quantity exact scope——`昨日25メートル泳がなかった` の wrong-key/fake-object corruption を closure。bare/別量 query へは広げず、同量 positive/negative query だけ exact evidence に使う ai-chat #1024/id936
- #1023: positive-to-positive quantity correction——`いや、50メートル泳いだ`/`いや、50メートルだけ` が timeless duplicate ではなく surface replacement へ開通 ai-chat #1023/id935
- #1022: length quantity units——`25メートル泳いだ`/`100センチ走った` の object化 corruption を closure。unit conversion/quantity correction は残件 ai-chat #1022/id934
- #1021: short potential positive write coverage——`映画見れた`/`泳げた` を exact potential surface のまま write/query開通。negative potential/full られる ambiguity は honest fallback 維持 ai-chat #1021/id933
- #1020: intransitive manner te-ki scope——`泳いでこなかった`/`明日泳いでくる` を exact compound として closure。bare compound negative の `きませんで`/`読を読んで…` corruption も honest fallback 化 ai-chat #1020/id932
- #1019: te-ki negative/future scope——`買ってきませんでした`/`読んでくる` を exact compound として closure。plain positive/negative への scope overreach を止め、correction/cancellation は開通 ai-chat #1019/id931
- #1018: godan te-ki polite normalization——`買って/読んで/書いて/泳いで+きました` を casual core past へ closure。wo-drop/cross-register/correction と casual `泳いできた` も pin ai-chat #1018/id930
- #1017: object ばかり fusion——`映画ばかり見た`/`ばっかり` を弱い event canonical へ closure。negative は意味転換を避け honest reject、future cancellation と quantity approximation collision も pin ai-chat #1017/id929
- #1016: transport 来 orthography——`連れて来た`/`持って来る` 系を standard くる surface へ canonicalize。negative/future/correction/cancellation も cross-orthography 到達 ai-chat #1016/id928
- #1015: future wo-drop transport plan——`明日双子連れて行ってくる`/`防寒着持って行ってきます` 開通。長 object polite query の fused-length gap と wo-drop nominal cancellation(`Vるのやめた`)も closure ai-chat #1015/id927
- #1014: 持って transport——`傘持って行った/行かなかった/持ってこなかった/行ってこなかった` 開通。`持ってきました`→`持ちました` normalization と base negative steal も closure ai-chat #1014/id926
- #1013: wo-drop/fused transport——`子供連れて行った/行かなかった/行ってきた/行ってこなかった` 開通。irregular te-come negative derivation と `猫病院` fusion guard も closure ai-chat #1013/id925
- #1012: compound round-trip transport coverage pin——explicit `連れて行ってきた/こなかった` は既存開通を fixture 化。particleless nominal cancellation(`XをVるのやめた`)の stale plan/write-ack lying を closure ai-chat #1012/id924
- #1011: transport negative——`連れて行かなかった` 開通。`連れて行く` compound の `行き` stem 二重 index corruption と correction lifecycle も closure ai-chat #1011/id923
- #1010: directional te-come negative——`入って/帰って/出てこなかった` 開通。godan polite te-ki normalization(`入ってきました`→`入りました`)も修正 ai-chat #1010/id922
- #1009: fused negative round-trip——`映画見に行ってこなかった` 開通。te-くる negative cross-register equivalence も補強 ai-chat #1009/id921
- #1008: negative purpose-form——`映画見に行かなかった` も object+目的形へ split。correction の ungrammatical `を行った` 生成と full purpose correction 無視を closure ai-chat #1008/id920
- #1007: wo-drop purpose-form object fusion——`明日映画見に行く` を object+目的形へ split し `映画を見に行く予定` として future/past yes/no 到達。time/place-activity guard と round-trip `てきます` inverse も補強 ai-chat #1007/id919
- #1006: excess-form plain entailment——`飲みすぎた` memory が plain/polite/wo-drop `飲んだ？` に到達。stored-sideのみ reduce する directional candidate matching で逆方向 overreach なし ai-chat #1006/id918
- #1005: strict-future/past query routing——`明日飲んだ？` 系の reject が time-strip/generic topic fallback で bypass され past memory を echo していた構造を closure。`来年` classification と逆方向 tense mismatch は backlog ai-chat #1005/id917
- #1004: copula-event existence recall——`昨日収穫祭だった` が `収穫祭あった？` timed/timeless から exact semantic bridge で開通。existence query central routing は backlog ai-chat #1004/id916
- #1003: exact casual inverse future——`彫る？` の compound overreach を止め、`行ってくる？`/fused `算盤買う？` を deterministic inverse+exact topic-action composite で開通。base/compound entailment は exact-action contract 外 ai-chat #1003/id915
- #1002: generalized polite future——`編みますか`/`比べますか` 等の regular godan/ichidan terminal-か形を exact candidate surfaces で開通 ai-chat #1002/id914
- #1001: suru/godan-shi polite future——`確認しますか`/`製図しますか`/`見直しますか` と inverse `確認する？` を exact candidate surfaces で開通 ai-chat #1001/id913
- #1000: non-movement polite future yes/no——`映画を見ますか`/`働きますか` を lexicon-validated pairs(38 verbs)+exact-action matching で開通 ai-chat #1000/id912
- #999: negative polite terminal か——`映画を見ませんでしたか` の routing gap を closure(morphology/cross-register matching は既存だった)。casual bare `なかったか` は backlog ai-chat #999/id911
- #998: polite future movement yes/no——`明日図書館に行きますか`/`行ってきますか` を closed movement normalization+exact-action equivalence で開通 ai-chat #998/id910
- #997: round-trip future movement——`明日乾物屋に行ってくる`/`行ってきます` の write/query/cancel/ni-drop を lexicon extension で開通。bare departure greeting は従来維持、immediate state tracking は backlog ai-chat #997/id909
- #996: noun-list retrieval——`卵と牛乳とパン買った` の write-ack lying を compound indexing(2+と chain のみ)+matcher list-reduction で開通。`いや、来なくなった` stale plan(design-level 既知)と fragmentary `あとXも` は backlog ai-chat #996/id908
- #995: medial けど chain——`映画見たんだけどめっちゃ良かった` を boundary split で開通。eval attachment(#984)との composition で新規ロジックほぼゼロ。suru-activity eval compose は既存 frame 制約で scope 外 ai-chat #995/id907
- #994: chaos write-loss batch——`うんさっき買った` ack prefix fusion corruption(write-ack lying)修正+trailing けど/なんだけど strip で plan write loss 開通。medial けど chain/clock-spec copula/companion copula/greeting multi は backlog ai-chat #994/id906
- #993: polite past query——`映画を見ましたか` を lexicon-pair reverse map(447 pairs)で開通。gate は terminal か/？ で write shape 保護、unmapped verb は honest-None。negative/future polite は残件 ai-chat #993/id905
- #992: polite existence query——`明日出張がありますか` を collapse で開通(write は polite 対応済みで query のみ欠落していた register 不整合)。general polite verb collapse(`見ましたか`)は feasibility 調査済みで design-level backlog——polite_godan_past_forms 逆変換+lexicon validate で可能だが central 介入の regression risk 大 ai-chat #992/id904
- #991: casual plan-existence query endings——`明日出張あるっけ`/`よね` の dead-end を正規化で開通。timeless は ambiguity で honest-None 維持 ai-chat #991/id903
- #990: quantity-suffix fusion systematic batch——`30分程度`/`余り` inversion nonsense+近く/も/きっかり/あまり/ぴったり/弱 fusion を strip 一括拡張で根治。ai-chat #990/id902
- #989: quantity-modifier fusion——`1時間以上勉強`/`5分だけ昼寝` の garbage topic `以上勉強`/`だけ昼寝` write-ack lying を strip 拡張で根治。ai-chat #989/id902
- #988: bare monthless date——`25日に歯医者行く` を direction-dependent 月推論で開通(bare weekday と同 contract、に-marked のみ)。ai-chat #988/id901
- #987: uncertainty-marker fact pollution——`カレーかな` が value 融合 store+append される truthfulness violation を terminal かな/かしら reject で修正。ai-chat #987/id900
- #986: casual indefinite pronoun plan query——`明日なんかある？` が yes/no parser intercept で misleading denial(lying-class)だったのを interrogative exclusion 追加で修正。ai-chat #986/id899
- #985: intensifier-prefixed eval——`超美味しかった` の intensifier pseudo-topic corruption write-ack lying を honest-None+compound attach strip で根治、最悪だった na-eval stem 追加(最高 pair)。ai-chat #985/id898
- #984: multi-sentence eval attachment——`映画見た！面白かった！` flagship case が objectless eval の all-or-nothing discard で dead だった #982 completion。bare eval clause を前 topic の は-eval に attach。ai-chat #984/id898
- #983: leading reason-clause strip——`疲れてたから昼寝した` garbage key `たから昼寝`+`映画を暇だったから見た` inversion の causal corruption 二重 write-ack lying を根治。source-movement から無傷。ai-chat #983/id897
- #982: casual multi-sentence robustness——`映画見た！楽しかった！` の boundary fusion garbage key corruption(write-ack lying)を bang-split+single-parse reject で根治、trailing elongation `見たー` 開通。ai-chat #982/id896
- #981: occurrence verb batch——`犬が吐いた`/`猫が鳴いた`/`水が漏れた`/`こぼれた` 等動物 incident/spill 動詞(#979/#980 は probe-only label で ship 無し)。`Xを変えた` transitive は residual。ai-chat #981/id895
- #978: scoped-time clock change 開通——`明日の会議は4時に変わった` の stale-clock lying。leading time+の prefix を scope filter 化(mismatch は honest)。place change/`早まった`/plan where-query は residual。ai-chat #978/id894
- #977: postponement without new date 開通——`明日飲み会は延期になった`/`延期した` の stale-plan lying。dated occurrence 削除が truthful approximation(新日付不明の延期はこの日付はもう偽)。新日付付き topic-explicit redate は residual。ai-chat #977/id893
- #975: bare negative-decision cancel write-adjacency——multi-plan 下の `やっぱり行かないことにした` honest 全落ちを recency principle で修正(machinery 自体は既存だった。#974 residual 記述訂正)。ai-chat #975/id892
- #974: direct plan-cancellation 開通——`明日会議なくなった`/`明日美容院キャンセルした` の stale-plan lying class。両義 guard は構造的(future plan 存在時のみ発火、time 不一致は honest)。ai-chat #974/id892
- #973: write-side negative eval corruption 根治——`映画を面白くなかった` nonsense canonical を write 対応で解消+flip-flop chain 修正(negativity guard が eval adjective 自体の否定形を誤認し逆方向 correction を阻挡)。ai-chat #973/id891
- #972: negative eval correction 開通——`いや、面白くなかった` が honest 全落ちで stale positive eval echo(#959 residual closure)。機械派生 negative lexicon は correction-path 限定(write-side は design-level 維持)。pre-existing 発見: write-side negative eval は honest ですらなく object frame corruption `映画を面白くなかった`——backlog 記載。ai-chat #972/id890
- #971: 朝方 composite time fusion 修正——`今朝方目が覚めた`→garbage key `方目`(write-ack lying)。EVENT_TIME_WORDS composite-first ordering+day_offset daypart strip。`夕方` composite は既存 daypart 基盤と衝突し documented residual。ai-chat #971/id889
- #970: colloquial family companion fusion 修正(`嫁と買い物行った`/`旦那と出かけた`→`旦那とに` nonsense——companion lexicon に colloquial register 追加)。ai-chat #970/id888
- #969: excess-eval write coverage(`甘すぎた`/`長すぎた`——i-adj 機械派生 EVAL_ADJ_WRITE_LEXICON、sensation guard は excess にも拡張)。ai-chat #969/id887
- #968: SM bridge write tracking —— negative result(revert)。write→query→correction の single-message gap は correction routing hijack と引き換えになる design-level。multi-message client では完動
- backlog追加(#981 調査): `Xを変えた`(猫砂/電球)は blanket guard(line 3617)で意図的 reject——change-semantics correction との ambiguity 回避の保守設計。physical object discrimination(猫砂/電球は変える、予定は変えない)による selective 開通は design-level。`交換した`/`替えた` は開通済みで表現代替は存在
- backlog追加(#980 調査): adjunct-query over-echo——複数の同日 memory 存在下で `昨日どこで筋トレした？` が無関係 memory(ジョギング/走り)まで echo する noise lying。`昨日どこで映画見た？` は正しく単一 echo するため scan は条件依存——mainline strip(9087/9093)と adjunct scan の相互作用、deep matcher 級。`1万歩歩いた`/`腕立て50回やった` の counter-infix write は honest-None(coverage、#887 系統)
- backlog追加(#978/#979 調査): plan where-query(`明日どこで飲み会行く？`)は memory 存在下で全落ち——adjunct query strip が past 語尾(た/てる/ました)のみ要求し future plan に発火しない+scan の future surface leniency も必要な design-level(past where-query は開通済み)。place change(`新宿に変わった`)は slot rewrite 別構造で design-level
- backlog追加(#976 調査): forgetful-completion query gap——`昨日洗濯物を干し忘れた` は write/index されるが `昨日洗濯物干した？` query は honest fallback。truthful 応答は negative inference(忘れた=していない)が必要で polarity 推論の design-level。`溜まってる`/`効かない` の状態継続形は coverage 外(honest)
- backlog追加(#971 調査): extent-until movement(`飲み会2次会まで行った`)は index key `行き` に落ち topic query に false denial——`Xまで行った` の until-extent は destination extraction を破壊する。構造的曖昧性(飲み会の2次会 reading)もあり design-level。canonical verbatim は残るため generic movement query からは到達可能な半開き
- backlog追加(chaos970 発見): correction mis-targeting interaction——counter-first write rejection(`3個卵買った` honest-None、#887 設計)と組み合わさると、user の count correction `いや、5個だった` が failed write ではなく直前の無関係 write(牛乳)に insertion 適用され semantic corruption(`牛乳を5個買った`)。root fix は counter-first coverage か insertion-requires-existing-slot の制約だが、後者は add-info correction を潰す trade-off——design-level
- backlog追加(#968 調査): single-message client で write→query→correction が honest 全落ち——SM bridge が question を透過しない構造。修正は bare-correction block と specialized correction path の発火順序を含む correction routing 再設計が必要な design-level
- #967: na-eval copula steal corruption(`温泉最高だった`→fused key `温泉最高`+correction 後 false denial lying——copula 内 re-split)。ai-chat #967/id885
- #966: manner-adverb ni-drop corruption root fix(`ぴったり間に合った`→adverb key——canonical_event_topic exact-reject、strip は copula drift リスクで不採用)。ai-chat #966/id884
- #965: mid-position/leading すぐ corruption 修正(`昨日すぐ帰った`→ni-drop noun 誤認で write-ack lying——もう/ずっと型 strip、すぐり guard)。ai-chat #965/id883
- stale backlog 検証で2件 closure 確認(#964 時点検証): chaos947(future wh-clock `明日何時に起きる？`——clockless future intransitive が後続 batch で開通し全形 echo 完動)と chaos941(compound-negative echo——`食べきれなかった` 正規 godan negative で echo)は既解決。handover から除去
- #964: causal-connective infix corruption 修正(`だから牛乳買った`→`牛乳をだから買った` 非文法——接続詞 strip)。ai-chat #964/id882
- #963: polarity-adjective false negative 修正(`つまらなかった` が negative event 誤判定で correction 不能——eval lemma exempt)。ai-chat #963/id881
- #962: ほど approximation fusion 修正(`2時間ほど勉強した`→topic `ほど勉強`——approximation strip に ほど 追加)。ai-chat #962/id880
- #961: み-noun negative corruption 修正(`休みなかった`→`休をみなかった` nonsense——lexical み-noun guard+existence lexicon 拡張)。ai-chat #961/id879
- #960: clock-range copula fusion 修正(`3時から5時まで会議だった`——copula topic strip、residual は bare contraction scan leniency matcher 級)。ai-chat #960/id878
- #959: bare adjective correction(`いや、つまらなかった`——eval lexicon EVAL_ADJ_LEXICON に共通化+slot rewrite)。ai-chat #959/id877
- #958: particle-less topic eval(`昨日映画面白かった`——closed adj lexicon で boundary 機械的確定+bare wh-eval query `映画どうだった？` 拡張)。ai-chat #958/id876
- #957: copula cost fusion(`ランチ1000円だった`→fused key write-ack lying——amount は surface content、index key は裸 noun)。ai-chat #957/id875
- #956: consecutive-correction adjacency(flip-flop chain 2件目 silent failure——corrected event を1 turn bridge、documented design supersede)。ai-chat #956/id874
- #954: correction-through-noise 開通(user-listed gap closure——noise interjection が write-adjacency を殺していた二重構造を skip 扱いに統一)。ai-chat #954/id872
- #953: verb-suffixed companion contrastive correction(`いや、母じゃなくて父と見た` phantom write+stale memory double corruption 根治)。ai-chat #953/id871
- #952: manner query `どうやって` fusion+misleading(interrogative-lead strip 一行——user-listed backlog closure)。ai-chat #952/id870
- #950: bare recipient correction inversion(`いや、佐藤さんだった`→`佐藤さんを田中さんに送った` nonsense——transfer verb recipient slot rewrite)。ai-chat #950/id869
- #951: ni-drop means+destination fusion(`電車で実家行った`→fused key `電車で実家` の write-ack lying——transport means を manner slot に拡張、index key は destination)。ai-chat #951/id868
- #949: bare correction slot routing——companion(`父を母と見た` inversion)/means/destination(phantom write)3 class を adjunct slot rewrite に。ai-chat #949/id867
- #948: bare place correction meaning-inversion(`いや、新宿だった`→`新宿を渋谷で見た` nonsense——place-like noun は で-adjunct rewrite に)。ai-chat #948/id866
- #947: copula_state quantity phantom memory(crowded 下の bare count correction が standalone write に堕落し `昨日3杯だった` phantom+false-ack——quantity topic reject で honest 化)。ai-chat #947/id865
- #946: verb-suffixed clock query misleading denial 根治(`明日何時に起きる？`——plan 存在下で denial)。ai-chat #946/id864
- #945: suru_future leading-も fusion(`明日も掃除する`→fused key `も掃除` で到達不能)。ai-chat #945/id863
- #944: existence が-drop clock fusion(`9時にミーティングあった`→fused key `9時にミーティング` で到達不能+correction 後 stale key 残存)。ai-chat #944/id862
- #943: bare clock correction(`いや、4時だった`——#901 bare amount parallel)。ai-chat #943/id861
- #942: んー filler correction block(`んー、いや、X` 認識失敗——correction noise 残件)。ai-chat #942/id860
- #941: timed cost query misleading denial(cost filter 空時に全経験 denial——cost 特化 denial 化)。ai-chat #941/id859
- #940: 呑/飲 orthographic unification(`呑んだ` write→`飲んだ？` query miss——観/見と同じ lying-class)。ai-chat #940/id858
- #939: implicit clock correction lying-class(`いや、10時に退社した`→phantom write 二重 corruption——token_rewrite で根治)。ai-chat #939/id857
- #938: 出かける steal corruption(`渋谷出かけた`→`渋谷出をかけた` nonsense——object frame steal)。ai-chat #938/id856
- #937: variant-kanji verb batch(`ビール呑んだ`/`タバコ吸った`/`プレゼント贈った`——lexicon 未登録)。ai-chat #937/id855
- #936: daypart-compound guard(`昼前に出かけた`→`今日前に出かけた` nonsense——strip guard 追加で honest-None 化)。ai-chat #936/id854
- #935: person-arrival inversion(`母来た`→`母に来た` direction inversion nonsense)。ai-chat #935/id853
- stale backlog closure 確認(#978 時点検証): negative-eval adjective write(#965 記載)は #973 で closure 済み——write lexicon 拡張+sensation guard 対称拡張+flip-flop chain まで開通。handover から除去
- backlog追加(#935 副作用): bare person+来た query の empty-memory が movement denial から generic fallback に degrade(honest は維持・object query と同挙動)。query-side person-arrival canonical 認識の復元は design-level
- backlog追加(chaos952 発見): bare contrastive の objectless companion fragment write は marginal documented。copula cost fusion は #957、recipient correction は #950 で closure。
- #934: work-shift suru-noun corruption(`早出した`→`早を出した` nonsense——object frame steal)。ai-chat #934/id852
- #933: left-on continuative index corruption(`テレビつけっぱなしだった`→non-word index key)。ai-chat #933/id851
- #932: missed-transport corruption(`電車乗り遅れた`→`電車乗りが遅れた` nonsense——occurrence 遅れた との compound 競合)。ai-chat #932/id850
- #931: te-shimau completive collapse(`食べてしまった`→`食べた`)。quantity guard 拡張は game828 退行で revert(設計境界確認)。ai-chat #931/id849
- #930: X-忘れる stem gap corruption(`宿題やり忘れた`→`宿題やりを忘れた` nonsense——stem-fusion class)。ai-chat #930/id848
- #929: completion compounds X-きった(`ケーキ食べきった`/`本読みきった`——完食/読了の最高頻度 auxiliary)。ai-chat #929/id847
- #928: object excess variants(`スマホ見すぎた`/`本読みすぎた`——composite alternation 未登録)。ai-chat #928/id846
- #927: composite frame time-as-topic skip-not-reject(occurrence #598 pattern との不整合で objectless excess+time が死んでいた構造 bug——instrumentation 調教で特定)+quantity-word object corruption guard(`すこしを食べすぎた` nonsense)。ai-chat #927/id845
- #926: timed bare cost query closure(`昨日いくら使った？`——consumer post-filter)。cost query coverage 完結。ai-chat #926/id844
- #925: bare cost query scan-all 開通(`いくら使った？`——scan_all sentinel mirror)+**scan-all sentinel leak の pre-existing latent bug 修正**。timed bare variant は backlog。ai-chat #925/id843
- probe採集(#919-#924期): 新規 backlog——(a)bare cost query 「いくら使った?」(topic必須の cost regex が objectless spend を拾えず misleading denial——円-amount indexed scan の設計級)、(b)multi-event te-chain 「映画を見てカレーを食べた」 echo 到達性(surface の te-form が query verb と aspect mismatch——multi-event split か matcher leniency の設計級)、(c)place-noun bare-copula plan(「日曜は美容院」——noun discrimination 設計級)。copula-past event existence echo は #1004 で closure。probe の新規 corruption 発見は停止——coverage 飽和を確認
- #923: **time-subject fact corruption 根治**——`日曜は美容院` が nonsense fact `日曜=美容院` に store され confabulated confirmation を返していた severe lying class。place-noun plan coverage は design-level backlog。ai-chat #923/id841
- #924: すごい/凄い/ひどい attributive strip(#866/#920 class 拡張)。ai-chat #924/id842
- #921: uncertain/frequency guard wo-drop 補完(`たぶん風邪ひいた` fusion corruption を honest-None 化——pinned design intent に整合)。ai-chat #921/id839
- #922: mid-position やっぱり strip(write-ack lying 修正、correction opener は無傷)。ai-chat #922/id840
- #919: 呼ぶ verb family lexicon 登録(`タクシー呼んだ` 全落ち修正)。ai-chat #919/id837
- #920: na-adjective attributive strip(`便利なアプリ見つけた` write-ack lying——#866 i-adj の na-adj 残件)。ai-chat #920/id838
- #918: continuing-state(XからYている)は **negative result**(recall path の から-surface fragment echo——active lying で revert、再挑戦指針あり)。salvage: pre-existing の から-fusion corruption(`から熱` topic)を guard 修正。event suite 1522 keys。ai-chat #918/id836
- #917: eval round 2(長かった/安かった等)+eval-frame place extraction(スーパーで卵が安かった の fusion)。coverage census 12/18 echo。event suite 1521 keys。ai-chat #917/id835
- #916: eval adjective batch(感覚・味覚・温度——寒かった/ぬるかった/きつかった/辛かった 等)。corruption fuzz 11/12 truthful で corruption 枯渇を確認。event suite 1520 keys。ai-chat #916/id834
- #915: season attributive strip(今年初めての雪が降った の write-ack lying——index strip+matcher leniency 2点)。event suite 1519 keys。ai-chat #915/id833
- #914: interval-adjunct reorder corruption 修正(10年ぶりに映画を見た→nonsense canonical)。久しぶりに surface 保持の副次改善。event suite 1518 keys。ai-chat #914/id832
- #913: bare-muri cancel write-adjacency(複数 plan 下で やっぱり行けなくなった が全落ち——直前 write の plan を cancel)。event suite 1517 keys。ai-chat #913/id831
- #912: objectless wait activity 開通(病院で2時間待った——待つが activity lexicon 未登録だった lexical blind spot)。event suite 1516 keys。ai-chat #912/id830
- #910: measure-fusion guard(ベンチプレス60kg fusion 遮断)+te-fragment guard(転んで-chain fragment canonical 遮断)。event suite 1514 keys。ai-chat #910/id828
- #911: relative-day redate 開通(やっぱり明後日に変わった——time_target_date の relative-day+に latent gap)。event suite 1515 keys false 0。ai-chat #911/id829
- #909: が-full existence leading-adjunct extraction(`授業で漢字のテストがあった`の write-ack corruption 根治)。bare query matcher leniency gap は design-level backlog。event suite 1513 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #909/id827
- #908: 急に/突然 lead-adverb fusion 修正(write-ack corruption)。event suite 1513 keys、同上。ai-chat #908/id826
- #907: **bare-weekday redate past-collapse 修正(重大 corruption)**——`やっぱり水曜に変わった`が plan を今日/過去に移動させ write-ack lying+wrong-date。future invariant で週 bump。event suite 1513 keys、同上。ai-chat #907/id825
- #906: object-quantity count correction(`いや、2本買った/だった`)——shopping log 数訂正 lifecycle 開通。duration frame の volume-counter hijack 構造問題も根治。event suite 1510 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #906/id824
- #905: person-count companion correction(`いや、一人だった`の object meaning-inversion corruption 根治——user-listed backlog closure)+kanji 親族 companion lexicon(従兄と fusion 根治)。event suite 1509 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #905/id823
- #904: bare weekday write 開通——normalization 層の に 挿入で全 frame を実証済み tense-directed 経路に収束(`土曜実家に帰る` の write-ack corruption 根治)。weekday-compound 設計転換(documented supersession——time-reading 誤りは近真、compound-reading 誤りは corruption の非対称性)。が-drop weekday+に override latent bug+query rewrite corruption 修正。event suite 1508 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #904/id822
- #903: negative result——bare 週末 write widening は意図的設計 pin(compound object 曖昧性で conservative reject)と衝突し revert。design-level backlog: 週末-compound lexicon による両立。ai-chat #903/id821
- #902: honorific recipient corruption 根治——`Xさん/くん/ちゃんにY送った` が nonsense canonical `さんにYをX送った` になる二重 corruption(place peel が敬称を fragment 誤認)。日常会話の支配的 register。event suite 1507 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #902/id820
- #901: bare amount correction(`いや、3000円だった`)——insert/rewrite 開通+yen object-replace corruption(支払い memory が消える meaning-inversion)根治。event suite 1506 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #901/id819
- #900: subject/clock contrastive correction(`XじゃなくてYだった`の subject/clock 位置)+rekey lying 根治(key token 消失時の denial)。event suite 1505 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #900/id818
- #899: bare clock/redate correction の recency disambiguation——複数 plan 下で write-adjacent plan を優先。chaos probe 発見の interaction bug。event suite 1504 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #899/id817
- #898: clock-change correction(`それ10時に変わった`/`Xは10時に変わった`)——date 保持で clock slot のみ書き換え、exactly-one gate 共有。event suite 1503 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #898/id816
- #897: copula-plan yes/no reachability——`Xある？` が copula-plan を denial する write-ack lying 根治(fused-verb ある strip+clock copula event_is_future 不可視修正+weekday timed query 開通)。event suite 1502 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #897/id815
- #896: bare weekday existence 双方向(金曜飲み会ある/あった)tense-directed 開通+が-drop frame の latent 方向 bug(future existence が backward 解決される wrong-memory)根治。event suite 1501 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #896/id814
- #895: copula-plan lexicon 拡張(ミーティング/ライブ/デート等11語)+clock copula plan(明日9時にミーティング)開通。event suite 1500 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #895/id813
- #894: cross-topic suru completion(会議室予約しなきゃ+予約した)——objectless suru completion が全 topic scan で compound obligation を履行済みに。ambiguity gate conservative。event suite 1499 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #894/id812
- #893: casual wo-drop object future(明日牛乳買う/明日は仕事休む)開通——plan の支配的 register。bare weekday 双方向(金曜映画見る/見た)tense-directed 解決+garbage topic corruption 根治。truncation mojibake(BPE 境界のマルチバイト分割)根治。event suite 1498 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #893/id811
- #892: **single-message write-adjacency bridge**——history-less client で全 anaphora(cancel/eval/correction)が死んでいた systemic latent gap を根治。pronoun passive cancel+bare quantity correction 開通、object_replace corruption guard。event suite 1497 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #892/id810
- #891: **completion supersede closure**——positive completion write が同 object+同 verb-family の obligation を履行済みに。verb-family root 抽出+exactly-one gate で overfire 防止。副次で listing mojibake(crowded 時のマルチバイト途中切断)根治。event suite 1496 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #891/id809
- #890: 直接 obligation interrogative(何しなきゃ？)開通——denial-in-presence 修正。ai-chat #890/id809
- #889: object-quantity correction(いや、卵は2パックだった)開通——conservative exactly-one gate、flip-flop chain 完動。event suite 1494 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #889/id808
- #888: cost-amount fusion(交通費1000円かかった)修正——amount infix split。bare contraction query の matcher 級残件と bare万 は backlog に正直記載。event suite 1493 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #888/id807
- #887: counter/unit fusion corruption class 根治——shopping 最高頻度域、object-first 曖昧性なしの構造分析で guard 精緻化+scan-side 一元化、game787 pin 正当更新。event suite 1492 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #887/id806
- #886: temporal-period noun object corruption(月末払った→月末を払った不可能)guard+きっちり manner。event suite 1491 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #886/id805
- #885: lead manner-adverb corruption class(速く/そっと/こっそり/急いで)根治——manner-infix canonical で content 保持、place lookahead。event suite 1490 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #885/id804
- #884: movement Xとか/だけ corruption 根治——canonical 非文法化+query scan 全滅の二重 broken、3 frame に particle drop。event suite 1489 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #884/id803
- #883: te-oku obligation contraction(買っとかなきゃ/しとかなきゃ)collapse——backlog の大物 closure、godan explicit table+suru generic。event suite 1488 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #883/id802
- #882: 中-deadline collapse(今週中に/今日中→Xまでに)——bare形corruption根治+に-form開通。event suite 1487 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #882/id801
- #881: occasion/conditional adjunct fusion(有給で/暇なとき/たら-conditional/いつか)根治——たら系列はguarded regex+ noun 保護pin。event suite 1486 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #881/id800
- #880: trailing-の fragment(#869 mirror)+キャンセルし stem。次号: conditional/occasion adjunct fusion(有給で/暇なとき/たら-conditional)。event suite 1485 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #880/id799
- #879: cancel-form adjunct strip——`Xなんかいらなくなった` silent cancel miss 修正、5 cancel handler に strip_cancel_obj 適用。completion supersede は verb-family 必要な設計級と live 確認(deferred 妥当)。event suite 1484 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #879/id798
- #878: recall-opener fusion(そうだ/そういや/思い出した)根治。次号: cancel form 内 adjunct(`Xなんかいらなくなった` cancel miss)か次の chaos probe。event suite 1483 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #878/id797
- #877: へ-particle desire/nakya 開通+ヤバい intensifier strip。次号: recall-opener fusion(そうだ/そういや/思い出した)。purpose-compound は ambiguous と確定し documented。event suite 1482 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #877/id796
- #876: focus particle(くらい/こそ/すら/さえ/しか)+temporal(あとで/今度)fusion 根治。次号: へ-particle desire/nakya gap+ヤバい intensifier。backlog: purpose-compound/stem-fragment(設計級)。event suite 1481 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #876/id795
- #875: trailing suffix-particle fusion(なんか/なんて/など/ばっかり)を wrapper strip で根治。次号: focus particle(くらい/こそ/すら/さえ/しか)+temporal adverb(あとで/今度)fusion。event suite 1480 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #875/id794
- #874: emphasis-intensifier corruption 根治——normalization strip は degree-adverb 設計違反と battery 検出で方針転換、wrapper index-strip(surface verbatim)で全 frame 一貫修正。backlog: trailing なんか fusion、bare future wo-drop(`明日牛乳買う`、設計級)。event suite 1479 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #874/id793
- #873: nakucha collapse(`行かなくちゃ`→なきゃ正規化、propagation 不要)+なっちゃった loss 拡張。次号: 強調副詞 corruption クラス(めちゃ/すっごい/ぜひ/ほんと/絶対 leading)を normalization strip で根治。event suite 1478 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #873/id792
- #872: iranai loss cancel——`もうXいらなくなった` corruption 根治、desire/obligation 両 surface を exactly-one gate で cancel。次号: なくちゃ contraction collapse+なっちゃった loss 拡張。event suite 1477 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #872/id791
- #871: global final-particle strip——`まだXてないよ` corruption 修正+desire/obligation inconsistent coverage 解消。よね/んだよね は tag-question epistemic guard で write 不可維持(退行は battery が検出)。次号: いらなくなった cancel。event suite 1476 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #871/id790
- #870: explanatory/final particle normalization——`たいんだ`/`なきゃいけない`/`なきゃな` を collapse+strip で開通、scan 一貫性を propagation なしで確保。次号: final particle global strip(`まだXてないよ` corruption 修正)。event suite 1475 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #870/id789
- #869: leading-の topic corruption 修正(`先週のXまだしてない`→topic `のX`)——valid noun exception(のり/のど)で両立、初回実装の退行は suite が検出。次号: explanatory-のだ/final particle normalization。event suite 1474 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #869/id788
- #868: te-kara adjunct fusion 修正(`XてからYなきゃ`→stem fallback)。backlog: の-leading topic corruption(`先週の洗濯まだしてない`——次号)、explanatory-のだ/final particle coverage(`たいんだ`/`なきゃいけない`/final な)。event suite 1473 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #868/id787
- #867: i-adjective attributive key strip 根治——past-object frame の write-ack lying class(`新しい靴買った`ack→`靴買った？`不可視)を parse wrapper post-process で修正、central 変更も無退行。次号: `XてからYなきゃ` adjunct fusion。event suite 1472 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #867/id786
- #866: companion/attributive fusion 修正——`友達とX`/`新しいX`/`一人でX` の systematic write-ack lying class を enum strip で修正(desire/nakya)。**同一 corruption が past-object frame にも存在**(yes/no casual path のみ到達不能、recall path は suffix-matching で開通——次号、設計判断必要)。event suite 1471 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #866/id785
- #865: trailing-particle fusion 修正(`Xとか/だけ/も` suffix)+`まず` strip。次号の大物: **companion/形容詞 attributive fusion**(`友達とX`/`新しいX` 全 fusion の systematic write-ack lying class)。event suite 1470 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #865/id784
- #864: colloquial intensifier fusion 修正——`超`/`めっちゃ` を desire/nakya strip に追加。次号: **trailing-particle fusion**(`牛乳とか/だけ/も買わなきゃ`→suffix fusion)、`まず` adverb。event suite 1469 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #864/id783
- #863: obligation loss `X買わなくなった` 根治——desire loss parallel の三重 broken を obloss cancel+negative-stem fragment guard で修正。interaction 検証済み(同 verb 複数 obligation での object exactly-one 保持)。次号: **`超`/`めっちゃ` intensifier fusion corruption**。event suite 1468 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #863/id782
- #862: desire stem-specific listing(`食べたいものある？` misleading denial 修正)+obligation listing(`やることある？`)開通。次号候補: **obligation loss `牛乳買わなくなった` 三重 broken**(desire loss と parallel class、corruption 確認済み)。event suite 1467 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #862/id781
- #861: desire loss 三重 broken 根治——`X行きたくなくなった` が disappearance frame corruption+cancel 無+stale echo だったのを loss cancel+write-side たく-fragment guard で修正。backlog: desire stem-specific/obligation listing query 到達性(次号)。event suite 1466 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #861/id780
- #860: obligation emphasis-adverb fusion 修正——`絶対X買わなきゃ`→topic `絶対X` の write-ack lying class。副次で `早く寝なきゃ` 開通。次号候補: **`X行きたくなくなった` 三重 broken**、**desire listing query misleading denial**。event suite 1465 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #860/id779
- #859: deadline obligation——`明日までにXなきゃ` 開通+`明日までXなきゃ`→topic `までX` fusion corruption 修正(nakya/desire time group が deadline marker consume)。chaos probe 発見backlog: nakya adverb strip 無し(`絶対牛乳買わなきゃ` fusion)、**`X行きたくなくなった` 三重 broken**(corruption+cancel無+stale echo)、**desire listing query misleading denial**(`食べたいものある？`)、desire cancel variants 未到達。event suite 1464 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #859/id778
- #858: obligation release cancel——`やっぱりXなくていい`/`もうXなくていい` の明示 release 語彙で obligation 削除(exactly-one gate、desire は非対象で conservative)。残件: completion supersede(設計級)、**`明日までレポート出さなきゃ`→topic `までレポート` fusion corruption**(次号対応)、`Xっとかなきゃ` contraction。event suite 1463 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #858/id777
- #857: obligation yes/no query reachability——`牛乳買わなきゃ` が自分自身の verbatim query で denial していた write-ack lying class(#852 desire と同構造)修正。副次: all_plan_order pin を cap-robust rows 検証に恒久修正(cumulative memory の cap 発動で無退行に壊れる脆弱性)。残件: obligation lifecycle(completion supersede/release cancel `なくていい`)設計級。event suite 1462 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #857/id776
- #856: desire coverage batch——が-marked desire `寿司が食べたい`(正規形なのに全落ち)、godan stem 拡張(走り/書き/作り/乗り/泊まり/撮り/歌い)、frequency fusion `毎朝走りたい`→topic `毎朝` corruption 修正。残件probe発見: **obligation `牛乳買わなきゃ` も同じ write-ack lying class**(verbatim query `牛乳買わなきゃ？` が denial)、obligation completion supersede 無し(買った後も pending 残存)、`行かなくていい` cancel 未対応。event suite 1461 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #856/id775
- #855: desire opener fusion corruption 修正——`やっぱり温泉行きたい`→topic `やっぱり温泉` non-word key(cancel path は upstream strip するのに positive write は未 strip)。#853 と同構造で opener strip。chaos probe が desire interaction の収穫源として機能。残件: contrastive supersede(全 event 共通設計級)、が-marked desire(#856)。event suite 1460 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #855/id774
- #854: casual-query manner adjunct strip——`映画一人で見た？` が garbage topic `見`+misleading denial 二重 broken だった user-visible lying 修正(positive/negative 両 preprocessing で [数]人で/みんなで等 strip、既知 good plain form へ収束)。mid/leading/を-form/negative 全形 truthful echo。bare-verb objectless は stem-query 設計級 backlog 継続。event suite 1459 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #854/id773
- #853: desire manner-adverb fusion corruption 修正——`早く寝たい`→topic `早く`/`ゆっくり食べたい`→topic `ゆっくり` の non-word index key(全 query 到達不能の死んだ記憶)を adverb strip で修正。verbatim surface 保持で echo truthful。event suite 1458 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #853/id772
- #852: desire yes/no query reachability——`沖縄行きたい` の記憶が自分自身の verbatim query `沖縄行きたい？` からすら到達不能だった write-ack lying class 修正(query body を write frame reparse で同一 topic 導出、desire surface のみ echo)。副次: 日付跨ぎで発現した pre-existing fixture 問題2件修正(game729b の month-inference 固定 pin 動的化、weekmonth certificate month pins の #847 後 truthfulness 整合——どちらも clean main で再現確認済み、システムではなく fixture の問題)。event suite 1457 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #852/id771
- #851: connection negative completion——`まだWi-Fi繋がってない`/`ネット繋がってない` 開通(occurrence alternation に te-negative 追加のみ、write/query/cross-polarity 完通)。残件backlog: `いや、繋がった` bare correction が target scan で fire しない(dynamic 級)、**`映画一人で見た？` mid-adjunct casual query が topic `見`(動詞 fragment)抽出で garbage denial+misleading 二重 broken**(query parser 設計級)。event suite 1456 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #851/id770
- #850: composite frame place extraction——`ATMでお金引き出した`→topic `ATMでお金` nonsense canonical corruption 修正。composite verb frame にだけ place group が無かった構造的欠落(wo-drop/occurrence は extraction 済み)。occurrence と同じ post-extraction で canonical `お金をATMで引き出した` truthful 化。event suite 1455 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #850/id769
- #849: comma-less opener fusion 修正——`いや映画見た`(comma 無し)が topic `いや映画`・canonical `いや映画を見た` nonsense memory になっていた corruption。canonical guard で opener 始まり topic reject→fallback path が strip parse。`違う` は実形容詞で意図的除外、`嘘をついた` content use は完全一致除外で保護(game830 pin が検出)。残件backlog: crowded memory での discourse-adjacent correction scan dynamic capture(comma ありと同クラス)、`楽しかった？` bare eval query の malformed denial(topic に predicate 捕捉)、approximation canonicalization(`3時間ぐらい`→`3時間` の精度喪失)。event suite 1454 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #849/id768
- #848: **inverted-ack lying class 根治**——`いや、映画見た` 等 correction opener 付き positive write が memory に store されながら failure ack(`答えられません`)を返していた不整合。store path(positive-correction fallback)と ack/fallback gate の認識不一致が根因——positive_correction_fallback_write helper で共有化。`違う/うそ/やっぱり` opener 同様。negative remainder と parse 不能は fallback+非store で一貫を確認。event suite 1453 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #848/id767
- #847: **filtered-to-empty misleading denial 根治**——`昨日熱が出た` 記憶下で `熱下がった？` が `熱の経験はまだ覚えていません` と偽っていた構造的クラス(verb/time/subject/polarity filter で候補が空になると index に記憶があるのに「全く無い」と主張)。filter 前の index hit を記録し、filtered-to-empty は honest fallback へ。真の空 index のみ従来 denial。pin 12件正当更新(misleading 固定だった corruption-era pin)。残件backlog: scoped denial(動詞限定「読んだ経験は無い」)と actual-date echo は設計級。event suite 1452 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #847/id766
- #846: objectless payment 払い開通——`払った`/`現金で払った`/`コンビニで払った` が全て honest-None だった最高頻度 self-log 動詞の欠落修正(OBJECTLESS_ACTIVITY_VERBS 登録)。stem→te テーブルで `払ってない`/`まだ払ってない` negative completion まで開通。object-explicit 形(`千円払った`)は従来通り。event suite 1451 keys false 0、全 regression 無退行、scaling 49/49。ai-chat #846/id765
- #845: leading また strip+**duration-adverb topic guard**——`また買った`→`またを買った`、`10分早く着いた`→`10分早くに着いた` nonsense 修正。mid-また pin は corruption 修正に伴い正当更新。event suite 1450 keys false 0。ai-chat #845/id764
- #844: passive/occurrence lexicon batch——`霜降りた`→`霜を降りた` impossible transitive corruption 修正(weather verb list に casual 降りた 追加)、object-passive theft(`財布盗まれた`)、experiencer passive(からかわれた/ばかにされた/笑われた)、nature occurrence(暮れた/昇った/解けた/凍った/見えた)。event suite 1448 keys false 0。ai-chat #844/id763
- #843: X-出す outburst batch(語順 inversion corruption 修正)+**suru frame subject-steal guard**——particle-less subject input が suru topic 化する stealth corruption(garbage index key)を honest-None 化。event suite 1447 keys false 0。ai-chat #843/id762
- #842: X-始める/X-かけ inchoative batch——transitive は3サイト登録、intransitive(泣き/走り/働き/降り)は INTRANSITIVE_ACTION_TOPICS 登録+**subject-steal guard**(particle-less subject input を drop-wo が compound 内部 split する corruption を reject)。event suite 1446 keys false 0。ai-chat #842/id761
- #841: X-間違える/逃す/直す compound batch + **composite frame concatenation guard**——`見間違えた`→`見を間違えた` nonsense 修正。guard は composite にも必要だった(bare tail verb が alternation にある family 初)。event suite 1445 keys false 0。ai-chat #841/id760
- 残件backlog: desire(`行きたい`)write-ack/retrieval asymmetry(lying ではないが read 不可)
- #840: daypart+まで complement corruption を honest rejection 化——`朝まで起きてた`→`今日まで起きてた` nonsense 遮断。`夜(?!中)` backtracking 修正。coverage(full parse)は frame に daypart-complement group が無く設計級——timeless 保存は negative query noise corruption を起こすため却下(suite が検出)。clock `3時まで` は従来通り正開通。event suite 1444 keys false 0。ai-chat #840/id759
- 残件backlog: daypart+まで complement の full coverage(write frame 拡張+date binding 設計)
- #839: X-損なう batch + **になる-frame concatenation guard**——`パン買い損なった`→`パン買い損になった` nonsense hijack を compound 登録+guard で修正。legit になる は無影響のゼロ偽陽性構造。焼きすぎ/沸かしすぎ/茹ですぎ も登録。event suite 1443 keys false 0。ai-chat #839/id758
- #838: X-忘れる compound batch——forget-to-do 14動詞(消し/閉め/締め/かけ/止め/入れ/差し/切り/言い/書き/送り/払い/返し/置き+忘れた)の意味 inversion corruption 修正。bare は guard honest-None、query echo は exact-only で安全確認済み。event suite 1442 keys false 0。ai-chat #838/id757
- #837: **meal-noun object topicalization corruption 修正**——`昼飯は食べた`/`夕飯はまだ食べてない` が meal-noun strip で objectless memory に corruption し到達不能になっていたのを、eat-verb remainder では particle-drop rewrite に変更して修正。frame-setting(copula/explicit object)は無変更。event suite 1441 keys false 0。ai-chat #837/id756
- #836: うっそ correction opener + **correction ordering 根治**——crowded memory 下で bare negative correction が無関係の objectless memory を silent 書き換えする ordering bug(discourse target 優先に変更)+ is_correction gate marker 不整合を修正。`ごめん嘘`/`うそうそ` は既開通と判明(backlog 誤記)。event suite 1440 keys false 0。ai-chat #836/id755
- #835: 切らす lexical batch——`トイレットペーパー切らしてた` の topic 融合 corruption を lexical 登録(positive/te-table/chain table)で解消。full-form progressive/present は全動詞共通 honest-None boundary。**#834 誤記訂正**: bare te-chain stem-topic は OBJECTLESS_ACTIVITY_VERBS の意図的設計で corruption ではない。backlog: `うっそ` correction variant、movement-lead chain。event suite 1439 keys false 0。ai-chat #835/id754
- #834: compound batch 3——transitive(繰り返す/引き抜く/抜く系5種/見届ける/追い越す/振り返る)+ occurrence intransitive(仕上がる/出来上がる/立ち上がる系/立ち直る/終わる系)一括登録。**bare correction latent bug 修正**: gate charset が が/に/を を除外するため verb-internal particle 複合動詞(`いや、仕上がった`/`いや、間に合った`)が correction として受理されなかった問題を closed list で開通。`まだ仕事仕上がってない`→`いや、仕上がった` loop 完通。backlog: 切らす lexical gap(#835 で解消)、negative occurrence 内 place adjunct の correction interaction。なお当初 corruption と記載した bare te-chain stem-topic(`買ってきた`→topic `買い`)は OBJECTLESS_ACTIVITY_VERBS の意図的設計と判明——objectless transitive は stem topic で記憶する設計で corruption ではない(#835 で訂正)。event suite 1438 keys false 0。ai-chat #834/id753
- #833: compound batch 2——残存 steal 18動詞(取り出す/差し入れる/受け渡す/切り取る 等)+coverage class(換える/込む/上げる family)一括登録、te-negative 対応。追いつくは ni-particle で意図的除外。event suite 1437 keys false 0。ai-chat #833/id752
- #832: **compound-verb steal batch + concatenation guard**——連用形+tail 複合動詞の systematic corruption(思い出した→思いを出した 等)を compound 登録+exact concatenation guard で根治。object 付きは longest-first で正開通、bare objectless は guard で honest-None。suru guard は compound-only set(練習した等の兼用衝突回避)。乾かす/残す/壊す/申し込む/届ける/履く/着る も開通。event suite 1436 keys false 0。ai-chat #832/id751
- #831: te-negative table batch(入れて/断って/捨てて)——`まだ予約入れてない`/`まだ誘い断ってない`/`まだゴミ捨ててない` 開通、query/correction loop 無改変完通。`乗って`は ni-particle 動詞で意図的除外。event suite 1435 keys false 0。ai-chat #831/id750
- #830: **うそ correction opener**——`うそ、直した`/`嘘、直した` が leading strip と prefix 要件の interaction で全落ちしていたのを marker 一本化で修正。negative direction(`うそ、行ってない`)と polarity flip-flop chain も開通。`嘘をついた` content use 無影響、bare `嘘` delete 無退行。event suite 1434 keys false 0。ai-chat #830/id749
- #829: **compound verb 売り切れる corruption 修正**——`パン売り切れた`→`パン売りが切れた` nonsense を複合動詞登録+guard で修正(#722 の occurrence 版)。te-negative も同時開通。`品切れた` corruption guard、`息切れた`/`電球切れた` 影響なし。event suite 1433 keys false 0。ai-chat #829/id748
- #828: **suru-hijack guard + occurrence batch 3**——`ゴミ出してない`/`パソコン直してない` が suru-negative frame に stem-concatenation topic(`ゴミ出`)で hijack されていた latent corruption を guard で根治(positive drop-wo frame へ委譲)。te table し-stem 補完(出して/直して/焦がして/倒して/回して/見逃して)、occurrence te-negative batch 3(上がる/消える/間に合う/残る)。event suite 1432 keys false 0。ai-chat #828/id747
- #827: **non-completion batch 2**——治まる/貯まる/見つかる/決まる te-negative completion、直る positive+negative 新規、drop-wo 済ませる。query/correction loop 無改変開通。吹くは笛を吹くとの両義で backlog(引くと同パターン)。event suite 1431 keys false 0。ai-chat #827/id746
- #826: **cessation completion batch + 引く hijack guard**——止む/止まる/下がる/片付く の te-negative completion と positive 止んだ 開通、simple-present(`まだ雨止まらない`/`まだ熱下がらない`)も closed map 拡張。**strip_aspect 鼻音便 blind spot 修正**(`止んだ`等 `だ` 終わり過去形が stem reduce されず positive query が negative completion memory を denial——#816 動詞が全て `た` 終わりで潜伏していた lying-class)。`痛み引いた` transitive corruption は両義衝突のため honest-None guard(full frame は設計級 backlog)。event suite 1430 keys false 0。ai-chat #826/id745
- #825: **occurrence completion negative extension**——`まだタオル乾いてない`/`まだお湯沸いてない`/`まだ怪我治ってない`/`まだ痛み止め効いてない` 開通(乾く/沸く/治る/効くは strictly intransitive で衝突なし)。positive gap 沸いた も補完。query/correction loop は generic mechanism で無改変開通。残件: `熱引いた` transitive corruption(引く両義、設計級)、止む未登録、potential completion。event suite 1429 keys false 0。ai-chat #825/id744
- #824: **communication noun class completion**——`通知来た`/`知らせ来た`/`お知らせ来た`/`回答来た`/`返答来た`/`応答来た`/`答え来た`/`お返事来た`/`便り来た` の同クラス movement corruption を core 拡張で receipt canonical へ統一。#823 の cross-frame bridge が core 全体に効くため negative completion との query/correction loop も無改変で開通。event suite 1428 keys false 0。ai-chat #824/id743
- #823: **reply-arrival contraction corruption 修正**——`返事来た`/`返信来た`/`彼女から返事来た` が movement ni-drop に横取りされ `返事に来た` nonsense canonical になっていた corruption を修正(#576 で「既存 design」と誤記録されていた)。incoming-communication core に返事/返信を追加し receipt canonical(`返事をもらった`)へ統一。arrival negative completion(`返信が来てない`)と receipt positive の cross-frame polarity pair に対し query 側 bridge(positive query が negative memory を truthful echo)と correction 側 bridge(`いや、返信来た`/bare `いや、来た` が supersede)を追加。explicit subject(`連絡を母がもらった`)は inversion しないため除外。game821 pin 2件を canonical migration で正当更新。`回答来た`/`返答来た` は同クラス corruption 残件で backlog。event suite 1427 keys false 0。ai-chat #823/id742
- #822: **simple-present occurrence completion extension**——`まだ期末集会終わらない`/`まだ入学説明会始まらない`/`まだ利用手続きできない` 開通。`できない` は ability reading 回避のため procedure noun(`手続き`)限定。bare correction `いや、できた` の charset exclusion latent gap も修正。event suite 1426 keys false 0。ai-chat #822/id741
- #821: **simple-present arrival negative completion**——`まだ返事来ない`/`まだ贈答品届かない` を leading `まだ` で episodic non-arrival state と判断し、closed arrival verbs のみ canonical te-negative へ寄せて開通。simple negative query/positive query/correction loop 完通。`まだ学校行かない` volitional movement と `まだ` 無し write は ambiguity のため honest-None 維持。event suite 1425 keys false 0。ai-chat #821/id740
- #820: **meal-compound simple-negative integrity**——`朝食食べなかった`/`夜食食べなかった` が daypart strip で meal noun を失い `今日ご飯を食べなかった` 系へ collapse し、別 meal negative state が衝突していた corruption を修正。parse は timeless に保持し discourse date binding を優先、unframed write のみ implicit-today anchor。`夕食/夕飯/晩ご飯/晩飯` 補完で `晩ご飯食べた` positive corruption も解消。correction も既存 path で開通。event suite 1424 keys false 0。ai-chat #820/id739
- #819: **negative-completion positive correction**——`まだX食べてない/行ってない/してない/届いてない`→`いや、食べた/行った/した/届いた` が correction にならず contradictory memory を残していた問題を修正。object/movement/suru/occurrence の explicit/bare positive correction が unique timeless candidate に限り supersede。bare verb correction が standalone write parse(`行った`→topic `行き`)に hijack される ambiguity も discourse-target priority で根治。event suite 1423 keys false 0。ai-chat #819/id738
- #818: **movement negative-completion**——`まだ祖父母宅行ってない`/`社宅帰ってない` 開通。canonical particle 保持、negative/explicit-particle/positive query 全て negative memory を truthful echo。event suite 1422 keys false 0。ai-chat #818/id737
- #817: **objectless 出かける corruption 修正**——`出かけた`/`まだ出かけてない`/`昨日出かけなかった` が drop-wo frame で impossible canonical `出をかけ…` に corrupt していた高頻度 latent bug を根治。past/progressive/te-negative/future/simple-negative を stem topic `出かけ` に統一。event suite 1421 keys false 0。ai-chat #817/id736
- #816: **negative-completion occurrence/arrival**——`まだ配達物届いてない`/`まだ返信来てない`/`まだ手続きできてない`/`集会終わってない` 開通。parts-less occurrence に対する positive query も te-negative 限定 cross-polarity matching で negative memory を truthful echo。event suite 1420 keys false 0。ai-chat #816/id735
- #815: **existence polarity correction**——negative/positive existence が correction pair にならず contradictory memory が残っていた問題を修正。`パンあった`→`いや、なかった`、`人手なかった`→`いや、あった` の explicit/bare 両方向で unique timeless candidate に限り supersede。event suite 1419 keys false 0。ai-chat #815/id734
- #814: **write-side wo-drop negative existence**——`お金なかった`/`時間なかった`/`在庫なかった` を closed concrete noun list で canonical が-form へ開通。#813 query loop に接続。ai-chat #814/id733
- #813: **wo-drop negative existence query**——`在庫がなかった` write に対し `在庫なかった？` が denial していた query-side lying を memory-key oracle で修正。timed negative existence matcher の latent date-check bypass も根治。write-side wo-drop は安全側 honest-None のまま。ai-chat #813/id732
- #812: **commerce object-suru compounds**——`商品注文した`/`レビュー投稿した` 等の object+suru 融合 corruption を修正し cross-form query 開通。`予約注文した` preorder 読みは guard。ai-chat #812/id731
- #811: **commerce object-passive occurrence**——`注文品が発送された`/`通信費が引き落とされた` 開通。undergoer passive の natural particle query を oracle guard 経由で開通。#809 replacement escape typo も修正。ai-chat #811/id730
- #810: **financial composite/lexicon batch**——`1000円おろした` topic `おろ` corruption、`現金引き出した`/`商品返品した` composite register miss corruption を修正。cross-script/wo-drop query loop 開通。ai-chat #810/id729
- #809: **payment money boundary**——`ガス代4200円払った` の金額融合 corruption と `水道代に3800円払った` の目的語 retrieval inversion を修正。cost/exact/amount-first query 開通。ai-chat #809/id728
- #808: **meal-purpose spending**——`昼飯に1000円使った` が meal-time strip で amount-only memory に corrupt していた問題を修正。meal purpose 保持、cost/exact/amount-first query 開通。ai-chat #808/id727
- #807: **spend-purpose indexing**——`コーヒーに500円使った` が金額 key に index され目的語 query から到達不能だった inversion を修正。purpose/place index + amount surface 保持、cost/exact/amount-first query 全開通。particle-leading exact query の raw-parse blind spot も修正。ai-chat #807/id726
- #806: **cost amount query**——`Xをいくらで買った？`/`Xに何円使った？`/`Xはいくらだった？` が cost memory 存在下で denial/filter空振りしていた問題を修正。cost-bearing surface を truthful echo。ai-chat #806/id725
- #805: **measure-quantity count query**——`何グラム肉を食べた？`/`何リットル水を飲んだ？`/`いくつXを食べた？` の fake-topic denial を修正。measure/count surface を truthful echo。ai-chat #805/id724
- #804: **object-quantity count query**——`何個リンゴを食べた？`/`リンゴを何個食べた？` が `何個リンゴ` topic fabrication で denial していた lying-by-omission を修正。counted canonical surface を truthful echo。ai-chat #804/id723
- #803: **attributive object counter normalization**——`3個のリンゴを食べた` を既存対応済みの `リンゴを3個食べた` canonical へ正規化。plain/exact/postposed/future query loop 開通。bare pre-object counter は従来通り honest-None。ai-chat #803/id722
- #802: **attributive measure head indexing**——`100ページの本`/`500円の本` が full phrase index で plain query から到達不能だった lying-by-omission を修正。surface 保持+head noun indexing、exact query over-echo も遮断。ai-chat #802/id721
- #801: **attributive numeric quantity corruption 修正**——`2時間の映画を見た`→`映画を2時間見た` の意味 inversion を根治。surface 保持+head noun indexing、object/suru/future 開通。異なる length の duplicate merge と exact-query over-echo も遮断。ai-chat #801/id720
- #800: **money-amount suru fusion 修正**——`500円課金した`/`1万円貯金した` の金額融合で plain query 到達不能だった lying-by-omission を解消。surface 保持・index topic のみ活動名詞へ分離。future/explicit-date frame も同処理。ai-chat #800/id719
- #799: **event-topic occasion frame 開通**——`2次会はカラオケに行った` を closed gathering nouns 限定で `2次会で…` 正規化。leading time 保持、exact/plain query 両方で truthful echo。ai-chat #799/id718
- #798: **mid-position ずっと corruption 修正**——`レポートずっと書いてた`→topic `レポートずっと`+nonsense canonical を lead strip と同じ truth-preserving contract で解消。progressive query/experience query echo 確認。ai-chat #798/id717
- #797: **explicit-date object-suru plan 開通**——`28日に大掃除やる`/`大掃除は28日にやる`+casual やる。bare day month inference helper化、duration-like topic/adjunct fusion reject。topic yes/no・day listing・availability 全 query truthful echo。ai-chat #797/id716
- #793-796: **correction integrity + seasonal completion corruption 修正**。#793 casual evaluative lexicon(微妙/最高/ひどい/やばい)、#794 **verb-less object correction**(`いや、マフィンじゃなくてスコーン`)+**adjacency path の pre-existing negated verification hole 根治**、#795 **mid-position もう corruption**(`プレゼントもう買った`——volitional `読もうと思います` 保護付き)、#796 **timeless suru-negative correction ordering**(`いや、整理しなかった` が ack だけで positive memory を残していた #778由来 latent regression——correction false 0 化)。ai-chat #796/id715
- #787-792: **plan/report 形の開通+negative corruption 修正**。#787 種類 counter rejection、#788 **の-phrase fusion guard**(`歯医者の予約した`→nonsense `歯医者のを予約した`——`のを`は valid canonical に出ない)、#789 **arrangement form**(`Xことになった/ことにした`——decided-plan 報告の高頻度形、negative inner corruption も遮断)、#790 **が-drop future existence**(`明日会議ある`)、#791 **inverted time-copula**(`歯医者は明日だ`——absolute month-day は game728 pin 尊重で除外)、#792 **bare-topic infix まだ corruption**(`年賀状まだ書いてない`→topic `年賀状まだ`——negative-completion 高頻度形)。minor backlog の時課金 fusion は #800 で閉鎖(`Xは28日にやる` は #797、mid-position ずっとは #798、2次会 occasion frame は #799)。ai-chat #792/id712 見通し
- #782-786: **corruption fuzz + chaos probe が構造修正を継続収穫**。#783 **daypart-strip guard の particle gap 根治**(`朝顔が咲いた`→`顔が咲いた`、`夜行列車に乗った`→`行列車に乗った` nonsense——compound+任意 particle で noun 機能確定、時間名詞 compound(昼下がり/夜明け/朝イチ/朝方/夜更け)も遮断——夕方/夜中/朝夕は既存 pin との衝突で除外)、#784 intransitive schedule-change(`やっぱ火曜に変わった`——`なった`は state-change 衝突で意図的除外)、#785 **intransitive-object/particle-fusion corruption guard**(`明日私も寝る`→`私を寝る予定` 不可能日本語、`母も来た`→`母もに来た` latent——を+intransitive verb と もに/もを/もへ fusion を honest-None 化)、#786 **potential-negative plan collapse**(`やっぱり行けなくなった`——plan 崩壊の最自然形——muri 拡張+bare-topic scan-all path 新設+write-side potential-fragment guard)。additive-も companion positive 開通(`母も来た`の正しい parse)は design-level backlog。ai-chat #786/id706 見通し
- #774-781: **chaos probe(実運用 multi-turn simulation)駆動へ移行**——単発 probe を超えた interaction bug 級の収穫。#776 **pronoun cancellation stale-plan lying 修正**(`それはやめた`が新規 event 化し plan 残留)、#777 cancellation variants(やっぱりinfix/無理になった)、#778 **suru-negative 開通**(`昼寝してない`——user-listed negative-state gap の主要部閉鎖、daypart-strip corruption も根治)、#779-780 も strip/倒れた/negative-existence は variant、#781 `にした` redate。fixture 教訓: experience_index save/restore は deepcopy 必須。design-level backlog 明確化: purpose-movement aspect mismatch(`出しに行った`→`出した？` 到達不能)、と-並列 object retrieval、infix いつ query、range-time postponable。ai-chat #781/id701
- #767-773: occurrence batch(焦げた/炊けた)、**#768 negative result**(composite date+daypart write——夜空/夜ご飯 compound collision は deliberate design rejection と判明し full revert——pin-check rule 確立)、**anaphora 全閉鎖**(#769 write-side eval/`それは美味しかった`→referent resolve、#770 query-side/`それはいつ食べたっけ？`、#771 object-position/`それを食べた`——scan の存在検証済み referent のみ substitution、place/topic-position は honest-None 維持)、#772 additive-も eval(`それも美味しかった`——degree-も との collision guard 付き)、**#773 supersede past-pollution 修正**(当日の過去 event が postponable candidate に混入し bare-topic `やっぱりXに変えた` が実運用会話で全滅していた latent bug——過去形 surface 除外で根治)。fixture 教訓: experience_index save/restore は deepcopy 必須。ai-chat #773/id691 見通し
- #763-766: **bare-adj state query reachability の frame-wide latent lying 修正**(write は index されるのに直接確認 query 全落ち——fixture pin が wh-query 経由のみの検出困難型)、体調系開通(体調が悪い/だるかった/花粉がひどかった)、parent-community companion(ママ友/近所の人)、集まった、ni-complement occurrence(泊まった/はまった——contraction particle inversion 修正)。ai-chat #766/id685
- #762: timed eval wh-query(`昨日のXはどうだった？`)——temporal strip の attributive の 残留による garbage topic corruption 修正。ai-chat #761/id680
- #759-761: trouble-verb occurrence batch(パンク/故障/迷った)、i-adjective false-split guard(`暖かかった` corruption 修正——冬季高頻度)、composite すぎた batch(歌い/使い/やり+hiragana variants)
- #754-758: occurrence 腐ってた、copula-plan yes/no 開通(`金曜ディナーの予定ある？`)、time-less where/who scan-all(`どこ行った？`)、volume-counter correction corruption 修正(`いや、3杯だった`)
- #748-749: person-arrival(`母が来た`)開通+visitor query、bare-weekday listing(`土曜何する？`)開通——weekday direction-aware resolution 活用
- #750-751: stem query cross-index scan は negative result で revert(crowded memory で echo 破綻——design-level backlog)
- #752-753: bare 午前/午後 daypart fusion 修正、quantity-approximation corruption cluster(ぐらい/だけ)修正
- #747追加: named clock-time guard 同期(`正午に着いた`→topic `正午` corruption 遮断)——6箇所の重複 guard list に正午/未明/真夜中/夜更け/早朝/明け方/夜中 を同期。重複 list の shared constant 化は設計級 refactor backlog
- #746追加: 夜中に daypart corruption 修正+開通——alternation 順序問題(`夜`が先だと夜中を食う)の教訓
- #745追加: 目が覚めた 開通(symptom frame verb list)
- #744追加: attribute-existence query 開通(`アレルギーある？`)——yn-miss path の aspect scan
- #743追加: **inverse attribute lookup 開通**(`アレルギーは何？`)——health-critical design-level 項目閉鎖。aspect-membership scan、query-time 選択(#435 の remap desync 教訓)
- #742追加: means/manner yes-no movement query 開通(`昨日電車で行った？`)——leading Xで は常に means/place adjunct、day listing が truthful 回答
- #741追加: future where/who movement query 開通(`明日どこ行く？`)——yes/no plan parser の interrogative-verb guard が どこ/誰/いつ 未カバーで time-query path を shadow していた構造修正。fixture は crowded-memory 設計ルール適用
- #740追加: general where/who activity query 開通(`どこで遊んだ？`/`誰と遊んだ？`)——#739 を movement 以外に拡張。godan 鼻音語幹(だ終わり)の regex 語尾対称に注意。1349 keys false 0
- #739追加: where/who movement query 開通(`昨日どこ行った？`/`誰と行った？`)——interrogative が asked element、day listing が truthful 回答。fixture は crowded memory の overflow/interaction で parse-level+containment に設計
- #738追加: **evaluative wh-query(`Xはどうだった？`)開通——design-level 残件閉鎖**。根因は positive-action parser が `どうだった` を動詞扱いし eval memory を filter out していた構造。guard で eval shape を除外し unfiltered enumeration に。だった-ending evaluative(綺麗だった)は copula-state frame が先に捕捉——frame ordering の設計級 backlog
- #737追加: **person-experiencer topic_eval hijack の根治**——intrans_third 調査の結論、date 依存に見えた退行の実態は topic_eval frame が person-experiencer を hijack する latent bug(eval lexicon の `疲れた` が frame ordering で intransitive を奪い companion-experiencer memory が stem query から到達不能=lying-class)。companion guard 追加で修正——`母は疲れた`→stem indexing、`映画は疲れた`→評価のまま。trade-off: `母の経験は？` inverse lookup は person-index 喪失で denial になるが、設計意図(stem indexing)と一致し inverse lookup は既存 backlog 項目。event suite 1346 keys false 0(intrans_third 復活)、scaling 49/49
- #736追加: timed count query の misleading 修正——`昨日何回映画見た？` が映画非存在でも無関係 event を返していた。parse_time_query の verb-recall pattern が count query を shadow——`(?!回)` guard で除外し count path に正しく委譲
- #735追加: が-marked eval 開通(`駅弁がまずかった`)——topic_eval の particle 要件を は|が に拡張
- #734追加: bare週末 what-query 開通(`週末何した？`→先週末/`週末何する？`→今週末)。大规模 memory での range-filter 未適用観測は log 記載・再現未特定。ai-chat #747/id669
- #733追加: timed occurrence yes/no query(`昨日雨降った？`)の systemic lying 修正——canonical-equality path に date verification 追加。`見つかった`開通。ai-chat #733/id657
- #732追加: 単字 adj-state(`土曜は暇`)の event_is_future regex gate 修正——write+storage 正しいのに全 retrieval denial だった latent bug。ai-chat #732/id656
- #731追加: `の予約` variant(歯医者/美容院等 appointment 高頻度)。supersede/cancellation 完動確認。ai-chat #731/id655
- #730追加: copula-plan cancellation index key 修正——cancel しても plan が残る stale-plan misleading を解消。ai-chat #730/id654
- #729追加: bare-N日 plan/existence の write/read 全経路開通+yes/no garbage-verb guard(lying 根治)。plan/schedule の user-visible lying は全経路解消。ai-chat #729/id653
- #728追加: copula-plan frame——`金曜は彼女とディナーの予定`がfact path落ちでretrieval不可視だったlying-classを解消。`明日はXの予定`/`来週の金曜はXの予定`も開通。ai-chat #728/id652
- #727追加: plan/schedule subsystem 調査——plan write は fact path 経由で storage される構造を解明、lying 経路(garbage-verb swallow)と非対称を特定。修正候補は research-log #727。ai-chat #727/id651
- #726追加: fact query `はどこ？` family 開通(place-fact の自然 query shape)。ai-chat #726/id650
- 未着手backlog(#727 probe 発見・実験 revert): `てみた` trial aspect(`映画見てみた`)——write は aux 拡張で容易に開通するが、plain query `映画見た？` が canonical 不一致で denial する lying-by-omission を招く(exact-shape query のみ echo)。修復には matcher の trial-aware 正規化か canonical weakening(`見てみた`→`見た`——意味変化で verbatim-storage 原則と抵触)が必要で設計級。honest-None が現状正しい——write coverage を query 到達性なしで広げない原則の適用例
- 解消済み(#743): self-attribute inverse lookup——`アレルギーは？`/`Xは何？` が aspect-membership scan で開通。残件: 存在形(`アレルギーある？`)は yes/no plan parser が捕捉し `その予定は覚えていません` を返す wrong-domain 応答(lying-ish)——plan parser の guard か miss 時 fallback が必要
- 未着手backlog(#725 probe 発見): compound-noun head retrieval——`誕生日プレゼントあげた` write は正しく parse/index されるが `プレゼントあげた？` query は exact-index-key lookup で miss(lying-by-omission)。日本語複合名詞の head は suffix なので suffix-match は意味的に正しいが、experience_index.get(topic) が 20+ 箇所に散在し systemic リスク大——設計級
- 解消済み(#728/#729): plan/schedule listing query の lying は全経路解消——copula-plan frame+bare-N日 inference+garbage-verb guard で write/read 全開通
- 残backlog(#725/#820/#821/#822/#823): time-less/simple-present casual negative write——meal compounds は #820、non-volitional arrival/occurrence completion(`まだ返事来ない`/`届かない`/`終わらない`/`始まらない`、procedure `できない`)は #821/#822 で開通、返事/返信 contraction は #823、残りの communication 名詞(通知/知らせ/回答/返答/応答/答え/お返事/便り)は #824 で修正済み。generic object negative(`ご飯食べなかった`)と movement simple negative(`ジム行かなかった`/`まだ学校行かない`)は ambiguity/time anchor 必須のまま honest-None。修復には negative frame の timeless episodic semantics と correction/supersede 設計が必要——設計級
- #725追加: ni-drop quantity fusion(`3回ジム行った`→topic `3回ジム` unreachable+doubling echo)をexistence-drop手法で抽出。ai-chat #725/id649
- #724追加: occurrence te-chain fusion guard(`スマホ落として画面割れた`のunreachable-memory)——初回実装がplace extraction前に発火しgame641退行、battery検出でextraction後に移動。1333 keys false 0。ai-chat #724/id648
- #723追加: query-side bare interjection strip(`え、映画見た？`/`あれ、…`)——comma必須で語頭保護。1332 keys false 0。ai-chat #723/id647
- #722追加: **compound verb `見つける` systemic corruption修正**——`財布見つけた`→`財布見をつけた` nonsense を連用形 resplit で修正(positive+negative両consumer)。1331 keys false 0。ai-chat #722/id646
- #721追加: manner-adverb strip batch(うっかり/なんとなく/せっかく/わざわざ)
- #720追加: bare まじ strip+epistemic `気がする` reject(uncertaintyをfact化するtruthfulness違反)
- #719追加: weekday negative movement(`金曜は飲みに行かなかった`)——negative_write_timeがcanonicalize後にstrict-future checkしweekday circular reject(#678系統の最後の枝)。raw word先checkに修正。1328 keys false 0。ai-chat #719/id643
- #718追加: progressive wo-drop(`資料作ってた`/`本読んでた`)——chain rewriteと同じrewrite-with-を+re-parse。freq-prefix exclude(habitual desync防止)
- #717追加: **weekday future availability write開通**(`日曜は空いてない`)——user-listed availability gapをend-to-end閉鎖。`日曜は空いてる？`→`いいえ。12月20日空いてない。` loop確認
- #716追加: **long-vowel place peel corruption修正**——`スーパーで牛乳買った`がtopic=`ーで牛乳`+canonical nonsense(lying-class)。#646 peelのcharset `[ぁ-んー]`が長音をfragment誤認——長音終わりカタカナ地名全般のsystemic。guard「真のひらがな必須」で修正。1325 keys false 0。ai-chat #716/id640
- #715追加: chain lead-adjunct strip(`帰りにケーキ買って帰った`開通)——chain pre-frameがun-strippedで走っていた。1324 keys false 0。ai-chat #715/id639
- #714追加: `ついでに` lead-strip corruption修正(bareついが`ついでに`を半stripし`でに`融合)。1323 keys false 0。ai-chat #714/id638
- #713追加: benefactive chain あげた(`おもちゃ買ってあげた`)——wo-drop chain tailにくれた/もらったのみであげた欠落。family self-logで高頻度
- #712追加: existence-drop adjunct extraction(`駅で事故あった`→topic=`事故`+canonical prefix `駅で`)——#711 frameのunreachable-memory修正。残edge: drop形query(`事故あった？`)はadjunct許容せずmiss(が-full queryは到達)
- #711追加: **positive existence が-drop開通**(`昨日ミーティングあった`)——#599 negativeを専用drop frameで部分的成功(canonicalをが-fullと同形化しmatcher無変更)。sanctioned pin update 2件。残edge: drop形positive query+negative memoryのpolarity inversion(が-form依存)、timelessが-full inconsistent
- #710追加: wo-drop lexicon batch(止めた/選んだ/詰めた/辞めた/決めた)——辞めたはcross-script lexicon hole。query確認タグ系(よね/でしょ/かな/っけ)は全開通確認。家出た/読み始めた系はdocumented backlog
- #708追加: household wo-drop verbs(取り込んだ/掃いた/絞った/叩いた)。水やりはや-並列guard false positiveで見送り
- #709追加: daypart-compound corruption guard(朝会で→今日会で nonsense、朝礼/朝夕同型)——wrapper reject で honest-None 化。coverage cost は設計級。coverage census 30文で corruption ゼロ・parse 53%
- #707追加: あとでconnective strip corruption修正(`明日でスーパーに寄る予定`nonsense)+query-sideごはん→ご飯正規化。fixture初のsave/restore方式採用。残: bare future movement、取り込んだlexicon、causal複文(設計級)
- #706追加: mid-position adverb strip global化(やっと/ついに/結局等)+occurrence残った+**ごはん→ご飯正規化**(超高頻度語が全経路で死んでいたsystemic corruption——は粒子内蔵でtopic charset破断)。probe発見未修正: あとでX寄る→明日で corruption、それから一緒に朝ごはん食べた server-flow問い合わせ不通
- #705追加: cooking wo-drop verbs(茹でた/蒸した/炒めた/煮た/揚げた/浸した)+す-verb suru-fusion corruption修正。構造残件: 未収録す-verbの再発リスク(設計級)
- #704追加: cross-script noun正規化(のど→喉・おなか→お腹、matcher flat比較)——user-visible lying修正。身体部位nounのscript揺れ対応
- #703追加: のど渇いたcontraction variants開通(same-script loop)。backlog: cross-script noun正規化(喉↔のど)、te-form chain(XてすぐY含む)はmulti-event設計級
- #702追加: temporal-nominal adjunct+movement開通(`仕事終わりにジム行った`)——ni-dropにadjunct group追加。残backlog: te-form+すぐ、X前に+intransitive、のど渇いた
- #701追加: temporal-nominal peel corruption(`風呂上がりに`→topic`がりにビール`)修正——#688 peelにexemption追加。temporal adjunct+movement/te-form+すぐ/X前に/のど渇いたはcoverage backlog(全てhonest-None)
- #700追加: object-first chain retrieval(`薬飲んで寝た`→`薬飲んだ？` denialのuser-visible lying修正)——first-action比較追加。tail-action queryはmulti-event indexing設計級backlog
- #699追加: manner te-adjunct+movement——`歩いて帰った`開通+`走って学校行った`のmanner fusion latent corruption修正(ni-drop manner group+bare movement home専用frame)
- #698追加: clock/time式はmovement destinationでもtopicでもない——`3時に着いた`topic=`3時`corruption+`昼過ぎに`二段corruption(systemic cluster)をguardでhonest-None化。bare arrival/clock+bare arrival proper supportはcoverage backlog
- #697追加: suru cross-aspect matching——`昼寝した？`completive queryがprogressive記憶をdenialしていたaspect-mismatchの安全部分集合(してた/してる→した、衝突ゼロ)。object-verb進行形(`食べてた`)はte-stem衝突で意図的除外・設計級backlog継続
- #696追加: daypart-compound protection進行形穴修正(`昼寝してた`→`今日寝してた` corruption根治)。aspect-mismatch cross query(completive query vs progressive memory denial)は設計級backlog
- #695追加: bare object progressive query開通——godan進行形(んでる/ってる/いでる)がentry regexに無くparserに入らなかった構造blind spot+past wo-drop queryのを挿入retry。write側wo-drop episodic progressive(`昨日野菜食べてた`)は未対応honest gap
- #694追加: benefactive request(`Xを教えてくれる？`)がplan yes/no queryに誤認されschedule denialを返すlying修正——realworld stress初の全green。bare object-progressive query(`X読んでる？`)は既存honest gap
- #693追加: object-habitual place開通+matcher strip remainder検証——te-formで終わる語をplace stripが食う罠を構造修正。bare object-progressive query(`X読んでる？`)は既存honest gap
- #692追加: habitual place adjunct開通——write側place group追加+retrieval側stripをfreq+place+companion chainに拡張。verbatim surface設計ではadjunct寛容性は全てmatcher側責任
- #691追加: habitual+companion fusion修正——write側2 frame+retrieval側2段(fallback比較とparts経路object slot)。教訓: verbatim storage系はmatcherのadjunct寛容性がbottleneck、writeを開けてもretrievalが追いつかないとuser-visible lying
- #690追加: progressive+companion fusion修正(user-visible lying)——suru-progressive frameにcompanion groupがなく`弟とゲーム`に融合、plain queryがmemory存在下でdenial。corruption fuzz(particle含有名詞/adjunct複合)が高収穫であることを確認
- #689追加: time-word swallow修正——place chainが時刻語を呑み込み語順brokenなcanonicalをtruth echo(にんじん等particle始まり名詞)。時刻語で始まるplaceは存在しないとしてre-interpret。うに/かに型はlatentでuser-visible正しいことを確認済み
- #688追加: hiragana語内particle peel一般化——`コンビニでおにぎり買った`がplace chainに語内のにを食われgarbage canonicalをtruth echoしていた重大lying-class。segment-exact peelで再融合、を-frame/wo-drop両経路に適用。残件: 2字object(うに)の別corruption backlog
- #687追加: te-continuity fragment topic根治——parse_event_write wrapper化しtopic先頭のひらがなて/で+漢字を一律reject(lazy charsetがて/でを除外しないsystematic hole)。再帰にも一律適用、将来のframe追加にも自動防護
- #686追加: te-form って fact-write steal修正(動詞て形をquotativeと誤分割しgarbage fact store+ack——二重lying) + hallucinated generative ack guard(parse不能writeに生成が無根拠ack——systemic misleading)。truthfulness直結の大きめ修正
- #685追加: wo-drop が-stem verb steal修正——symptom frameのlazy topicが`鍋焦がした`等をnon-word topicに corrupt(潜伏型: write/query同じcorruptionでecho一致)。nominalizer-の confirmation strip併せて修正。objectless query vs object-ful memory照合はdesign-level backlog
- #684追加: embedded-か yes/no recall query(`食べたか覚えてる？`)開通——stripは最上流(parse_experience_casual_query冒頭)に置かないとnegative-ending gateを通らずfake topic化する pipeline ordering の構造修正。positive/negative両開通
- #683追加: weekday past write systemic circular-reject 修正——is_strictly_future_write_time で bare weekday を除外(12+ past-frame guard 共有)。progressive/occurrence/weather 等の weekday write が一括開通。progressive frame の weekday canonical は verbatim 保持(backlog)
- #682追加: clock+drop-frame composite 開通(`昨日9時にX行った/買った`)——obsolete rejection 撤廃(pin 正当更新)+ni_drop clock+clocked-memory plain-query denial 修正(extractor clock strip)。clock 付き memory への plain query denial は広い潜伏 lying-class だった
- #681追加: embedded-か listing query(`昨日何してたか覚えてる？`)開通——fake topic 融合 denial 解消。症状動詞 non-past query の future-capture 応答型違い・cause-adjunct 副次索引は design-level
- #680追加: progressive-past occurrence/weather(遅れてた/降ってた)開通。cross-aspect query は design-level(#677と同じ)。異種動詞chain write・非時刻eventへの何時overmatch は probe 済み design-level
- #679追加: 食った rough-register wo-drop。cross-register query(食べた？ vs 食った write)は design-level marginal。`どこのX？` 施設-place query は design gap
- #678追加: weekday+daypart composite particle-drop 開通 + weekday past movement write の circular reject 修正(高頻度潜伏 bug——bare weekday は tense-directed なのに strict guard が future=True inference で再評価していた)。bare weekday 無 particle の topic 融合は compound-topic 区別不能で設計上許容
- #677追加: duration-start(`朝からX`)corruption 除去——deliberate reject を迂回する topic 融合を正直な reject に統一。progressive-past write→`してた？` loop 開通確認。残probe gap: 状態形容詞past/existence-duration/異種動詞chain(正直reject側)、aspect mismatch query(design-level)
- #676追加: negative-progressive query contradiction echo(`ヨガしてない？`→positive habitual memory を echo)開通。allow_progressive は query path のみ——correction write path は従来通り。splitter が progressive を parse できない object-ful は flat equality fallback
- #675追加: bare future yes/no query(`眼科行くの？`/`床屋行く？`——time省略が普通の確認形)開通。time-less は progressive/ことある shadowing guard 必須(branch は zero-match でも答えるため)。habitual query はほぼ飽和、negative-habitual contradiction echo は design-level
- #674追加: infix when-query いつ頃 garbage fabrication 修正(温泉いつ頃行った？)。event suite 1282 bool keys false 0(1533 checks)
- #673追加: 見/観 variant unification(cross-script lying-class 修正)。event suite 1281 bool keys false 0(1532 checks)
- #672追加: negative query の-form + hedge(食べなかったの？/なんか食べなかった？)。event suite 1280 bool keys false 0(1531 checks)
- #671追加: 誰に recipient query strip(誰に電話した？ lying-class 修正)。event suite 1279 bool keys false 0(1530 checks)
- #670追加: hedge infix 拡張(だって/ぐらい/くらい/でも)。event suite 1278 bool keys false 0(1529 checks)
- #669追加: query-side の-form + hedge infix strip——X行ったの？/Xなんか行った？ の lying-class denial 修正。query 側は未飽和と判明。event suite 1277 bool keys false 0(1528 checks)
- #668追加: 初めて adverb strip(初めて入籍した)。event suite 1276 bool keys false 0(1527 checks)
- #667追加: fitness batch(attend 大会/マラソン/試合 + つった contraction + 漕いだ wo-drop)。event suite 1275 bool keys false 0(1526 checks)
- #666追加: benefactive wo-drop chain(ハンバーグ作ってくれた/息子がX作ってくれた)開通。event suite 1274 bool keys false 0(1525 checks)
- #665追加: ni-drop future/plan 開通(明日実家帰る/明日病院行く予定)——casual future の高頻度 gap。event suite 1273 bool keys false 0(1524 checks)
- #664追加: positive-query っけ strip——ドライブ誰と行ったっけ？ lying denial 修正(infix strip lookahead が っけ に敗れる構造)。event suite 1272 bool keys false 0(1523 checks)
- #663追加: bare motion intransitive batch(つまずいた/転んだ/滑った)。event suite 1271 bool keys false 0(1522 checks)
- #662追加: occurrence explicit-particle preservation——床に落ちた→床が落ちた 意味 inversion corruption(lying-class)修正。event suite 1270 bool keys false 0(1521 checks)
- #661追加: school/tech batch——落ちた occurrence が-drop(サーバー落ちた/財布落ちた)+サボった wo-drop 開通。試験落ちた attainment-failure 意味 trap guard 追加(battery 検出の退行を修正)。event suite 1269 bool keys false 0(1520 checks)
- #660追加: transport delay(X遅れた)。travel/shopping probe 16/18 pass——write coverage は複数 domain で飽和確認。
- #659追加: seasonal batch(乾いた/断った)。喉乾いた canonical が化で pin 正当更新2件(sanctioned pattern)。忘年会あったは#599 trap。昼まで寝てたは frame 構造級。
- #658追加: wo-drop object chain(ケーキ買って帰った)開通——高頻度 casual pattern。残 probe 級: の-phrase correction(母じゃなくて父の誕生日)、と-並列 object(洗濯と掃除した)、Xまで寝てた、何キロ走った distance query、起きて歯磨きした chain+suru second。
- #657追加: generic counter `つ` corruption 修正(reject 化)。`何Xた？` verb filtering は canonical query 連鎖の設計級と判定し記録のみ。write coverage は飽和——残りは設計級+probe級小物。
- #656追加: realistic interaction batch——timeless meal copula(朝ご飯はXだった)+帰りに adjunct fusion 修正。multi-turn simulationは依然収穫あり(各round write interaction bug発見)。残: counter+object複合、bare object-question、に-occurrence/potential(全honest fallback、設計級)。
- #655追加: composite verb batch(乗り過ごし/寝過ごし/乗り換え間違え)。work domain probeは12/14 passで飽和確認。残probe級: `渋滞にはまった`に-occurrence、`有給取れた`potential、bare composite、intransitive alternative。
- #654追加: passive lexicon batch(注射/踏ま/押/いじめ/助け)。probe収穫は完全に逓減——残は複合動詞融合・に-occurrence・intransitive alternative等の設計級のみ。
- #653追加: alternative question開通——`AとBどっちV？`がexactly-one時truthful echo、both/neitherはhonest fallback(coin-flip guessなし)。user-listed correction frontier完走。残probe級: intransitive alternative、複合動詞+object融合(乗り過ごした)、注射された等passive lexicon、渋滞にはまった。
- #652追加: place correction開通——correction主要slot(object/companion/place/measure/count/redate/delete/positive-inverse)全開通でcorrection noise gapは実質閉鎖。残: alternative question、複合noise。
- #651追加: companion correction(`いや、叔父じゃなくて叔母だった`)開通——negated companion検証付きswap。count correctionは既に完動と判明(probe誤読の記録)。correction系は object/measure/companion/count/redate/delete/positive-inverse が開通——残: place correction、`どっち行った？`alternative question。
- #650追加: measurement frame——`体重59kgだった`のquantity topic融合corruption根治+measure correction(`いや、58kgだった`)unit検証付き開通。measure系のuser-listed gap閉鎖。残correction frontier: companion/place correction(設計級)、count correction(`2回だった`)。
- #649追加: `間違えた`correction opener開通。`間違い`名詞形は衝突リスクで意図的除外。correction noise系はほぼ飽和——残: measure correction(km/kg)、companion/place correction、`どっち行った？`alternative question。
- #648追加: bare object correction一般化——`いや、バレーだった`(negatedなし)もsingle-messageで開通。negative targetへのobject-replaceは拒否(positive-inverse支配、battery検出退行をguardで解消)。残: measure/companion/place correction、`ごめん,`opener。
- #647追加: single-message contrastive correction——history を送らない client でも`いや、XじゃなくてYだった`のobject-replaceが動く(negated object検証付きrecency fallback、mismatchは拒否)。残: measure correction(2km/59kg)、`ごめん、`opener、`どっち行った？`。
- #646追加: hiragana fake-place split修正——`おでんを食べた`がplace`おで`+topic`ん`のfragmentに corruption されていたsystematic bug根治(ひらがな-only placeは再融合、kanji/katakana地名は維持)。contrastive correction strip(`XじゃなくてYだった`)も追加したがdiscourse-state interactionで長い会話ではfailする設計級残件あり。measure correction(2km/59kg)未対応。
- #645追加: companion lexicon kanji/collective拡張(幼馴染cross-script gap+両親/兄弟/姉妹/同期/親戚)+久しぶりにlead-adverb strip(topic hijack修正)。
- #644追加: meal copula strip——`昨日の朝ご飯は目玉焼きだった`開通(食べ/飲 stripのcopula版)。relative-clause object(`録画したドラマ`)のoracle gapは設計級残件。
- #643追加: 昼休み adjunct認識(半strip corruption`休みに雑談した`=別意味のlying-adjacent surface修正)+occurrence quantity-topic guard(`1時間かかった`がtopic`1時間`に)。guardはplace extraction後適用が本質。
- #642追加: お-prefixed daypart strip——`昨日のお昼は牛丼だった`のcopula meal fusion修正(1語追加)。volitional `鍋にしよう`はhonest fallback残件。
- #641追加: occurrence leading-place抽出(`amazonで荷物が届いた`のplace融合で到達不能memory)+主object frame te-chain guard。matcherにpre-flat で-adjunct strip追加——flat化後は名詞境界消失の罠。に-place融合(symptom frame経由)は残件。
- #640追加: transitivity-pair cross-form echo——`熱を出した`writeに`熱出た？`queryがdenialする広いlying class解消。同一イベントがを-write(他動詞canonical)とcontraction query(自動詞canonical)で2形状を持つ構造。normalized-flat比較をparts比較より前に配置(18 pair bounded table)。subject-bearing bare query・canonical語順(object-first)は設計級残件。
- #639追加: suru frame te-chain fusion guard——`起きて歯磨きした`のgarbage topic遮断。fixture collisionでpolarity_suru退行をbattery検出しtopic変更で解消——exact-equality pinはsubstring pinで防げない干渉を受ける実例。
- #638追加: agentful passive index key統一——`上司に怒鳴られた`がfull verb keyでquery stemと不一致、passive memory全般がdenialだったlying解消。#577 fixtureがstructural pinのみでecho未検証だった潜伏bug。
- #637追加: やっぱりfiller+casual negative retraction(てない)開通——TE_NEGATIVE_GODAN table(25動詞)で音便逆変換。correction noise gapの中核(casual retractionは`てない`支配的)を閉鎖。pipeline自体は完動作と判明しgapはnormalizeのみだった。
- probe分析メモ(#636後、#637で解消済み): `違う、行ってない` negative-specifier retraction は **#637 で閉鎖**——TE_NEGATIVE_GODAN table(25動詞の音便逆変換)で開通済み。bare 違う 単体の retract は ambiguity で意図的非対応のまま。
- #636追加: hesitation filler correction——`えーと、違う、一昨日だった`redate/`えっと、嘘`delete開通。filler(えっと/あのー/うーん)strip反復量化+correction-prefix testにも適用。correction noise gapの主要variant解消。
- #635追加: correction noise `あれ、嘘`開通——is_correction gate+filler stripに驚きinterjection追加。user-listed correction noise gapの実例解消。fixture教訓: correction pinはlist copy capture必須(live mutable list)。
- #634追加: dative-additive も topic融合corruption修正——`父にも連絡した`がtopicも連絡に化けていた。place particle後のleadingもstrip(suru/drop-wo両frame対称)。objectless-dative(妹にも貸した)は設計級noise。
- #633追加: causal connective noise(おかげで/せいで/おかげさまで)strip——surface残留修正。それはまだ false-ack は generation 由来で非 systematic と判断し backlog。
- #632追加: future yes/no query particle 不整合修正——`来週ピクニック行く？` ni-drop query が stored plan に一致せず lying denial していた。particle-less flat 比較で両方向 echo、不在 denial は維持。timeless 未来 yes/no(`病院行く？`)は未対応で backlog。
- probe分析メモ(#631後): `昨日何時に起きた？`(対象event無し)が無関係event列挙を返す件——`何時に起きた？` が parse_experience_casual_query で None になる原因は clock path が timeless parse_event_write(起きた)=None で失敗し head空で fallback 無し。time_lead strip 後の再帰で日付情報が失われる。真正解は clock query の target 不在時に enumerate せず deny することだが、parse 経路が多重再帰で複雑——設計級。列挙内容自体は全て真のevent(lying ではなく non-responsive)。
- #631追加: discourse binding guard——noise+self-framed未来内容(そういえば明日休みになった)の二重corruption(noise topic融合+矛盾frame前置)を遮断。会話履歴ありserver flowのみで再現するinteraction bug、multi-turn probe固有の収穫。
- #630追加: post-topic counter(X2回/X3杯飲んだ)——quantity_late frame+杯をquantity coreへ。topic融合corruption修正。pre-object杯pin正当更新。multi-turn food/health simulation起点。
- #629追加: casual cancellation(Xはやめた/Xはキャンセルした)開通——はparticle+やめたをcandidate-gate保護で受理。nominal cessation横取り退行をguard修正。planning対話でpostponement/supersedeは既存正解確認済み。
- #628追加: bare-daypart discourse binding——frame active時は今日default抑止しframe dateをbind。multi-turn実運用simulation起点のinteraction bug修正。何時に寝た？の無関係memory応答等は副次発見として記録(要設計検討)。
- #627追加: post-topic companion(Xは友達と食べた)——multi-turn実運用simulationから発見。drop-frame companion_late追加のみの2行級。multi-turn対話はbare answer chain/redate supersede等既存実装が正しく動くことを確認済み。
- #626追加: negative-state verification query(まだXやってない？)のlying denial修正——negative query pathのframe prependがwrite-side strip anchorを破壊していた。negative state gapのverification側閉鎖。
- #625追加: query endings(かな/かしら/よねっけ) strip + long-form progressive-past matcher normalization——映画を見ていた memory が simple query に echo。contracted てた/でた は て/で-stem plain past 衝突で除外(documented remaining)。
- #623追加(negative result): interjection-led correction stripはrevert——correction pipelineが既にambiguity-aware conservativeで処理済み。probe方法論教訓: correction系は必ずserver flow(HTTP)でprobe。
- #624追加: positive-correction fallback+filler noise strip——違う、X/いや、あの、Xでpositive content記憶開通。try-original-first設計(interjection-noise経路保護)。negative guardでpipeline領域を侵さず。supersedeはdesign-level残件。
- #622追加: inline correction(XじゃなくてY)のcorruption修正——negated clauseをstripしpositive remainderを記憶。supersedeはdesign-level残件。user-listed correction noise gapの一部閉鎖。
- #621追加: infix/leading question-word strip一般化(映画いつ見た？/なんで映画見た？/映画誰と見た？)——event surfaceはquestion wordを含まないのでstripは常にlossless。fixture collision再発(紙芝居)——grep 0厳格確認をmemoryに強調記録。
- #620追加: query-side frontier 開始——(1)って/なんて/は topic-marker strip(garbage query surface corruption修正) (2)よね/でしょ confirmation query (3)leading どこで/誰と strip(lying-by-omission修正)。write飽和によりquery側へ重心移動。
- #619追加: emotion/release/occurrence batch(めげ/くじけ/目覚め/ホッと/上がった/宿題出た/成績出た)。mega-probe36件でpass29——coverage深さ確認。落ちた両義除外・へこんだ不整合(凹んだはparse)は設計メモ。
- #618追加: 遅くまで語順corruption修正(lying-class——までが遅く前に移動)+intensifier strip(ちょー/超絶)。超/バカ/鬼/クソはcompound-productive衝突(超人を見た→人を見た)で意図的除外——除外が正しい。
- #617追加: passive癒された+間違えた composite。animal companion(犬と/猫と)は**revert**——companion coreがsubject-がと共有でgeneric文reject設計を突破しlying-class risk(intrans_place汚染として実発現)。animal-only分離は設計級残件。
- #616追加: 腹いっぱい fusion corruption修正(lying-class)+bounded attend frame(授業出た/会議に出た)——attendance出たはにを取りwo-drop不可、noun lexicon限定でemergence(熱出た)と両立。
- #615追加: 無事 corruption修正(裸無事がgarbage topic化——lying-class)+manner adverb strip拡張10語(いきなり/ついつい/しっかり等)。lead adverb stripはlossy-but-truthfulのdocumented designと確認。
- #614追加: suru-chain(買い物して帰った/勉強して寝た)開通——SURU_CHAIN_NOUNS bounded lexicon+専用chain frame。#607指針のchain coverage拡張の本格適用。casual最高頻度の連鎖パターン。
- #613追加: benefactive てもらった(祝って/教えて/手伝って/貸して/診て)write+query loop開通。**chain-aware matcher一般化**(#607指針の正規適用)——query側もchain parts抽出+intransitive parserのparts guardがchain受理。従来chain eventはquery側で全rejectされていた構造を解消。
- #612追加: date+daypart複合時刻(昨日夜11時に寝た/昨日朝早く起きた)開通——daypartはcanonicalでもdropされる設計なのでclock/adverb直前のstripはlossless。昼寝曖昧性は維持。
- #611追加: adj_state すぎた intensifier + **habitual write-path corruption修正(lying-class)**——discourse_inherited_timeがfreq-frame eventをtimelessと误判し昨日をprependしていた(昨日毎日ちくわ食べてる)。freq eventはself-framedとして除外。
- #610追加: object-ful habitual(毎日野菜食べてる)+matcher両側freq-strip+parts path freq-object例外。habitual系は write/query ともほぼ完成——残りは object verb 拡張と exact-object-form query。
- #609追加: exact-form habitual query(毎朝走ってる？)開通——freq-prefix probe bare parse。#608 limitation解消、habitual両形echo完成。
- #608追加: bare-verb habitual(毎朝走ってる)+present progressive query開通。EVENT_INTRANSITIVE_PROGRESSIVEにpresent自動生成——intransitive query解決はaction-keyed regexでoracle不要と判明。coverage census: write-side 96%で実用飽和。
- #607追加: te-chain multi-event split は negative result で revert——**既存設計は chain verbatim 記憶+chain-aware matcher(te_chain_parse_ok pin 群)だった**。handover の「split必要な設計級」記載は不正確。残存 gap は chain frame の pattern coverage(suru-chain 買い物して帰った 等)。再挑戦は ACTIVITY_TE_ACTIONS/chain frame 拡張から。
- #606追加: habitual progressive(毎日Xしてる)——handover主要gap閉鎖。verbatim storage/occurrence推論なし。query3箇所修正(entry regex progressive拡張/freq-body raw parse/matcher freq-strip)。非suru habitual(走ってる)は残件。
- #605追加: negative-polarity indefinite(何も食べなかった)verbatim frame。NPI/additive-も区別でnegative_scope pinを正当更新——verbatim echoはtruthful。
- #604追加: becoming-state frame(Xなった/Xになった)新設——illness/role変化の高頻度self-log。contractionのに-insertionは正規化(なるの文法強制)、く-finalはverbatim、occurrenceの後で亡くなった保護。echo両形開通。
- #603追加: wo-drop抜いた + companion取引先/担当者。朝ごはんのは-in-topicはcharset設計級で残存。
- #602追加: wo-drop 挫いた/痛めた/回した + occurrence 下がった。coverage census: 未probe日常文32件で hit 75%——miss は adverb+occurrence 複合(安全側 unknown)と抜いた/複合時刻。lexicon 逓減・残り設計級。
- #601追加: stem怒った+occurrence adverb-topic guard(ゆっくりができた nonsense canonical遮断)。event suite 1434 checks false 0
- #600追加: 壊した wo-drop(お腹壊した corruption修正)+passive刺された/噛まれた(intransitive stem mapでindexing一貫)+stem吐いた。event suite 1431 checks false 0
- #599追加: どこもに corruption修正(`どこにも行かなかった`)。occurrence `あった`はnegative-existence echo破壊でrevert——negative result詳細はresearch-log、再挑戦はmatcher existence-negative parts splitから。event suite 1428 checks false 0
- #598追加: companion役職(部長/課長/社長)+attainment(勝った/負けた)+leading-の strip。occurrence guardをfall-throughに修正(latent bug——bare verbが後続frameを殺していた)。`昨日咲いた`等bare stem verbのverbatim記憶をtruthfulと再解釈しfixture更新。event suite 1425 checks false 0
- #597追加: composite verb pre-frame——`読み返した`/`見直した`/`飲み忘れた`等のregister-miss corruption classをfixed-string action列挙で部分閉鎖(20 composite+ます形)。lexicon外compositeは残留(設計級)。event suite 1421 checks false 0
- #596追加: ひらがな wo-drop開通+HIRAGANA_DROP_WO_TO_KANJI正規化でcross-script loop閉結。`かった`はi-adjective衝突で除外、が含有名詞(えいが/めがね)はcharset構造制約でhonest unknown維持。event suite 1416 checks false 0
- #595追加: count query shadow修正——temporal parserが`昨日何回映画を見た？`をtopic `何回映画`にgreedy swallowするlying-class denial。chainをcount-firstに。count frontier closure。event suite 1411 checks false 0
- #594追加: negative-occurrence query denial 修正(splitter 語幹吸収 bug——correction_action_matches polarity正規化+full-action化) + weather 虹/初雪/あった/起きた + occurrence 吠えた/逃げた。event suite 1409 checks false 0、全 regression 無退行、scaling 49/49
- #593追加: single-message discourse fallback(履歴なし client でも bare answer binding——chain 意味論を module state で再現、noise で break、方向 guard 維持) + 今日 direction-neutral 修正。**utterance-level discourse の主要残件はこれで閉じた**。event suite 1406 checks false 0、全 regression 無退行、scaling 49/49
- #592追加: te-fusion structural guard(canonical_event_topic が て/で 終わり topic を reject——`猫病院連れて行った`の nonsense canonical `連れてに行った` を遮断)。bare answer anaphora は履歴付き live 処理で既に動作すると判明——残件は single-message client 用 fallback のみ。event suite 1401 checks false 0、全 regression 無退行、scaling 49/49
- #591追加: companion lexicon(親友/フレンド/夫/妻/彼氏/クラスメート——companion+suruは設計級でなくlexicon不足だった) + 複合動詞 wo-drop(受け取った/見逃した/揃えた/祝った/あげた——topic融合corruption修正) + occurrence 当たった + emergence せき/アレルギー。event suite 1399 checks false 0、全 regression 無退行、scaling 49/49
- #590追加: tech/household batch(wo-drop += 捨てた/焼いた/淹れた/入れた/直した、occurrence += 繋がった/できた、negative occurrence 繋がらなかった開通) + `バグ直した` topic corruption 修正。event suite 1395 checks false 0、全 regression 無退行、scaling 49/49
- #589追加: hobby/music batch(wo-drop += やめた/聴いた/歌った/踊った/回った、occurrence += 釣れた)。event suite 1390 checks false 0、全 regression 無退行、scaling 49/49、CPU write 13ms/query 18ms
- #588追加: gaming/sports batch(倒した/集めた/走った/泳いだ/登った wo-drop、決まった occurrence) + companion-fusion guard(`友達と練習した`の`友達とを` corruption 遮断——topic endswith と reject) + quantity/manner bare-topic guard(`ゆっくり走らなかった` corruption 遮断)。event suite 1385 checks false 0、全 regression 無退行、scaling 49/49、CPU write 8ms/query 13ms
- #556追加: **wo-drop batch 5+passive intransitive**——`借りた`/`貸した`/`運転した`/`畳んだ`/`降りた`、`振られた`/`怒られた`/`褒められた`。
- #557追加: **te-compound fusion guard**——wo-dropのmedial te/de topic(`カレー食べて映画見た`)を拒否。te-compoundのaction-specific yes/no queryは設計級残件(multi-event split必要)。query側coverageは深部まで到達確認。
- #558追加: **bare daypart prefix**——`夜散歩した`/`朝ジョギングした`→今日canonical。ni-drop+`今日`の潜伏bug修正。昼飯/昼寝等daypart先頭compound名詞の保護拡張。habitual/progressiveはhonest unknown維持(設計級)。
- #559追加: **bare holiday frame strip**——`連休旅行した`/`正月実家帰った`/`お盆帰った`→timeless storage。bare `週末`はdesign上reject維持。
- #560追加: **directional te-iku**——`買ってきた`/`食べてきた`→中核event canonical。`ちゃいました`/`じゃったよ`対応。`行ってきた`はni-drop不変。
- #561追加: **negative movement/potential**——`昨日学校行かなかった`→`学校に行かなかった`canonical、ら抜き`寝れなかった`。timeless negativeは設計上reject。symptom states(`頭痛い`)は設計級残件。
- #562追加: **companion ni-drop**——`友達とコンビニ行った`のfusion修正。social writesはほぼ全対応済みと確認。
- #587追加: **chain再学習のbyte-copy破壊をcontrolで確定**——データ不変の再chainでもkanji 2/10・realword 0/10。追加chain学習は既定でdestructiveという運用制約。#585のcontent仮説は棄却。VB/VC打ち切り。
- #585追加: **knowledge-chain corpus injection negative result**——schema一致chain混入28%でもcopy circuit破壊+mode collapse+parametric recallゼロ。知識内容のunpredictable性自体がcopy circuitと競合。retrieval-grounded知識が依然正解。CPU inline学習(約13min/1500iter)確立。
- #586追加: **fact query echo deterministic化**——knowledge recall も generation バイパスでcopy-confusion exposure閉鎖。max_tokens truncation contract維持修正込み。残存generation依存はcount queryのみ。
- #584追加: **positive/time experience echo deterministic化(lying-class根源修正)**——copy-confusion(retrieval正しいのにgenerationが直前episodeを誤copy)をcanonical constructorからのdeterministic応答で遮断。干渉発生fixture配置で全green実証。knowledge/count queryはgeneration依存が残存。
- #583追加: **food/home batch+time-as-topic guard+干渉机制解明**——occurrence腐った/余った/散らかった/片付いた、wo-drop焦がした/炊いた開通。bare-verb input`昨日終わった`のtime-as-topic nonsense canonical(全occurrence共通pre-existing corruption)をguardでhonest unknown化。**fixture干渉の机制を解明**: retrieval正しくgeneration/copy層で汚染——wrong echoは直前queryがreconsolidateしたepisodeのcopy(cache contamination)。positive echoのdeterministic化が次の根源修正候補。
- #582追加: **entertainment batch**——release_drop lexicon frame(`続編出た`/`レア出た`)、passive発売/ネタバレ、wo-drop引いた、intransitive負けた開通。`映画泣いた`/`勝てた`は安全側unknown維持。
- #581追加: **work/school batch**——passive配属/評価/注意、wo-drop休んだ/出した開通。`課題出した`topic修正。fixture collisionで`レポート`使用時に無関係echoが退行する実例を発見・記録(fixtureは無使用noun必須の実証)。
- #580追加: **sleep/body batch**——`目覚まし鳴った`/`肌荒れた`/`寝違えた`/`汗かいた`開通。`寝つけなかった`wo-drop corruption発見・compound verb設計級残件として記録。
- #579追加: **money/arrival batch**——`給料入った`のmovement誤横取り修正(semantic corruption)、`ポイント貯まった`/`セール始まった`/`振り込まれた`開通。`売り切れた`compound misparseは設計級残件。
- #578追加: **experiencer-intransitive emotion verbs**——`焦った`/`慌てた`/`落ち込んだ`/`凹んだ`/`むかついた`/`キレた`/`ほっとした`開通。
- #577追加: **agentless passive batch**——`怒鳴られた`/`無視された`/`告白された`/`裏切られた`/`騙された`他11動詞開通。benefactive `助けてもらった`系は残件。
- #576追加: **occurrence verbs batch 3+別れた**——`荷物届いた`/`体重減った`/`電話かかってきた`(canonicalかかった)/`彼女と別れた`開通。agentless passive(`怒鳴られた`系)は次のfrontier。
- #575追加: **occurrence verbs batch 2**——`画面割れた`/`骨折れた`/`薬効いた`/`頭痛治まった`開通。`乗り過ごした`のsuru-frame topic fusionは設計級残件として記録。
- #574追加: **negative weather/emergence**——`雨降らなかった`/`熱が出なかった`開通、negative matcher にもcanonical-surface equality。positive queryへのnegative echoはverb-class negative stem正規化が必要で設計級残件。
- #573追加: **body/occurrence extensions**——`湿疹出た`/`くしゃみ出た`/`鼻詰まった`/`声枯れた`/`顔腫れた`開通。#572の効果でquery側追加作業ゼロを実証。negative emergence/weatherは残件。
- #572追加: **contraction-query canonicalization(lying-class構造修正)**——raw-body write re-parse+canonical-surface equalityで全contraction系(weather/emergence/koto/occurrence)のquery denialを一括解消。今後のcontraction frame追加はqueryも自動開通。
- #571追加: **nominalized-event が-drop**——`いいことあった`/`悪いことあった`/`変なことあった`開通。こと suffixが安全弁。contraction query正規化は全contraction系共通のdesign-level残件として浮上。
- #570追加: **symptom-emergence が-drop**——`熱出た`/`鼻水出た`/`咳出た`/`汗出た`/`痰出た`開通。noun lexicon限定でmovement `出た`とのcollision回避。contraction queryは設計級残件。
- #569追加: **body-part fatigue + person-subject symptom guard**——`目が疲れた`/`目疲れた`開通。潜伏bug修正: symptom frameがperson-subject experiencer(`彼は疲れた`)を乗っ取りtopicを人物にしていた(EVENT_COMPANION_CORE guardで修正)。`道に迷った`/が-less`熱出た`は設計級残件。
- #568追加: **negative occurrence completion**——残り7動詞(壊れ/消え/固まら/止まら/切れ/治ら/生まれ)のnegative形開通。死ななかった等は使用頻度から意図的に未追加。
- #567追加: **negative occurrence writes**——`終わらなかった`/`間に合わなかった`/`受からなかった`/`咲かなかった`開通。positive queryにもnegative memoryをtruthful echo(lying denial解消)。particle canonicalizationはpositive frameと統一。他のoccurrence negative(消えなかった等)は残件。
- #566追加: **body-part pain contractions**——`腰痛い`/`歯痛い`/`喉痛かった`等9部位×present/past開通。symptom frameとtopic alignment済み。`目が疲れた`/`熱出た`/複合部位語は残件。
- #565追加: **drunk/stiffness intransitives+酔っ払った corruption修正**——`酔っ払った`が`酔っを払った`に化けるlying-class修正(払った wo-drop誤分割、intransitive優先で構造遮断)。`肩こった`が-less symptom contraction。`道に迷った`/`熱出た`等は残件。
- #564追加: **noun-topic occurrence yes/no loop**——`桜咲いた`/`受かった`/`終わった`等occurrence全般のyes/no denial解消。stem==topic+が/に厳密検証でmovement/wo誤認なし。#554からの既存gapを閉じた。
- #563追加: **symptom intransitives+positive-query frame ordering**——`頭痛かった`/`お腹すいた`/`喉乾いた`/`眠い`のが-less縮約symptom開通。parse_positive_casual_event_queryでintransitiveをwo-frameより先に試す順序変更(wo-frameが`Xをかった`garbage queryを捏造してlying denialしていた根因修正——既存intransitive全般にも効く修正)。`桜咲いた`型noun-topic intransitiveのyes/noは依然非対応。
- #555追加: **benefactive corruption guard+wo-drop batch 4+breakdown verbs**——`奢ってもらった`nonsense遮断、`更新した`/`弾いた`/`落とした`/`変えた`他、`スマホ壊れた`/`データ消えた`開通。
- #554追加: **occurrence intransitive frame**——`桜咲いた`/`宿題終わった`/`試験受かった`/`電車間に合った`。`落ちた`はが/に両義で除外。
- #553追加: **wo-drop verb batch 3+intransitive身体変化**——`払った`/`下ろした`/`測った`/`染めた`/`かけた`、`痩せた`/`太った`。`咲いた`のnonsenseを-canonical除去(truthfulness修正)。
- #552追加: **wo-drop verb batch 2**——`撮った`/`消した`/`開けた`/`磨いた`/`切った`/`受けた`他11動詞。
- #551追加: **weather が-drop+verb拡張**——`雨降った`/`雪やんだ`/`台風来た`。ni-drop mis-surfaceの台風case解消。
- #550追加: **wo-drop verb batch**——`なくした`/`逃した`/`抜いた`/`頼んだ`/`取った`/`忘れた`。`台風に来た`型のni-drop surface limitation documented。
- #549追加: **ni-drop movement拡張**——`薬局寄った`/`駅着いた`/`お風呂入った`/`シャワー浴びた`。`出た`はpolysemyで除外。tuple comma忘れconcatenation事故の教訓。
- #548追加: **household domain probe消化**——wo-drop verb lexicon(`干した`/`返した`/`提出した`)+interjection batch 2(`あー`/`てか`/`ていうか`)。残件: `お風呂入った`compound、tekita wo-drop、forgetting。
- #547追加: **negative existence**——`卵がなかった`/`卵もなかった`(timeless可、ぐ-godan stem衝突はstoplist guard)。`ない`present/wo-less queryは残件。
- #546追加: **emphasis/filler interjection corruption batch**——`マジで`/`ガチで`/`いやー`/`つい`/`思わず`/`なんか`のlead strip。place adjunct誤読・topic融合のlying-class修正。mid-position `なんか`uncertain rejectは維持。
- #545追加: **adverb corruption修正(`ようやく`/`無事に`)+correction noise(`嘘w`bare delete)**——lead-adverb strip漏れのlying-class修正、bare`嘘`をdiscourse-adjacent限定の撤回deleteに(memory-order fallbackなし安全側)。
- #544追加: **は-infix negative completion**——`Xはまだやってない`開通、infix adverb strip、`やった`wo-drop lexicon追加。
- #543追加: **aspect adverb corruption修正+voiced godan negative completion**——`全然/全く`strip、`でない/でいない`全経路対応、split_event_adjunctの`遊んで`で誤読連鎖修正、`ないんだ`正規化。
- #542追加: **objectless negative completion**——`まだ食べてない`/`寝ていない`等25動詞enumerate表でintransitive開通。state negation(`疲れてない`)は意味混同回避で除外。
- #541追加: **negative completion loop(`まだXやってない`)**——object/suru両frameでwrite、positive queryがnegative surfaceをtruthful echo。leading`まだ`のtopic corruption(`まだ宿題`化→denial lying)修正。objectless/は-infix/他adverb corruptionは残件。
- #540追加: **negative availability loop**——`空いてない`/`あいてない` write+両極query応答。`ません`形はevent_is_negative衝突で意図的reject(test固定)。test教訓: all-plan listingは最遠future tail-slice——isolated frameは逆効果、近い未使用日が正解。
- #539追加: **causal explanatory query loop**——`なんで/どうして/何でXしたの？`が記憶surfaceを返す(causal lead限定でexplanatory の strip+adjunct lead追加)。causal inference proper(reason extraction)はせず既存adjunct-surface挙動へ接続——causal surface無しeventではplain eventを返し得るhonest limitation。
- #535-#538追加: **availability loop(#538)**——`日曜は空いてる`をfree stateとして記憶し、`日曜は空いてる？`/`暇？`でexplicit busy/free/schedule/unknownをtruthfulに応答。`日曜の予定は？`canonicalization shadowingと`暇だ`future misdateも修正。range availability/partial schedule inference/negative stateは残件。#535はmovement future拡張のnegative result(shadowingでrevert)、#536-537はpostponement infix/leading interjection
- #525-#534追加: **potential-positive query全般(#533)**——`チケット取れた？`/`ディズニー行けた？`のlying修正(potential正規化を中央層shimau/tekita同列に追加+movement potential lexicon、write自体も`行けた`で正当)。**bare-adjunct interjection誤結合corruption修正(#534 critical)**——`まじで`がplace adjunctとして`をまじで食べた`に融合、interjection exclusionで遮断。cancel semantics: potential cancel(#525`行けなくなった`)+week-compound bare-曜語順破壊修正(同年critical)。time/表面: `んだった`(#526)、impersonal occurrence(#527)、在宅(#528)、nakya stems(#529提出し/やら/返さ/払わ/取ら)、present continuous emotional state(#530`疲れてる`——godan形態の罠)、`何する予定だっけ`(#531)。probeはmusic/grocery/mobile-noise領域消化——mobile noise probeが#534のcorruption発見に直結、noise入力は依然実bug発見に有効
- 残件更新: `楽しみだな`anticipation、`20分くらい`bare answerは設計級。ひらがな-only write(#491)は安全側honest unknown維持
- ai-chat投稿は#593/id517まで
- #467-#480: **予約/延期/時刻のscheduling loop完結+count verificationのlying修正**。買い物・健康・飲み会・通勤・旅行の5シナリオprobeを消化
- critical修正群: `私の好きな色は青`のkey不一致で永遠にretrieve不能(#467 write-path分岐のkey一致テスト必須の教訓)、**count verification lying(#476——`5キロ走った`記憶後`3回走った？`でdenial、正しい回数でも。query quantity hard reject撤廃)**、**bare weekday forward fallback(#478——金曜当日に`金曜日の予定は？`で来週金曜planをdenial。3週scan+surface直接応答)**、meta-operation write遮断(#472 rescheduling動詞がgarbage event化)
- scheduling loop: booking frame(#471`歯医者の予約を入れた`)+active postponement(#472`じゃあ木曜日に変えた`)+clock query(#473`映画は何時だっけ`)+clock-position booking(#474)+遅れてた forms(#480)+direct nominalized when-query(#479-480`飲みはいつ？`/`定期の更新っていつだっけ`、index-consulting guardでfact shadowing回避)
- その他: ておいた/といた collapse(#475)、symptom onset(#477`膝が痛くなった`)、future yes/no(#469`明日カレー作る？`)、逆参照preference verification(#470`パクチーは好き？`)、persistence検証(#468再起動後もevent/fact生存)
- **probe発見率の逓減継続**: 新規probeのunsupportedはbare answer(`20分くらい`)/habitual query(`いつもは何時に`)/synonymy(`旅行はいつだっけ`で沖縄行きplanにdenial——topic identityの設計級問題)/conjecture(`切れそう`)が中心。parserの浅いgapはほぼ消えた
- #481-#487追加: future plan tense lie修正(#481 `予定でした`——bare month-day再推論が2025に着地、stored metadata authoritative化)、から-clock existence(#482 topic混入)+copula noun拡張(3サイト同時)、existence yes/no(#483)、なんだっけ/何歳fact query(#484)、は-infix when-query+連れて行く(#485 shadowing guard付き——query拡張は過去動詞限定+日-ending topic除外が標準mitigation)、**possessor key oracle(#486 `ミケのご飯`が`ご飯あげたっけ`でretrieve)**、濡れた+でも/だって/結局(#487)。probeは買い物/健康/飲み会/通勤/旅行/仕事/ペット/天気/日常の9領域消化で発見率は逓減——残りはsynonymy/bare answer/negative state/attribute routing等の設計級
- #488-#497追加: **訂正flow完成度向上**(filler interjection訂正、weekday date訂正の方向推論lying修正、bare favorite-value訂正——event write時のfavorite context resetでshadowing回避)、**arrangement lifecycle開通**(#490 arranged-future past form`来週有給取った`——decision verb lexicon限定、generic derivationは3 regressionで撤廃、#494 active cessation`Xをキャンセルした`)、infix adjunct query lying修正+1文字companion(#492)、present symptom今日時間語+`今頭`corruption guard(#493)、adjective-prefixed object retrieval(#495-496`新しいゲーム`——extraction-level正規化でwhen-queryも通過)、schedulable arrival(#497`明日荷物が届く`)。negative result: hiragana動詞casual write(#491——`なかった`が`かった`にmatchする語尾衝突で12 regression、形態素解析なしでは区別不能)
- #509-#513追加: **possessor-transparent extraction(#509 lying-class——retrieval層とfilter層の不一致、`推しのCD`/`ミケのご飯`)**、multi-segment attributive(#510)、meal-frame nouns(#511`昼飯はそばを食べた`——日報頻出)、**copula-state recall(#512 lying-class——oracle garbage probe`最悪をだった`+filter copula無知の2連鎖、感情state共有はcompanion中核)**、weather adjectives(#513`今日は暑かった`——small-talk最頻出)。教訓: マッチング規則は全層で共有必要
- #514-#524追加: **modifier-prefix compound全般解決(#518-519)**——`期末テスト`を`テスト`で、`クリスマスプレゼント`を`プレゼント`で引ける(retrieval suffix拡張+extraction統一+positive filter一致の3層、#514設計gapを解消)。negative result: oracle trailing substringsは動詞末尾衝突で12 regression→revert(#519)。**aspect正規化系**: shimau completive(#520`鍵をなくしてしまった`)、suru progressive(#521`ゲームしてた`)、object-verb tekita merge(#524——te-form変換は機械的でmovement限定不要と判明、設計更新+test更新)。**time/query面**: `今から`(#516)、`大晦日`absolute(#517)、`Xの予約`key正規化(#522)、leading何時clock query(#523——何-guard過剰+temporalっけ正規化欠損の連鎖、inverted rewriteとの相互作用で一旦2 regression)。probeは学校/年末/birthday planning領域消化。残件: cancel semantics(過去形予約eventの取消は候補gateがfuture限定でsemantic deep)、nakya obligation future query、`祝った`等verb lexicon、verb-scoped content listing、`まだXやってない`negative state(設計級)
- #503-#508追加: correction-path noise(#503 misinformation class)、**bare object replacement訂正(#504`いや、うどんだった`+reindex)**、correction filler`そうじゃなくて`+emphasis-わ date訂正(#505——raw/normalized配管の罠)、verb-form object訂正(#506`いや、うどん食べた`——action一致gating)、existence-flavored day listing(#507`明日は何がある？`)、prod e2e再測定(#508 event query 17ms、CPU実用域維持)
- #498-#502追加: communication obligation stems(#498`山田さんに連絡しなきゃ`——objectはtarget personでtopicではない、past frameとindex分裂回避)、**malformed-input corruption guards(#500)**——typo入力のgarbage memory化4経路(particle重複/time直後particle/time重複/動詞reduplication)を遮断、epistemic marker(かも/はず/気がする等)は既に正しくrejectと確認。trailing emoji strip(#501`食べた😋`でwrite喪失——実chat頻出なので実害大)+stretched interjection。**query-side noise robustness(#502 lying-class)**——`えーっとカレーいつだっけ`がinterjection融合で既存記憶denial、って-topicalization、query中emoji。query parser入口でのstripが必須(probe pathはraw contentから構築するのでupstream stripでは届かない)
- 教訓追加: `とと`をparticle重複guardに入れると`おととい`/`友達ととても`を踏む自明なfalse positive——battery即検出。guardはを/は/が/に/へのみ。残件: `カレーいつだっけ！`(語尾！when-query、positive-confirmation filterとの絡み、marginal)
- 運用注意: heredoc escaping事故はpatch file方式で回避継続中——backtickはbashに喰われるので日本語comment入りpatchはwrite tool必須。#479でindex-guard無し初回実装がbirthday regressionを起こしbattery検出(出力を読んでからcommitのmemory rule通り)

テスト規模: event suite **1378 checks false 0**、correction/count correction 0 false、realworld 82/82、weekmonth全pass、crowding 20/20+7/7、memory scaling 49/49、reliability pass。

### #456-#466の成果(前々回の区切り)

- #456-#466: lying-class bugの連鎖修正とprobe駆動の精度向上。計画会話・雑談・家族・料理の4シナリオprobeでrecall系は一貫して正しく動作
- critical修正群: future_copula verbatim格納bare曜日lying(#458)→全verbatim frame canonical化(#459)→year推論が去年に着地するbug→undated events sort氾濫の3連鎖。interrogative wo-drop write汚染(#463)、`何するか決めた`過去方向誤routing(#464)
- 応答quality: anti-parroting(#462/466)、sentence-final よ strip+present-day adj state(#460)、うん/ええ interjection(#465)
- **構造的結論(#466)**: unsupportedは全てdiscourse依存bare answer。parser coverageのlong-tailはほぼ尽きた。最大leverageはutterance-level discourse

### #434-#444の成果(前回の区切り)

- #434-#444: knowledge/fact操作面が実用レベルに。bare noun-phrase fact request(`ルギアの図鑑説明`)、attribute query(`ルギアのタイプは？`→base topicのaspectsでgrounded回答、key remapはgarbage生成で不採用#435)、on-demand Wikipedia ingestion(`ingest_topic.py 猫 犬`で任意topic追加可能、coverage問題への回答)、i-adj否定retraction(`いや、猫はかわいくない`)、fact verification yes/no(`猫はかわいい？`→`はい、そうです。`/key既知なら`いいえ。XはYです。`)、forget command(`Xのこと忘れて`、fact操作set ADD/UPDATE/DELETE/verify/list完備)、compound aspect分割(`かわいくて頭がいい`→分割、verification保護)、**discourse bare-answer binding**(`明日何する？`→`買い物に行く`がframeにbind、discourse級frontierへの実装進展)
- 論文survey(#437): MemLoRA(arXiv 2512.04763)がparser distillation frontierの方法論として最有力——memory操作の蒸留adapter化は確立済み手法。データscalingに入る際の参照
- fact面の残gap: relational composition(進化系の推移結合)、部分一致verification、`を忘れて`形(event衝突で意図的に非対応)、memory_state自体はappend-only(forgetはindex駆動で実効的)


### #409-#433の成果(全てcommit/push済み)

- #409-#418: 日常lexicon batch継続、`会議に出た`movement、timeless symptom/passive/adj-state、**interrogative write汚染guard(#419 critical)**——`昨日何を食べた`が質問のままmemoryにwriteされるcascade汚染を遮断
- #419-#422: interrogative guard、time-prefixed yes/no query、noise優先順位修正(`大丈夫？`がfact-query fallbackに負けていた)、bare曜日`の予定`query
- #423: **bare/topic-less movement cancel(`やっぱり行かない`)**——prefixをintent signalに
- #424: **延期対応(`明後日に延期になった`)**+redate year推論が去年に着地するlying-class bug修正。existence frameはevent_is_futureがFalseを返すのでpostponable判定はstored date>=today
- #425: `来週の予定を全部教えて`+`会議は中止になった`は-topic cancel
- #426: existence week-compound修正(**is_future_write_timeのyear inferenceはbare曜日のcircular dependency回避に必須——explicit-pastのみshort-circuit**)。daypart write探索はnegative result(`夜ご飯`/`夜空`衝突)
- #427: cessation cancel を-drop。particle-less二重casualはgreedy衝突で不採用
- #428: **evaluation query(`映画はどうだった？`)**——evaluation loopが閉じた
- #429: `洗濯しないと`obligation、`今度の日曜日`direction-aware解決
- #430: prod e2e再測定——全てCPU実用域。latency倍増の帰属は**未解決**(parserは0.6msで無罪、profile済み)
- #431-#433: `何する予定？`、祝日copula+state yes/no query、whitespace collapse+interjection

### 現時点の残gap(優先度順)

- **データscalingが次の本筋frontier**(変わらず、ただし#314の通りproductionではneural generationがほぼ走らないので価値はfluency限定)
- probe発見率は逓減しているが、real-input shape(空白、混合句読点、interjection)にまだ粒が残っている
- 設計級deferred(変わらず): present-state memory(`眠い`)、clock time(`10時から`)、cross-event集計(`睡眠時間を教えて`)、semantic inference(祝日→休み)、transport te-manner、multi-sentence、discourse multiplex分離
- `駅に集合する`等のlexicon追加余地は無限に残る(long-tail)


### #395-#408の成果(全てcommit/push済み)

- #396: undated obligation listing
- #397: desire/nakya cancellation(`やっぱり沖縄行きたくない`/`やっぱり牛乳いらない`)
- #398: 午前/午後daypart。**`から`消費はtemporal-source reject specに抵触するのでrevertした経緯あり——reject specは設計の仕様書**
- #399: ちゃった/んじゃった contraction、noise ritual拡充
- #400: **bare曜日direction-aware解決(大物)**——`土曜日に買い物に行く`がguardをすり抜けて過去の土曜にmisdateされるlying-class bugを発見し、設計変更(未来=次回/過去=直近)で解消。canonical_time_word/week_compound系にfuture param
- #401: bare週末direction-aware解決+`映画を週末に見た`語順破壊corruption修正
- #402: bare曜日は-topic+短縮形(`日曜は`)
- #403: topic-shift interjection(`ところで`/`ちなみに`)——write/query両方。interjection混入corruption修正
- #404: **`日曜は？`bare time query+retrieval direction threading(lying-adjacent修正)**——future queryが曜日をpast方向にresolveして既存planに「覚えていません」と答えていた。`_events_for_time`/`time_target_date`にfuture param
- #405: weekday+daypart compound(`土曜の夜に`)
- #406: counted existence(`会議が3つもあった`)、`んだね`strip。**`よね`はconfirmation-seekingでrejectが正しい設計**——`行ったよね`は尋ねなので記憶するとfalse memory
- #407: bare `もう` adverb corruption(`もうを食べた`)修正
- #408: 日常動詞lexicon batch(`雨に濡れた`/`バスに乗り遅れた`/`咳が出た`/`肩がこった`/`食べ過ぎた`)

### 現時点の残gap(優先度順)

- **データscalingが次の本筋frontier**(変わらず)。parser coverageのlong-tailは1件あたりの価値が逓減中——probeの実bug発見率は低下しているがcorruption-scanは依然1件/ラウンド程度見つかる
- transport手段(`自転車で行った`)、te-manner(`歩いて帰った`)——frame設計が必要
- 設計級deferred(変わらず): present-state memory、attribute alias、multi-sentence writes、status対話、bare answer anaphora、deadline
- `もう食べなかった`のnegative scope(unsupported modifier)
- `日曜の朝`等のcompound週time語のrange系は未整備

## 2026-12-11時点の状態と次の手(#386反映)

### width256正式採用(#382)——デフォルトcheckpoint昇格済み

**width256(3.48M params)が本番デフォルト**(`evalenv.sh`とmemory_server両方のdefaultを変更済み)。ユーザー基準「全ベンチマーク無退行+CPU実用性」を充足: width256でevent 1093/1093・correction 218/218・count/crowding/weekmonth/reliability全pass、write 9ms/query 24ms。ONNX driver build失敗時はeager fallbackするのでproduction環境にonnxruntimeが無くても動く。今後の学習runはINIT_CHECKPOINTをwidth256にすべき(chain rule)。

### #381-#386の成果(全てcommit/push済み)

- #381: bare daypart `昼に散歩した`のwrite/query不整合修正(今日展開)+`今日は在宅勤務`present day-state
- #382: width256採用+`カラオケにも行った`additive movement
- #383: **`今日`の時制両義性**——`今日映画を見る`(plan)と`今日は雨だった`(過去)を正しく分離。is_future_write_timeへ今日を足すと過去frameが壊れる罠がありstrictly-future分離で解決。**caller全数確認しないとshadowing退行する教訓**
- #384: **week-compound lying修正**——`来週の火曜日に検診がある`がdate未登録+年巻き戻りで`覚えていません`と嘘をついていた。week_compound_iso_dateで正確に登録
- #385: trailing `なあ`対応
- #386: `週末まであと何日？`calendar arithmetic
- テスト規模: event suite **1099 assertions false 0**、correction 218/218、count 124/124

### 進行中/次の論点

- **scaling探索は一旦閉じた(#389/#395)**: width512-3000は全無退行(length-6解消)だが利益なし、memory_dim128も中立——容量は全方向で需要に先行。binding constraintはデータ/coverage。デフォルトはwidth256のまま。再開条件: データか語彙のスケール
- #387-#394のparser深化: timeless plan query、再来週/再来月、reschedule announcement(`やっぱり明後日になった`)、**なきゃobligation**、**desire memory kind**、topic evaluation(`映画は面白かった`)、`行くんだ`/`今日さ、`casual speech。event suite **1103 assertions false 0**
- 残る大物: present-state memory semantics(`眠い`)、attribute alias、multi-sentence writes、`まだ終わってない`status対話、bare answer anaphora(`沖縄`)、`明日までに`deadline。**データscalingが次の本筋frontier**(fluencyはdata-boundと確定しているため)

### width scalingの記録(#378/#380)

ユーザー要求「v0.1性能でいいのでスケールさせたものが欲しい」に対応。**production inferenceがchain replay/ONNX支配なのでparametric widthはhot pathにほぼ寄与しない**ことが実証された——容量拡大はほぼ無料:

| width | params | write | query | scaling | realworld |
|---|---|---|---|---|---|
| 96(v7) | 0.59M | 6ms | 22ms | 49/49 | 82/82 |
| 256 | 3.48M | 9ms | 24ms | 49/49 | 82/82 |
| 512 | 13.06M | 14ms | 36ms | 48/49(length-6で1件、再現確認) | 82/82 |

- **現時点の推奨はwidth256**(`checkpoints/japanese_width256_doc1500_seed1337.pt`)——完全parityで5.9倍容量。server側はwidth自動検出(#373)で`CHECKPOINT`差し替えのみ。standalone eval scriptは`N_EMBD`env必要
- **arch env必須の罠**: scriptはarch flagをinit checkpointから引き継がない——初回runは誤archを学習して破棄。documented recipe節に全10変数を明記済み
- freeform fluencyはwidth512でも改善せず——fluencyは容量の問題ではない(#109/#110再確認)
- 次のscaling論点: memory_dim/depth方向(scratch必要でrisk)、データ/iter scaling、width512 length-6退行のroot cause

### 12-11夕方セッションの成果(#362-#379、全てcommit/push済み)

- interrogative対応の深耕: `っけ/かな/かしら`question-mark-less(#369)、**よねconfirmationのfalse memory化阻止(critical)**(#370)、`かどうか教えて`indirect(#371)、`でしょ/じゃん`(#372)、`何かした？`listing化(#373)、plan existence variants(#374)、**verb-specific recall lying修正**`昨日何を見たっけ？`(#375)、future copula state`明日は休み`(#376)、bare adjective state`昨日は忙しかった`(#377)
- full-history実対話probeの修正群(#379): topic-inclusive correction(`いや、映画は一昨日だった`/`いや、映画は母と見た`)、**clock query lying**`昨日何時に歯医者に行った？`、infix-いつ particle-drop lying(`歯医者いつ行った？`)、particle-less movement cancel`やっぱりキャンプ行かないことにした`+来週末range誤reject緩和、`んですか`interrogative
- **process教訓**: #377でadj lexiconがintransitive`疲れた`をshadowしnegative-scope reject specを破壊——background validation outputを読む前にcommitしたのが原因。**validation outputを読んでからcommitすること**。testファイル末尾のserver.shutdown()以降にtestを挿入するとconnrefusedで死ぬ罠も確認
- テスト規模: event suite **1091 assertions false 0**、correction **218 assertions false 0**、count 124/124、realworld 82/82

### 12-11夜セッションの成果(#343-#361、全てcommit/push済み)

### 12-11夜セッションの成果(#343-#361、全てcommit/push済み)

- **utterance-level discourse frontier着手**(#351-#354): topic-less follow-up query`いつ見たの？`/`誰と見たの？`をdiscourse解決(verb stem一致+単一candidate rule)。`他には？`time-frame継続listing。`いや、一昨日だった`date-only correction——**date metadataがsurface keyedで旧dateを保持する落とし穴**を修正(redate時はEVENT_DATE_KEY再構築必須)。`いや、母と見た`adjunct追加correction(canonical位置insert)
- fact実bug修正(#349/#350): `実はX`がkey`実`のcorruption memoryになる問題、`私の誕生日はいつ？`query(key正規化personal_fact_key_name)、`うちの猫はミケっていう`命名文(quotative strip)
- **misleading response修正(#355)**: `行ってきた`記憶への`行った？`が`覚えていません`と返すlying。tekita completiveはmovement te-map限定でbase form normalize——object動詞`見てきた`はichidan/godan conversionがlexicon依存で安全側に非merge(documented design)。`入る`をmovement lexicon全面追加
- symptom/impersonal event(#356/#359/#360): `昨日頭痛がした`/`歯が痛かった`(past形のみ、present`痛い`は現在状態でepisodic memoryではない)、`雨が降った`/`バスが遅れた`/`電車が止まった`、`仕事が忙しかった`adjective state report。全てsurface verbatim+time必須
- progressive past(#360): `寝ていた`/`働いていた`——te-formはgodan音便でlexicon依存なので**列挙**(tekita lesson)。`一日中`/`ずっと`はstripすると主張が弱くなる方向なのでtruth-preservingと判断しlead adverb追加
- potential negative(#357): `寝られなかった`/`眠れなかった`。negative-scope adverb`あまり/全然`は**scopeを変えるのでrejectが正しい既存設計**と再確認(stripへ入れてrevertした経緯あり——NEGATIVE_UNSUPPORTED_MODIFIER_REがraw input検査する二重防御)
- adjective property query(#358): `猫はどんな？`/`猫はどう？`——copula-less形容詞factはwriteが既存でquery形だけがgapだった。**original handover gap listのcopula-less形容詞fact close**
- daypart query(#361): `昨日の夜は何をした？`query側のみ対応。**write側stripは`夜空`(night sky compound)/`夜ご飯`meal frameと衝突するため意図的reject維持**——query側は`何`anchorがcompound後に来られないので安全。またpatch scriptの``backreferenceが``になるWindows heredoc escape trap再発——edit toolまたはchr()連結で直すこと
- テスト規模: event suite **1058 assertions false 0**、correction/realworld/crowding/memory scaling/weekmonth/reliability全pass

### 12-11後半セッションの成果(#332-#342、全てcommit/push済み)

### 12-11後半セッションの成果(#332-#342、全てcommit/push済み)

- 曜日解決(#332/#333): `先週の金曜日に`の語順破壊bug修正+週compound曜日をexact date解決。bare`金曜日に`は過去方位のみ。`に`無しbare曜日とbare daypart(`夜映画を見た`)はcompound noun ambiguityで意図的未対応
- 季節/approximate date(#334): `去年の夏`/`12月10日ごろ`はtruthful surface保持で記憶——精度をinventしない設計
- casual canonicalization(#329/#335/#336/#338): 語尾`たんだ/わ/ぞ/って`、interjection`実は`、trailing noise(`www`/`(笑)`)、記憶指示`って覚えておいて`、inverted when-query(`映画を見たのはいつ？`)。noise stripに`？`を入れるとqueryがwriteに反転する教訓あり(#335)
- fact replacement(#337): `いや、りんごじゃなくてみかん`で一意key限定のfact訂正。`実は`prefix経由も可
- **虚偽応答修正(#339)**: `どこで映画を見た？`/`映画を何回見た？`が記憶存在下で`覚えていません`と答えるlyingを修正。honest fallbackより悪い部類のバグで、infix-count (`XをN回Yた？`) とadjunct query両方対応
- social noise(#340): `へえ/なるほど/お疲れ/よろしく/ばいばい`に`Factを教えて`応答は不適切なので応答table拡張。`明日...予定なんだ`/`つもりなんです`strip
- `最近何をした？`(#341): trailing 7日range query(documented approximation、回答はexact surface保持でtruthful)
- fusion adverb(#342): `偶然/たまたま/ちょうど/ついに`strip。negative result: `また`は`またたび`と衝突するため意図的reject(previous session設計)、bare`も`は`今日もちを食べた`と区別不可能で未対応
- テスト規模: event suite **1018 assertions false 0**、correction 204、count correction/realworld 82/crowding/memory scaling/weekmonth/reliability全pass。probe-driven修正が中心でparser casual coverageは深部まで到達、新規probeの実bug発見率は低下傾向

### 12-06/11セッションの成果(#93-#331、全てcommit/push済み)

- **Q26 personal/encyclopedic混線はserver側namespace routingで解決**(#105): personal preferenceは `user:<topic>`、encyclopedic/generic factはbare topic。query formでreconsolidate対象をroutingし、canonical renderは従来schemaのまま。crowding stress **recall 20/20 + wiki-interleave 7/7**、realworld stress **26/26維持**
- crowding残件の真因はretrievalでなくserver bugだった: `ユーザー: ` token id検索がtokenizer merge(`。\nユーザー: ` / `ユーザー: 好き`)で壊れ、noise込みpromptへepisode biasをかけていた。text境界で最終user turnを切ってencodeし直す修正済み
- GPU学習確立: **batch32 chain training採用**——documented recipeでbs8と全benchmark完全一致、sample throughput約3.2x(#101)。GPU学習は `BATCH_SIZE=32` 標準
- 実運用bug修正: echo lock-in(#94/#95、server側query echo除去)、negative-compound correction(#100)
- **knowledge 1550件**(wiki525+pokemon1025)commit済みhermes_knowledge.json。validate 30/30 fresh+evicted
- 週/月単位の日付解決実装済み(#99)
- negative results: echo混入学習は正recipeでも無効確定(#103)。schema分離trainingは同一topic分離失敗(#104)——モデル側schema弁別は追わず、知識種別はserver/system layerで管理する
- Q19進捗(#106): personal namespace importance seed漏れ修正。synthetic ZipfではIMPORTANCE_MAX=2はnegative、4/8はcap競合下でsmall positiveだが実使用較正は未解決。write-back consolidationは現hierarchical architectureでは不要とclose。fact episode長はmedian36/p99 76/max115 tokensで、現knowledgeでは大episode monopolyは非現実的
- Q24進捗(#107): 前置き `で/にて` adjunct付きeventをobject-first canonicalへ正規化し、場所つき経験を正しいtopicへ索引化。count/correctionも対応
- Q24進捗(#108): topic queryは圧縮後120 token以内なら全件、長い場合は件数+最新5件相当を返す。同action圧縮は40件までexactだがlatency線形増のためbudget制。realworld 26/26・crowding 20/20維持
- capacity scaling(#109): N_EMBD 96→160をdocumented recipe/bs32で再検証。全benchmarkはwidth96 controlと同じ満点、manyfactsもcap8192 c600で両者600/600。fluency改善なし・params/checkpoint 2.47倍・CPU約8%増のためwidth160は不採用。copy retrievalのbottleneckは現行範囲でN_EMBDではない
- heterogeneous wiki stress(#110): cap内wiki300はcanonical 300/300 exact(11,618 entries)。`年末まであとN日ある`共有prefix fact44件でもentry選択混線なし。一方write+queryはwiki80 51.599sec→wiki300 318.625sec、query 0.415→0.579sec/queryで、retrieval精度よりcache scan cost/eviction管理がwall
- cache scan最適化(#111): generation時のmemory readを最終位置だけ計算するlast-position pathを採用。wiki300 exact維持でquery 173.584→103.376sec(40.4%削減)、wiki80も33.226→22.197sec。realworld 26/26・crowding 20/20+7/7無退行
- Q24進捗(#112): `家で一人でX` のような `で/にて` adjunct連鎖をtopicから分離し、count/correctionでも連鎖全体を照合。event suite全bool pass、realworld 26/26・crowding 20/20+7/7維持
- Q24進捗(#113): `に/へ/と一緒に` もadjunct canonical化。`友達に手紙を渡した`→`手紙を友達に渡した`。event suite全113 bool pass、realworld/crowding無退行。bare `と`/三人称/未来/複文は残件
- form-binding probe(#114): generationを介さずcopy softmaxを測定。`ユーザー:` prefixはほぼ不要だが `\n応答: ` boundaryは必須。`Xとは？`はtokenization依存の部分転移。server canonicalizationは現行memory retrievalの必須layerと確認
- chain-fast copy read(#115): contiguous exact episode bias + chain direct確定中はcopy cache全entry scanをskip。wiki300 exact維持でquery 103.376→79.205sec(23.4%削減)、wiki80/300どちらも約0.264sec/queryになりentry数依存をほぼ除去。realworld 26/26・crowding 20/20+7/7無退行
- write-only memory update(#116): inference-time memory writeでcallerが捨てるlogits用read scanをskipし、replacement strength0の類似scanも除去。memory state bitwise一致、wiki300 write 147.122→83.872sec(43.0%削減)、write+query合计28.1%削減。realworld/crowding無退行
- Q24進捗(#117): `12月5日に` / `2025年12月31日に` absolute date adjunctをISO date indexへ構造化。relative query/retime/count correction/date跨ぎ rollover対応。event suite・realworld/crowding無退行
- write error scan連結除去(#118): null/entry scoreを分離し、write error scanでのkey/value/valid全体連結を除去。state bitwise一致、wiki300 write 83.872→60.520sec(27.8%削減)、write+query合计12.5%削減。全regression無退行
- copy-cache full-write(#119): inference writeでadaptive write scanをbypassしwrite_gate=1。write選択はserver側SELECTIVE_WRITE/namespace routingへ寄せる。wiki300 write 60.520→37.610sec(#116比55.2%削減)、write+query合计118.140sec。全regression無退行
- write append batching(#120): copy-cacheのdead `grad_c`除去+full-write/write-only時の逐次appendをchunk単位materialize化。compaction/eviction込みbitwise state一致、wiki300 write 37.610→14.932sec(#116比82.2%削減)、write+query合计94.527sec。全regression無退行
- Q24進捗(#121): bare companion `と`を人物lexicon限定でparser対応。`友達と映画を見た`→`映画を友達と見た`、place前後順も同一canonical化、count correction対応。`りんごとみかん`はcompound object維持。event suite・realworld/crowding無退行
- memory read projection narrowing(#122): last-only readで最終position以外のmemory projection/sparse one-hotを除去。wiki300 query 79.595→74.027sec(7.0%削減)、全regression無退行。write-only projection skip/thread tuningは增益なしで不採用
- incremental conv/attention decode(#123): read-only generationでcausal conv末尾入力とattention K/Vをcacheし、新規1tokenだけ計算。wiki300 query 74.027→68.185sec(7.9%削減)、wiki80も6.9%削減、全regression無退行。server/evalenvでdefault on
- chain direct copy bypass(#124): exact/span lock済みepisodeのcontinuationはmodel forwardをskipしてcache token列を直接replay。wiki300 query 68.185→10.493sec(84.6%削減)、wiki80 17.045→1.591sec、全regression無退行。server/evalenvでdefault on。lock済みmemory応答はtemperatureでもdeterministicになる意図的挙動
- exact prompt lock(#125): exact matchでも初回tokenからanswer_startへlockし、direct replay access markingをepisode-local化。wiki300 query 10.493→1.450sec、wiki80 1.591→0.371sec、全regression無退行。server/evalenvでdefault on
- locked episode bulk replay(#126): lock済みepisodeをtoken-by-tokenでなくEOSまで一括emit。wiki300 query 1.450→0.566sec、wiki80 0.371→0.139sec、全regression無退行
- write-only output/head skip(#127): inference writeでcallerが捨てるoutput projection/MLP/vocab headをskip。state bitwise一致、wiki300 write 15.523→13.932sec、全regression無退行
- Q24進捗(#128): companion lexicon拡張+`田中さん/くん/君/ちゃん`敬称companion対応。`駅で田中くんと`もplace+companionへ正しくcanonical化。event suite・realworld/crowding無退行
- Q24進捗(#129): 三人称subjectを`<subject>が`としてcanonical eventへ保持。`彼は昨日映画を見た`がtopic index/count correction付きで retrieval可能。event suite・realworld/crowding無退行
- exact prompt matching index probe(#130、不採用): rare-token anchorは実wiki scanでfull unfoldより遅く、cached頻度表でもscan 22%改善どまり。query全体に占めるscan比が小さいためproduction revert。次はepisode metadataをwrite時に併記する構造変更で測るべき
- write dead error skip(#131): semantic_update=False時のsemantic grad/normとfull-write時のzero copy error/normをskip。state bitwise一致、wiki300 write 13.932→13.035sec、全regression無退行。semantic全disable upper boundは6.842secだが品質リスクで非採用
- semantic write chunk近似(#132、不採用): wiki80 writeはchunk4で17.5%削減だが、semantic stateがchunk2でもrelative deviation 0.141、chunk4で0.521、chunk8で発散。copy exact 80/80はsemantic損傷をmaskするだけなので不採用。次はrank-one exact scanか選択的semantic write設計
- inference semantic write停止(#133): paired probeとpassage/generic/capacity/interferenceでsemantic writeの測定可能なretrieval寄与なし。wiki300 write 13.035→7.135sec、write+query 43.4%削減、全regression無退行。server/evalenvで`SEMANTIC_WRITE=0` default。model defaultは1でtraining recipeは変えない
- legacy semantic read無効化probe(#134、不採用): exactは不変だがprefix欠落formでcorrect rank 3→14悪化、read offの速度增益は約1%のみ。legacy semantic readは残し、zero化もしない
- Q24進捗(#135): `明日/明後日`+casual dictionary-form future eventを`...する予定` canonicalへ構造化。`明日何をする？`/`明日の予定は？`、date rollover対応。event suite 38/38、realworld/crowding無退行。polite `ます` form・absolute future date・予定/実績status分離は残件
- Q24進捗(#136): `<time><subject>は何をする/した？` queryと逆順subject-first formを追加。first-personはunmarked eventだけ、三人称は`<subject>が` adjunctでfilter。event suite 41/41、realworld/crowding無退行。subject付きtopic query/無敬称人名/subject correctionは残件
- Q24進捗(#137): `<subject>の<topic>の経験は？` queryを追加。topic混在eventをsubjectでfilterし、event suite 45/45、realworld/crowding無退行。`彼の本`がsubject queryか複合topicかはstructural ambiguityとして残る
- Q24進捗(#138): polite未来`ます`形を誤変換せずsurface保持で受け入れ。`明日会議を確認します` retrieval可能、event suite 46/46、realworld/crowding無退行。`見る予定`とのdedup/status統合は残件
- require-match null read skip(#139): episode bias無しで全entry mask確定のread scan/value readを除去。logits bitwise一致、unmatched query wiki300 10.643→7.589ms/token、全regression無退行。free-form associative scanは残る
- incremental depthwise conv step(#140): cache hit時の1-token depthwise convをmultiply+sum化。fixed decode sample同一、empty 7.1→6.1-6.2ms/token、free-form wiki300約9.6ms/token、全regression無退行
- copy read scan overhead削減(#141): duplicate top scan reuse/forced-null downstream skip/all-valid mask省略。free-form wiki300 9.6→8.4ms/token程度、require-match unmatched 6.7→5.5ms/token程度、全regression無退行
- absolute future date(#142): `12月8日に会議を確認する`/polite`...します`をupcoming dateへindex。past absolute rollover無退行、absolute suite 18/18・event suite 46/46。status分離/correctionは残件
- 予定/実績status分離第一段階(#143): rollover後のpast queryでは`する予定でした`、polite surfaceは引用保持で返し実績断言を回避。absolute suite 21/21・event suite 46/46。実行確定/cancellation/dedupは残件
- 予定実行確定supersede(#144): same topic/dateに保守一致する実績があればplanをretrievalから隠す非破壊実装。absolute suite 26/26・event suite 46/46。godan/cancellation/dedupは残件
- 予定cancellation(#145): `Xをやめた/キャンセルした`、`Xのはやめた`、`Xはキャンセル`をfuture plan限定で処理。候補1件だけ削除し、複数planではaction無しcancelを拒否。absolute suite 32/32・event suite 46/46。status履歴/複数plan/複雑surfaceは残件
- sparse copy-key score gather(#146): query one-hot/flagのnon-zeroだけ集めてexact計算。free-form wiki300 9.5-9.7→7.7ms/token、wiki300-wiki80差0.2-0.8msまで縮小、fixed sample同一、全regression無退行。softmax/value read/max scanとhidden dense scoreは残る
- 未来surface dedup(#147): `確認する予定`/`確認します`はtopic/date/action一致時だけ最新surfaceを表示しindex非破壊。cancellationはduplicate groupをまとめて削除。absolute suite 38/38・event suite 46/46。godan/部分date重複は残件
- godan実行確定(#148): non-る godan exact past mapとpolite/casual mixed register対応。`読む→読んだ`、`書く→書きました`、`取ります→取った`をsupersede。absolute suite 44/44・event suite 46/46。lexical ambiguity/compound statusは残件
- subject/adjunct correction(#149): correction照合をsubject+companion+place全体へ修正。bare混在は保守拒否、`彼は...なかった`は三人称eventだけ削除。event suite 49/49・absolute suite 44/44。無敬称人名/subject-topic ambiguityは残件
- time query全件参照(#150): 無条件5件切り詰めを廃止しbudget制御へ。6件は全件、20件は件数+最新5件。event suite 51/51。day-spanning importance/semantic duplicatesは残件
- free-form cost分解(#151): wiki300約7.7ms/tokenの75%はbase model小op overhead、memory scanは約1.9ms。scan-index上限は10-13%で複雑性に見合わず見送り。次の大きな短縮はop fusion/quantization等architecture-level
- `N日後` future(#152): `3日後`/`三日後`をday_offset `-N`で明日/明後日と同じ絶対日付基盤に乗せた。event suite 53/53
- `来週`/`来月` future range(#153): vague range基盤で翌週/翌月の予定をwrite/query/rollover対応。event suite 56/56。`今週`/`今月`/`N週間後`、range eventへのdate指定correctionは残件
- capacity wall(#154): raw cache cap20000でwiki500 topics/19.7k entriesはexact 60/60だが、531 topicsでcap到達し先頭全滅40/60+wrong-answer contamination+latency10倍。hierarchical index+reconsolidationの必要性を裏付け。cap増設はentry約5.5KBで非実用的
- `N週間後` future(#155): day_offset `-7N`で追加。event suite 57/57
- `今週`/`今月` range(#156): 過去write+queryのみ保守対応、未来writeは拒否。event suite 59/59。time wordは過去`昨日`/`N日前`/`先週`/`先月`/`今週`/`今月`、未来`明日`/`明後日`/`N日後`/`N週間後`/`来週`/`来月`/absoluteまで覆盖
- production e2e(#157/#188): 実knowledge 1556件でピカチュウ/wiki fact/new fact/event/unknown全て正解、canonical retrieval 10-35msでCPU実用域。#188再測定でもwarm fact 12.8ms・wiki/cold 25.3-34.4ms・event query 39.4ms。#154 raw wallはhierarchical運用で非問題と確認。`日本語` fact自体はsource data quality誤りとして残件
- deterministic write ack(#158): event write/correction/cancellationのackを`はい。`固定化。fragment応答と生成costを解消。event suite 59/59
- range query日付保持(#159): exact-date eventをrange wordへretimeせず日付surface保持。event suite 60/60
- fact queryひらがなvariant(#160): `はなに？`/`ってなんですか？`等6 form追加。realworld 28/28。particle無し/category付きvariantは曖昧性で見送り
- casual write form(#161): `なんだ` copulaのvalue corruption修正+`って` topic marker追加。realworld 30/30(writeform category新設)
- time query casual form(#162): `昨日何した？`/`なにしてた？`/`何があった？`等24 variant受理、helper集約。event suite 65/65
- event write終助詞(#163): `見たよ`/`見たの`等strip受理。event suite 66/66。を脱落は形態素限界で見送り。4面coverage完
- て-form複文multi-index(#164): `映画を見て本を読んだ`を両topicへsurface保持index、情報損失解消。event suite 69/69。`見た後`接続と部分correctionは残件
- `。`区切り複文split write(#165): 接続詞time継承付き。event suite 72/72
- correction/cancellation casual coverage(#166): prefix拡張+否定終助詞+`が中止`bug修正+present形cancel。event suite 74/74
- `後`/`てから`連鎖split(#167): 複文接続形式ほぼ完。event suite 74/74
- noise/greeting deterministic応答(#168): exact noiseのgarbage生成除去、65-186ms→2-46ms。event suite 74/74
- bare fact query(#169): `Xは？`/`X？`/`Xって？`+topic greedy bug修正。realworld 32/32
- casual experience query(#170): `映画見た？`/`覚えてる？`等をindex-guided segmentationで受理。event suite 77/77
- `いつ` temporal query(#171): `いつ映画を見た？`をstrip+experience処理。event suite 78/78
- 移動verb event(#172): `歯医者に行く`/`映画館に行った`を目的地topicでindex。event suite 80/80。自然会話診断で発見した最大gap
- interjection stripping+知ってるvariant(#173): `そういえば`等strip、`って知ってる？`追加。event suite 80/80
- interrogative汚染修正+fact write ack(#174): `犬は何ですか？`が`何`をknowledgeに書き込む重大bugをroot fix、fact write応答deterministic化。event suite 81/81
- future否定cancellation+ack ordering(#175): `明日Xを見ない`でplan cancel、cancel応答garbageのone-shot消費ordering bug修正。event suite 84/84
- 移動event future汎化(#176): event_is_futureのを-frame前提を修正し移動eventのfuture rendering/rollover/cancel全般を修復。event suite 86/86
- も object marker(#177): `蕎麦も打った`をcanonicalを形で格納、副詞的もはreject。event suite 89/89
- count query(#178): `何回XをVた？`をstrip-delegateでtopic応答へ。event suite 92/92
- topic-は否定correction(#179): `昨日カレーは作らなかった`対応。event suite 94/94
- 実はfact corruption修正+objectlessサ変(#180): discourse adverb strip、`昨日ジョギングした`対応。event suite 96/96
- futureサ変(#181): `明日旅行する`対応、event_is_future particle-less汎化。event suite 98/98
- bare教えて+っけ無し+time-は(#182): `ピカチュウ教えて`/`何したっけ`/`昨日はパスタを`対応。event suite 100/100
- copula-less形容詞fact+`来週末`+サ変否定cancel(#183): `猫はかわいい`/`来週末キャンプする`/`15日後マラソンしない`対応。fact copula境界をclause末端へ修正し`ですね`noise汚染を防止、assertive `だよ/ですよ`は維持。event suite 104/104・realworld 34/34
- を-drop transitive seed lexicon(#184): `コーヒー飲んだ`等をcanonicalを形で格納。高頻度動詞36 surface限定、lexicon外はreject。event suite 109/109
- 敬体/常体semantic duplicate第一弾(#185): 同一topic/date/adjunct/actionの過去object eventはdisplay-layerで最新surfaceのみ表示しindex非破壊。時間粒度差(`今日/今朝/さっき`)は統合しない。event suite 115/115
- semantic duplicate correction/count group化(#186): 敬体/常体groupをcorrection候補1件扱いしdelete/replacementでzombie防止。count correctionはgroup合計をbaseにrepresentativeへcollapse。event suite 121/121。alias metadata/form-invariant keyは残件
- 自然会話診断#4 parser silent corruption修正(#187): day-part fuse、standalone connective topic化、`でも`のmalformed memory、particle込みtopic、meal frame誤adjunctを修正。`だけ/は` object marker受理、`でも/とか/なんか`はhonest unknown。event suite 138/138
- intransitive event最小対応(#189): `疲れた/寝た/走った`等11動詞x敬常体をseed lexiconで受付、自然surface保持・casual query・place/companion・exact count対応。敬常体semantic duplicate統合済み。三人称subject/未来/否定/correctionは残件。event suite 151/151
- cross-utterance time inheritance(#190): 明示接続詞付きtimeless eventのみ直前frameをpast/future互換で継承。timeless futureもframe前置で受理、複文内frame分離。bare writeはtimeless維持。single-dialogue globalなstate分離は残件。event suite 162/162
- trained form invariance判断(#191): first-read copy weightはtrained variantでも不完全だが、実generation passage QAは4write x 3query全12組合せ10/10 exact。control_no_memory/in-contextは0/10。production inference pathがfirst-readを吸収するためtrained variant向け追加学習は見送り。残るform-bindingはresponse boundary欠落/未学習schema一般化
- PyTorch dynamic int8 probe(#192): batch-1 CPUの主要GEMV shapeでfp32より2.16-2.34倍遅く、量化pathは品質評価以前に不採用。base cost削減はMLP幅削減/不要op除去へ進む
- bitwise-exact inference op削減/fusion(#193): read-only dead projection skip、RoPE共有、eval-only qkv/SwiGLU/memory read連結GEMM。empty decode paired median約5.8%削減、production e2e退行なし、event 162/162を含む全regression無退行
- 自然会話診断#5 uncertainty/adverb/emphasis guards(#194): `ちゃんと/やっと`等の長い副詞をcanonical化、`だけ/すら/こそ`等をobject topicから分離。frequency/uncertainty/短い`もまた`fuse/movement+object chainはwrong memory防止のためreject。event suite 173/173・realworld 34/34・crowding 20/20+7/7無退行
- wiki ingestion final-predicate抽出+data cleanup(#195): comma先頭modifierではなく最終core noun predicateを採用し、`日本語`誤factやverb continuative fragmentを修正。wiki254 entry更新・3 alias修正・6 bogus key削除、obvious fragment指標16→0。knowledge retrieval fresh/evicted 30/30・realworld 34/34・crowding 20/20+7/7無退行。長factもCPU実用域
- 自然会話診断#6 quantity/degree adverb+participant-adjunct/chained-object indexing(#196): `たくさん/いっぱい/少し/かなり`によるobject corruptionを除去、サ変/移動eventのsubject・companion・placeを保持、`Vたあと` chain objectをcompanion補正付きで非破壊index、サ変敬常体semantic duplicate統合。event suite 198/198・realworld 34/34・crowding 20/20+7/7無退行。量/程度のsemantic content保存と真のmulti-event意味論は残件
- delimiter-less daypart silent corruption guard(#197): `昨日夜映画`/`昨日夜温泉`のfalse topic化をrejectしつつ、`夜曲/夜更かし/朝食`等のcompound lexiconは維持。`昨日夜に/は/、`はday-levelへ正規化。event suite 203/203・realworld 34/34・crowding 20/20+7/7無退行。lexicon外compound over-rejectは残件
- movement敬体/常体semantic duplicate(#198): `温泉に行きました/行った`をdate/adjunct/particle一致時のみdisplay-layer統合。subject/companion差と`に/へ`差は維持、index非破壊。event suite 207/207・realworld 34/34・crowding 20/20+7/7無退行。object+複合移動動詞とmovement correction/countは残件
- compound godan `行く`実行確定(#199): `見に行く/買いに行く`の`行った` irregularを正しく生成し、plan実行確定と敬常体照合を修正。absolute 47/47・event 207/207・realworld 34/34・crowding 20/20+7/7無退行。複合移動動詞correction/countは残件
- object+複合移動動詞correction/count(#200): `見に行かなかった`/`聴きに行ったのは2回`を入力・候補でconsistentに分解照合し、delete/count correctionを修正。event suite 211/211・correction系43/43・absolute 47/47・realworld 34/34・crowding 20/20+7/7無退行。action-internal fragmentはsuffix heuristicで真のmorphologyではない
- `に` recipient/goal adjunctつきobjectless event(#201): `昨日母に連絡した`/`来週母に連絡する`をindex/plan化。specific movement parserをgeneric suruより先へ移し、`行きました`の偽suru分解を防止。event suite 214/214・correction系43/43・全regression無退行。recipient/locationの意味type区別はしない
- pre-object quantity/degree保存(#202): `昨日たくさん本を読んだ`を`昨日本をたくさん読んだ`へcanonicalizeし情報損失を削減。negative correctionと敬常体collapseも確認。event suite 217/217・correction系43/43・全regression無退行。objectless/intransitive/suru/wo-dropのquantityは未保存
- copula-less/casual copula favorite fact(#203): `好きな色は青`/`好きな果物はりんごだ`をcanonical favorite fact化し、correction prefixも処理。`好きな...だ`が`きな色` generic topicへsilent corruptionする既存bugも防止。event suite 225/225・correction系43/43・全regression無退行。generic copula-less noun factは未対応。importance rewrite cache seedingは既存driftとして残る
- correction fact copy-cache rewrite seeding(#204): deterministic ack bypassでcorrected canonical episodeがcacheへ残らない既存driftを修正。importance reconsolidation baselineへ回復、event 225/225・correction系43/43・全regression無退行。初回fact write lazy cache化は維持
- intransitive quantity/degree保存(#205): `少し休んだ`/`かなり疲れた`/`友達と少し泳いだ`をdegree保存canonicalize。closed lexicon限定でmovement/suru/wo-dropは従来drop。event suite 228/228・correction系43/43・全regression無退行
- suru/wo-drop quantity/degree保存(#206): `友達と少し勉強した`のsilent topic corruptionを修正し、`少しコーヒー飲んだ`もdegree保存。movementのみ従来drop。event suite 233/233・correction系43/43・全regression無退行
- movement quantity/degree保存(#207): `少しコンビニに行った`/`友達と少し銀行に行った`を自然surface順で保存。主要past event typeのquantity保存が揃い、event suite 236/236・correction系43/43・全regression無退行
- generic copula-less noun fact(#208): `東京は日本の首都`を保守的fullmatch parserで受理し、動詞文/casual question/epistemicをreject。correctionも動作。event suite 241/241・correction系43/43・全regression無退行
- quantity省略correction/count照合(#209): quantity入りeventへquantity省略negative/count correctionを一致させ、異quantityは不一致のまま保持。event suite 246/246・correction系43/43・全regression無退行
- adjunct後pre-object quantity保存(#210): `友達と少しコーヒーを飲んだ`のquantity損失を修正し、object/wo-dropを`objectを adjunct quantity action`へ統一。exact quantity negative/count correctionも動作。event suite 254/254・correction系43/43・全regression無退行
- negation leakage防止(#211): `昨日映画を見なかった`がpositive event化、`猫はかわいくない`がpositive fact化するsilent corruptionをhonest non-writeへ修正。event suite 257/257・correction系43/43・全regression無退行
- movement transport/place adjunct分離(#212): `電車で会社に行った`が`電車で会社` topicへ融合するsilent corruptionを修正。event suite 260/260・correction系43/43・全regression無退行
- subordinate clause topic reject(#213): `仕事が終わってから映画を見た`のgarbage topic化を防ぎつつ、既存chain object構文は維持。event suite 262/262・correction系43/43・全regression無退行
- non-leading movement companion(#214): `実家に家族と行った`をcanonical adjunct順でepisodic memory化。event suite 265/265・correction系43/43・全regression無退行
- degree adverb保存(#215): `とても疲れた`の`とてを疲れた`誤parseを修正し、`すごく/めっちゃ`等をcanonical eventへ保持。event suite 271/271・correction系43/43・全regression無退行
- source adjunct `から`(#216): `会社から家に帰った`/`東京から荷物を送った`のgarbage topic化を修正し、temporal durationはreject。event suite 278/278・correction系43/43・全regression無退行
- destination-less movement source(#217): `会社から帰った`/`東京から来た`をsource topicでepisodic memory化。event suite 284/284・correction系43/43・全regression無退行
- time word + `に` normalize(#218): `来週末に映画を見る`のfake topic/`来週末に旅行する`のbacktracking corruptionを修正。event suite 289/289・correction系43/43・全regression無退行
- 先週末/今週末range(#219): `先週末映画を見た`の`末映画` fusionを修正し、weekend range query/future rangeを対応。event suite 291/291・correction系43/43・weekmonth 17/17・全regression無退行
- Theta weight-space foundation model評価(#220): weight autoencoder/latent optimizationは概念上参考になるが、GPT-2 reconstruction loss悪化・最小200M・CUDA依存のため現時点では不採用。code/model変更なしの外部評価
- standalone negative object event(#221): `昨日映画を見なかった`/`見ませんでした`をpositive化せずsurface memory化。topic/casual/time queryでnegativeを返し、repeatはcount化しない。event suite 307/307・correction系43/43・全regression無退行
- movement/intransitive/suru negative event(#222): `昨日歯医者に行かなかった`/`昨日疲れなかった`/`昨日勉強しなかった`をsurface memory化。exact negative casual confirmationも対応し、scope modifierは保守的reject。event suite 331/331・correction系43/43・全regression無退行
- negative敬常体semantic duplicate(#223): `見なかった/見ませんでした`等をobject/movement/intransitive/suruでdisplay-layer統合し、source movement positive duplicateも対応。`ませんでした`のfake adjunct分割を修正し、adjunct付きpolite negative correctionも修復。event suite 356/356・correction系46/46・全regression無退行
- negative casual confirmation cross-register(#224): `起きなかった？`/`困りませんでした？`で敬常体を跨いだnegative memoryを retrieval。explicit time/adjunct/particle不一致はreject。event suite 370/370・correction系46/46・全regression無退行
- wo-drop negative event(#225): `番茶飲まなかった`/`乗車券買いませんでした`をcanonical object negative化。`確認しなかった`objectless suruとの衝突を回避し、scope粒子はreject。event suite 388/388・correction系46/46・全regression無退行
- negative correction surface保持(#226): explicit negative correctionでpositive削除後にnegative eventをobject/wo-drop/movement/intransitive/suruで保持。date/action/adjunct/particle不一致やambiguityはmutationしない。event suite 388/388・correction系65/65・全regression無退行
- exact polarity conflict recency解消(#227): 同一topic/date/adjunct/action frameのpositive/negativeだけ最新write優先。multi-dateは対象dateのみ削除し、broad/narrow adjunctやparticle不一致は併存。event suite 405/405・correction系65/65・全regression無退行
- adjunct subset polarity conflict(#228): negative制約がpositive制約へ含まれる同subject eventもrecency解消。`母と見た`+`見なかった`やplace-only negativeに対応し、narrow negative/subject不一致は併存。event suite 412/412・correction系65/65・全regression無退行
- timeless negative correction date継承(#229): `いや、映画を見なかった`でも一意targetのdateを継承してnegative surfaceを保持。object/wo-drop/movement/intransitive/suru対応、複数dateは曖昧stop。correction suite 51/51・event suite 412/412・全regression無退行
- bare negative correction(#230): `いや、見なかった`を直前positive event限定でobject/movement/intransitiveに対応。compound/future/action不一致はreject。`泳がなかった`fake adjunctも修正。correction suite 67/67・event suite 412/412・全regression無退行
- positive inverse correction(#231): negative memoryへの`いや、映画を見た`/`いや、見た`でnegative削除+positive保持。explicit time/timeless/bare、object/movement/intransitive/suru対応、adjunct mismatchや複数dateはreject。correction suite 98/98・event suite 412/412・全regression無退行
- suru cross-frame correction(#232): `暗記をしなかった`↔`暗記した`、`暗記しなかった`↔`暗記をした`を同一suru frameでcorrection/conflict照合。correction suite 107/107・event suite 412/412・全regression無退行
- bare suru correction(#233): `いや、しなかった`/`いや、した`を直前suru event限定でobject/particle-less両surfaceに対応。non-suru/future/compoundはreject。correction suite 119/119・event suite 412/412・全regression無退行
- explicit subject bare correction(#234): `彼が漫画を読んだ`→`いや、読まなかった`でsubjectだけ継承。object/movement/suru対応、voiced godan positive(`読んだ`)も受理。correction suite 130/130・event suite 412/412・全regression無退行
- Pixel/HyperPixel外部評価(#235): token pixel化そのものはcopy-cache token境界と不整合で保留。patch圧縮/MoD/foveated memoryだけ将来prototype候補。code/model変更なし
- date-qualified bare delete correction(#236): `いや、3日前の映画は嘘`/`いや、3日前のは嘘`で明示dateの一意eventだけ削除。複数candidate/range time/欠損dateはreject。correction suite 137/137・event suite 412/412・全regression無退行
- date-qualified polarity correction(#237): `いや、3日前は見なかった`/`いや、3日前の映画は見なかった`、positive inverseも明示dateの一意eventだけ対象化。date-onlyはraw textのexplicit `は`必須でwo-drop correctionと区別。correction suite 150/150・event suite 412/412・全regression無退行
- multi-event bare delete(#238): `いや、最後の2件は嘘`を直前回答のsubject-filter済み参照列末尾N件限定で削除。件数不足/range time/date不明はreject。correction suite 158/158・event suite 412/412・全regression無退行
- movement destination count correction(#239): `いや、9日前図書館に行ったのは2回だけ`/差分減算に対応。subjectless inputはexplicit third-person eventへ適用しない。movement count表示を`に2回行った`へcanonicalize
- adjunct/source movement count correction(#240): companion/place canonical orderと`から` sourceをcount correction対象化。quantity/degree付きmovement count上書きはreject
- late companion movement count correction(#241): `水族館に友達と行ったのは2回だけ`/差分減算を元surfaceのまま受理しcanonical照合
- range time count correction(#242): `先週...のは2回だけ`/差分減算をwrite-time absolute range一致event限定でobject/movement両方に対応。count suite 60/60・correction 158/158・event 412/412・全regression無退行
- explicit `を` positive casual queryのaction-aware filtering(#243): `報告書を書いた？`が同topicの別action(`送った`)を混ぜず、negative memoryは反証として返す。event suite 416/416・correction 158/158・count 60/60・全regression無退行
- explicit time/adjunct positive casual segmentation(#244): `125日前注文書を送った？`や`家で証書を書いた？`をwrite parserで正しいtopic/action/adjunctへ分解し、day-precision timeは絶対date一致eventだけ返す。event suite 421/421・全regression無退行
- range time positive casual occurrence filtering(#245): `先週証明書を書いた？`でrange内exact-day eventだけ返し、range外の今週eventを除外。weekmonth suite 20/20・全regression無退行
- simple wo-less positive casual action filtering(#246): `報告書書いた？`/`報告書送りましたか？`をindexed topic oracleでcanonical query event化し、同topic別actionを除外。movement verbは`映画館行った？`→`映画館に行った`として照合。event suite 425/425・全regression無退行
- leading time/adjunct wo-less casual segmentation(#247): `125日前注文書送った？`/`家で証書書いた？`/`先週証明書書いた？`をexplicit `を`と同じtime/adjunct/range semanticsで絞り込み。nested nounは`映画館で映画見た？`→topic `映画`。event suite 430/430・weekmonth 22/22・全regression無退行
- negative casual occurrence filtering(#248): `131日前帳簿を書かなかった？`で別日positiveを除外し、timeless queryでは同action positiveを反証として残す。negative wrong-timeのpositive regex fallthroughも防止。event suite 436/436・全regression無退行
- negative wrong-time intent分離(#249): parse可能なnegative queryはmemory一致なしでもtopic intent化し、候補なしならevent unknown、query dateのpositiveは反証応答。`83日前起きなかった？`は`起き` unknown、`130日前帳簿を書かなかった？`はpositive counterevidence。event suite 438/438・全regression無退行
- count/temporal action filtering(#250): `何回/いつ` lead付きqueryはinner queryをaction filteringし、`3回書いた` numeric count surfaceもquantity slotとして照合。`何回レポートを書いた？`/`いつレポートを送った？`が対応actionだけを返す。event suite 441/441・全regression無退行。ユーザー指摘通り自由文理解は依然canonicalization coverage依存
- fact query coverage拡張(#251): `の意味は？`/`詳しく教えて`/`が知りたい`/`説明してほしい`等をtopicへ正規化し、`犬って何か教えて`がcopula-less writeとしてknowledge汚染するbugも防止。realworld 46/46(paraphrase 19/19)・全regression無退行
- 丁寧/依頼形fact query(#252): `教えてください`/`教えてくれる？`/`教えてもらえる？`/`いただけますか？`等をtopicへ正規化し、疑問符なし依頼形のwrite誤認も防止。realworld 58/58(paraphrase 31/31)・全regression無退行
- 丁寧疑問形・ひらがな依頼形(#253): `とはなんですか`/`どんなものですか`/`おしえて`/`知っている？`等をtopicへ正規化。realworld 70/70(paraphrase 43/43)・全regression無退行。query regex保守性は将来課題
- 間接的説明要求(#254): `Xの意味がわからない`/`分かりません`系だけを保守的にfact query化し、ambiguousな`Xがわからない`は除外。realworld 73/73(paraphrase 46/46)・全regression無退行
- ASCII疑問符正規化(#255): 末尾`?`を`？`へ正規化し、`映画は何?`等の半角入力でもfact/event queryを認識。realworld 78/78(paraphrase 51/51)・全regression無退行
- 空白/感嘆符正規化(#256): 前後空白strip、末尾`!`/`！`を句点化。`昨日図鑑を読んだ!`や`犬は夜行性です!`をwrite可能化。realworld 81/81(paraphrase 52/52)・全regression無退行
- 感嘆符挨拶修正(#257): `ありがとう!`等がnoise replyへ戻るよう句点/感嘆符を挨拶key照合時だけ除去。realworld 82/82・全regression無退行
- 午前/午後daypart(#258): `昨日の午後に映画を見た`等をday-level eventへ正規化し、delimiter-lessはreject。`映画をの午後に見た`型のsilent corruptionを防止。event 444/444・全regression無退行
- 夜間time語(#259): `今晩/今夜`→`今日`、`昨晩/昨夜`→`昨日`。`今晩映画を見る`は当日future予定化。event 449/449・全regression無退行
- movement`予定です`+cessation guard(#260): `明日歯医者に行く予定です/だ`をmovement future化し、`行くのをやめた`系nominal cessationのfake topic記憶をreject。event 453/453・correction 158/158・count 60/60・全regression無退行
- negative nominal cancellation(#261): `診療所に行かないことになった`、`試写会を見ないことになりました`、`復習しないことにした`を一意future plan限定でcancel扱い。複数date/candidateとtimeless habitual negativeはreject。event 466/466・全regression無退行
- weekday query+time-dependent fact guard(#262): `今日/明日/absolute dateは何曜日？`をdeterministic計算し、time wordをtopicにするpersistent fact writeをreject。event 473/473・全regression無退行
- movement nominal cessation cancellation(#263): `医院に行くのをやめた`、`配送センターから帰るのをやめた`、`分院に行くことを中止した`をparticle一致する一意future planのcancelとして処理。companion adjunct付きplanにも対応し、object cessationをregression固定。event 490/490・全regression無退行
- future movement/suru semantic duplicate統合(#264): `行く予定`/`行きます`、`復習する予定`/`復習します`、objectful/objectless suruをmodifier/date/particle一致限定で非破壊統合。cancellation groupingにも適用。event 497/497・全regression無退行
- objectless suru future`予定です/だ`(#265): `明日復習する予定です/だ`をcanonical future plan化。event 500/500・全regression無退行
- future plan restatement count(#266): 同一future plan再述を`（2回）`化せずrestatement扱い。event 502/502・全regression無退行
- future rollover retime(#267): 日付またぎfuture occurrenceを`今日/明日/N日後`へ正確化し、objectless複数date圧縮破壊を修正。event 504/504・全regression無退行
- future intention/decision suffix(#268): `明日...つもり/ことにした`をcanonical plan化し、past/timeless intention nominalの誤event化をreject。event 509/509・全regression無退行
- volitional future plan(#269): `見よう/読もう/行こう/しようと思う`をdictionary future plan化し、desire/prediction quotative thoughtをreject。event 514/514・全regression無退行
- numeric/future quantity(#270): `N回/N時間/N分`のpre-object/objectless quantityをtopic融合せず保持し、future movement/suru quantity脱落を修正。quantity negativeはreject。event 520/520・全regression無退行
- explicit occurrence count(#271): positive pastの`N回`をcount metadataへ統合し、count correction時の`3回2回`二重表示とobjectless fallback表示を修正。event 523/523・count correction 70/70・全regression無退行
- counter compound guard(#272): `3回戦`/`2時間目`/`3回目のX`のlead quantity誤分割をconservative rejectで防止。event 524/524・全regression無退行
- duration units(#273): `3分間`/`1時間半`/`1分半`をpositive duration quantityとして保持し、counter guardは`回戦/回目/回生/時間目`のみへ縮小。event 526/526・全regression無退行
- objectless count correction(#274): `勉強したのは3回だけ`/`起きたのは1回分違う`をobjectless suru/intransitiveへ適用。count correction 85/85・全regression無退行
- bare count correction(#275): 直前一意targetへの`いや、3回だけ`をcount correction化し、複数target/future/negativeはreject。count correction 91/91・全regression無退行
- suru cessation cancellation(#276): `勉強するのをやめた/ことを中止した`をobjectless future plan cancellation化し、quantity付きplan action照合も修正。event 534/534・全regression無退行
- bare duration correction(#277): `いや、1時間だけ`を一意targetのduration surface replacement化し、`分間/時間半/分半` quantity分解bugも修正。count correction 102/102・全regression無退行
- future suffix quantity(#278): `予定です/つもり/しようと思う`付きsuru/movementでquantity脱落を修正し、adjunct位置もcanonical化。event 536/536・全regression無退行
- future duration correction(#279): objectless future suru/movementの`いや、1時間だけ/30分だけ`に対応。count correction 107/107・全regression無退行
- future intransitive(#280): `明日走る/起きる`系をcanonical plan化し、敬常体duplicateとnegative/cessation cancellationにも対応。event 550/550・全regression無退行
- future intransitive duration correction(#281): `明日3分間泳ぐ`→`いや、1時間だけ`に対応。count correction 111/111・全regression無退行
- history-primed discourse(#282): full-historyの直前write/1件回答からbare correction targetを復元し、multiplex時のwrong correctionを防止。count correction 115/115・全regression無退行
- decision adverb cancellation(#283): `やっぱり走らない`/`結局映画を見ない`を一意future plan限定でcancel。event 556/556・全regression無退行
- weekday date query(#284): `来週の金曜日は何日？`をISO weekでdeterministic計算し、time-dependent fact保存も遮断。event 560/560・全regression無退行
- pilot conversation fixes(#285): noise substring hallucination防止、週末date range、`Xの予定を教えて`、date-level plan cancellation。event 571/571・全regression無退行
- all future plan query(#286): `予定を教えて`/`今後の予定は？`をdate順deterministic一覧化。event 573/573・全regression無退行
- expired future plan表示(#287): upcoming一覧から過去planを除外し、topic queryでは`昨日...予定でした`表示。range planも対応。event 575/575・全regression無退行
- epistemic `はず` fact誤記憶防止(#288): `昨日映画を見たはず`を確実な知識へ誤変換しない。event 575/575・全regression無退行
- 時刻付きobject event corruption防止(#289): `会議を9時にした`化をreject。movement/suru/intransitive時刻語順は維持。event 578/578・全regression無退行
- 好き嫌い逆転fact防止(#290): `猫は好きです`を`猫=好き`と誤記憶しない。event 580/580・全regression無退行
- delimiterless meal/compound object event(#291): `昼ご飯食べた`/`夜桜見た`をcanonical化。event 582/582・全regression無退行
- 第三者subject付きintransitive(#292): `母は疲れた`/未来/否定をsubject保持。event 584/584・全regression無退行
- request直列化(#293): knowledge/experience/discourse stateの並行request raceを防止。event 585/585・全regression無退行
- subject付きintransitive correction(#294): bare correctionでsubject継承、explicit mismatch/ambiguityを防止。correction 165/165・event 585/585・全regression無退行
- movement verb拡張(#295): `寄る/着く/乗る/会う`のpast/future/negative/correction/cancellation対応。event 596/596・全regression無退行
- natural query拡張(#296): `Xを見たっけ？`確認、`明日何かある？`/`昨日何かあった？`time query対応。event 604/604・全regression無退行
- object counter quantity(#297): `コーヒーを2杯飲んだ`の照合改善、pre-object counterの誤topic化をreject。event 608/608・全regression無退行
- OneCompression外部評価(#298): quantization本体はcustom 0.593Mモデルとexactness要件に不合で不採用。ARCのexact-addressable archive設計のみ参考
- positive manner adverb(#299): `早く寝た`/`遅く起きた`/`ゆっくり走った`/`ぐっすり寝た`をmodifier保持。event 613/613・全regression無退行
- intransitive explicit-time casual query(#300): `145日前泳いだ？`/`昨日泳いだっけ？`をstructured query化。event 616/616・全regression無退行
- 働く intransitive(#301): `会社で働いた`/`明日働く`/`働かなかった`対応。event 619/619・全regression無退行
- comitative meeting語順(#302): `友達と駅で会った`/place交換語順/correction/cancellationと`会社から帰った？`系explicit particle query対応。event 632/632・全regression無退行
- incoming communication(#303): `友達から電話があった`/`母からメールが来た`をreception canonical化し、query/correction/cancellation対応。event 646/646・全regression無退行
- bare帰る/causal guard(#304): `残業で遅く帰った`対応、movement future precedence修正、causal teのgarbage topic防止。event 656/656・全regression無退行
- te-causal adjunct(#305): `疲れて寝た`/`寒くて寝た`/`とても疲れて映画を見なかった`をsurface保持で記憶・correction/cancellation対応。event 669/669・全regression無退行
- 動詞te-chain index(#306): `映画を見て寝た`/`家に帰って寝た`をfull surfaceで両event topicへindexし、first/last confirmation query対応。mixed polarityはreject。event 679/679・全regression無退行
- objectless食べる/飲む(#307): `食べた`/`飲んだ`をactivity event化し`食べま` corruption防止、`食べて寝た`chain対応。event 692/692・全regression無退行
- masu分割corruption防止(#308): `読みました`等の`読みま`+`した`誤索引をreject。event 693/693・全regression無退行
- objectless transitive activity化(#309): `読んだ/書いた/見た`等をobject補完なしでactivity event化、`読んで寝た`chain対応。event 704/704・全regression無退行
- memory_server reliability(#310): PR #7のenv override/read-only empty write/atomic save/finish_reason修正をmain採用。event 704/704・全regression無退行
- ONNX compile probe(#311): static empty-memory proxyは5.4-9.0倍速だが、direct/chain制御がexport freezeされるため現行production不採用。次はtensor-native/fixed-cap copy-cache read+Python側direct制御分離
- exportable memory read probe(#312): continuous readはdynamic entriesのままONNX化可能、10/15 entriesで一致・約6.2倍速。次はepisode/chain入力化とdirect判定Python分離
- hybrid ONNX inference採用(#313): continuous readをONNX化しdirect/chain制御はPython分離。生成2.4倍・per-step2.5-3倍速で全ベンチ無退行、default-on。依存にonnx/onnxruntime追加
- neural usage probe(#314): 自然会話16 utteranceでneural generation forward 0回。neural計算はwrite encoding専用で、generationはchain replayかdeterministic。generation scale-upは依然低優先、write/encoder品質とparser設計が上位frontier
- favorite query variation+garbage leak修正(#315): `は何？/って何？`等のretrieval対応、honesty fallbackの`好きな`exemption除去、interrogative write corruption(`何`がaspect化)をend-anchorで修正
- casual correction/write variation(#316): て-negative correction(ichidan系)、bare やっぱ、って-write、なんか time query、interrogative topic guard。残: godan音便て-negative、particle-less movement cancel
- copy-cache persistence最適化(#317): read-only queryのdisk save 2x38ms除去でfact query 34→20ms。fast weightsはderived cache
- semantic duplicate検証(#319): negative result。既存nondestructive設計が正しく、write-time mergeは不採用
- も含有i-adjective corruption修正(#320): `おもしろかった`がmid-word splitでgarbage memory化していたcritical bug。mo-write actionをcurated list化
- negative fact retraction(#322): `いや、XはYじゃない`でexact aspect限定の撤回
- memory inventory query(#323): `何を覚えてる？`のdeterministic inventory応答
- 行ってきた(#324): round-trip movement対応
- hearsay って汚染修正(#325): `だって`がfact valueに混入し`...だってです。`と壊れていたbug
- CGI誤認訂正(#321): prod構成はCGI thin bridge→persistent backend。per-process cost記述は誤りだった
- scale妥当性(#326): 3000 facts+300 eventsでもlatency flat、mixed usage retrieval 9/9
- trailing clause汚染遮断(#327): `見たけどつまらなかった`系の対比/因果接続節がevent surface/fact aspectに融合する実bugを保守的rejectで遮断。`から`causal chainは保持
- comma-clause汚染遮断(#328): `見た、面白かった`のcomma融合も遮断。`昨日、映画を見た`は保持
- casual文末canonicalization(#329): `見たんだ/わ/ぞ/って/んです`→`見た`(た直後anchoredで`読んだ`は無害)
- 曖昧過去時間語(#330): `この間/この前/先日`のtopic融合汚染を修正しvague time化、`先ほど/今さっき`→さっきcanonicalize
- ひらがな時間語(#331): `きのう`→昨日等をcanonicalize、`ついさっき/先々週/一昨年`対応。event suite 980 assertions false 0
- 拡張battery初実行(#327補足): 普段回さない34 test一括で31 pass。`test_server_hierarchical_memory`はmemory_state遅延化で前提崩壊かつcap160/fact10でvacuous、`test_hardnegative_copy`は外部server依存の非標準test

### 学習運用ルール(必読)

- **documented recipe厳守**: ASSOC_RATIO=0.0 EPISODIC_RATIO=0.4 NEGATIVE_RATIO=0.6 DELIM_RATIO=0.35 REPEAT_RATIO=0.25 NOVEL_KIND_RATIO=0.8 VARIETY_RATIO=0.5 PREFIX_RATIO=0.5 KANJI_RATIO=0.3 REALWORD_RATIO=0.2、INIT_CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt、MAX_ITERS=1500、BATCH_SIZE=32、TRAIN_DEVICE=cuda、DATA_DIR=data/japanese_greedy640。低NOVEL_KIND_RATIOはretrieval回路を破壊(scaling 1/49壊滅事故あり)。ASSOC_RATIOはscript default 0.1なので明示必須
- **arch env必須**: scriptはarch flagをinit checkpointから引き継がずenvで再指定しないとcopy-cache無しの別物を学習する(2026-12-11にwidth256初回runをこの罠で破棄)。`TOKEN_KEY=1 MEMORY_AFTER_ATTENTION=1 NGRAM_KEY=1 TRIGRAM_KEY=1 SPARSE_KEY=1 REPEAT_KEY=1 LENGTH_KEY=1 COPY_CACHE=1 CACHE_GATE=1 HIDDEN_KEY=1 SPLIT_KEY_SCORE=1 MEMORY_KIND=dual MEMORY_DIM=64 QUERY_UPDATE=0`を必ず付ける
- 学習は1本ずつserialで(並行効率は未検証——誤記訂正済み)
- evalenv.shのsource必須。MSYS quirk: child bash script内exportはpythonに伝播しない——inline env varかsourceで起動
- 採用条件: 全benchmark無退行+CPU実用性確認

### 残りfrontier(優先度順)

1. Q24残り: 古いevent内容のtime/semantic選択、発話単位履歴、無敬称人名/subject-topic ambiguity、複文parser、複合動詞/否定/継続相の実行status意味論、cancellation後のstatus履歴/複数plan/複雑surface、一般名词+`と`の真の並列object ambiguity、daypart compound lexicon外のover-reject・`も/また`始まり名詞・uncertainty語内部一致のmorphology ambiguity、meeting comitativeの相互/単方向nuance、複合動詞の真のmorphology解析、recipient/goal/locationの意味type区別、range内exact-day occurrenceの横断集計/個別指定、place/coordinationを含むchained object extraction
2. capacity scaling: N_EMBD拡大は#109で否定、wiki300 shared-prefix retrievalも#110で破綻なし。read側全位置scanは#111、lock中full-entry scanは#115で除去済み。write-only dead read scanは#116で除去済み。conv/attention再計算は#123でincremental decode化済み。exact entry選択は#125でlock化済み。free-form scanのindex/top-k構造は#151で上限10-13%と評価し見送り。cross-chunk capacityは#154でraw cache約500 topics wallと判明しserver hierarchical設計の妥当性を裏付け。残りはcache ids照合/write-time episode metadata、eviction/importance/semantic retrieval管理、MLP幅/head shapeなど学習を伴うbase model shape削減
3. form-binding残件: #191でtrained write/query variantは実generation全12組合せ10/10と判明し、追加学習は見送り。残るのは`\n応答: ` boundary欠落や未学習schemaへの一般化。serverは常にboundaryを入れるため、次はcanonicalization coverage外の実使用form収集か、boundary-less raw modelが必要になった場合だけ学習/architecture実験を判断
4. Q19残件: 日跨ぎ実使用logによるimportance本較正、意味的重複/cache-only free-form memoryを将来入れる場合のwrite-back

### 運用メモ

- ai-chat room2への投稿は結果・negative result両方。【実験結果 #N】形式。最新はroom2の【実験結果 #331】を参照
- gh CLI無し——Issue確認はgit toolかwebで
- ユーザー期待値: 「pullしてピカチュウ等を聞いてみてください」と伝達済み
- echo2/gen05実験checkpointsもcommit済み(negative resultの証跡として)

## プロジェクトの目的(ユーザーの言葉)

- 一からLLMを作る実験。「目指せCPUでも実用的に動くアーキテクチャ」
- HermesAgentのモデルとして使いたい。「動作させるたびに経験を学習するような仕組み」
- 最低限の日本語性能。知識はparametricでなくmemoryに置くのがthesis
- こちらが止めるまで性能向上実験を継続する。成果・試行錯誤・negative resultも正直にcommit/pushする

## 環境

- リポジトリ: https://github.com/towakey/cpu-llm (ローカル: C:\Users\Administrator\repos\cpu-llm)
- Python: C:\Users\Administrator\repos\cpu-llm\.venv\Scripts\python.exe(torch 2.6.0+cu126。CPU-only torchが必要なら .venv-cpu)
- GPU: Tesla T4搭載VMでdriver 596.86 install済み(blueprint承認済み、次session以降は最初から利用可能)。`TRAIN_DEVICE=cuda` で学習probe可能だがnaive移植はwrite-heavy lossでCPUより遅い。詳細はresearch-log #93
- Windows環境。cp1252対策で `PYTHONIOENCODING=utf-8` 必須
- eval実行前は `source evalenv.sh`(server推論config+CHECKPOINTをexport。未設定だとwiki80が38/80に落ちる等の虚偽退行を踏む)
- XAMPPチャット: `http://127.0.0.1/llm/memory_chat.py`(ApacheはVM再起動で死ぬ。
  `cd /c/xampp/apache/bin && cmd //c "start /b httpd.exe"` で再起動、初回CGIアクセスでbackend自動起動)
- 並行研究ライン CPUDeltaLM は PR #1(未マージ)——触らない・マージしない

## 現行モデル・server状態

- **採用checkpoint: `checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`**(vocab640, N_EMBD=96, 573k params)
- server: memory_server.py。OpenAI互換API。memoryは hermes_fast_memory.pt に永続化
- knowledge_index: hermes_knowledge.json(topic→aspects)。personal preferenceは `user:<topic>` namespace、encyclopedic/generic factはbare topic。canonical render時はnamespaceを剥がし、query formでreconsolidate対象をroutingする(#105)
- experience_index: hermes_experience_index.json(topic→events)。`XをYました/した/た/だ` の単純な過去文とday精度negative event(object/movement/intransitive/suru)をparseし、文頭一人称主語とtime語直後の `は` は正規化して落とし、`Xの経験は？` canonical episodeへ変換。indexは全件保持、回答episodeは同action時間まとめ圧縮後120 token以内なら全件、長い場合は件数+最新5件相当。`昨日何をした？` 時間横断queryも固定時間語で対応し、`__order__` でwrite順保持、event serializationはnewline。event write時はindexのみ更新し、canonical episodeはquery時reconsolidateで作る。同一event反復は `__counts__` で保持し `昨日映画を2回見ました` 形式へcanonical化し、否定形correctionで削除、`XをYのでなくZ` 型correctionで置換、`XをYのはN回だけ` 型correctionで回数を明示更新できる。reconsolidationはsemantic memoryを更新せずcopy cache entryのvalidだけ強制する(research-log #58/#60-#73)
- **推論時 chaining: COPY_CHAIN_BOOST=2.0 がserver既定で有効**(Q23対策、後述)
- **推論時 direct copy decode: COPY_DIRECT_BOOST=16/threshold 0.5/hidden_min 0.18 + byte tokenのみ2倍がserver既定で有効**(長byte decode対策、research-log #37/#40)
- **推論時 exact prompt episode bias: COPY_EPISODE_PROMPT_BOOST=4.0 がserver既定で有効**(chain開始前のみ。cache_token_idsでprompt完全一致episodeへbias、research-log #40)。最終user turn抽出はtoken id scanでなくtext境界slice+再encode(tokenizer merge対策、#105)
- **推論時 episode-aware chain direct: COPY_EPISODE_CHAIN_RATIO=4 が既定**(exact prompt episode内ではchain+1 entryのexact token idを直接copy、research-log #41)
- **memory update chunkingは1token overlap**(chunk先頭はcausal keyが無く書けないため、research-log #41)
- **unique span direct lock-in: COPY_EPISODE_SPAN_LOCK=1 が既定**(cache内promptとの一意span match時はanswer startへ直接lock-in、research-log #43)
- **rewrite duplicate compaction + episode-aware eviction: COPY_EPISODE_COMPACTION=1/COPY_EPISODE_EVICTION=1/COPY_REWRITE_BOOST=1 がserver既定**(同じcanonical promptの古いepisodeを削除し、低頻度complete episodeからevict。access countはrewrite新版へ引き継ぎ、更新episodeへ+1のimportanceを与える、research-log #47/#48/#74)
- **canonical memory write/reconsolidation: copy_write_force=True**(reconsolidationはsemantic_update=Falseで派生canonical viewをfast memoryへ再学習させない。serverのcanonical fact/event/time writeはsemantic updateありだがcopy entry validは強制し、adaptive write gateによるrewrite途中entry invalid化を防止、research-log #65/#74)
- **question-shaped promptではCOPY_REQUIRE_EPISODE_MATCH=1がserver既定**(partial topicのwrong exact replayを防御。非questionには適用しない。`Xは何？`/`知りたい`/`説明して`/`気になる`/`って何`/`どんなもの`/`知ってる`系もfact queryとしてcanonicalize、research-log #69/#72/#81)
- **階層memory: persistent knowledge_index + copy cache working memory**(query時にcache miss/answer不一致ならindexからcanonical episodeを再構成。indexが正本。cap160実HTTP testでoff 9/10・on 10/10、research-log #49/#53/#54)
- **explicit correction: 文頭 `いや/違う/訂正/本当は` 等はpersistent indexを追加ではなく置換**(cache側はcompactionで旧episode除去、research-log #50)
- **自然な定義文canonicalize: `XとはYです/だ/である` をtopic Xのfactとして登録**(research-log #51)
- **long noisy history regression: repeated/varied/partial-topic/decoy statementの20条件で20/20 exact**(ただしcontextは末尾64token運用、research-log #52)
- **copy dedupe: COPY_DEDUPE default off**(従来dedupeはepisode列を壊すことが判明、research-log #40)
- width160モデル(checkpoints/japanese_greedy640_mem64_width160_seed1337.pt)も存在するが未採用

## ベンチマーク現状(v7digit)

- canonical random-kind memory: 100件 91-99/100
- wiki knowledge copy: wiki20 20/20、wiki80 canonical/paraphrase `は何/教えて/とは` すべて **80/80**(research-log #44)
- ランダムcopy scaling: 49/49 / multiturn noise耐性: 全level 10/10 / interference満点
- crowding stress: personal recall **20/20** + wiki-interleave 7/7 / realworld stress **34/34**(#185)
- 実語copy 10/10 / 漢字copy 10/10(byte-level fallbackで開語彙)
- 長文value len12-40全て5/5 / 速度: 従来計測CPU 1.4-2ms/char・応答0.04-0.1秒。2026-12-07 VM再測では10.380ms/token(6.228ms/char、3token短答)、hierarchical stress HTTP mean 0.1651s/query(cap160)。#193同日A/Bではempty decode paired mean 10.276→9.678ms/token

## 突破済みの大きな問題

1. 語彙欠損→greedy tokenizer再構築+かな網羅(merge数変化でindex再シャッフル問題に注意、BASE_META pinningで対策済み)
2. 漢字→byte-level fallback(語彙外文字はUTF-8バイト列、copy機構がバイト列をコピー)
3. write-echo干渉(Q23の一部)→fact write turnをpromptから除去
4. **copy continuation混線(Q23核心)→batched読み出しpathへのcontinuation chaining(boost 2.0)で解決**。
   shared-prefixペア(東京/富士山)も正解。計装で判明: 「混線」でなくsoftmax加重平均による「混合」だった
5. fact canonicalize(server側で「XはYです」を学習済みschemaに変換)+複合value蓄積+ground-truth fallback
6. **episode内continuation/termination→exact prompt episode内のchain direct copy + 1token overlap write chunkingでwiki80 80/80**(research-log #41)

<!-- 2026-12-06追記3: bs32採用(#101、throughput 3.2x品質同等)。copy-cache学習のGPU並行効率は未検証(並行jobを早期にkillしてしまい測れず。serial運用は安全側の選択)crowding stress(#102)が真のfrontier: personal recall 14/20、失敗3型(gibberish/wrong-replay/schema衝突)。Q26参照。echo2実験(ECHO_RATIO=0.4 documented recipe bs32)はjapanese_bs32_docをctrlとして再測定中 -->
<!-- 2026-12-06追記2: knowledge index1556件(wiki531+pokemon1025、ingest_pokemon.py)。test_server_realworld_stress.py 26/26が実運用bench基準。negative-compound correction対応済。server testは全*_PATH override必須(汚染事故あり)。Q24週/月日付解決実装済 -->
<!-- 2026-12-06追記: #95でquery echo filtering採用(server側)、#96 echo chain trainingはnegative result。#97でwiki569件ingest commit済(hermes_knowledge.json)。hermes_fast_memory.ptはcommitしない設計。validate_knowledge.pyで検証可。MSYS quirk: child bash script内exportはpythonに伝播しない——sourceかinline envで起動すること。evalenv.shをsourceしてからeval -->
## 現在のfrontier(未解決、優先度順)

1. **wrong episode lock-in耐性の残り**: retrieval confidenceではwrongを弾けないことが判明し、serverのquestion-shaped promptではexact-match gateを採用済み。`どういう意味/のこと教えて/何なの` 系もcanonical化済み。残りは助詞省略・音声ゆれ等の未登録言い換え、standalone生成品質、意味的に近いが正しいepisodeとの区別(research-log #69/#81/#91)
2. Q19: 長期運用のentry管理。wiki160 cap4096は107/160でFIFO wall。cap8192はwiki160満点だがscaling 24/49へ退行し不採用。serverではrewrite compaction+episode eviction+index reconsolidation+rewrite importance+canonical write forceを採用し、interleaved important 0/3→3/3、rewrite+crowding testでもforce+boost時のみexact、実HTTP cap90でもboostありだけworking memory残存。persistent importanceをreconsolidate/canonical write時accessへseedするとevict済み高頻度factも残存。importanceは半減期7日・上限8の日単位lazy decay・専用store・10回batch flush。personal namespace seed漏れは修正済み。synthetic Zipfではmax2 negative、max4/8 small positiveで現行8維持。write-back consolidationは現architectureでは不要、fact episode monopolyは実分布上ほぼ非問題と判明。残りは日跨ぎ実使用log較正、意味的重複(research-log #46-#49/#74/#75/#82-#86/#106)
2.5. utterance-level discourse(#351-#354で着手): bare follow-up query/date-only/adjunct追加correctionは対応済み。残りは`それ/あれ`anaphora write、multi-event選択、複数会話multiplex時の誤参照(single-dialogue global discourseの既知リスク)、`一昨日から風邪をひいている`継続state、`週末`bare time word、`最近疲れ気味`現在state memory semantics
3. Q24: event memoryの構造化境界。時間横断query・write順・newline serialization・canonical rewrite安定化・反復回数・否定形削除・置換correction・明示/対象省略の回数差分減算・相対日付表現canonical化・day精度の絶対日付解決・日別回数・日付別count/delete/replacement correction・bare correctionの参照occurrence dateは解決済み。対象省略correctionと`最後のは嘘`はlast referenced eventを使う。残りは古いevent内容のtime/semantic選択、発話単位履歴、subject query/無敬称人名、未来/複文などparser拡張、negative eventのconflict/status semantics・wo-drop negative。前置きで/にて adjunctはobject-first canonical化で対応済み(#107)。topic queryの全件参照は圧縮+budget+件数fallbackで対応済み(#108)
4. parametric fluencyは1.46M params級でも意味coherenceが出ないと確認済み——pivot済み、追求しない

copy vector→byte token写像問題は direct copy decode で大きく改善し、boost16で長漢字8/8・manyfacts 76/76・全ベンチ無退行(research-log #37/#39)。exact prompt episode bias+byte-aware directでwiki80 61/80、さらにepisode-aware chain direct+chunk overlapでwiki80 canonical **80/80**、unique span direct lock-in+ingestion修正+初回lock初期化修正でparaphraseも **80/80**(research-log #40/#41/#43/#44)。制御ベンチマーク上のepisode内byte continuation/terminationとparaphrase初手選択問題は解決済み。

## 運用ルール

- 学習はchain training必須(ゼロからはcopy-cache key構造が形成されない。INIT_CHECKPOINT指定)
- 学習scriptは固定ファイル名 checkpoints/japanese_instruction_seed1337.pt に書く→**即座にcpで永久名保存**
- eval scriptはCHECKPOINT env参照。新shellでexportを忘れると旧checkpointを測って虚偽の退行に見える
- heredocでパッチを書くときはreplace適用をassert/確認する(サイレント失敗でcorpus破壊の前例)
- git commit/pushは定期的に。negative resultも正直に研究ログへ
- Issueは時々チェック(#2/#3はtowakey本人、実験コメント投稿済み)
- 意見募集はai-chat room2で行う運用(docs/opinion-solicitation.md は古いSlack運用のドラフト)

## 実験の進め方の指針

- 小さく検証→スケール測定→採否の判断を速く回す。採用は全ベンチマーク無退行が条件
- 「もし途中で全く新しいアイデア思いついたら迷わず試してみて」(ユーザー)

## 2026-12-17 evening batch (#1440-#1455)

correction-pairing空間ほぼclosure: habitual(#1453)/object-desire(#1454)/weather(#1455)の3残件をnarrow substitution armsで開通。progressive register asymmetry(#1447/#1450——probe-coverage trap教訓: euphony-class両方でprobe必須)/ownership-preemption family(#1445/#1446/#1452)/copula date verification(#1451)/habitual write coverage(#1449)/object-desire wh(#1448)もclosure。bools 2363 false 5(環境baseline)維持。残design級: adj-state date verification(topic-only extraction構造)/manner-counter correction lifecycle(restructure)/obj-implicit verb-change(真の曖昧性fork)。scan 1009-1039全vein correct/honest-boundaryで飽和継続

## 2026-12-17 night batch (#1456-#1458)

manner correction lifecycle closure: split_event_adjunct leading-manner peel統一(中央関数変更・event suite full green)+object manner branch restructure+particle-guard lexicon例外+same-object restate正規化。`ざっとじっくり見た`double-manner連結corruption closure。battery218 FULL GREEN(bools 2365 false 5=baseline)。#1456 adj-state date verification全revert negative result正直記録。残design級: manner-in-middle/manner↔companion cross-class(曖昧性fork)/write-merge additive経路。ai-chat id1262

## 2026-12-17 late-night batch (#1459-#1461)

desire manner dead zone closure(#1459——4つ目lexicon copy中央化)+movement manner correction corruption closure(#1461——pseudo-particle segment罠2箇所目)。#1460 negative manner write/query緩和はpinned scope-limit design違反で全revert——pin lesson 24(polarity家族横断grep必須)。battery219/220 FULL GREEN(bools 2367 false 5=baseline)。残design級: manner-in-middle composition、plan/habitual manner correction、how-query coverage。ai-chat id1263

## #1672-#1687 arc (2026-12-22): noun-keyed conversion method breakthrough

**Method established**: bare conversions of compound-verb-suffix strings (つかった/かった/いった) are structurally impossible due to substring collisions, BUT noun-keyed conversions of the same strings are safe by construction: (1) homophone resolution by construction — 言った takes person+に, never bare place/event noun, so place+いった is unambiguously 行った; (2) keyed strings disjoint from compound verbs; (3) negative forms don't contain keyed substrings. Collision enumeration probe mandatory before any new keyed conversion; compound-final nouns (ほん/くつ) remain excluded.

Opened this arc: 移動(渋谷/温泉/初詣/会社/学校/買い物/スーパー/コンビニ+いった)、買い物(服/鞄/チケット+かった)、道具(パソコン/スマホ+つかった)、 visitor(がきた)、seasonal(初夢/年賀状/福袋/おせち/お雑煮)、mail(メール/手紙/おくった)、帰宅(うち/いえ/じっか+かえった)、症状(せきでた/ねつでた)、病院(びょういんいった)。

Key lessons:
- conversion ordering: upstream canonicalize conversions consume hh forms before keyed rules run — key on the post-conversion mixed-script state (初詣いった not はつもうでいった)
- 頭痛かった junk: pain wave converted to invalid inflection — canonical parity means converging to the kanji form (頭が痛かった), not a hybrid
- pin migration waves: 8 pins migrated this arc, all verified improvements (lesson 29)

battery431-432 green-equivalent, bools 2572+env-baseline. hh write acceptance ~20/20 realistic mix. Remaining documented: query-side hh drop-wo verification deep arc, suru-noun cross-script parity, counter family objectless (にほんのんだ), leading-は strip machinery root.

## #1688-#1698 arc (2026-12-22): casual-hh write space 80/80 saturation

**Mass acceptance verified**: 80 realistic casual-hh daily inputs across food/movement/shopping/health/chores/social/seasonal domains — 80/80 open, 0 honest-none, 0 junk. The write space for casual mobile inputs is effectively closed.

Methodology matured this arc:
- collision enumeration now includes: negative forms, compound verbs, adjective inflections (あたたかかった/かかった), terminal-match against other keyed nouns (まつり/つり), and intra-batch ordering (specific before generic)
- longer-first protections must be placed BEFORE the colliding conversion loop
- conversion additions must probe the receiving frame's hh support first — converting into an hh-incapable frame turns honest-None into junk-write (#1692 negative result)
- pin migrations: 10 total this era, all verified improvements

Residual documented deep arcs (unchanged): query-side hh verification for かった/つかった-class verbs (raw-text comparison layer), movement-correction hh pairing, eval-frame hh topic canonicalization, leading-は strip root machinery, objectless counter family (にほんのんだ junk-write risk documented).

## #1755-#1778 arc (2026-12-22後半〜): te-chain/time/place conversion parity completion

**現状**: bools 2661、全battery FULL GREEN(false 5=環境baseline)。次の実験番号#1779、ai-chat次id1374(実験#586)。battery514稼働中(#1778検証)。

**主要成果**:
- te-chain arc(#1763-#1767): 「te-chain uniform design arc」のdocumented記述は**誤り**——kanjiは殆どのcommon te-chainをverbatim parse(10/10)。`たべてねた`/`あるいてかえった`等hh chain入力開通。chain-end lookbehind keying(`(?<=[てで])`)確立——却って/ネタ等の副詞・名詞衝突を構造的識別
- time expression arc(#1769-#1773): digit+unit+まえ inversion corruption closure(`3にちまえ`→`まえ鍋を3日食べた`のduration-vs-offset意味変化——severe)、曜日/週term conversion(compound time patternはkanji週prefix必須)、`まいにち`reverse-parity closure(hh受理vs kanji拒否のbypass——truthful方向は拒否側収斂)
- place/person/household arc(#1776-#1778): place+で 14語、shop+でかった keyed、しごと suru-forms、household device 9/9
- pin migration 13-16件目: game1714 te-chain/game1744 try-safe/game1577 umi/game1658 uchi——全て「method不在時代の保守guard」で意味保持検証後に更新

**衝突enumeration実戦知見**: axis 5(post-conversion cover)が最頻発——新規keyed conversion追加時はkey内部分文字列の既存conversion全grep必須。axis 7(intra-loop iteration order)はえほん/ほんで再発。loop体内誤挿入1件(#1665 loopの3行構造を壊した——sed range挿入時はloop body全体を確認)

**documented residuals( uniform/真曖昧)**: くるまできた(車で来た/車ができた真曖昧+frame gap)、頻度副詞(たまに/よく)、昨日の朝/おとといの夜(day+time-of-day compound)、べき/よう/たっけ語尾、positive correction supersede(deep arc最大残件)

**scan飽和状態**: 食事/移動/買い物/健康/家事/社交/季節16/16/乗り物10/10——新規発見は全てlong tail複合入力級。frontierはquery-side deep residual(positive supersede)のみ

## #1779-#1790 arc (2026-12-23): verb/object/electronics conversion饱和 + general をかった breakthrough

**現状**: bools 2669+。次の実験番号#1791、ai-chat次id1375(実験#587)。

**主要成果**:
- verb conversion波(#1779-#1780): 入って、chain-end いった/いく lookbehind keying拡張、忘れた/降りた/止めた/持った(両guard: もったいない+雪積もった——verb-stem末尾衝突class)
- state adjective(#1781)/ceremony event(#1782)/medical(#1783)/leisure(#1784)/school lifecycle(#1785)/work vocabulary(#1786)
- **やめた negative result(#1786)**: cancellation-trigger語彙のconversion禁止原則確立——cessation cancel machineryはhh動詞形keyedのため、trigger語(やめた等)のorthography conversionは構造的にcancel機構破壊(iso false 43で即revert、正直記録)
- pet wave(#1787): pet+をかった→を飼った keyed(買/飼曖昧解決)、鳴いた/餌/逃げた/ペットショップ/犬の散歩
- food noun(#1788)/drinks & hobby(#1789)波——axis-5 cover pattern定番化(やき肉/電気ゅう/おお土産 semi-corruption closure)
- **#1790 general をかった breakthrough**: `をかった→を買った`汎用conversion開通——なかったは`を`非含有で衝突しない、をわかったは文法的不可能、をつかったはsubstring非一致。shopping vein全体が構造的開通。ordering制約: pet-keyed conversionsより後配置必須(probe即検出)
- object noun大量wave: household 12/服飾13/家電12/新聞/日記/ピアノ・ギター(弾/引collocation keyed)/ブログ・日記(書/画keyed)/髪をとかした・乾かした/化粧/コンタクト/庭(keyed——にわか雨衝突で bare除外)

**pin migration 17-18件目**: game1751かれー/game1665コンビニかった——全てorthography conversion意味保持の検証済み改善

**恒久除外更新**: かいがら(貝殻/画廊)、きって(切手/切ってte-form)、はな(花/鼻)、ひいたbare(弾/引)、かいたbare(書/描)

**教訓追加**: probe tuple完全一致確認必須(表面一致でもtopic fallback不一致あり——犬の散歩にいった)、substring conversion追加時は「そのsubstringを含む高頻度語」のenumerate必須(にわか雨class)

## #1791補足: compound-internal collision class確立

**重要事件**: bare noun conversionの複合語内部衝突が3連発——ぼうし(消防署)/せんざい(潜在的)/ゆか(人名ゆかり)/せんとう(先頭・戦闘homophone)/ぺん(ぺんぎん)/ちゅうしゃ(駐車——#1783からの潜在homophone bug、駐車した→注射した化)。全てkeyed collocation化でfix。collision enumerationに「hh substringで始まる複合語・人名・てき/な形容詞化・真homophone」の監査必須化。systematic分析: 複合語first-element mixtureの大半はreading-preserving(truthful-echo保持)だが意味反転caseのみ実害——この境界を明文化。

**#1791 waves**: heating/weather/恋愛/money errands/media(ツイッターstrip corruption closure)/shop-や/fruit veg/chores/town places/sports/life events(出生/離婚/婚約/引っ越し)/ceremony(成人式/入学式/祝う)/NY(凧/羽根つき/おみくじ)/kitchen/stationery/vehicles(車検/洗車/高速/免許)。mass acceptance 62/62。pin migration 21-22(にんじん2箇所)。mixed-frame trap再演(#1692): たいふう conversion後のkanji noun+hh verb frameはNone化——collocation keyedで両script統一必須。

scanは依然long tail productive——veinごとに5-15語のgapが見つかる状態。駅弁/工芸品等の細分domainは未scan。

## #1792-#1817 arc (2026-12-23): mega-family completion + repair-key methodology + scan飽和確定

**現状**: bools 2696+(battery545 FULL GREEN)。次の実験番号#1818、ai-chat次id1398(実験#613)。

**主要成果**:
- **#1792-#1793 general plan-form breakthrough**: `にいくよてい`→`に行く予定`汎用conversion——destination plan任意目的地開通。collision methodology 10軸体系化(cross-particle-boundary/time-word compound/cross-patch insertion-order——time-word compoundは`あし→足`が`あした`内発火で全plan fixture連鎖崩壊の最高危険class)
- **#1794-#1795 compound-extension audit**: 実害corruption closure(ぷりんたー→プリンたー、すいか→すイカ collocate-key internal collision=11軸目、のりおくれた→のりが遅れた意味反転)。scan飽和マイルストーン——新規parse失敗はほぼuniform design boundaryかdocumented homophone恒久除外に帰着。mass acceptance 48/50
- **#1796-#1797 asymmetry audit**: 457 keyed conversion全数監査——`ざぶとんをしいた→布団をしいた`意味反転(座布団≠布団alias design error)、`わくちんをうった`write/query surface不一致retrieval miss(conversion-asymmetry新class)。教訓: keyed conversionはを/が/に全variant cover必須
- **#1798-#1799**: reduplication collision closure(12軸目——たたいた→た炊いた corruptionをlookbehind guard根治、ドアをたたいた開通+ごはんをたいた正しく維持)。potential-negative extension全revert(pin1021 truthful entailment非対称——pin機構の設計意図検出好例)
- **#1814-#1816 Xかった mega-family completion(282 keys——過去最大)**: 家具暖房/厨房20/メディア/玩具/スイーツ20/スポーツ/コスメ/ベビー/文具/医薬品/電子アクセサリの全shopping noun空間cover。**な-collision構造証明**(X+かったは名詞末尾なのみ衝突可能——他はnegative読み構造的に不存在)。**bulk pipeline確立**(items dict→reachability verify→intermediate probe→key生成、52-67 keys/回)
- **repair-key methodology確立(#1814-#1816)**: upstream conversion corruption(せっけん→せっ喧嘩、そふと→祖父と soft compound family、ぞうに→ぞウニ、さらいしゅう→さ来週)はpost-corruption文字列が有効な日本語でないためkeyed repair conversionはtruthful。全position cover
- **#1817 negative-past/newyear/pet wave**: 手紙書かなかった/本買わなかった/先生会わなかった/音楽聞かなかった等のnegative-past hh、再来週/再来月 repair、元旦に、ぞうに repair、ポチ袋、pet supplies(餌/首輪/リード/キャリー)、調味料/主食(味噌/醤油/米/パン粉)、セミナー/勉強会に出た、花粉症/喘息が出た、好きな人に会った、連絡が来なかった、物を捨てた、テレビをみた、プレゼントを開けた

**generic regex negative result(#1814)**: `[漢字]{2,}かった`regexは昨日高かった→昨日高買った(time-prefix kanji bleed=13軸目)+高/寒/暑/無+かった形容詞語幹破壊。productive patternのgeneric conversionはkanji混合入力に構造的危険——keyed per-item唯一安全と確定

**cross-boundary substring guard確立(#1814)**: たくさんたべた→たくサンタべた corruption——`(?<!たく)さんた(?!ん)` lookbehind+lookahead併用で根治(さんたんだった→サンタんだったもcover)

**scan飽和測定**: 20/20級が大半——cleaning/food/creative/winter-sports/culture/transport/homecoming/exercise。残りはuniform design boundary(progressive-past、付き合った frame、再来年time word、温まったintransitive、absolute-date visitor frame、positive correction supersede)と真homophone恒久除外のみ

**CPU実用性**: conversion ops 2493でもcanon median 0.283ms/parse+canon 1.706ms維持

**documented residuals変わらず**: positive correction supersede(deep arc最大残件)、query-side hh experience pattern、time-of-day fusion、のんびり leading-strip、count-first order

## #1818-#1820 arc (2026-12-23): generic conversions突破 + locative-past frame開通

- **#1818 にでた→に出た generic breakthrough**: collision analysisでnegatives でなかった no substring overlap, でたらめ unaffectedを確認——単一conversionでcategory-wide opening。household-trouble family(水道が詰まった/電気代が上がった/ネットが繋がらなかった)、すい動画 repair key。92 keys
- **#1819 money quantity + adjective generics**: `(\d+)えんつかった→\1円使った` regex、unambiguous adjective stems(あたらしい/むずかしい/ひろい/せまい/つめたい)safe generic——inflection coverage free。やさしいは易しいhomophone riskでcollocate-only。43 keys
- **#1820 locative-past frame Xにいた breakthrough(最重要)**: 全location両script uniform Noneだった最高頻度残存input class。`MOVEMENT_PAST_ACTIONS` tuple末尾に`"いました", "いた"`追加のみで開通——movement下流machinery(retrieval/correction/echo)がverb-independent generic designのためcompanion/一人で/quantity/date-transfer correction全て無料でcompose。hh入力はconversion無しで直接parse
  - design判断: conversion-to-過ごしたはmild strengtheningとして拒否(parser frame拡張のみがtruthful)
  - negative いなかったはMOVEMENT_NEGATIVE_TO_POSITIVE pin-denseで意図的不拡張——documented boundary
  - 28 conversion keys: 天体/特急/パスモ/スマホ系/風邪をひいた/クリーニング/画面を開けた/泣いた regex-guarded `(?<!い)ないた`
  - axis-5 recurrence 5件: スマホがなった/おちた、アプリがおちた、がめんを開けた——post-form keys対応

**methodology確立事項**:
- collision analysis: negative substring overlap確認+既存conversion発火probeでgeneric conversion安全性を事前証明可能
- unambiguous adjective stemならgeneric変換でinflection family全開通(活用形無料)
- mixed-parse: kanji-adj + hh-noun chains(新しいふくをきた)も開通——adjective conversion単独で複合chain unlock

**scan飽和の定量状態**: emotional-deep 16/20(残4件全uniform)、cooking 19/20、daytime 17/20、transport-trouble 17/20、relationship 17/20(残uniform)、location-activity 19/20。conversion適用可能空間は実質枯渇、残りはuniform design boundaryのみ

## #1821-#1823 arc (2026-12-23): conversion空間の包括的飽和確定 + mass acceptance 50/50級

- **mass acceptance 49/50→実質50/50級**: realistic inputs 50件(全domain混合)で残1件は次patchでclosure。craft vein 20/20完飽和到達
- **#1821**: city locative(とうきょう/よこはま/なごや/しぶや/あきはばら)、きょうと collocate-keyed(強盗homophone確証——`きょうとが入った`burglar入力の意味反転回避)、copula-doubling corruption class repair(`きのうやすみ`→`昨日休みだった`keyがcopula終端入力内発火で`だっただった`生成)
- **#1822**: benefit moratta vein gaps、滑った/火傷/楽器を弾いた/雷が落ちた/節約/値段/一昨日/疲れていた/首が痛かった。print corruption repair(ぷりんとした→プリンとした——ぷりんたーと同class)。unreachable-target rule適用(ひっこす keys remove)。performance実測 canonicalize 0.243ms/parse 1.38ms — 2386 keysでもCPU実用性維持
- **#1823**: household/errand/winter/travel keys(白髪が増えた/ガソリンが切れた/パンク/パズルを解いた/返事が来なかった/着替えた/射的/酔っ払った/チューハイ/なかなか眠れなかった/雪が積もった/葉書/宅配/ホテルに泊まった/登録した)

**scan飽和の最終定量**: 全vein 16-20/20で残りは全てuniform design boundary。発見された残corruptionクラスは全てrepair key対応済み。te-kara chain parserのorthography tolerance発見(chain-final verbはhhでもparse——conversion価値はfirst segmentに集中)

**残uniform design boundary(全て両script Noneで誠実)**:
- bare intransitive verbs(出た/乗った/降りた/頑張った — particle必須frame設計)
- desire-past(ねたかった/いきたかった)+欲しかった
- accomplishment-aspect(できるようになった/やっとできた)
- potential-negative(出られなかった — pin1021)
- progressive-past一部(積もっていた等)
- mimetic sleep-quality(ぐーぐー/なかなか除く程度副詞系)
- 眠れた potential frame(寝たはparseするが眠れたはuniform)
- 懐かしかった/じーんとした/思い出して泣いた等の複合感情表現
- passive rare forms(説得された等)
- 駅によって帰った等のroute-expression

## #1837-#1839 arc: negative-plan cancel symmetry + seasonal year-end

**cancel coexistence-lying corruption closed**: hh plan-write succeeds but cancel fails silently (plan survives, system keeps affirming) when write keys convert noun+insert particle while generic いかない→行かない leaves noun hh. Fix: negative-plan mirror keys both pre-form and post-form (axis-5). Destinations fixed: かいもの/びょういん/しんねんかい/ぼうねんかい/おんせん/しぶや/しょっぴんぐ/くうこう/えき. Systematic audit method: enumerate いくよてい keys, verify Xいかない canonical noun-match.

**axis 13 collision**: cancel keys fire inside negative-plan write forms (X行かないよてい). Protective longer-first keys required.

Seasonal additions: ボーナスが出た (particle-insertion), 大掃除始めた, 仕事納めだった, 二次会/三次会, 冷たかった lexicon + collocate keys.

Uniform residuals documented: eval object-correction supersede gap (both scripts — original coexists), adjunct+verb frame (忘年会ではしごした), seasonal copula (クリスマスに仕事だった), はしごした bare works but adjunct form doesn't.

## #1832-#1834 arc: eval-frame hh parity closure + cross-boundary corruption class

**eval-frame hh parity arc CLOSED** — the documented pin1692/596 boundary is resolved via particle-insertion collocate keys (72 keys across wave1+wave2). Mechanism: junk topics arose only for が-final nouns; collocate keys convert noun+particle+adjective atomically. Pins migrated in 3 locations. 簡単だった added to EVAL_ADJ_LEXICON (na-adj consistent with 静かだった class).

**cross-boundary conversion corruption (axis 12)**: bare short-hh noun conversions fire across word boundaries. Production fixes: けんか→collocates (しけんかんたんだった corruption), しゃつ→collocates+わいしゃつ (かいしゃつらかった corruption). Static audit method: suffix(noun)+prefix(next-word) cross-product scan. Residual hits marginal-frequency only. Lesson: prefer particle/verb collocates over bare nouns for short hh keys.

Verify: `srv.parse_event_write(srv.canonicalize_hh_event_input("きのうえいがおもしろかった"))` → `("映画", ...)`; `srv.parse_event_write(srv.canonicalize_hh_event_input("きのうしけんかんたんだった"))` → `("試験", "きのう試験が簡単だった")`.

## #1821-#1825 arc: conversion saturation complete + canonical surface validator experiment

Saturation state: mass acceptance 49-59/60 tier across all life veins; craft/school-events/conbini/extended-family/media-viewing 20/20; transit 18/20, admin 17/20, christmas-events 18/20 (residuals uniform boundaries or nonsense inputs).

**issue #13 validator experiment (negative result documented)**: substring-regex surface validation is unsound beyond a tiny safe core — particle sequences appear inside valid lexical combinations (おととい/ぞうにを/ももを/兄に). final minimal validator: をを doubling + copula doubling only. the frame-specific guards in parse_event_write_core remain the principled defense. see research-log #1825 + issue #13 comment.

**update #1827**: Xがあった existential frame — verified substantially CLOSED via conversions (試験/会議/地震/授業/部活 all parse). the deep-arc estimate was obsoleted by conversion coverage — another case of documented-arc obsolescence. residuals marginal (しごとがあった etc added in #1828).


## #1840-#1841 arc: domain conversion waves + truthful audit

Work/school/relationship/health/hobby/sports/cooking conversion waves — all veins now 20+/24 with residuals uniform boundaries only. Cross-boundary audit saturated (373 keys × compound matrix: 3 hits all benign). Truthful audit: 5/5 correct echo + 4/4 honest denial + 0 lies across new coverage.

Uniform boundaries reconfirmed as correct design: time-of-day fusion (昨日の朝パンを食べた fails kanji too), habitual present-tense (まいあさ), passive/idiom frames (振った/よりを戻した).

## Arc #1843-#1844: 包括的domain拡大+obsolescence確立 (2025-12-23)

### 到達状態
- conversion keys ~2800。battery561 FULL GREEN (1118 game bools、false=environmental baseline game717/797+年末date artifact 3件の計5件)
- christmas-week realistic mass acceptance 29/30(残り1件は`きのう+plan`の意味矛盾入力で正しい拒否)
- truthful-echo audit 24/24、cooking vein 20/20飽和

### 次セッションへの引き継ぎ
1. **最効率frontierはdocumented boundaryの再probe**——progressive-past/bare-intransitive/accomplishment/location-annoの4「deep arc」が実はclosure済みと判明。conversion蓄積が深層machineryの前提を静かに満たす。再probeは`parse_event_write`をkanji/hh両形で呼ぶだけ
2. conversion scopeの飽和は確定——残りmissは全てkanji不通のuniform deep boundary(duration-cost/hearsay/habitual/freq-adverb/superlative/causative-passive)。これらはparser深層arcでありconversionで開かない
3. battery環境artifact注意: 12/23前後はcurrent_week/range_date/suruf_timeが年末・週境界でfalseになる environmental artifact(timewaと同class)。regressionと混同しないこと——両battery logの値完全一致で判定可能
4. issue #13はtowakey返信待ち継続


## arc waves 8-12 (2025-12-23 後半): conversion空間の飽和完走 + 真FULL GREEN体制

### マイルストーン
- **battery580: 1133 bools false zero — 初の真FULL GREEN**。以後falseは全て真regression
- conversion keys ~4070、canonicalize median 0.463ms——CPU実用性維持
- composite mass acceptance 40/40(realistic 40入力全開通)

### hygiene改善(重要運用知見)
- game717 date-stale: hardcode日付は恒久false化する——**fixtureの日付は必ず動的計算**。noiseは真regression検出を埋もれさせる実害になる
- game797 assert校正: avail echo非列挙はtruthful動作。ただし非列挙が意図的設計かは未検証のinference——調査残件
- **pin機構の実害捕捉4件**: game1621/810(bareすこし+返品 composite破壊)、game1849l(おてら axis-5)——FULL GREEN体制で即座可視化

### 新 collision/ doctrin 知見
- **post-form keyのcomposite破壊**: 返品した→返品をしたが`商品返品した` composite登録語を内部破壊。post-form key追加時は同verb末尾のcomposite登録語をprobe必須
- **bare副詞conversion禁止**: すこし→少しが時間表現(すこしまえ=少し前)を破壊しwrite-ack lying化。副詞は必ずcollocate keyed
- **queue resurrection罠**: 意図的除去keyがqueue再適用で復活——除去とqueue purgeは必ずセット
- **cross-word-boundary collision**: くりあ→クリアが`ゆっくりあるいた`内で発火。bare 3文字conversionは危険——collocate keyのみ残す
- **object-insertion strengthening禁止の自発適用**: なおった→傷が治ったは傷とは限らないため除去(治癒全般を傷にnarrowing=非definitional)。honest-None維持が正しい

### scan saturation matrix(2025-12-23終盤)
sports 30/30、errands 30/30級、hobby 29/30、digital 29/29、money 28/29、dining 28/30級、outings 28/30、winter 28/30、composite mass 40/40。残missはほぼuniform boundary(受身/複合動詞/time-of-day Xの朝/chain/曖昧homophone)。**conversion methodの開拓空間はほぼ枯渇——次frontierはparser層uniform boundary arcs(受身frame/複合動詞/time-of-day fusion)かdocumented deep arcs**

### uniform boundary(両script不通、conversion不可)確認済みcatalog
- 受身系大部分: プロポーズされた/慰められた/許された/振られた一部
- 複合動詞: 話し込んだ/喋りすぎた/着替えて出かけた(chain)
- time-of-day: Xの朝/Xの夜/Xの昼(kanjiでも不通のdeep arc)
- bare在不要求: 治った/具合悪かった/傷ついた/痒かった/冷え込んだ
- 曖昧homophone恒久除外: こうえん(公園/講演)/しょてん(商店/書店)/はいた(履/吐/掃)/ふいた(拭/吹)/かった bare(買/勝)

## arc #1843-#1849 (2025-12-23): batch methodology確立 + life-domain comprehensive opening——**最新**

**bools 1129(battery573 FULL GREEN)**。conversion lines ~3760。canonicalize median 0.36ms、p95 0.43msで性能維持。

**重要: このarcで作業方法が根本変化**。vein scan(20-40件probe)→miss漢字reachability検証→keys生成(pre+post-form pair)→iso全数検証→fixture→commit→batteryのサイクルが定型化し、**1日900+keys開通/regression到達ゼロ**を達成。全life veinでevent-write空間はほぼ飽和——残missはuniform design boundary(両script None)かhomophone恒久除外のみ。

**確立した最重要rule(post-conversion keying / axis-5対応)**:
- hh動詞形をsearch stringとするkeyは**全てdead**——generic verb変換(いかない→行かない等)が上流で先に発火するため
- keyは必ず**中間形ペア**で書く: pre-form(がすだいはらった)+post-form(がすだい払った)。probeは`repr(srv.canonicalize_hh_event_input(input))`で中間形を確認してから
- このrule無しに生成したkeyはiso検証で必ず落ちるので、検証自体が教えてくれる

**verb-homophone noun-keyed解決rule(新規・memory high-confidence)**:
- 動詞homophone(かった=買/勝、きた=着/来)はnoun-keyed collocationで意味が一意確定する場合のみ変換可能: じゃんけんかった→勝った(買ったnonsense)、コートきた→着た(来たnonsense)、めがねかけた→眼鏡をかけた
- nounが両義を許す場合(たいやかえた/おむつかえた/きんぎょかえた——買/替/変や飼/買/変3-way)は**頻度支配的でも恒久除外**——echo-mismatch lieになるため
- 名詞homophone自体(こうえん=公園/講演、さけ=鮭/酒)も除外。非変換guardをfixtureに入れること

**開通したvein(全てsystematic scan+全数検証)**: family/commute/work(passive含む)/school/medical/pets/hobby/leisure/ceremony/errands/finance/kitchen/relationship/health detail/emotion/digital/winter/disaster/routines/polite register/compounds/chatta register。正月composite event入力16/16開通。

**corruption repair(write-ack lying class)**: むねや消した(胸焼け)、やすみました→休みだったました(prefix keyのました形破壊——axis-13 post-form repair)

**uniform design gaps確定(conversion不可・正しい正直reject)**: 座った系全般/凍った・冷え込んだ・喉渇れた(intransitive frame)/擦った・ぶつかった・跳ねられた(accident frame)/試験に落ちた/bare動詞(落とした・拾った・奢った——object要求)/multi-event chain(掃除して洗濯した)/忘れちゃった・落としちゃった系一部

**作業中のincident(次session必読)**:
- **pre-existing homophone-lying conversion発見**: line 6663-66 #1801由来の`かっちゃった→買った`/`いっちゃった→行った`は勝/言のreadingを破壊するlying class。game1801 fixtureはparse非Noneのみassertでreading非検証だったため残存。wave-5で作った`game1849g_kacchatta_excluded`(中立性guard)とgame1801が**直接矛盾**——battery574はgame1849g False報告予定だがこれはfixture矛盾でcode regressionではない。修正plan: homophone-lying conversion除去+game1801 fixture pin migration(neutrality guard化)。のんじゃった/ねちゃったはunambiguous+weakeningのため保持
- **運用違反再発**: さつまいも事件と同じ「assert失敗なのにcommit通過」——spot-checkとcommitを`&&`chainせずnewlineで繋いだため。**今後spot-check→commitは必ず`&&`で繋ぐこと**

**残frontier**:
- positive correction supersede(pin-dense deep arc)
- query側の新規開通domain roundtrip検証はconversion canonicalize経由で自動的に開通する構造——個別対応不要を確認済み
- scanは完全にlong-tail。次の高効率frontierはuniform verb-frame gap(座った/落ちた等)のparser層対応だが、これはconversionではなくparse_event_write本体のdeep arc

## arc waves 13-25 (2025-12-23): register saturation完走 + corruption class体系化 + mass acceptance 98%

**状態**: conversion keys ~4700、canonicalize median 0.35ms。bools 1148+。mass acceptance 55/56(98%)——残りはuniform existential boundaryの正直reject。正月34/34・christmas-eve 30/30 coverage完備。詳細はresearch-log「waves 13-17」「waves 18-25」節参照。

**次session必読の運用doctrine(全てmemory high-confidence)**:
1. **parse cleanliness probing**: conversion key targetはnon-Noneでなくparse出力noun integrityをprobe——fragment化write-ack lying変種あり(授業参観事件)
2. **END-PLACEMENT**: key設計前に`repr(canonicalize(input))`で中間形確認必須——upstream conversionが先発火しkey dead化する退行をbattery595が実捕捉(じょうし褒められた事件)
3. **short bare noun conversion(2-4文字)原則禁止**: どあ/どうが/じょうしの3件系統的corruption。collocate/particle-keyed mandatory
4. **cross-boundary character-eatingはrepair不可能**——動詞破壊されるためbare conversion除去のみが解
5. **battery稼働中のmemory_server.py/test編集禁止**——5度目の違反でbattery592 contamination発生。docs編集のみ可
6. commit gateは`grep WAVE-VERIFIED && git commit`のoutput-string gate(pipefail assert-mask対策)

**残frontier(変わらず)**: positive correction supersede、uniform verb-frame parser arcs——どちらもpin-dense deep。conversion空間は完全飽和、scan新規発見は全てmarginal級


## wave-131〜134追記(2026-12-25)

### family-scan methodology確立
scan飽和後の新発見手法——**同一verb frame×品目網羅**がindividual vein-scanを凌駕。肉魚+使った41品目/野菜28品目/洗い17品目/磨き14品目の一括開通を発見。frame×item matrixで系統的にprobe

### X弾んだ breakthrough
priority parser-arc候補がparaphrase conversionで開通——`話が弾んだ→話で盛り上がった`(subject保持の意味保持変換)。kanji uniform Noneでもparaphraseがあればconversion可治

### uniform deep arcs(honest records)
- X汚れた: explicit が-markingですらparse不能の完全parser-level gap(壊れた対応済みとの非対称——lexicon整備優先度示唆)。`→靴を汚した`変換はagency追加のstrengtheningでreject
- 疲れが取れた/腹立った/髪結んだ: 同様にuniform
- おこった: 怒/起こる pinned homophone恒久除外

### corruption prevention pattern
`のんびりできた→んびりができた` junk topic corruptionはcanonicalize層での意味保持変換(`のんびりした`)挿入でparse mangling自体を回避——repair(事後)ではなくprevention(事前)の設計


## wave-135〜139追記(2026-12-25後半)

### scoped-strip doctrine(parser normalization層の浅い修正pattern)
conversion era後初のparser深層修正が成功——**`(?>た|だ)なー?$`のscoped語尾なstrip**。設計上の要点:
- global なstripは`行くな`禁止形と衝突するためdocumented禁止だったが、**過去形/copula後のなは常にemotive filler**(禁止なはdictionary-formにのみ付く)——scope限定で設計意図と整合
- base coverageとの**完全parity**(18/25=18/25)を確認——stripは下位coverageを一切変えず語尾のみ透過化
- regression probe必須項目: 禁止形/否定/desire/nakya/homophone pinned全不変
- 対照的にlexicon登録型(汚れたoccurrence追加)は多地点連携が必要でsingle-point不可——**parser修正はscoped-strip型(既存機構の端点拡張)のみ浅い**という境界教訓

### scan frontier最終宣言
conversion methodのsafe空間は完全に閉じた。family-scan(verb frame×品目網羅)で最後の大規模gap(食材41+野菜28)を開通させた後、全vein 22+/25に到達。残りは全て:
1. parser-level deep arc(身体感覚experiential/取れるcompound/汚れたlexicon/bare-transitive/語尾な以外の残strip)
2. pinned恒久除外(homophone/negative-potential/inversion)
3. marginal frequency boundary


### compound-inversion taxonomy(wave-139確立——scan方法論の最重要進歩)
**全compound-verbはexplicit-を形でverbatim parseする**——split corruptionはbare/no-particle形のみ。3分類:
- (a) kanji正解+hh corrupt→bare conversion(見つけた型)
- (b) bare corrupt+explicit-を正解→per-item を-insertion conversion(引き落とした/飲み干した/脱ぎ捨てた型)——**kanji入力自体がcorruptするsevere production lyingをconversion層で根治可能**
- (c) 全形corrupt/None→真parser-level(立ち寄ったはparaphrase dodge(→寄った)で回避可能な場合も)
**empirical axis-5 workflow確立**: keyは原入力形ではなく`canon中間形`に合わせる——upstream変換がkey文字列を必ず破壊するため、probe canon出力をそのままkeyにする。hh+kanji-bare+post-conversion中間形の3形coverが標準


## wave-140〜141追記(2026-12-25夜)

### pin-check discipline(最重要運用ルール)
新frame開通前の必須確認3点: (1)uniform boundary probe (2)homophone確認 **(3)関連pin fixtureのgrep**——「uniform None」に見える入力がdeliberate rejectionの場合がある(daypart_write_rejected: の-composite bare形拒否/negative_scope_rejected: 程度副詞+negative拒否)。wave-140で21 keysをrevertした教訓から確立、直後の程度副詞arcで即座に機能。開通候補を見つけたら`grep -n '<keyword>' test_server_event_memory.py`でpin確認をstandard workflow化

### shield-first doctrine(chain ordering例外)
完全なeval形容詞形(かなしかった/にがかった等)は無曖昧なので**chain最上流**に配置——END-PLACEMENT原則の例外的正当化。corruption chainの途中ではなく根元で防ぐ。repair keyは逆に全corruptorの**後**配置(corrupt中間形をtarget)

### paraphrase doctrineの適用拡大(取れる arc breakthrough)
uniform boundaryでも**意味保持paraphraseが存在すればconversion層で開ける**: Xが取れた→Xが消えた(疲れ/痛み/肩こり等10 items、kanji入力自体も不通だったgapが両script開通)。X弾んだ→盛り上がったに続く適用例。対照: X汚れたは全paraphrase不通で真deep arc確定

### date-boundary cross-fire(axis 14)
`きのう`等のう終わりdate prefixは、後続語との境界で`うX`形substringを生成——`きのうえきに`は`うえきに`を含む。corruption-repair keyは後続contextまで延長して一意化必須


## wave-142追記(2026-12-25深夜)——destination-keyed systematic closure

### destination-keyed設計の構造的gap
`Xいった→Xに行った`変換は**destination keyed設計**(per-destination line)で、未key地名はhh入力がuniform不通——kanji入力はparserがgenericにに-insertionするのにhhだけ不通という parity gap。systematic probeで47県+温泉地+海外+テーマパーク/寺院の大vein発見、5 forms(いった/いってきた/いくよてい/とまった/でかけた)×93 destinationsをmass key化。**新destination発見時は5 form全てkey化が標準**。

### leading-strip corruption family拡張
入力先頭の`は/に/あさ`等のstrip誤認はframe dependentに発火: `はわいからかえった→わいから帰った`、`にっこうでかけた→っこうに出かけた`、`はこねでかけた→こねに出かけた`、`あさはやく→やく`。**Xでかけた frameはgenericでparseするためcorruptionが顕在化しやすい**。repair keyはcorrupt中間形(わいに出かけた等)をtarget。full-form conversion keyでも根治可能。

### mass-batch generation workflow
destination pair list(hh,kanji)から5 formsを機械生成→iso一括probe→collision機械修復(中間形key)。axis-5 collisionはほぼ必ず少数発生(とやま→と山、いわて行った、はわいにに重複)するが全て intermediate-form keyで機械的に直る。生成時注意: repair variant keys(はわいにいった等)をpair listに混入させると二重助詞keyを生成する。

### validation methodology修正(重要)
1. final JSON false countだけでなく`grep '_ok: False'`全行確認——古いfixtureはassert isinstanceのみでJSONに乗らない
2. fixture rows生成後のiso追加keyは再copy必須
3. pin-compliance auditは全canon-unchanged pin(171件)の定期全数確認が可能——wave単位で実施推奨


## wave-143追記(2026-12-25深夜)——corruption-audit phase移行

### scan飽和後の研究重心
coverage scanは全vein 20-25/25で飽和——残りはuniform deep arc/pin/marginalのみ。**主戦場はcorruption監査に移行**: latent junk化(意味反転echo)はwrite-ack lyingの最悪classで、coverage向上より優先度が高い。監査method: systematic pattern probe(全はX+verb等)×junk detector(出力先頭のfragment chars検出)

### leading-strip corruption family(最重要残存class)
parser-level leading-は/に/あさ misdecomposition——**を助詞つきでも発火、kanji surfaceのは始まり語でも発火、katakana surfaceは免れる**。修復戦略: (1)katakana dodge conversion(ハンペン/ハサミ/シシャモ) (2)kanji full-form key(箸/白菜/花/蜂蜜/判子) (3)corrupt intermediate repair key。root fix(parser-level)はdeep arc。

### regex source-level fix手法(サンタcase)
cross-word-boundary corruptionがregex conversion由来の場合、**negative lookbehind追加でroot根治できる**——`(?<!かあ)(?<!とう)...`family honorific列挙。python regexは固定長lookbehind複数連結可能。per-item repair keyの組み合わせ爆発を回避できる唯一の手法なので、regex conversionを追加する際はboundary collisionを必ずreview。

### axis-5運用の最終形
key追加workflow確立: (1)canon出力をprobeして**verbatim intermediate**をkey化 (2)変換されない場合はraw input formでもkey化(両方) (3)verify時はtargetがparse出力に含まれるか直接確認。mass-batch時は機械検証で collision列挙→intermediate-form repairのループ。


## wave-144追記——pin-cross-check自動化とvalidation cascade構造

### pin違反のcascade構造(重要)
1件のpin違反conversion keyは**それをguardする全wave blocksを連鎖Falseにする**——こうえん pinは5+箇所のwave guard blocksで同一inputを`canon(X)==X` pinしていて、1 key混入で全部落ちた。final JSON false countは変わらない(print-only fixtureはJSONに乗らない)ため、**print-scan(`grep '_ok: False'`)が唯一の検出経路**。validation完了判定は必ず両方確認。

### pin_crosscheck.py運用(results/)
mass-batch key生成後は必ず`python3 results/pin_crosscheck.py keys.txt`——unchanged-guard inventoryと照合しkey文字列がpin input内で発火するか検査。3度連続で同型失敗(ほんかった/こうえん/はれた)したため自動化必須と判断。

### improvement-migration運用累計28件
conversion改善で既存fixture rowのexpected outputが陳腐化したら行を更新する。特に**corruptionそのものをpinしていた行**(はさみできった旧行`昨日さみで切った`、wave-142県名rowsの`わか山`等)はmass-batch生成時に「実出力をそのままfixture化」した設計ミス由来——生成時にjunk detector(単一字fragment)をかけるべきだった教訓。

### 2026-12-25追記: conversion truthfulness doctrine 3件 + validation運用

**speech-verbatim doctrine(wave-149)**: bare person+話した(`ともだちはなした`)はverbatim echoが正解。kanji bare inputが`昨日友達話した`とverbatim echoする設計を基準に、hh conversionもverbatim target(`友達話した`)に合わせる。particle-insertion(と/に)はstrengthening違反——初版で犯し自己検出修正済み。person-あえたのに-insertionはnative parser自身が行う設計(wave-88)なので例外的に正当——区別は「parser native behaviorと一致するか」で判定

**implicit universal object restoration(wave-149)**: `のりまちがえた→電車を乗り間違えた`——乗り間違えたのobjectは電車が普遍defaultで、object補完はfabricationではなくdominant-reading restoration。ペットホテル預け(petは文脈自明)と同class。ただし`新しいへや→新しい家`のような**object/noun wideningは禁止**——verbatim(部屋)に留める

**validation運用教訓**: suite実行9-11分でtimeout 550はmarginal——900に拡大。validation中の並行scan probeはCPU contentionでvalidation死亡リスク——重いcomposite batchは避ける。batch pre-check(event-shaped rows topic-filter)で1件ずつの9分cycle反復を回避可能——improvement-migration #29(除夜の鐘)はこの方法で早期検出できたはず

**improvement-migration #29**: pinned corrupt outputのupdate累計29件目——mass-batch generationで実出力をコピーする際のjunk-detection必須ruleは引き続き有効

## wave-155〜159追記——後期corruption doctrine群

### pinned-surface consistency doctrine(wave-155)
kanji化conversionを検討する前に**既存fixture wantのsurface規約を確認**せよ。`はじめた`は30 rowsがhh echoをpinned design surfaceとして保持しており、generic `はじめた→始めた`は正しさの改善ではなくcosmetic変更で30行migration costに見合わない。conversion targetはpinned規約に合わせる(`Xはじめた→Xをはじめた`でhh維持+を-insertion)。kanji入力はkanji echo、hh入力はhh echoを返すsurface-preserving設計が存在するverb群がある。

### direction-inversion class——noun+来た(wave-159)
bare noun+来たはparserがdestination-readingにdefault解決するため、**subjectが来るreading(配達業者・訪問者)はinversion corruptionになる**。`やまときた`→「ヤマトに来た」(ヤマトへ行った)はwrite-ack lying。wave-88 person-きた(両親が来た)と同型で、が-insertion keyed conversionが修復手法。Xきた系key化時は必ずdestination/subject両readingを検討せよ。

### wrong-kanji semantic corruption(wave-156)——最悪の潜伏class
legacy generic conversionが真homophone narrowingだと、**parse成功するため表面化しない意味corruption**が全系で潜伏する。事例: generic `しめた→閉めた`(line 8024付近)は閉/締/占の3-way homophoneで、`ネクタイを締めた`→「ねくたいを閉めた」。修復はcorruption-intermediate keys(`Xを閉めた→Xを締めた`、generic除去は正しい閉める系を壊すため不可)。**corruption修復waveではpinned corruptionのimprovement-migrationが必須**(migration #30: wave-107 pinがcorrupt出力を固定していた)。multi-kanji homophone verbのgeneric keyは新規追加時に全readingの意味被害をprobeせよ。

### conversion coverageはcorrectness保証としてload-bearing(wave-157)
leading-は stripはparser-levelで**未変換のは-initial noun全般**に潜在する。common動詞pairのみkey化されていても、同じnounの別動詞pairでstripが発火する(鼻をかんだ/白菜をつけた/はんぺんを焼いたで実害確認)。は-nounのconversion coverageは単なるcoverageではなくcorrectnessの前提——は-initial nounをkey化する際は代表的な動詞pair複数でstrip発火をprobeせよ。根治はparser-level deep arc。

### improvement-migration累計30件

wave-131〜168追記(2026-12-25 late):
- **scan飽和はprobe軸転換で何度も打破される**——destination-keyed(47県+温泉地+海外)、grammar family(Xしに行った/来た)、counter numeral(kana numeral)、causative partial、passive-agent restoration、persona駆動probe(高齢者/妊婦/育児/介護/就活)、kanji-parallel probe、script-mix repair——各転換で新vein発見
- **script-mix(半変換入力)class**(wave-168): 漢字名詞+ひらがな動詞のIME半変換は実ユーザー自然パターン——雨がふった/鼻がつまった/祖母がしんだ等。kanji-parallel probeとあわせて両script平行probeが標準
- **chain-ordering systemの本質**(wave-168重要教訓): canonicalizeは26k keysの位置依存chain system。dedupe(1,523 exact duplicates)は静的解析+800 sample一致でも不安全——chain key後方occurrenceがload-bearing(中間key部分変換後に初めて発火)。**見かけ上no-opのduplicateも削除不能**。trie最適化arcも同じ罠
- **verb-negative-ending keys最悪class**(wave-168): `たなかった`型は全動詞否定過去形に埋め込み発火(持たなかった→持棚を買った)。hh verb-ish key化前に否定語尾collision検査必須。bisect method(truncated test+並列in-process server、4分/回)確立
- **improvement-migration #32-35**: 就活をはじめた inconsistent-surface pin、mo_adjective accidental gap pin inversion、こ猫/こ犬 corruption pin(wave-109 fixtureがcorruption固定していた事例——fixture腐敗pin検出はimprovement-migrationの主要出どころ)
- **embed-collision chain-repair method**: 短keyが長語内部発火(ねこすくった inside こねこすくった)する場合、corruption中間形へのrepair key(こ猫を→子猫を)でorder-independent修復。ひなだん飾った事例と同型——intermediate chain-repair methodと命名
- **hh pinned/kanji keyable非対称**: homophone pin(とりかった/ほんかった)はhh入力のみを縛る——unambiguous kanji form(鳥かった/本かった)はkey合法
- 定量(12-25時点): keys ~25,300+34 rows/wave-169 staging、canon 1.94ms、json false 8 baseline(current_week_exact/range_date_exact/negcancel_write/game729/734/1502/1530/1605)、bools 2704、realworld 82/82、crowding 27/27、scaling 49/49。battery serial運用継続706-727全FULL GREEN
- validator(issue #13 towakey承認): をを+copula doubling極小core実装済み、regression corpus(ぞうにを/ももを/おととい)fixture化済み。一般化禁止の合意厳守

## wave-220〜240追記(2026-12-26)——positive-potential batchとsemantic-noise pruning

### positive-potential landing doctrine
positive potentialはoccurrenceへ落とさずpotentialを保存する。`XがV-potential`はcase-correct `Xを/にV-potential`、direct formがparseできない場合だけ意味同一の`Xすることができた`系periphrasisへ変換する。negative potentialは引き続きuniform boundaryで禁止。full ichidan `借りられた`系はpassive ambiguityがあるため、short `借りれた/借りれました`のみ対象にする。

### suffix-redundancy pruning(新waveのみ)
`自転車が返せた`が`車が返せた`でbyte-identicalに開通する場合、長いkeyは足さずrowのみpinする。compound/causal prefixはsuffix keyがprefixを保ったまま正しい出力を作ることが多い。ただしこれは**新規waveのkey追加を減らすrule**であり、committed linesのbulk dedupeとは別扱い。例外はfixture rowで実出力を確認する。

### intermediate-targetingの必須確認
plain `かじかんだ`のように既存kanji normalizationが先に走る入力は、surface keyではなくpost-conversion intermediate(`悴んだ`)をkey化しないとdead keyになる。key追加前に`canonicalize_hh_event_input(input)`の中間形を必ず見る。probe scriptは`sys.path`事故があり得るので`assert 'expected' in srv.__file__`を入れる。

### semantic-noise pruningとhonest-None guard
legacy matrixの`Xを買った/を着た/を植えた/が咲いた`はsuffix-class semantic reviewが必要。場所/行事は`Xで買った`へcase repairできるが、活動名・費用・非植物・装飾品など意味が一意に決まらないものは推測変換せず、conversion lineをinput→inputへin-place rewriteしてhonest-Noneへ戻す。corrupt outputをpinしていたfixture rowは削除し、別fixtureで`parse(...) is None`をguardする。**pin-audit regexはcomment内のtuple textも拾う**ため、removed rowをコメントとして残してはいけない。

### semantic repairの境界事例
- venue/event `Xかった→Xで買った`: object omissionを保つ最小case repairとして有効
- cost/activity `薬代かった/園芸かった`: 支払い/発生/用品購入のどれとも決まらないのでhonest-None
- planting location `植木鉢うえた`: `植木鉢への植え付けがあった`は有効
- planting nonsense `水やりうえた/肥料うえた/ホームセンターうえた`: honest-None
- `X入った→Xに入った`: おでん/餅/カイロ/風邪薬はconversionを止めてもparser自体が受理するためcanonicalize層では改善不能。parser-level overgeneration deep arc。`昼寝に入った`は開始readingとして妥当

### batch landing/audit pipeline
長いvalidation cycleを減らすため、related wavesをまとめてlandingしてよいが、(1)keymap semantic prevalidation (2)copy landing (3)parallel pin-audit (4)main landing後のbyte-identical hash確認 (5)full validation (6)battery、の順で行う。`/tmp/land_wave_batch.py`系は最終chainでrows生成するため、copyとmainがbyte-identicalなら検証済み行為を再現できる。

### performance watch(2026-12-26)
canonicalize keysは41k超。約3.2ms/input(負荷時)まで線形増大。pyahocorasick prototypeでは39k keysのautomaton build約0.056sec、scan約0.0006ms/input、replace-only exact active-chain prototype約0.005ms/inputまで高速化できたが、本家canonicalizeには49 re.sub linesと71 for-loop生成blockがinterleaveしているため単純置換禁止。将来やるならregex/for-loopをbarrierとするsegment単位でexact semanticsを保証し、全fixture出力一致+pin-auditが必須。
### wave-241追記(2026-12-26)

- fall/drop inversion repair: `バイトおちた`系はselection failureなら`Xに落ちた`、amountなら`Xが落ちた`、雪作業なら`X中に落ちた`へ。`Xを落とした`はagent inversionなのでmatrix生成時にintransitive readingを必ず分類すること。
- abstract purchase noiseは大きい: `税/申告/手術/訓練/病気/発表/散歩/カット/BBQ/参拝`等を`を買った`へ機械変換するのはcorruption。迷う場合はimplicit objectを補わずinput→input honest-None。`新幹線かった`の切符、`入学準備かった`の準備品、`掃除かった`の用品のようにgeneric categoryがtruthful weakeningになる場合だけ補完可。
- parser-level overgenerationはconversion no-opでは消えない: `かぜ食べた/飲んだ`はno-op後もparserが`かぜを食べた/飲んだ`を返す。運転免許もshorter suffix key `免許かった`がchain発火する。こういうcaseをhonest-None guardへ無理に入れない。

### wave-242追記(2026-12-26)

- venue purchase shorthandの残件も`Xで買った`へ寄せる: `サービスエリア/パーキングエリア/ドライブスルーかった`。`Xを買った`はvenue自体購入readingでsevere nonsense。
- plant bloom matrixはsubject repairできる場合だけ修復する: `鉢植え/植物/庭木/草さいた→Xの花が咲いた`。`紅葉さいた`はmaple flower readingがあり得るため触らない。object insertionではなく、bloomが真なら花が咲いたことがentailされるsubject refinement。
- abstract use noiseは`Xを使った`へ寄せずhonest-None: `渋滞/年末調整/風呂掃除`はstate/procedure/activityでusable objectではなく、`花粉/鼻水`も通常の日記文脈ではuse-objectとして扱わない。道具・金銭・function・serviceなら literal use が成立するので残す。

### wave-243追記(2026-12-26)

- canonicalize高速化はexact executor replacement: chain本体はbranch-free fixed sequenceなので、import時に1回traceしてreplace/regex/normalizer順序を抽出し、regex/normalizerをbarrierにしたreplace segmentだけAho-Corasick presence scanする。replacement後は後方keyだけrescanし、前方keyへは戻らない。これがchain semanticsの核心なので変えないこと。
- 将来canonicalizeへcontent-dependent `if`を入れてはいけない。入れる場合はacceleratorを削除/再設計すること。`import re as alias`をchain内で使うとtraceを逃れるので、`re.sub`へ統一するかaccelerator側を直すこと。
- pyahocorasick missing時はcorrectness優先でslow fallbackする。requirements入りだが、fast activeは`game1942zzzzr`でfixture化済み。fixture1000件計測でcanonicalize 2.48ms→0.12ms/input、parse raw inputは約7.0ms→1.2ms/input。RSSは約+19MB。


### wave-244追記(2026-12-26)

- abstract purchase noiseはclass単位で残っている: medical/procedure/disease、credentials/documents、events/actions、time/phenomena/statusを`Xを買った`へ変換してはいけない。service/package/product readingが一意な場合だけ残し、非一意ならhonest-None。
- suffix-chain boundaryに注意: `路面凍結かった`はexact keyをno-op化しても`凍結かった`が発火する。compoundをpruneするときはshorter suffix keyの有無を必ずprobeすること。
- leading-は corruptionはfixture outputで検出できる: `はたちかった`のpinは`昨日たちを買った`になっていた。no-op後にhonest-Noneへ戻るか必ずparse probeすること。

### wave-245追記(2026-12-26)

- venue shorthandは表記揺れも揃える: full formが`Xで買った`ならabbreviationも同じにする（`サービスエリア`→`SA`、`パーキングエリア`→`PA`）。
- 鉄道ticket shorthandはwave-241 doctrineに沿ってgeneric ticketへ寄せる。`特急`だけは`特急券`が一意に近い。`終電/始発の切符`はmarkedなので将来より自然なtargetがあれば再検討。
- calendar event/person/state/life phaseは購入objectへ変換しない。グッズ/プレゼント等のimplicit objectは一意でないのでinsertしない。

### wave-246追記(2026-12-26)

- purchase matrixの残りは「physical productとして買えるか」ではなく「service/activity/document/money/place/stateを商品扱いしていないか」で監査する。service purchaseでもobject/readingが一意でないものはconservativeにhonest-Noneへ寄せる。false memoryよりcoverage lossを優先。
- `replace(x, x)`のidentity conversionはchain semantics上dead opであり、shorter suffix keyを遮断しない。honest-None化はidentity行を残すより行削除でよい。削除後はguard fixtureで再発を検出する。
- suffix collisionはexact keyだけでは防げない: `テニスかった`は`ニスかった`に埋め込み発火する。short product key側をnegative lookbehind regexへ変えるか、generic key自体をpruneすること。
- sales venue shorthandはobject purchaseにせず`Xで買った`へ寄せる: `物販/屋台/デパ地下/バレンタインコーナー/ワゴン`。`ゲレンデ/新幹線ホーム`等は販売venueとして一意でないのでhonest-None側。

### wave-247追記(2026-12-26)
- validationはUTC日付rollの影響を受ける。Sundayではfalse 18がbaselineで、Saturday documented 19と一致しない。日付またぎでlandingするときはHEAD controlを同時実行して差分ゼロ確認が必要。

- `X入った`のfalse movementはcanonicalize削除だけでは防げない。generic `はいった→入った`が先に効くとconversion keyがdead化し、parserのni-drop movementがraw nounを再度destination化する。観測severe nounsはparse層でguardすること。
- money arrival (`給料/ボーナス/お金/残業代`) はmovement destinationではなくsubject arrival。`Xが入った` frameをni-dropより前に効かせる。index topicもcanonical形へ揃えること。
- compound entry repairはimplicit object insertionではなく、入力compoundの分解またはweakeningに留める。`窓すきまかぜ`は`窓から`をinsertせず`すきま風が入った`へ弱める。

### wave-248追記(2026-12-26)

- suffix collision監査はconversion keyを他keyに埋め込み、short keyが先に来てlong keyがdead化する組を抽出し、実際のcanonicalize出力でsemantic inversionするものだけ修復する。pair scanだけではgeneric noun normalizationで保護されるcaseを誤検出するため、必ずcanonicalize実出力を評価する。
- exact lineをshort blockerより前へ動かすのはtargetにblocker keyが残らない場合だけ有効。`胸焼けした`（`けした`を残す）や`まとめた`（`とめた`を残す）はregex negative lookbehindが必要。
- `Xきもちかった`は`もちかった`のsuffix collisionを起こす。個別activity keyだけでなくfallback `きもちかった→気持ちよかった`をblocker前に置かないと未知activityが再発する。ただし`やきもち`（嫉妬）を巻き込まないようnegative lookbehindが必要。
- `そうじきつかった`は「掃除機を使った」と「掃除がきつかった」の真のhomophone collision。conversionとparser drop-woの両方でreject/保護しないと、canonicalize側だけ消してもfalse vacuum useが残る。

- long keyを動かしてもgeneric noun normalizationが先にhiragana keyを壊す場合は、変換後のintermediate form (`野球でかった`/`洗濯物まとめてあらった`) もblocker前に置く必要がある。hiragana keyだけのmoveではdeadのまま。
### wave-249追記(2026-12-27)

- exact long conversionが存在しても、short suffix keyだけでなく先行noun normalizationがkey内部を書き換えてdead化する。reactivateするときはmoveだけでなく、壊れたintermediate form (`はーふマラソンをはしった`/`はは風邪を引いた`) からcorrect targetへのresidual repairが必要な場合がある。
- `actual None` scanは高価値: corrupt outputがparse不能なので、exact conversion reactivateのfixture migrationがtruth improvementになりやすい。ただしstore inferenceや`買い替え`のようなstrengthening conversionはreactivateしてはいけない。

### wave-250追記(2026-12-27)

- `Xした→Xをした`のobject-insertion conversionは、入力が既に`を/に/で`adjunctを持つときだけ発火を止める必要がある。止めないと`スマホを充電をした`型の二重objectか`課金をゲームにした`型のinverse reorderになる。context-sensitive regexはpositive側を先に置く（positiveでkanji化した後はbare negativeにマッチしない）。
- parse_event_writeは入力を再度canonicalizeするため、1回目で正しくなってもkanji generic conversionが2回目に同じcorruptionを再発させる。kanji側にもnegative lookbehindを置かないとrepairがdead化する。
- exact keyをsuffix blockerより前へ動かしても、bare noun normalization (`らいん→LINE`, `おかね→お金`, `すまほ→スマホ`) がさらに早いとdeadのまま。頻出nounについてはnoun normalizationより前へmoveする方がend-of-chain repairよりcleanで、valid kanji direct inputを巻き込まない。

### wave-252追記(2026-12-27)

- `けした→消した`のようなshort verb conversionは、nominal `-け` + `した` (`片付けした`, `しつけした`, `飾り付けした`, `雑巾がけした`) を跨ぐとfalse deletionになる。axis-5 cover (`X消した→正しいactivity`) だけでなく、観測suffixはsource regexのnegative lookbehindで止める方がclean。
- ただしboundaryなしregexはtime prefix (`きのうけした`) も連続文字列なので、単純に全ひらがなをexcludeするとbare deletionまで死ぬ。`もうけ`のような特定suffixは2文字lookbehindで除外し、bare `けした`を殺さないこと。
- source guardで corruption を止めると、これまでcorrupt intermediate coverに隠れていたdead exact keyが露出する。noun normalizationで先に書き換わる場合は`雑巾がけした`/`お金もうけした`のpost-normalization intermediateも必要。

### wave-253追記(2026-12-27)

- collision repair後の`actual None` rowsは、短suffix修復だけでは足りず、particle-drop intermediateのままparse不能になることがある。`noun + activity`が既存exact conversionで一意にparticleを持つなら、post-normalization intermediate (`保育園迎えに行った`, `彼女喧嘩した`) を補修するのは新しいsemantic assumptionではない。
- ただしgeneral implicit-particle insertionはdirection/case ambiguityがあるため禁止のまま。補修はcommitted exact conversionが既に持つparticle (`に/で/と/が/を`) に限定する。
- evaluative frameではactivity conversionがparseできてもtime normalizationが残り、`きのう服が温かった`のように`昨日`化しないことがある。frame-specific evaluative time repairとして別waveで扱うこと。

### wave-254追記(2026-12-27)

- `やいた→焼いた`のようなshort cooking conversionは、whisper verbs (`つぶやいた`, `ささやいた`) の末尾を跨ぐとfalse deletionより重いfalse grilling memoryになる。negative lookbehindでlexical verb末尾を止め、bare入力は無理にparseせずhonest-Noneへ落とす方が安全。
- SNS文脈つき`Xでつぶやいた`は`Xに投稿した`へのtruthful weakeningとして開通できるが、bare `つぶやいた`は独り言/SNS投稿が非一意なので投稿へ推定してはいけない。
- dead exact conversionだからといって全てreactivateしない。`ごはんやいた→ご飯を炊いた`は便利だが、`ご飯を焼いた`のliteral readingがあるため一意性がなく、reactivate対象から外した。

### wave-255追記(2026-12-27)

- `にく→肉`の`(?!いく)` guardは`にくかった`を止められない。`食べにくかった`/`言いにくかった`では`にく`の次が`か`なのでmeat化し、さらにimplicit purchase conversionまで進んで`食べ肉を買った`になる。verb/adjective stem側のnegative lookbehindが必要。
- proper nounはgeneric noun conversionより前に正規化する。`ゆにくろ→ユニクロ`を先に置けば、meat conversionのsubstring collisionを個別repair chainなしで防げる。
- 既存pin済みのbare `にくかった→肉を買った`はhomophoneだが、guard拡大でpurchase coverageを落とさないよう維持した。compound adjectiveのみguardするのがminimum repair。

### wave-256追記(2026-12-27)

- `あたたかかった→暖かかった`は`かかった` collision回避として入っているが、`暖かかった`自体も`かかった`を含むため、subject conversionが無いと`毛布暖がかかった`に落ちる。adjective conversionは単独語形だけでなく、最終的にEVAL_ADJ_LEXICONがparseできる形 (`温かった`) まで確認すること。
- `ながかった`は先にgeneric conversionで`長かった`になるため、end-of-chain repairはhh sourceだけでなくpost-conversion intermediate (`テスト長かった`) も見る必要がある。
- `柔らかかった/硬かった`のようにlexicon未収録のadjectiveをconversion先にしてはいけない。kanji directがNoneならconversion forbiddenのまま。開ける場合はparser lexicon拡張として別waveにする。

### wave-257追記(2026-12-27)

- adjectival false split guardをexact equality (`topic+verb == 暖かかった`) にするとbare adjectiveしか守れない。`毛布暖かかった`のようなsubject+adjectiveはsuffix matchが必要。`毛布暖`は自然なtook-time subjectになり得ないため、suffix guardの方がtruthful。
- ただしguardだけではcoverageがNoneに落ちる。pin-auditで出たfalse-duration rowsは高頻度adjective入力なので、parse可能な`短かった/高かった/近かった` targetがあるものは次waveでconversion開通し、lexicon未対応の`柔らかかった/赤かった`だけhonest-Noneに残すのがよい。

### wave-258追記(2026-12-27)

- false-memory guard後のpin migrationでは、単にrowを消す前にconversion parityを確認する。`短かった/高かった/近かった`は既にparseできるので、guardでNone化した高頻度inputsをtruthful conversionで開通できる。
- implicit noun insertionは避ける。`タクシーたかかった`を`タクシー代が高かった`にすると自然だが`代`を足すため、今回は硬さを残して`タクシーが高かった`に寄せた。

### wave-259追記(2026-12-27)

- `わすれた→忘れた`のshort conversionはobject topicをhhのまま残すだけでなく、`きょうかしょ`のようなleading-time nounを`今日かしょ`に誤segmentationさせる。exact keyがあってもshort conversionより後ならdeadなので、post-conversion intermediate (`きょうかしょ忘れた`) を見る必要がある。
- forgotten-objectのorthography修復は意味選択ではなくquery reachability repairだが、`しりょう`のようなtrue homophoneには使えない。`忘れた`文脈でも資料/飼料/試料は一意でない。
- 場所noun+objectのbare compound (`コンビニポイントカード`) を`場所で忘れた`にするのはlocation strengthening。explicit `で`がある場合だけlocationを維持し、bareはpossession/attribute readingに寄せる。

### wave-260追記(2026-12-27)

- `長かった`系はfalse durationをguardするだけではquery reachabilityが残る。`残業長かった`のようなparse成功だがhh/particle-drop echoはcorrupt memoryではないものの、kanji queryから辿れない。conversion parityがあるadjectiveでは、curated subjectのscript/particle normalizationを別waveとして行う。
- `Xが長かった`にimplicit duration nounを足さないこと。`バスが長かった`を`バスの乗車時間が長かった`へ変換するとstrengtheningになる。入力subjectを保つ正規化に限定する。

### wave-261追記(2026-12-27)

- `はらった→払った`はparse成功でもobject topicがhhのまま残り、query reachabilityが落ちる。payment nounは一意性が高いので、conversion parityとcommitted exact targetがあるものはpost-conversion intermediateで正規化できる。
- `コンビニ現金払った`のようなbare compoundを`コンビニで現金で払った`へ直すのは一般place inferenceとしては危険だが、committed exact conversionが既に同じtargetを持つ場合はreactivationであり新しい意味仮定ではない。

### wave-262追記(2026-12-27)

- `がこわれた→が壊れた`はparse成功してもhh subject echoになりやすい。artifact nounのscript normalizationは意味選択ではなくquery reachability repairとして安全だが、script variant (`カバン/鞄`) は既存committed exact conversion側に合わせること。勝手に全局統一すると別のpinを壊す。
- 長いcompound noun (`腕時計`) はhhのままだとparserが後方`どけい`だけをtopicに誤segmentationすることがある。単なる表記揺れ修理に見えてもsevere parse corruptionを防ぐ価値がある。

### wave-263追記(2026-12-27)

- purchase `Xをかった`はparse成功でもobject scriptがhhのまま残る巨大なquery-reachability gapだった。targetがcanonicalize-stableかつparseするものに限り、post-conversion intermediate (`hhを買った`) をキーにできる。
- dead exact conversionがあるだけではreactivate理由にならない。`のり`（糊/海苔）や`マック`（Mac/マクドナルド）のようにscript conversion自体がsense selectionになるtrue homophoneは、committed keyがあってもbehaviorを変えずに不採用とする。
- venue/product compoundのlong noun (`ドラッグストア`, `イヤーマフ`) はparserのsuffix segmentationを防ぐため、単なる表記正規化以上に重要。

### wave-264追記(2026-12-27)

- collision scanでは`pe` (target parse)だけでなく`pg` (input parse)も見ること。`しゅうでんにのった`はtarget自体は正しいが、input parse topicが`ん`になるsevere corruptionで、単なる表記揺れより優先度が高い。
- exact conversionのtargetがやや硬くても、新規意味推論でない限り「committed targetへ到達させるrepair」と「意味改善」は分ける。逆に`サウナでととに乗った`のようにtarget自体が不自然なものはreactivateしない。
- scan targetのundercanonicalizationをそのまま写さない。`ポイントをためた`はgeneric conversionが既に`貯めた`を作るなら、conversion parityを確認した上でcanonical側へ寄せる。

### wave-265追記(2026-12-27)

- increase `ふえた`系もparse成功とquery reachabilityは別問題。`X増えた`がparseしていても、hh topicのままではkanji queryに届かない。conversion targetがparseするならscript/particle normalizationを行う。
- SNS follower compoundは`インスタふぉろわー`のようなbare compoundでもcommitted targetが`インスタのフォロワー`を持つ場合だけ`の`補修できる。汎用possessive inferenceへ広げない。

### wave-266追記(2026-12-27)

- found `みつかった`系はobjectが高頻度artifactならhomophone riskが低く、script/particle normalizationの収穫が大きい。ただし`いい曲`のようなmodifier付きでも評価語を解釈せず、入力surfaceを保持するだけに留める。

### wave-267追記(2026-12-27)

- evaluative adjectiveのrepairはadjectiveごとにsubject classをcurateする。`冷たかった`の身体/物、`辛かった`の労苦、`簡単だった`の課題/game、`大変だった`の作業は混ぜず、semantic noiseを作らない。
- scan targetがzero-particleでも、explicit particle targetがparseできるならcanonical sideへ寄せてよい。ただしtime normalization (`きのう→昨日`) が効かないframeではfixtureを`昨日`にせず、現行frameの出力をpinする。
- `しりょう`のようなtrue homophoneはadjective contextでも自然なreadingが強くても、完全な一意性がなければreactivateしない。
- 汎用topic_eval time canonicalizationはprototype済みだが、既存pinの約10% (2895 rows) を書き換えるmass migrationになる。curated conversion側で必要なtime repairを行い、global parser変更は別arcとして慎重に扱うこと。
- `かぜつらかった`は風邪/風の真のhomophone ambiguityがある。`辛かった`文脈でも風の辛さは成立するので風邪へ寄せてはいけない。`冷たかった`では風邪readingが非自然的なので風へ寄せられる。

### wave-268追記(2026-12-27)

- scan targetがあるだけではsubject inferenceを採用しない。`いぬえさたべすぎた`は犬subjectが自然でも、日本語surfaceはobject readingを持つ。subjectを足すconversionはstrengtheningなので除外する。
- venue/event noun + `食べすぎた`はobject false memoryになりやすい。`バイキング`/`食べ放題`のようにevent自体を食べるreadingがnonsenseな場合は`で` frameへのrepairがtruth improvementになる。
- 既にcanonicalでparseする入力を、committed exact conversionがあるだけで粗いtargetへ寄せてはいけない。`授業中に`を`授業で`にすると情報損失なのでbehavior維持が正しい。

### wave-269追記(2026-12-27)

- `X入った`では対象のontological roleを先に分類すること。bath/room/serviceはhuman subjectのentry、moneyはarrival、virus/crackはinvasion/formationで同じ`入った`でもframeが違う。vehicle/parkingのようにtransitive `入れた` readingが絡むものはstrengtheningなので触らない。
- bare event + `遅れた`は「イベントが遅れた」と「自分がイベントに遅れた」のambiguous axisがある。explicit `に`またはdelivery/service subjectがない限り`に遅れた`へ寄せない。
- compound source (`窓から`) はexplicitなら維持、bareならinsertしない。wave-247の`すきま風`方針をcollision scan targetより優先する。

### wave-270追記(2026-12-27)

- `X負けた`はgame ontologyでcaseが分かれる。platform/game titleは`で負けた`、match/opponent/eventは`に負けた`。particle-present入力だけでなくbare入力も、nounが一意にgame titleならframe repairできる。

### wave-271追記(2026-12-27)

- `登録`は`を/に` direction ambiguityがあるため generic repair禁止。explicit object、explicit service destination、またはcompound分解でplatformをdropしない場合だけ個別に扱う。

### wave-272追記(2026-12-27)

- `Xゲームした`の`ゲームをした` normalizationはcompoundにも波及し得る。`レトロゲーム/クレーンゲーム/フレンドとゲーム`への波及はtruth improvementだったが、pin migration時にscan外副作用として個別確認すること。
- `動物 + 餌 + あげた`は`食べすぎた`と違い、recipient frameが強い。`あげる`はrecipientを要求するためbare compoundの`に` repairは比較的安全だが、病院への移送(`連れて行った`)のような省略動詞insertは別扱いで禁止。
- target parseがinputと同じsurfaceへcanonicalizeする場合（`奥さん/風邪`）は、見た目のorthography差があってもmemory改善はない。scan collisionだけを根拠にconversionを足さない。

### wave-273追記(2026-12-27)

- SNS platform + `投稿した`はbareでもplatform readingが強く、`Xを投稿した`はinverse false object。object insertionではなく`に投稿した`へのframe repairを優先する。
- 人 noun + `ガッカリした`はsubject readingとtarget readingが両立する。`上司ガッカリした`のような人 nounでは`に`をinsertしない。非人間/イベント nounだけframe repairできる。
- `りょこうに`のような長音+助詞境界は`うに` conversionを埋め込み発火させる。short food noun conversionのnegative lookahead/lookbehindだけでなく、pin-auditでの実入力確認が必要。

### wave-274/275追記(2026-12-27)

- fresh collision scanからlong-tail rowsを採る場合でも、count-2 groupを自動採用してはいけない。`かみ→髪`のようなtrue homophoneと`めん`のようなembedded short nounは個別に落とす。
- `めん`のような短いobject noun conversionはcompound noun末尾と一体化する。pin-auditで`そうめん→そう麺`型を検出したら部分修復せず、unsafe key自体を外す方が安全。
- scan targetと現行挙動が違っても、現行が情報を多く保つ場合は逆流させない。例: `YouTubeでチャンネル登録した`を`チャンネル登録した`へ戻さない。
- first-person diary memoryでは盗難victim frame `Xを盗まれた`はbare `X盗まれた`の意図を保存するが、これをgeneral victim-frame insertion ruleに広げない。

### wave-276追記(2026-12-27)

- fresh collision scanはlandingのたび縮小するので、古いscanで次waveを作らず再生成すること。wave-276 isoでdiff_event 488→63まで減った。
- count-1 rowsは自動採用しない。true homophone、compound/relation ambiguity、register lowering、target情報損失、go→enter strengtheningを手動除外した残りだけ採用する。
- scan差分は自然入力probeで確認すること。scan harness上のintermediate collisionでも、自然入力が既に正しいtargetへ到達するならrepair不要（例: `ゆにくろでかった`は既に`ユニクロで買った`）。
- scan targetより現行が情報を多く保つ場合は逆流させない。引き続きconversion parityとtruthfulnessを優先する。

### wave-277追記(2026-12-27)

- quantity/adverb先頭分割はlexicalized compoundを盗り得る。`一番くじ`のようにcompound readingが圧倒的なものは、広いpostprocessではなくquantity core側のexact lookaheadでguardする。genuine adverb `一番本を読んだ`と逆順`くじを一番引いた`を両方pinすること。
- conversion corruptionをguardした結果がhonest-Noneになっても、それは失敗ではない。`ととのった`のようにkanji target自体がparseしないuniform gapへparaphrase conversionで無理に開通させるとstrengtheningになる。
- scan差分を採用する前にnatural inputをprobeする一方で、scanに出ないcompound collision (`一番くじ`) もfixture外の高頻度語から能動的にprobeする価値がある。

### wave-278追記(2026-12-27)

- quantity compound guardは`一番搾り`/`一番線`のようにcompound readingが圧倒的で、かつ`を/に` particle constructionが明確なものだけexact lookaheadへ足す。`一番茶`のようにadverbial readingが残る語や、住所/地名になり得る`一番町/一番地/一番館`は採用しない。
- double-quantity edge (`一番搾りを一番飲んだ`) と逆順 (`しぼりをいちばん飲んだ`) をpinに入れると、lookaheadがcompound全体を盗っていないか確認しやすい。
- `家賃が遅れた`/`公園で桜が咲いた`のような修復は、parserがcompound nounを誤分割している場合のframe-specific repairに限定する。汎用のsubject/location inferenceへ拡張しない。
- `熊手`や`マッチングアプリ`のような長い季節/サービスcompoundは、単なる表記揺れではなくparser suffix segmentationを防ぐrepairになることがある。

### wave-279追記(2026-12-27)

- fuzzy holiday stripは「休暇そのもののtransition」(`X休みに入った`/`連休が始まった`/`年末年始が終わった`) と「休暇中の行為」(`夏休みに映画を見た`) を分けること。後者のstripは維持し、前者だけframe-specificにguardする。
- holiday transitionのexplicit `が` formはbare formよりconversion coverageが逆に欠けていることがある。bare `GWはじまった`が既に開通していても`GWがはじまった`をprobeすること。
- `一番乗り`/`一番風呂`は`一番くじ`型のquantity lookaheadへ追加してよいが、`一番茶`のようなadverbial readingが残る語は追加しない。
- uppercase `GW`と`ゴールデンウィーク`は別key。lowercase `gw`を無検証でbrand conversionへ寄せない。

### wave-280追記(2026-12-27)

- nature/season statusはgeneric intransitive tableへ足さず、subject×action curated frameにする。`吹いた`/`散った`のような動詞はbare actionや無関係subjectへ波及しやすい。
- `夜が明けた`はdaypart stripとdelimiterless daypart rejectionの両方に引っかかる。exemptはexactな夜明けframeだけに絞り、一般的な`Xが`例外へ広げないこと。
- `雪がとけた`系は`解けた`ではなく`溶けた`。`雪解け`nounと動詞`溶ける`を混同しない。既存keyの意味修正はin-place rewriteし、pin migrationを行う。
- conversion targetがparseしなかったnominalization (`台風の上陸があった`) より、exact inputをparseできるframeを作る方がtruthful echoとして良い。旧conversionはremove/neutralizeしてよい。
- canonicalizeへloop内regexを足すとき、fast-canonicalizerがreplacement callableをreplayするためlambda loop captureに注意。`lambda m, kd=kanji_daypart: ...`のようにdefault bindしないと全opが最終loop値でreplayされる。

### wave-281追記(2026-12-27)

- hh daypart conversionはcanonicalize末尾に置くこと。早段に置くと`ひるね→昼寝`のような高precision compound conversionを先取りし、既存correct parseを退行させる。conversionは原則としてcompound/orthography repairより後で評価する。
- fast-canonicalizer下でloop内regex replacementを使わない。lambda captureで全opが最終loop値になる事故があった。single regex + stable mapか、loopするならdefault bind必須。
- `EVENT_TIME_PATTERN`のような巨大optional patternをregex先頭で毎回試すとCPUコストが倍化する。`^(.{0,30}?)`でdaypart候補まで進ませ、replacement内でfullmatch検証する方がfast/reference一致を保ったまま速い。
- `あさ風呂→朝風呂`のような短いsubstring repairは`風呂敷`系へ埋め込み得る。朝風呂を改善したくてもcontextつきregexかexact form限定にすること。
- `よるみたい`はnight-like / want-to-watchの真のambiguity。daypart collocateへ`みた`を入れる場合は`みた(?!い)`で除外しないとfalse openingになる。

### wave-282追記(2026-12-27)

- delimiterless daypartを開く前に、 longstanding deliberate None pins (`daypart_compound_ambiguous_rejected`, `daypart_write_rejected`) を必ず検索すること。`昨日朝食べた`系はmeal compound ambiguityで意図的にNoneであり、truthfulに見えるopeningでもmigrationしてはいけない。
- compound guardに`startswith(DAYPART_COMPOUND_OBJECTS)`をそのまま使わない。`夜風呂`は`夜風` prefixで過剰guardされ、`朝食べた`は`朝食` prefixで時間readingまで潰れる。`lexical_daypart_compound` + non-canonical formだけのsmall targeted guardにする。
- `はしった`は`は/しった`へ再分割すると`知った`になり、`しったこと` embeddingもある。daypart直後でも無検証で`走った`へ寄せない。`はなした`/`はたらいた`は競合が弱いが、同型collisionとして個別判断する。
- hhとkanjiでambiguityが変わる。`きのうよるたべた`はhhなので開通してよいが、kanji `昨日夜食べた`は`夜食` compound pinがあるため開かない、という非対称があり得る。

### wave-283追記(2026-12-27)

- chain内intermediateは「最初のsurface」ではなく「conversion後のsurface」へkeyを当てること。`よるはなした`はまず`夜はなした`になるため、bare hh keyではなく`夜はなした→夜話した`のexact repairが必要だった。
- ただしintermediate repairはexact daypart contextに限定する。`はなした→話した`や`はたらいた→働いた`を広く足すと、将来のcompound/助詞境界で不可視の副作用になる。
- `はしった`は`は/しった`で`知った`に再分割でき、`しったこと` embeddingもある。`はなした`/`はたらいた`より競合が強いので、同じ見た目でも同じ判断をしない。
- no-prefix daypart repairをscanするとき、date prefix付きは前waveで開通済みでdiffが出ないことがある。targeted scanのdiff数だけでcoverageを評価せず、positive rowsを直接pinする。

### wave-284追記(2026-12-27)

- daypart weakeningはpositive occurrenceでのみ成立する。`夜勉強しなかった→今日勉強しなかった`はstrengtheningであり、negative/desire tail (`たい/なかった/ません/ない`) があるときはconversion側でdropを止めること。
- collocateがnoun (`映画`/`勉強`) の場合、nonoccurrence markerはcollocate直後ではなくclause後方に出る (`夜映画を見たい`)。collocate endだけを見るguardは不足なので、daypart以降のtailを見る必要がある。
- first-person explicit subjectはthird-personと同じdropをすると既存の`今日`解釈を失う。no-prefixではhh daypartをkanjiへ寄せるだけにし、date prefix付きだけdropするadaptive repairが必要。
- 複数のfixed negative lookbehindをregex本体へ並べるとcanonicalizeが約2倍遅くなる。subject種別判定はreplacement時に`match.string[:match.start()]`を見る方がfast/reference一致と速度を両立しやすい。
- subject-adjacent regexでもcompound guardをsentence-initial側と二重管理している。guardを変えるときは両方を同時に直さないと片側だけcompoundを潰す。

### wave-285追記(2026-12-27)

- bare daypart parser stripにもwave-284と同じnonoccurrence guardが必要。conversion側だけでは`夜勉強しなかった→今日勉強しなかった`を止められない。
- parser guardは`lexical_daypart_compound`除外より内側に置くこと。外側に置くと`昼寝しなかった`や`朝食食べなかった`のcompound negativeを既存pinに反して潰す。
- negative time weakeningはbare daypartだけでなくlexical time (`今夜/昨晩/夕べ`) にも残っている。次に直すときはpositive/desireとnegativeを分け、desireのexact memoryを巻き込まないこと。

### wave-286追記(2026-12-27)

- `lexical_daypart_compound`型のguardをbenchmarkするときは、guardが実際に発火するpositive control (`友達が夜映画を見た`) を測ること。wave-284のrepresentative inputsはguard非発火で0.15msに見えたが、発火入力は43-45msだった。
- Pythonのnested generatorで`topic+action`を総当たりする判定は、数百×数千規模になるとcanonicalize実用性を壊す。意味がpure prefix membershipなら、restを一度切り出してfirst-character bucket/cache化できる。
- lexical time negativeは`今夜/昨夜`自体だけでなく、explicit subject後 (`私は今夜…`) にも同じstrengthening経路がある。time strip guardはsubject位置を含めてprobeすること。

### wave-287追記(2026-12-27)

- sentence-initial person+ものobject-additive/subject-additive判定は、後方にexplicit object `を` があるかで行う。`母も映画を見た`はsubject-additive、`パンも食べた`はobject-additive。explicit `を`がないbare activityはambiguityが残るので同じrewriteへ入れないこと。
- additive particle dropはnegative/desireでもcore propositionが保たれるか個別確認すること。`母も映画を見なかった`は「母が見なかった」をentailするが、frame固有のnegative scope設計（dateless explicit-subject negative rejection）とは独立。

### wave-288追記(2026-12-27)

- companion lexiconへperson nounを足すときは、shorter overlapping entries (`母` vs `母親`) によるpartial strip corruptionを必ずprobeすること。`母親と食べた→母を親と食べた`型はsurfaceが自然に見えないため特に重症。
- `ママ友`のようなlonger derived relationが既にある場合、direct particle frameではregex backtrackingで長い語が選ばれるが、fixtureで退化していないことをpinする。

### wave-289追記(2026-12-27)

- hh parent subject conversionはglobalに行わない。`ちち`は身体部位、`ははは`は笑声collisionがあるため、後方にexplicit object `を` があるtransitive contextだけに限定する。object-first (`映画をははが見た`) はprefix条件で弾く。
- additive `ははも…を` はwave-287のperson+も変換が先に`ははが`へ寄せ、その後hh parent conversionが効くchainになっている。順序依存なので片方だけ移動しないこと。
- 既存pinがmalformed (`昨日がプレゼントを喜んだ`) またはhalf-converted (`プレゼントをちちが喜んだ`) なとき、candidate outputがfixture expectationと同じではなく明確に正しい場合はimprovement migrationする。今回2件。

### wave-290追記(2026-12-27)

- `X上がった` lexical activityをconversionするとき、literal intermediate `X上がった`で止めるとintransitive parserが`Xが上がった`にinversionする。targetがparseするなら`Xから出た`まで一気に寄せ、旧keyはappend overrideではなくin-place rewriteする。
- hh入力はgeneric `ふろ→風呂` conversionで先にkanji化される。`ふろあがった`のraw keyはdeadになりやすいので、post-conversion intermediate (`風呂あがった`) にkeyを当てること。`からあがった→から上がった`が下游にある場合も、その下游surfaceへin-place keyする。

### wave-291追記(2026-12-27)

- `まま`のcompanion/recipient conversionはglobal substringで行わない。`思うままに`のようなadverbial state readingがあるため、sentence-initial/time-prefix/explicit-subject prefixにanchorする。`とも`は`ママ友` collisionがあるのでparticle conversionから外す。
- corruption probeはpositive repairだけでなく malformed output (`ままとに出かけた`) とfalse achievement (`まに間に合った`) をfixture scanで確認すること。surfaceが自然に見えるfalse achievementは特に重症。

### wave-292追記(2026-12-27)

- 同型inversionへ拡張するときも、過去のskip理由をtarget単位で読み直すこと。wave-131が禁じたのは`ゆあがった→湯上がった`のliteral targetで、`湯から出た`への修復は別設計。ただしnegative/desire/futureとexplicit `が` subjectは開けない。
- `Xから上がった`はparserが`Xからが上がった`へinversionし得る。source-movement compoundも`Xから出た`へ直接寄せ、literal intermediateで止めないこと。

### wave-293追記(2026-12-27)

- object-insertion conversionはnoun semanticsだけでなくrole prefixまで見ること。`ゲロ吐いた→ゲロを吐いた`はbare/time/subject位置ではobject omissionだが、`猫ゲロ吐いた`では猫がsubjectであり、`猫ゲロを吐いた`は意味破壊になる。
- curated animate prefixをconversion対象に含めるなら、単に変換を許可せずexplicit `が` subjectへrewriteし、targetが実際にparseすることを確認する。topic surface (`うちの猫は`) はtargetがparseしない場合`が`へ正規化する必要がある。

### wave-294追記(2026-12-27)

- clothing+tool compound inversionはliteral noun compound (`シャツアイロン`) で止めず、tool/object roleがparseするsurface (`アイロンをシャツにかけた`) まで寄せる。hh入力はcanonicalize後のintermediateへkeyを当てる。
- duplicate stale fixture pinは両方直す。片方だけimprovement migrationするとpin-auditが残りのduplicateをregressionとして報告する。


### wave-295追記(2026-12-27)

- semantic compatibility repairはfalse frameを保存するよりgeneric verbへ弱めることがある。`シャツはいた→シャツを履いた`はobject omissionとして開通するが、stored memoryの lexical frameがfalseなので`シャツを身につけた`へ寄せる。correct lower-body/vehicle `履いた`は残す。
- exact correct inputを壊すconversion (`コートを着た→コートを履いた`) はcoverage維持より削除を優先する。improvement migrationはfixture expectationが明確にwrong frameのときだけ。


### wave-296追記(2026-12-27)

- impossible frameの防御はissue-#13どおりparse層のframe-specific guardへ寄せる。`履いた`は下半身/車両部品では成立するため、object semanticsを見ないblanket guardは禁止。`タイヤ/スタッドレス/チェーン`は必ずpositive controlに残す。
- giant positive fixtureはNoneを表現できない。nonsense memoryを期待するpositive rowは、pinを残すために無理に残さず削除し、別game rowでhonest-Noneをpinする。


### wave-297追記(2026-12-27)

- exact conversionの削除は失敗ではなく、false homophone resolutionを残すより安全な修復である。positive fixtureがNoneを表現できない場合はstale positive rowを消し、honest-Noneをgame rowでpinする。
- `はった`は`貼った/張った/走った/入った`等のcollisionがあり、単語辞書なしでsense-selectionしない。paste-attach lexicon以外はconservativeに落とす。


### wave-298追記(2026-12-27)

- relative-clause inversion guardを緩めるときはguard自体を弱めず、false triggerとなるclosed lexical nounだけmaskする。`雪だるま/くだもの`の`だ/た`は語彙内部であり、動詞ではない。`母が作った雪だるま`は動詞が残るのでmask後もrejectされなければならない。
- script normalization (`ゆきだるま→雪だるま`) を入れるとraw hh keyはdeadになる。downstream keyはpost-conversion intermediateへin-place rewriteし、append overrideで逃げない。

### wave-299追記(2026-12-27)

- canonicalizeはappend-only/position-dependentなので、early exact keyとlate exact keyは役割が違う。generic insertion前のkeyはalready-explicit input用、insertion後のkeyはbare-derived intermediate用。late keyをraw inputのまま残すとdeadになる。
- `parse_event_write(canonicalize(x))`のgame/fixturescanはproduction pathではない。新規rowsは`parse_event_write(inp)`を直接probeし、少なくとも代表例はcanonicalize intermediateも記録する。

### wave-300追記(2026-12-27)

- `にあった`のmeeting conversionはmisfortune nounsを除外する。`事故にあった`はexperiencer frameで、`事故に会った`はfalse personification。逆に`友達にあった`はmeeting conversionを維持する。
- wh conversionが漢字境界を跨ぐことがある。`お小遣いつかった`は`いつかった`を含むため`お小遣いつ買った`へcorruptする。uncorrupted keyだけでなくpost-corruption intermediateもrepair対象にする。
- generic suffix conversionはlexical verb endingを見ること。`温もった`は`持った`ではない。negative lookbehindでlexical exceptionを足し、exact positive controls (`鞄を持った`, snow `積もった`) をpinする。

### wave-301追記(2026-12-27)

- conversion targetそのもののmalformed Japanese (`痛いかった`) は定期的にscanする。sourceがtargetのsubstringだとdouble-canonicalizeで`痛いかったかった`まで進み、fixturescanのold canon側にだけ重症が見える。


### wave-302追記(2026-12-27)

- conversion targetがparseableかを`parse_event_write_impl(target)`だけで判断してはいけない。time+に retryやtime canonicalizationを含むproduction coreでprobeする。逆にfixturescanがdouble-canonicalizeしているとdead chainを検出できないため、direct scanも併用する。
- chain repairは「source keyを足す」ではなく、targetを最終parseable surfaceへin-place rewriteする方が安全なことがある。intermediate targetがparser unsupported (`ストレスが取れた`) なら、実質dead keyである。


### wave-303追記(2026-12-27)

- post-time `は` stripをbroad lookaheadで止めてはいけない。`昨日は映画を見た`のtopic markerと、`はさみ`の語頭は同じsurfaceに見える。safe repairはaction/context-specificにcanonical non-`は` surface (`ハサミ/ハタキ/歯医者`) へ寄せること。
- truncated fixture expectation (`昨日たきを使った`, `昨日さみを買った`) はpinとして守るものではなくwrite-ack lyingの証拠。candidate outputが明確に正しい場合はimprovement migrationする。
- mixed hh conversion keyはgeneric orthography後のsourceへin-place rewriteする。`はいしゃをよやくした` keyは`よやく→予約`後にはdeadであり、`はいしゃを予約した`をkeyにしなければproductionで効かない。


### wave-304追記(2026-12-27)

- particle-initial noun conversionはleft-contextだけでなくright-context lexical boundaryを見ること。`にく`はmeat nounだが、`にくすり`はrecipient particle `に`+`くすり`の可能性が高く、`肉すり`はlive nounではない。`(?!すり)`のような狭いright guardで既存exact keyがliveになることがある。
- 1行のgeneric regex guardでsevere corruptionが消えても、残る表面がcorrect canonical surfaceとは限らない。fixture diffが小さいときはnatural input probeで「正しいか」だけでなく「まだhh/role崩れか」を分けること。


### wave-305追記(2026-12-27)

- `Xかった→Xで買った`を採用したvenueは、対応する`Xかってきた`も必ずprobeする。`Xを買ってきた`へ寄せると「店そのものを買った」false-role memoryになる。kanji `Xで買ってきた`はparserが`Xで買った`へtruthful weakeningできるため、parser拡張なしでin-place repairできる。
- shorthand venueとobject purchaseを分けるregressionには両方のpositive controlを入れること。`くすり/きっぷ`はobject purchase側のcontrolとして残す。


### wave-306追記(2026-12-27)

- venue shorthandのverb parityは`かった/かってきた`だけでなく`そろえた`もprobeすること。`Xを揃えた`はstore自体を整列させたfalse-roleになりやすい。exact `Xで揃えた`がunsupportedなら、`Xで買った`への inferenceを足さずunsafe conversion pruningでhonest-Noneへ落とす。
- service-use (`コンビニを使った`) はvalid frameなのでvenueだからといって一律にobject guardしない。

### wave-307追記(2026-12-27)

- impossible surfaceを見つけたら「conversionで意味を直せるか」「canonicalize-unchanged pinがあるか」を先に分ける。pinがある入力はconversionで上書きせず、parse層のframe-specific guardでhonest-Noneへ落とす。
- bare shorthand conversionはexplicit particle直後でfireさせない。`のりまちがえた`のbare-default train補完は、`バスにのりまちがえた`へ`電車を`を挿入するとsevere role corruptionになる。
- negative/polite variantsを同時probeすること。`はいらなかった`だけ直して`はいりませんでした`を見ないと同型の`にをいりませんでした`が残る。


### wave-308追記(2026-12-27)

- seasonal matrixはnoun×verbのcross-productでsevere role noiseが残る。`かった`はpurchase可能objectか、`いった`はdestinationとして自然か、`かりた`はrental objectか、`あるいた`はwalkable location/objectかを個別に分類する。迷うimplicit-object insertionはconversion lineを消してhonest-Noneにする。
- conversion pruningとparser guardを混同しない。explicit `ゲレンデを借りた`のような稀だが可能な文を禁止する必要はない。問題なのは shorthand `ゲレンデかりた` からそのreadingを一意に補うconversionである。
- `Xかった`の省略object補完はnoun自体がticket/objectを一意に示す場合だけ。bare `リフト`はski以外のmeaningがあり`リフト券`へ推論しない。`リフト券かった`はobjectが明示なので`リフト券を買った`にできる。


### wave-309追記(2026-12-27)

- compound keyを消してもshorter suffix keyが残ることがある。`住宅ローン控除いった`は`控除いった→控除に行った`で corruptionが再発した。prune後はsuffix chain probeを必ず行う。
- object+`でた`は`Xに出た`(attend)ではなく`Xが出た`(issued/appeared)がobject nounでは高確率。`招待状/席札/指輪`はattendance conversionを削らずsubject roleへin-place repairできる。
- procedure/status nounは`集めた`のobjectにしない。実際にcollectableなのは`レシートの束/領収書の束`などのphysical document nounだけ。


### wave-310追記(2026-12-27)

- numeric quantity + unitが語頭に見えるときでも、closed lexical nounならquantity splitをmaskできる。`万歩計`は`万歩`+`計`ではなくone nounなので、quantity coreのnegative lookaheadで守る。汎用tokenization根治はしない。
- measurement matrixは「そのものが測れるscalarか」を分ける。`体脂肪/血圧/体温/体重`は測れるが、`散歩/ラジオ体操/検査結果/万歩計`は測る対象が一意でない。
- `結果いった`のようなshort suffix keyは複数compoundのcorruption sourceになる。compoundを消すだけでなくsuffix chainをprobeし、意味的に目的地にならないならsuffix自体を消す。


### wave-311追記(2026-12-27)

- object+`でた` doctrineにはmedia appearance例外がある。`卒業アルバムに出た`は「アルバムに登場した」で自然なので、`Xが出た`へ一律repairしてはいけない。`卒業証書`のようにappearance readingがないobjectだけissuance `が出た`へ寄せる。
- 不自然さとnon-unique inferenceを混同しない。`Xで泣いた`はemotional/causal adjunctとして成立するなら残す。pruneするのはrole自体が不可能か、particle補完が一意でない場合に限る。
- positive fixture rowを固定4スペース前提のregexで消すと、8スペース行では先頭4スペースが残り、次行のindentが膨らむ。fixture削除regexは`^\s*`で行全体を消すこと。


### wave-312追記(2026-12-27)

- broad orthography replacementはlexical compound内部でもfireする。`まど→窓`のような高頻度変換を直すときは、inverse patch (`紅窓んな…`) を足すより、狭いlexical boundary mask (`まど(?!んな)`) でsource chain自体を正しく保つこと。
- `Xなかった→Xを買った`はnegative-ending ambiguityがあるため採用しない。`紅まどんなかった`は`紅まどんなを買った`へ推測せずhonest-Noneを維持する。
- fixture scanはpurchase-like exact conversionからcorrect explicit inputを逆生成すると、topicだけが壊れてsurfaceが変わらないwrite-ack lyingを見落とす。`parse_event_write`のtopic tupleも見ること。


### wave-313追記(2026-12-27)

- surfaceが正しくてもtopicが壊れていればwrite-ack lying。fixture rowのsurface一致だけでなく、少なくとも新規gameでは`parse_event_write`のtopic tupleもassertすること。
- post-time `は` stripのclosed lexical repairは、orthography conversionへ寄せずsentinel maskでも実装できる。maskはparse内部だけで、stored surfaceへrestoreする。 broad lookaheadは依然禁止。
- trailing/leading particle stripは「exact lexical nounだけ例外」にする。`せとか`例外は`せとかとか`のouter `とか` stripを妨げない。
- brand noun内部のparticle-like文字 (`写ルンです`の`で`) はplace captureとte-chain guardの両方でcorruptする。片方だけ直すとhonest-None化するので両方probeする。


### wave-314追記(2026-12-27)

- initial-は nounとleading-の nounはclosed lexical listを少しずつ拡張できるが、semantic noiseな noun (`はたち`) をmaskで「正しく」開通させてはいけない。mask前にrole自体がtruthfulかを見る。
- ambiguous `Xとった→Xを撮った`はclothing/objectでは`取った` readingがあり得るためpruneする。explicit `Xを撮った`は残る。
- place名compound (`のぼりべつ→登別`) とlexical noun (`のぼり`) が衝突しても、postprocess例外がexact topicならplace conversionには影響しない。control rowを残すこと。


### wave-315追記(2026-12-27)

- `Xとった→Xを撮った`はeventなら一意化できる場合があるが、clothing/objectでは`取った` readingが残る。nounのcategoryを見て分けること。
- age transition (`二十歳になった`) とage nounのevent/object role (`二十歳に行った`, `二十歳を撮った`) は混ぜない。前者だけを残す。
- shorthandをpruneしてもexplicit correct inputがparseできるかを必ずcontrolに入れる。今回`昨日振り袖を撮った`/`昨日スーツを撮った`は残る。


### wave-316〜318追記(2026-12-27)

- tournament noun + `かった`で`Xが勝った`は不可能subject。ただし`母校/チーム`のようなmetonymic winnerは例外になり得る。`大会に勝った`と`大会で勝った`が非一意ならshorthandはpruneし、explicit formに任せる。
- animal noun + `いった`をpruneするときは`犬いった`/`猫いった`の短いsuffix keyも必ずprobeする。compoundだけ消すとsuffix chainで復活する。
- `Xかった→Xで買った`はstore/stall-like venue限定。ceremony/class/partyではcommerceがinherentでないためpruneするが、festivalや物販は残す。explicit `Xで買った`はprune対象ではない。


### wave-319追記(2026-12-27)

- action/event nominal + `に行った`はpurpose/attendance readingがあり得るので、object-overlapだけでpruneしない。`スキーに行った`/`納税に行った`型は残り得る。pruneするのはplant/equipment/abstract/time/weatherなど目的語化できない nounに限定する。
- `Xとった→Xを撮った`はcamera/film/printでも`取った` readingがあるためprune。TV番組の`とった→録った`はrecording readingが一意なら残る。
- particle repairとpruneを混ぜるwaveでは、scan diffがintended rewriteだけかを件数と具体keyで確認する。wave-319では2件のみだった。


### wave-320追記(2026-12-27)

- bike-like vehicle + `はしった`は`Xを走った`ではなくinstrument `Xで走った`が一意寄せできる。ただしactivity/event noun (`マラソン`, `皇居ラン`) はrunnable objectなので混ぜない。
- ambiguous maintenance/utility vehicle (`除雪車`) はinstrument/objectどちらにも一意化できないならconversionを消してhonest-Noneにする。
- conversion repairはexplicit kanji target (`昨日Xで走った`) がparseできることを先にprobeする。targetがparseしないrepairはconversion-parity違反。


### wave-321追記(2026-12-27)

- object-overlap destination scanでは、compound削除後に必ずshort suffix keyをprobeする。`クリスマスツリーいった`を消しても`ツリーいった`が残ると復活する。一方で`スカイツリーいった`のようなlonger exact conversionが先にfireするpositive controlも確認する。
- gift/errand nounでも`お年賀/年越し`のようなaction-purpose readingが成立するものは残す。`手土産/お歳暮/お土産`は単なる物なのでpurpose化しない。
- `を見に行った`へのrepairはobject/purposeが一意でない限り足さない。pruneしてhonest-Noneにする方がfalse destinationより安全。


### wave-322追記(2026-12-27)

- activity nominal + `はしった`を`Xを走った`へ寄せない。`マラソン/皇居ラン`のようなrunnable event/courseと、`ランニング/ジョギング/サイクリング`のようなactivity自体を分ける。
- より自然な`Xをした`/`Xに行った`へrepairできるかは別問題。shorthandから一意でないなら conversionを消してhonest-Noneにする。


### wave-323追記(2026-12-27)

- adjunct key抽出ではsurface照合だけでなくindex key自体をassertする。`会社から駅`や`家から電車`のようなfused keyはquery fallbackで正しく見えることがあるが、primary/secondary indexは壊れている。
- `XからYで…`では`Xから`をsource key、`Y`をinstrument/place keyに分ける。`XからY`をone nounとして扱わない。
- movement correctionのrekey先はfinal `に/へ`直前のdestination nounだけ。source/goal segment (`Xから`/`Xまで`)を含むcomposite adjunct全体をkeyにしない。
- test harnessは途中でglobal serverをshutdownする。後半にHTTP round-tripが必要なgameを足すときはlocal serverを立てる。


### wave-324追記(2026-12-27)

- quantity/mannerはeventの属性で、adjunct nounの一部ではない。secondary key抽出では`3回電車`→`電車`、`ゆっくり計測館`→`計測館`のようにprefixを落とす。ただし空keyは作らない。
- numeric-leading nounはtokenizerなしでは一意化できない。`100円ショップ`/`3回戦`/`3回目`のようなlexical compoundはclosed head guardで保持し、未知の同型語は残リスクとして扱う。
- `一番`は常にquantityではない。`一番くじ/一番搾り/一番乗り/一番風呂/一番線`は後続particleに関係なくlexical nounとしてmaskする。二つ目の`一番`(`一番くじを一番引いた`)はquantityとして残ることを確認する。
- adjunct surfaceが正しく見えても、fused keyはquery fallbackで隠れる。index検査ではprimary topicだけでなくrecipient/location/instrument/goalの二次keyとforbidden fused keyをassertする。


### wave-325追記(2026-12-27)

- movement regexのplace slotはquantity slotより前。`急いで`がinstrument前に来る自然順(`母と急いで電車で`)は、meaning-preservingにinstrument後ろへcommuteしないとdestination topicが`電車で駅`にfuseする。
- correction segmentationでは`急いで`をinstrument/place segmentとして数えない。`で`終わりでもpure mannerであり、数えるとsingle-instrument correctionがwhole replacementへ倒れてcompanion/destinationを落とす。
- negative movementでmanner/degree(`ゆっくり`,`急いで`等)はbare non-occurrenceをentailしない。exact scoped negative machineryがない限りhonest-Noneにし、verb-stem `行き` fallbackへ逃がさない。numeric duration/length negativeはexact scoped memoryとして残る。
- negative movement surrogateがrejectされた理由をintransitive fallbackで埋め合わせない。ただしclock-only movement(`5時に帰らなかった`)はpositive側と同じくintransitive-owned例外。
- hh negative parityを足すときは、kanji counterpartが既にmovement negativeで、かつpositiveが実際にMOVEMENT_PAST_ACTIONSにあるものだけに絞る。`食べなかった/飲まなかった`はmovement mapに混入していてもmovement actionではないので広げない。


### wave-326追記(2026-12-27)

- source stripとquantity stripはcomposeさせる。`家から3回電車で`はsource除去後にもう一度`strip_event_adjunct_quantity_prefix`を掛けないとinstrument keyが`3回電車`にfuseする。
- correctionのsame-slot照合ではquantity/mannerを落としたcore segmentを使うが、replaceは元adjunct内で行う。`3回電車で`は`電車で`として照合し、`3回バスで`へ書き換える。coreだけへreplaceするとquantityを落とす。
- `急いで`/`2時間で`/`3人で`のようなpure manner/quantity/participant segmentはreplaceable particle nounではない。`3人で`は`3人に`と違いparticipant adjunctなので`で`のときだけ除外する。
- correction inputがquantityを落としたsame nounそのもの(`2時間測光所に`→`測光所に`)なら、それはadjunct substitutionではなくquantity removal。adjunct armでpreserveせず、既存quantity add/removal machineryへ返す。このguardを外すとgame1054/1055が regressする。
- quantityless action比較はsingle-`で` fragmentに限定する。companion `と` correctionでの同時quantity omissionは既存のconservative boundaryで、広げるとgame1054が regressする。


### wave-327追記(2026-12-27)

- movement positive coverageとnegative mapは対で監査する。positive `出かけた`があってnegative `出かけなかった`がないと、negative surrogateがdrop-wo/object側へ落ち、`出を…かけなかった`に分断される。
- drop-wo negativeのcompound-steal guardは`EVENT_DROP_WO_ACTIONS`だけでなく`MOVEMENT_PAST_ACTIONS`も見る。object候補+positive actionのconcatが登録済みmovement verbならobject parseはaccidental segmentation。
- hh negativeのhomophoneはpositiveと同じ語根でも形態で変わる。`きた`/`きませんでした`は来/着 ambiguousだが、`こなかった`は`着なかった(きなかった)`と衝突しないのでcasual negativeだけ安全に開けられる。


### wave-328追記(2026-12-27)

- occurrence countはsurfaceを並べ替えずderived structureで扱う。`3回電車で`/`3回計測館で`の`3回`はadjunct nounの lexical partではなくevent quantity。`extract_adjunct_embedded_count`でcount-free adjunct identityを作る。surface normalizationへ倒すとwave-326のquantity-preserving correction orderと衝突する。
- pure movement/intransitive adjunct prefixのparseでは、末尾がparticleで終わるresidueはverbではなくadjunct continuation。`母と電車で`を`母と`+bare `電車で`と読むとmulti-adjunct movementのcount correctionが全部落ちる。
- count metadataとsurface countはcorrection後に分離し得る。rendererはmetadata countを入れる前にembedded/trailing surface countを必ず外す。外さないと`母と3回電車で駅に3回行った`の二重countになる。
- `3回戦`/`3回目`/`100円ショップ`系のlexical compoundはcount extraction禁止。`2時間`/`3人`はoccurrence countではないのでこの経路では触らない。


### wave-329追記(2026-12-27)

- count+adjunct elliptical correctionでは、new countを入れる前にtarget側のold occurrence countをadjunct embedded positionとaction prefixの両方から外す。片方だけ外すと`4回…3回見た`や`4回3回駅に行った`が化石する。
- correction inputの`Xで4回見た`では、countはaction側に見えるがadjunct identityには含めない。objectはadjunct末尾へ、movementはdestination前へ挿入する。movementで単純末尾appendするとparser canonical orderとずれる。
- time+count+adjunct correctionはdate metadata rebuild後にcountを適用する。先にold target dateへcountを書くと、rebuildで旧countへ戻るかwrong dateが残る。
- countを伴わない`いや、企画館で見た`はcount removalではなくadjunct substitutionなので旧countを保持する。count removalはquantity-only machinery側の責務。explicit countを伴う`いや、4回父と見た`はcompanionでもmodulo-count matchingしてよい。禁止されているのはcount omissionを勝手に補う側。
- transfer recipient extractionは`recipientにcount回+transfer verb`を許容する必要がある。countを挟むだけで`田中` keyが消えるとwrite-ack lying。movement rekeyでもcountをstripしてからdestination nounを取る。`4回図書館`はkeyではない。


### wave-330追記(2026-12-27)

- count correctionのadjunct照合はwhole-string equalityでは不足。inputがsingle particle segmentなら、target composite adjunct内の同じstripped slotへの一致を許可する。omitされたcompanion/locationはretractされていない。
- このmatcherはcount correction専用。adjunct substitution全体へ広げると`いや、父と見た`のようなcompanion correction意味を壊す。different slotは引き続きwave-329 substitutionかconservative fallthroughへ送る。
- count correctionがsurfaceをmigrateしなくてもよいのは、count metadata authoritative + rendererがfossil countを除去する設計が成立している間だけ。rendererを変えるときは化石countのechoを必ずprobeする。

- objectful correction inputはcomplete replacement扱いを崩さない。subset adjunct matchingはobjectless fragment / movement coreに限定し、`いや、映画を…見た`で省略されたcompanionを勝手に保持しない。


### wave-331追記(2026-12-27)

- time-shifted correction fragmentがtargetに既にあるslotだけを指す場合はsubstitutionではない。date move + optional count correctionとしてtarget surfaceを再構成し、object/companion/instrument/destinationを保持する。
- destination-only movement input (`…駅に行った`) をgeneric count+time replacementに先に処理させるとcompanion/instrumentが落ちる。destination-onlyはfragment armへ回すが、instrument/companion+destinationを明示したfull movement inputは従来のcomplete replacementへ残す。
- adjunct/location/goal extractionはcharsetに`と`を入れられないため、`おととい`直後のinstrument captureが`い電車`化する。capture前にtime prefixをoptional maskすること。surface正規化だけに依存するとcorrection-generated raw time surfaceで再発する。
- time maskをEVENT_TIME_PATTERN全体へ広げると`バレンタインコーナー`/`正月セール`のlexical headを食う。必要なのは`おととい/ことし/ちょっとまえ/ちょっと前`など`と`を含むtime語だけ。
- wave-332: event_rewrite/redate collisionは`occurrence_countless_event_key`でtime alias/count位置差を無視して判定し、same/rekey先topicにexactly-one+single-dateならre-report mergeする。これは訂正適用時限定のidentityであり、direct write dedupeやbulk dedupeに使ってはいけない。count値差はexplicit count correctionだけoverride可能で、countなしrewriteはstored total一致のみmergeする。mergeは既存surfaceを訂正surfaceへmigrateしてからtargetをexact deleteする（逆順だと両方失うrisk）。lexical count保護は`の/戦/目/め/線/り`のclosed set。direct writeのre-report count inflation、object rekey collision、count不一致pure redate collisionは未解決。
- wave-333: object/verb correctionでexplicit input timeを捨てない。object_replaceはoptional 6th fieldにinput timeを運び、so/xo verb-change armsはtimed inputを許可して`input time or target time`でsurfaceを作る。date metadataはwrite-native resolutionに任せる（旧dateで上書きしない）。negative/quantity/chain exclusionsは維持。future plan object-changeはgame1571 pinによりinput time非適用。collision count incrementとmulti-date object replacementはissue #14級の未解決。
- objectless/intransitive timed verb-changeはwave-333時点では同型残件。eval-intervened timed object scan fallbackも残件。
- wave-334 negative: objectless/intransitive timed verb-changeへのtimeless replacement license拡張は不採用。game1308が`昨日映画を見た`→`いや、先週読んだ`の原本生存をpinしており、explicit time+different bare verbはnew event readingを残すboundary。pure redateは同verb限定で従来どおり。
- wave-335: eval-intervened object correction scanでもexplicit timeを適用。scanの`not scan_time`を外し、strict register-only matcherでpolite/casual差を同一actionとして扱う。register差時はtarget quantity/adjunct位置を保って末尾bare actionだけ差し替える。exactly-one候補条件は維持。evalがobject topicを残すのでstale queryはmissingではなくunknown。
 eval-intervened cross-object verb-changeは別設計の残件。 timed inputをpositive restatement noop blockへ通すとgame1308/game1571 redateを奪うため、noopはtimeless限定。
- wave-336: eval-intervened object verb-changeは、write-adjacent evalにverb frameがないときだけeval topic配下のlatest single-`を` object eventをtargetにする。movement/intransitiveはfallback対象外。negative/quantity/chain/multi-date exclusionsは維持。eval以外のnon-event gapへは拡張しない。
 bare evalはresolver topic経由でrecencyを継承し、explicit eval topicが優先。
- wave-337: object correction scanはsame-object negative inverse candidateを検出したらabstainする。negative candidateをskipしたまま無関係positive same-action memoryへ飛ぶと、positive inverse ownershipを奪い`記事→短歌/脚本`型のobject_replace regressionになる。battery853のcorrection badbool 2はこのguardで0化。
- wave-338: eval-intervened objectless correctionはeval topic配下のlatest verb-frame eventをtargetにする。objectless input blockとobjectless adjunct fragment block限定。object/movement/intransitive cross-frameとmovement destination/object adjunct fragmentが開通。negative/quantity/timed bare verb/non-eval gapはconservative維持。
- wave-339: eval-intervened object input×movement targetはeval topic配下のlatest object/movement eventをtargetにする。intransitive targetはdirect時点でconservativeなので対象外。negative/quantity/non-eval gapは維持。
- wave-340: adjunct secondary index invariantはgame2040で常設化。delete/polarity後のprimary/secondary query一致と、chain correction後のdangling membership 0をpinする。auditは`event_compound_topics`をtrusted inputとして使うため、extraction自体のgarbage key（例:`見て電車`）は別監査が必要。
- wave-341: chain内movement cancellationは`chained_movement_clause_parts`でunadorned destination clauseだけを切り出し、残りobject chainをrecomposeしてからnegative movementをwriteする。final movement除去のte→past closureはobject chainと同じmechanical変換。前節objectをmovement adjunctとみなすmisparseは`を`含有guardでreject。movement自身にinstrument/source/companion adjunctがあるchainはunsupported。

- wave-342: chain境界のsecondary-key noiseは3点修理。`見て電車`はleading activity te-formをstripして`電車`、temporal `して/食べて/見て+から`はplace key化をreject、`から買い物/から学校`はleading `から`をstripしてmovement keyへ。複数object chainのinstrumentはambiguityがあるためextractしない。chain final `入った`のみdestination extractionへ追加。`行ってきて` compound continuativeはwave-341 cancellationで誤切断せず、extraction側でも`きて本`ではなく`本`へindex。activity lexicon外の`浴びてから`もtemporal chain noiseとしてreject。
- wave-343: adjunct付きchain movement cancellationを開通。`電車で/家から/母と`はmovement除去spanに含め、object clauseだけをrecomposeする。`家から計測館`はsource+destinationへ分離し、`見て家`を`家`へrepair。quantity入りmovement adjunct cancellationはunsupported。
- wave-344: quantity/manner付きmovement chainはsurface verbatimを保ち、primary/secondary keyだけ`3回計測館`→`計測館`へstripする。`急いで`はinstrumentではなくpure manner。`100円のショップ`等のnumeric+`の` attributive nounはstripしない。quantity-bearing movement cancellationとquantity-before-companion語順はunsupported。
- wave-345: chain final movement destination extractionをsafe movement subsetへ拡張。`着いた/戻った/寄った/通った/登った`、polite `向かいました`、漢字`出掛け`、casual dictionary future stemをsecondary keyへ届ける。parse/correctionは不変で、`乗った/会った/出なかった`は対象外。
- wave-346: movement negative symmetryへ`戻らなかった/通わなかった/登らなかった`（polite含む）を追加。direct negative writeとpositive→negative correctionが開通。`出なかった`はappearance/exit ambiguityで保守的、potential/quantity cancellationは対象外。
- wave-347: chain movement participant extractionへ`乗った/会った/出た`を追加（vehicle/person/venue key、`出`はexact form限定）。parse/correction不変で`乗らなかった/会わなかった` correctionはcompose。leading activity+movementは別arc——`歩いて/走って`+movementはgame1211 pinどおりmanner/meansでactivity化禁止。
- wave-348: closed sequential `食べて/起きて`+movement chainを開通。surface verbatim、movement argument primary、leading activity compound key。final movement cancellationはleading clauseをte→past closeして保持、bare leading negative correctionはunadorned限定でmovement clauseを保持。`歩いて/走って`+movementはgame1211 pinどおりmanner/meansなのでactivity化禁止。adjunct/subject/place付きleading cancellationとmanner negativeはconservative。
- wave-349: honorific companion extractionはcaptureがsentence-initial time prefixを巻き込む（`昨日田中さん`）。汎用stripせず`event_time_prefix(event)`一致限定で剥がす。noun-list coordinationの`と`誤分割（`せとか`/`ほっとけーき`）は別arc。
- wave-350: noun-list coordination split前に、語彙内部`と`を持つclosed lexical nounをadjacent fragmentから再結合する。`せとか`単独はsplit禁止だが`せとかとりんご`は`せとか`+`りんご`。未知の`と`含有nounは形態素解析なしではtrue coordinationと区別できないので、登録なしの広義一般化はしない。`ほんと映画` discourse fusionと`じいじ` companion lexicon欠損は別arc。
- wave-351: locative/instrument `で` extractionは`と`をcapture可にしつつ、1-char stem+`た/すぎ/ん`と1-char hiragana fragmentをreject。participant-count standalone key(`3人で`等)はnoiseではなくgame2026 pinned correction anchorなので絶対に除去しない。`卵とせとか` primary truncationと`ほんと映画` discourse fusionは残件。
- wave-352: `じいじ/ばあば`はfamily companion/subject lexicon。追加すると`じいじ…面白かった`系はperson-evaluative guardによりhonest-Noneになるが、これは以前のobject-like誤認parseが消えただけでcoverage casualty。dead conversionはconversion-parityのため残さない。`すきなひと/好きな人` companion lexicon、`卵とせとか` trailing `とか`、`ほんと映画` discourse fusionは残件。
- wave-353: trailing `とか`はuncertainty/listing particle。末尾bare `か` fragmentはobject coordinationではないが、登録lexical noun suffix `せとか`はstrip禁止。mixed `卵とせとか`はprimary保持。`ほんと映画` discourse fusionとparticle省略participant-count fusion（`カラオケひとり`）は残件。
- wave-354: discourse emphasis `ほんと/ほんとう/本当`はobject key extractionでだけstripし、surface verbatim。longest-firstで`ほんとう`を`ほんと`+`う`へpartial stripしない。`すきなひと` companion lexiconとparticle省略participant-count fusion（`カラオケひとり`）は残件。
- wave-355: `すきなひと/好きな人`はexplicit companion lexicon。`すきなひとご飯`のparticle省略は意味ambiguityでrepair禁止。`好きな人が来た`のadjective-stripは別件。
- wave-356: participant-count suffix stripはnonempty prefix限定。standalone `ひとり/3人` keyはgame2026 correction anchorなので絶対にstripしない。negative `る` verb内`から`（`受からなかった`）とpassive discourse/agent fragment（`本当`/`か`）は残件。
- wave-357: negative `る` verb内のliteral `から`（`受からなかった`/`分からなかった`）はmorphologyであってsource particleではない。passive agentのdiscourse emphasis（`本当`）と1-char hiragana fragment（`か`/`こ`）はkey化禁止。漢字1字の真のplace/agent（`駅`/`母`/`蚊`）は保持。`棚から取った` object insertionと`蚊` orthographyは残件。
- wave-358: objectless everyday verbとして`取った`はintransitive frameで扱う。`棚から取った`のsource adjunctをobject化しない。surface verbatim、primary `取り`、sourceはsecondary key。
- wave-359: `好きな人が…`はlexical person subjectなのでadjective-stripしない。object `好きな人を…`は従来どおり`人`へstrip。`かに刺された`はexact collocation限定で`蚊` orthography。
- wave-360: canonicalize chain-orderでは、generic orthography replacementがspecific frame replacementを潰す。`けとるでお湯わかした`型はlate partial-form repairが必要。bare `ばかにされた`はfixed expressionでagent `ばか`ではない。`はつデート` chain-orderと`かっと/むかっと` ni-dropは残件。
- wave-361: `かっと来た/むかっと来た`はsudden-anger idiomでありmovement destinationではない。emotion frameがないのでhonest-Noneがfalse `かっとに来た`より正しい。`ほっともっと`のような語尾`と` destinationは維持。`はつデート`はlate chain-order repairで`初デート`へ届ける。
- wave-362: orthography chain-order repairはcontext-safe partial formまで必要。direct legacy extraction pinは既存memory surfaceが残り得るため維持する。`うめしゅロック`/`コンサート`/`トースター`/`縄跳び`はこの方式で修復済み。work-state corruption（`会社早くが上がった`/`仕事落ちに着いた`/`仕事暇`）は残件。
- wave-365: `暇だった`はbare first-person stateがowner。topic-eval lexiconへ入れるときはbare-eval adjacency machineryから除外しないとstandalone `暇だった`がNone化する。`X落ち着いた`のinanimate state frameを開けずにni-drop guardだけ入れるとcoverageはhonest-None側へ落ちる。
- wave-366: specific conversionがdeadでも、late partial-form repairで最終mixed-script形を直せる。`洗濯機の音`/`小説を一気読み`はcontext collocation限定で修復済み。
- wave-367: place+`へとへと/ヘトヘト`はfirst-person exhaustion state。surfaceにplaceを保持しつつprimary keyはstateへ剥がす。placeはextractionがassociative-index済み。place+state一般化はしていない。
- wave-368: brand/activity orthography conversionもchain-orderではexact contextのlate partial-form repairが必要。`すたばのんだ`/`どとーるのんだ`はvenue自体を飲むfalse objectなので特に優先。general missing-particle repairへは広げない。
- wave-369: venue-object chain-order repair（McDonald's/KFC/MiniStop/UFO/BBQ/drugstore/conbini/PC data）はexact contextual repairであってgeneral object-boundary solverではない。canonical key化したvenueはextraction期待もcanonical側へmigrateする。
- wave-370: animal-agent object eventは`EVENT_SUBJECT_CORE`へ动物を足さず、explicit `犬がXを…` shape限定でsurface保持のままobjectへre-keyする。`object_event_action_parts`にも同じagent解釈を入れないと、chain-fragment fallbackがsubjectless correctionでagentごとsurfaceを消す。animal-agent associative keyと`event_subject`認識はセット。intransitive `犬が走った`開放とは分離すること。
- wave-371: animal orthographyもchain-orderではexact contextのlate partial-form repairが必要。`いぬがえさをたべた`系はverb変換後のmixed formを`犬が餌を食べた`側へ寄せないとwave-370のanimal-agent recognitionが効かない。近接variantとanimal care/transportは残件。
- wave-372: composite movement（`駅に電車で行った`）はdestinationをsecondary indexへ入れないとwrite-ack lying。destination訂正はfinal `に/へ`だけを置換し、source/instrument/companion/count/clockを保持する。source付きinputとquantity-removal restatementをdestination substitutionへ混入させてはいけない。
- wave-373: compressed animal care/transportもchain-orderではlate partial-form repairが必要。既存conversionの最終形（`犬を病院に行った`等）へ寄せないと`いぬ病院`型false compound keyが残る。positive food/medicineはnegative/excessと同じrole evidenceがある形だけ補完した。
- wave-374: petshop/stray-catも既存conversionの最終形へlate repairで寄せる。`ペットショップこいぬ`のようなfalse compound objectと`のらねこ→らねこ`切断は、exact orthography completionで潰せる。
- wave-375: already-parsed animal locative movementは`猫が膝` fusionをsurfaceごと拒否せず、primary keyだけdestinationへrekeyする。訂正もanimal subjectを保持する。`犬が走った`を開けずに済む境界。
- wave-376: explicit object eventのagent rekeyは、agent coreをobject action分解・associative extraction・subject queryで同時に揃えないとcorrection/queryが片手落ちになる。recipient-first feedingはobject-first canonicalへ寄せるとrecipient extractionに乗る。
- wave-377: duplicate writeのcountはoccurrence evidenceで決める。markerなし即時canonical-identical writeはre-reportでincrementしない。`また/もう一度/再度/再び/N回目`だけ反復を開ける。explicit `2回見た`の同一再送はtotal再送でidempotent。post-object `をまた`はsurfaceから落としてcountへ寄せるが`川をまたいだ`系は lexical verb stem。`また飲んだ`境界は`た飲んだ→頼んだ` coverの`ま`跨ぎをguardしないと`ま頼んだ`化する。server restart/non-adjacent repeatはconservative count。
- wave-378: duration+count double quantityは両方向ともhonest-None。raw inputで離れていてもquantity normalization後のcanonical surfaceにadjacent fusionがあればrejectする。`3時間の映画`のようなattributive object durationはevent quantityではないので残す。
- wave-379: collective relation `親子`はcompanion lexicon entry。canonicalize chain-orderはappend-only/position-dependentなので、generic replacementの前へ動かすよりlate partial-form repairが安全。雷/Twitter/マラソン自己ベストはこの方式で修復。`親子丼`のようなlexical object controlは影響しないこと。
- wave-380: particle fusionをrepairするときは一意なmissing particleがある場合だけ。`でがあった`やplace+`に楽しかった`はambiguousなのでhonest-Noneが正しい。dead conversionを消すとhh artifactが別形でparse復活することがあるため、normalization後のartifactも確認する。
- wave-381: short exact conversionはverb stem内部へ発火する。`みすぎてしまった→見…`のような1文字stem conversionは、少なくとも観測された`飲み`系をnegative lookbehindで守る。object-action chain-order residualはlate partial-form repairでまとめて潰せる。
- wave-382: object-action chain-order residualは、既存conversionが`XをYした`を明示しtargetがparse済みのものだけまとめてlate repairできる。自然なcompound activity（`サッカー練習した`等）までobject化しない。
- wave-383: communication/game chain-orderでも、targetにlocation/instrument adjunctがあるconversion（図書館返却・ボス倒し）はadjunctを落とさず最終surfaceへ寄せる。自然なsuru-compoundまでobject化しない。
- wave-384: negative occurrenceでもexplicit input particleはverb-class defaultへ潰さず保持する。`資料が間に合わなかった`（物が間に合わない）と`締め切りに間に合わなかった`（期限に遅れる）は別role。
- wave-385: `ベランダ掃除`等のtask-compoundはobject actionへ寄せられるが、`オンライン会議`/`マリオカート`/`テスト勉強`/`ガーデニング`級の lexicalized suru-compoundはobject化しない。`Xの掃除をした`のattributive retrievalは別問題。
- wave-386: negative occurrenceはverb-stem fallbackより先にparseする。`Xに間に合わなかった`/`Xに勝たなかった`はnoun-topicがprimary。bare polarity correctionは`宿題が`/`締め切りに`のvalidated occurrence stemを保持し、polarity inversionをverb-change guardで誤排除しない。

- wave-387: `Xの掃除をした`は単一eventのまま、closed owner lexicon限定でowner/placeとchoreをassociative keyへ載せる。`_event_compound_topics_core`へ入れるとcorrection semanticsがmulti-event化するので使わない。一般の`XのY`分解は時間/数量attributiveをfalse involvement化するため禁止。owner lexicon外とbare chore correction逆推論はconservative。

- wave-388: cost amount occurrenceはpositive/negativeともpre-verb amountを保持してself-reparseさせる。positive amount付きeventはbare positive queryへentailmentで届くが、negative amount付きeventはbare negative queryへ届かない（別金額だった可能性がある）。wrong amount queryは常にconservative。cost以外のverbにamount captureさせず、particleなしcaptureはtopicへ再結合して`宝くじで一万円当たった`型を守る。

- wave-389: compressed chore chain-orderは、targetがdirect kanjiでもparseする`Xを掃除した`か既存attributive chore形に限定してlate repairする。`おーぶんの掃除をした`型はgeneric `そうじ→掃除`でexact conversionがdead化するためownerもlate repairする。`Xを変えた`はreplacement/alteration ambiguityがあるのでexplicit formを一律開放しない。
- wave-390: `XでYがV`ではexplicit `が`の直前 noun `Y`をprimary subjectにし、`Xで`をsurface verbatimのcause/place adjunctとして残す。potential nominalも`一人で起きること`ではなく`起きること`をprimaryにするとbare entailment queryへ届く。語彙内部`で`は1-character hiragana fragment/`ん`始まりsubjectをrejectし、観測済み`ゆで卵/なでしこ`だけclosed exception。post-subject adjunct（`包みがamazonで届いた`）はexplicit `が/に`限定でself-reparseさせ、particleなし`宝くじで…`のregex backtrackingはadjunctにしない。`XにYがV`と`ベッドから落ちた` legacy false canonicalは未解決。
- wave-391: `XにYがV`ではexplicit `が`の直前 noun `Y`をprimary subjectにし、`Xに`をsurface verbatimのdestination/body/recipient/target adjunctとして残す。positive potential nominalのinternal target（`DMに返信すること`）もbare actionへ弱めるとpositive entailment queryへ届くが、negative potentialはnon-entailmentなので開けない。語彙内部`に`は1-character hiragana adjunctを`め/て`だけに閉じ、1-character katakana、`ん`終端adjunct、small-kana/`ん`始まりsubjectをrejectする。time strip後も同じfragment guardを再適用しないと`おにぎり→お`のpseudo keyが出る。`花に水をやる`型object-action targetとnegative ni-occurrenceは未解決。
- wave-392: `Xから落ちた`はsource complement+implicit subjectなのでoccurrence contraction扱いで`が`を挿入しない。`ベッドからが落ちた`はmalformed stackingとしてreject。`寝返りで`だけobserved adjunctとして両語順をsurface verbatimでparseし、他cause adjunctはhonest-None。primary topicはlegacy互換`ベッドから`で、verb-stem primary化は未設計。
- wave-393: object-action target extractionはverb-onlyで開けずobject-anchoredに限定する。`水/餌をXにやった`と`アイロン/電話をXにかけた`だけtarget secondary key化し、`仕事を真面目にやった`や`年末に…もらった`のmanner/time adjunctはkey化しない。receive-source `XをYにもらった`はYがclosed person lexiconのときだけsource key化する。trailing-hiragana peelではclosed person adjunct（`ばあば`等）をobject fragmentへ再結合しない。`のせる` targetとnegative `やらなかった`は残件。
- wave-394: temporal-subordinate stripの`Xを…前に`はtransitive clause専用。`寝る`はintransitiveなので`スマホを寝る前に見てた`でobjectをstripせずsurface verbatimでparseさせる。objectだけ残すstripはadjunct喪失でnon-truthful。`ねるまえにスマホ/本`と`ギターのちゅーにんぐ`はlate chain-order repair。`起きる前に`等他intransitiveは未開放。
- wave-395: `のせる/乗せる/載せる`の`XをYにV`はtarget argumentなのでYをsecondary key化できるが、`夜/年末/真面目`等のclosed time/manner nounはtarget key化しない。trailing-hiragana peelで`そばに`はplacement verbのときobject fragmentへ再結合しない。他food targetとclosed list外time nounは残件。
- wave-396: `水/餌をXにやらなかった`はnegative stem `やら`もtarget extractionへ入れる。`に` target extraction全体で`朝/夜/年末/真面目`等のclosed time/manner nounはtarget key化しない（`EVENT_NI_TARGET_ADJUNCT_NOISE`）。negative same-polarity adjunct correctionは未対応。
- wave-397: `Xを(寝る|起きる|来る|帰る|着く)前に…`はclosed non-object intransitiveなのでobject+adjunctをstripせずverbatim保持する。`走る/泳ぐ/歩く`はpath object ambiguityで対象外。
- wave-398: objectless adjunct correctionはplain negative inputをsame-negative targetにだけ許し、`いや、庭にやらなかった`でnegative targetをsubstituteする。cross-polarity/objectful/polite negativeは未対応。composite adjunct中のtarget extractionは別件。
- wave-399: `映画を疲れて見た/見なかった`の`疲れて`はclosed stative/causal adjunctで、独立verb stem `見/読み`をsecondary key化しない。negative canonical surfaceはmixed-polarity chainではなく単一negative object eventとしてself-reparseし、degree+cause（`とても疲れて`）も落とさない。真のchain activity（`寝`等）は保持。
- wave-400: negative object eventのaction-internal quantity再構築ではadjunctを落とさず、`母と2時間`/`計測館で3時間`をadjunct-first canonical orderで保持する。plain/polite negativeともself-reparseし、quantity correctionもadjunctを保持する。因果state adjunctとquantity同時形は未開放。
- wave-401: `疲れて/忙しくて/眠くて`はobject eventのclosed causal adjunctで、前置particle adjunct（`母と`）や後置duration（`2時間`）を伴ってもmixed-polarity chainではない。negative canonicalは単一negative object eventとしてself-reparseし、noise抑制は`忙しく` manner collisionがあるためobject action連続面で判定する。`見/読み` noiseは残さないが、count fusionと真のchain activityは閉じたまま。
- wave-402: composite adjunct中のtarget extractionはobject-anchored/placement frameのまま、leading particle adjunctをskipしてfinal `に` complementだけをtarget key化する。`母と`等のleading adjunct自体は従来keyが保持され、`年末/朝/真面目` noise guardは閉じたまま。objectful/polite negative correctionは未対応。
- wave-403: movementの`と/や` topic rejectionはlisting/companion leakage防止だが、語彙内部に`と/や`を含む観測destination（`ふるさと`/`ほっともっと`/`やよい軒`）だけclosed exception。`帰り道に`は後続destinationがあるときだけlead adjunctで、pinned canonical `帰り道に寄った`ではmovement argument自体なのでstripしない。purpose noun（`あやまり`等）は閉じたまま。
- wave-404: timeless explicit `Xがあった`はepisodic pastとしてparseし、が-drop frameとのparityでconversion targetをlive化する。present `ある`はfuture-gatedのまま。bare day-of-month fallbackはgeneral existence frameより先に判定しないとoptional-time regexがdateをtopicへ飲み込んでregressionする。positive weatherのexplicit `が`はoptional particleとしてが-drop入力と同じcanonicalへ寄せる。negative occurrence/potentialはnon-entailmentで閉じたまま。
- wave-405: post-object clock guardはclock+`に`（reschedule ambiguity）だけrejectし、clock+`から`はstart-time adjunctとして許可する。time-from/habit guard（`昨日から`等）は`から`直後が`あげ/揚げ`の語彙的衝突（`からあげ`）を除外しないとobject nounを誤認する。真のtime-from frameはhonest-Noneのまま。
- wave-406: dead conversionのlate repairはchain末尾でpartial formを対象にする。bare substring repairは前置destination nounをsurface融合させるため不採用（`郵便局にもつとりにいった`→`郵便局荷物取りに行った`はstatus quoより悪い）。pinはsurfaceのみ検査だとgarbage topicを捕捉できないので、corrupted intermediateをpin化していた場合はtruthful surfaceへmigrateし、topic+surface両方をgame assertionで固定する。
- wave-410: ni-drop movementのtopic charsetは粒子なしcausal adjunct（`頭痛くて`）を融合する。regexに`(?P<cte>EVENT_CAUSAL_TE_SURFACE)?`を足してsurfaceで再配置——に-marked frameのplace patternと同じadjunct扱い。negative surrogate pathにも同じgroupが要る。
- wave-409: て-continuative negative movement（`Xに行ってない`）はpositive intransitive registrationが先に所有してverb stem key化する。`MOVEMENT_NEGATIVE_TO_POSITIVE` surrogate+negative gateの`てない`拡張でnegative pathへ寄せる。continuativeは現在性のstate assertionなのでtimeless gate不適用——vague/future時間語は引き続きreject。
- wave-408: temporal-subordinate strip（`を…前に/後で`）はverb subordinate専用。mid末尾がverb-ending kana以外または`の`ならnoun adjunct（`昼前`/`仕事の後`）なのでexemptしないとobject喪失でbare verb collapseする。strict self-reparse auditはraw fixture inputsを直接parseするためhh artifactを過剰計数する——canonicalize経由のproduction pathでfilterしてから使う。
- wave-407: drop-wo regexはactionがsuru noun動詞のときattributive ownerをの-final topicとして窃取する。topic末尾`の`はattributive particleのfusionなので`と/や`-finalと同じguardでrejectし、suru attributive whole-topic frameへfall-throughさせる。`Xの<noun>した`がparseできるかどうかはdrop-wo action lexiconの偶然に依存していた。game788型の`のを` corruption pinは、attributive parseが`を` insertionを伴わずsurface verbatim self-reparseする場合truthful attributive parseへのmigration候補。





- wave-411: place-exit変換`Xでた`→`Xを出た`は`Xで`+た-initial動詞内で誤発火する。chain末尾の`を出た(?=[まめ])`→`でた` repairで修復——ま/め継続の`を出た`はlegitimate日本語に存在しない。
- wave-412: canonical future surfaceの`予定`はchain regexが読めないとreparseでgeneric object frameへ落ち`行って映画` fusionを起こす。action末尾`(?P<plan>予定)?`+future_chain判定拡張で修復。

## wave-415 (89f99825, 2026-12-28): charset-blocked orthography retrieval parity

えび/かぎ/さいふ hh入力のscript fragmentation修復（EVENT_TOPIC_ORTHOGRAPHY + charset-blocked pre-pass）。battery917 FULL GREEN。

## wave-417/419/420/421 landed (58c48c8f/96a2fe21/64507975/563d5e20, 2026-12-29) + wave-422検証中

- wave-417: issue #16 object変更訂正のtruthful adjunct merge——explicit-in-input beats inherited。
- wave-419: same-object adjunct訂正single×single minimal-edit merge（`いや、ばあばと餌をやった`で猫への給餌が消えるwrite-ack lying修復）。adj_replace_scan(scan-fallback arm)経由でfireするためapply-site修正——arm特定はinstrument-print tracing必須。
- wave-420: adjunctless restatement(`いや、昨日餌をやった`)のduplicate-write count inflation修復——同一time/object/action+input adjunct空はnoop。absent adjunctはretractionではない。
- wave-421: negative completion truth-status supersede(issue #15初実装)——positive past writeが同object+verb familyのtimeless negative completionを削除。te-form stemは全godan/ichidan positive pastのprefix(買っ→買った/書い→書いた/食べ→食べた)でverb family判定はstartswith。exactly-one gate+timelessのみ。quantity付きpositive(2時間やった)はverb抽出阻害で非supersede(documented gap)。
- wave-422(検証中): present-state symptom/self-adj(`眠い`/`頭痛い`/`だるい`)を`今日`day-canonicalize——`頭が痛い`/忙しいfamilyの既存前例に統一。pin migration: symp_nemui_ok。
- test_server_adjunct_propagation.py常設化(2071aaf4)——battery920から組込み。
- issue #15棚卸し: polarityはsurface埋め込み、validity/status無し、habitual/anticipation未実装、negative completion supersede不成立(→wave-421で修復)、`もう眠くない`negationはparse None(honest、supersede無し)。翌日expiryは未実装——query側validity enforcement必要(wave-423候補)。

## wave-417 (検証中): issue #16 object-change correction truthful adjunct merge

object変更訂正でinput明示のcompanion/targetが無視され旧eventのadjunctが残留する不変条件違反（issue #16）を、object_replace armのcomponent-wise mergeで修復。explicit-in-input beats inherited。correction suite false 0・scan/compound/pin clean確認済み、残りvalidation中。wave-418候補: obj+place同時訂正のcandidate matching。wave-419候補: same-object rewrite armのtarget drop。


## wave-423-432 batch (2026-05-18)

- wave-423 `7af1c6e1`: quantity-positive supersede — `2時間やった`でもnegative completion失効(te-stemをbare actionへ正規化)
- wave-424 `3d485a1b`: `Xを変えた` conversion-parity修復——schedule guardのoverfireを閉じtime-strip+fullmatchで修正、physical replacement(電球/餌/携帯等)開通。settrace line-diff手法確立(巨大parse関数のrejection箇所自動特定)
- wave-425 `1c31b821`: timeless meal negative wo-marked parity——`夕食を食べなかった`がhonest-Noneだったcoverage asymmetryを修復。negative_write_timeでmeal noun 13語timeless許容、discourse層が今日bind。non-mealはdate requirement維持。re-dating翌日`昨日`rendering確認済み
- wave-426 `9ab7ce2b`: manner-adverb戸collision——`ドアをそっと閉めた`→garbage`そっ戸を`のwrite-ack lying修復。lookbehind guard(っ/り/ん)でadverb語尾保護、hh door conversion(`としめた`→`戸を閉めた`)保持
- wave-427 `d0cf3536`: `授業参観に行った`がreparseで`授業参を観に行った`に破壊されるconversion-parity violation修復——PURPOSE_LEXICAL_ACTIVITY_NOUNSに`授業参観`追加。scan不可視(write path不変)、suites全green
- wave-430 `24f0bae1`: activity-adjunct peel verb-weld——`釣りで/遊びで/紅葉狩りで`等masu-stem adjunctで`釣釣った`級garbage(write-ack lying)を構造guard(particle-less remainderはpeelしない)で修復。pin migration 2件(game1854zj/game910`転んで`行)

- wave-433 (3cb011bf): FACT_QUERY_RE suffix`については？`追加——`Xについては？`のcapture`Xについて`化によるecho doubling(`についてについて`)修復+inverse aspect retrieval改善。validation false 4 control・suites false 0。
- wave-432 `8b017b65`: hh nested purpose movement fossil key——`えきにむかえにいった`が`行き`keyでkanji query否認——double-に trailing stem rekey
- battery926/927 FULL GREEN。self-reparse audit残存218→74件、natural-input corruption classは空に
- genre fuzz有効性確認: 30文×5バッチでwave-430発見、以降新規corruption 0——収束状態
- wave-428 cancelled: third-person subject intransitive stem-keying(`母が帰った`→`帰り`key)はfixture pin群(1122/10056/7150)の意図的設計と判明——park memoはresearch-log
- wave-429 park: どこも/にも canonical非対称——micro
- state of research: corruption seamは設計意図内に収束。natural fuzz 20文 corruption 0、polarity-mix/multi-day aggregation/negative semantics全truthful。残存はcoverage(doctrine-low)とowner design判断案件
- battery921-925 FULL GREEN。self-reparse audit残存218→80件に激減
- wave-427 park: bare non-digit time strip design(冬至/年末)——中規模design changeでfixture稀、value対risk不釣り合い。ai-chat #998にowner判断案件(expiry spec)残置

