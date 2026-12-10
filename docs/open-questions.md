

## Q15: 表面形式不変性と個別fact識別性をhidden key内で両立できるか

variety学習でwrite/query表現一般化は完全に解決したが、canonical 100件capacityは99→62/100に低下。β8で99/100まで戻すとcopy系(scaling/episodic/ack)が劣化する。splitkeyの鋭いkeyとvarietyの不変keyは同じ容量を奪い合っているように見える。

聞きたいこと:
- これはkey次元不足か、invariance学習がdiscriminationを破壊する本質的問題か
- fact選択keyとcopy keyを明示分離するアーキテクチャは有効か
- メトリック学習的なcontrastive lossをhidden keyに入れるべきか

## Q16: 200件級でnegative耐性とretrieval鋭さを両立できるか

varneg(negative強化)はack 8/8・passage一般化満点だがcanonical 200件で156/200に低下(splitkeyβ2は193/200)。固定β4-16のいずれでも改善しないためβ校正ではなく学習のtradeoff。100件級では93/100と実用十分だが、より大規模で両立する方法(fact選択keyの分離、contrastive key学習など)を募集中。

## Q16追記(ほぼ解決)

crowd-β天井をβ16・ramp1024へ拡張したところvarnegでcanonical 200件194/200・100件98/100と、ack 8/8・passage一般化満点・scaling 49/49と完全両立した。negativeのコストはβ校正不足だった。残る問い: なぜ固定β16(148)よりcrowd-adaptive(194)が良いのか——write時retrieval状態の役割を含むメカニズム解明。

## Q17: memory-aware応答生成の分布不一致

推論時はfact writeがmemoryへ入った状態でack/応答を生成するが、学習時のwrite-ack exampleはmemoryが空。
この不一致がwrite ackの不安定さの一因と推測される。memory書き込み後の状態でack生成を学習するには
meta-episodic loss内でwrite後stateを使ったresponse lossを追加する必要がある。未実験。

## Q18(解決): 200件frontierの正体はFIFO evictionだった

「multi-turn頑健性と200件retrievalのtradeoff」は誤診だった。真因はmax_copy_entries=1024の
FIFO evictionが古いfact entryを消していたこと。cap4096でwide modelは200/200満点。
hidden key容量・β・学習widthのいずれもボトルネックではなかった。
教訓: retrieval失敗はまず「entryが生きているか」を疑うべき。

## Q19: 長期運用でのentry管理(server第一版採用・設計継続)

cap4096のwiki160ではcanonical/`とは`とも107/160で、古いepisodeのFIFO evictionがwallと確認。cap8192ではwiki160は160/160になるが、controlled scalingは49/49→24/49へ大退行するため、単純な容量倍増は不採用。

第一実装として、chain directで再生されたepisodeのaccess countを増やし、evict時にentry単位ではなくcomplete episode単位で低頻度/古いものから外すepisode-aware evictionを追加した。mixed importance test(cap240、先に4件recall済み、後からone-shot 10件)ではFIFO 0/4、episode-aware 4/4。rewrite compactionと組み合わせたinterleaved testではimportant 0/3→3/3、latest rewrite維持、recent one-shot 2/2→1/2という明示的tradeoffだった。memory_serverではeviction/compactionともdefault on。さらにrewrite新版へのaccess引き継ぎへ+1 boostし、canonical user memory writeではcopy entry validを強制した。rewrite+crowding testではforce+boost両方ある時だけ更新factをexact再生できた。詳細はresearch-log #46-#48/#74。

残る問い:
- wrong lock-inした誤episodeのaccess強化は、少なくともpartial topicでは発生しないことを確認(research-log #55)。`COPY_REQUIRE_EPISODE_MATCH=1` でwrong exact replayは防げるが未知時出力はgibberishになるためdefault off。explicit correctionはpersistent index置換で処理済み(research-log #50)だが、copy cache単体の意味あるunknown応答/検出は未解決
- frequencyにsurprise/write時初期重要度をどう統合するか。rewrite importance +1は実HTTP cap90競合下でもcache残存へ効き(research-log #75)、prompt key単位のpersistent importanceをreconsolidate/canonical write時にseedすると一度evictされた高頻度factもworking memoryへ残せた(#82/#83)。importanceは半減期7日・上限8の日単位lazy decayで、query時I/Oは専用store+10回batch flush済み(#85/#86)。synthetic Zipf較正ではmax2はcold饱和でhot/cold分離を壊してnegative、max4/max8はcap256競合下でhot repeat hitをsmall positiveにしたが差は小さく、実使用日跨ぎlogによる本較正は未解決(#106)
- rewrite済み重複episodeのcompactionはexact prompt一致で実装済み。paraphrase/表記ゆれ重複は未解決
- persistent `knowledge_index` からcache miss時にcanonical episodeを再構成するrecall-driven reconsolidationはserver採用済み。cap160実HTTPではoff 9/10（evicted topicをwrong replay）→on 10/10(research-log #49/#53)。cache/index矛盾時はcanonical episode全文比較でindexを正本として再構成(research-log #54)。long-term importanceは専用JSON storeへ分離済み(#86)。canonical memoryはcache write前にpersistent indexへ保存されるため、evict前write-back consolidationは現architectureでは不要としてclose(#106)。意味的重複とcache-only free-form memoryを将来入れる場合のwrite-backは未解決
- episode monopolyは#75の小cap artifact側面が大きい。実knowledge 1556件のcanonical fact長はmedian36/p99 76/max115 tokensでcap4096の2.8%までしか使わない(#106)。topic queryとtime queryはともにbudget制御(120 token以内なら全件、超過時は件数+最新5件)となった(#108/#150)ため、多数event/day運用のriskは大きく低下

## Q20(解決→対応中): 日本語coverage問題

greedy256 vocabはcorpus(134 unique chars)由来で、ね/ぎ/も/茶等の基本かなが欠損。
未収録charはencode時に改行tokenへ写像され、入力表現が破壊されていた。
「continuation copy失敗」の一連の謎は全てこれで説明できる。
対応: corpus拡張+tokenizer再構築+再学習。kanji coverageは限定的になるため、
長期的にはbyte-level fallbackかサブワード分割が望ましい。

## Q21: parametric知識学習とepisodic copyの干渉

wiki LM学習(WIKI_RATIO=0.3)で非定型生成が微増した一方、kanji copy 10→6・realword 10→8に退行(v7実験)。byte列を「予測する」回路と「コピーする」回路が競合していると見られる。小容量モデルで両立する方法はあるか? 代替案: 知識をparametricに持たずmemory運用(RAG的)に寄せるほうがアーキテクチャの thesis と一致するのでは?

## Q22: schema汎化とcopy fidelityの両立

generic「XはYです。」episodesで retrievalは強く一般化したが、copy continuation/terminationが崩れ実用exactに届かず、realword/canonicalも退行(v8実験、不採用)。現状の実用解は(b)server側canonicalizeで、`XはYです` に加えて `XとはYです/だ/である` も既存schemaへ変換する(research-log #51)。学習によるschema汎化(a/c)は未解決。残る問いは、regex canonicalizeをどこまで広げるか、過剰canonicalizeで意味を曲げて覚えないか、長文/複合文/形容詞終止をどう扱うか。

## Q23: 経験蓄積によるmemory劣化(最重要frontier)

実サーバで1日分のテスト書き込み(数十件、重複・書き換え含む)が蓄積した状態で、noise zero・直接schema queryでもcopy continuationが劣化する例を確認(寿司→リ司/ケこ)。一方で東京等は正しくrecallできる——key特定の劣化ではなくentry混雑時のcontinuation/選択の問題と見られる。「動作させるたびに経験を学習する」運用そのものがmemoryを劣化させていくなら、これは本研究の核心課題。関係しそうな要因: 重複write(compactionの効き)、rewrite痕跡、entry数増加時のβ校正、長contextでのcopy continuation劣化(30turn会話で東京recall失敗・短contextでは成功する例も確認)。切り分けと、重要度eviction/consolidation(Q19)の設計が必要。

2026-12-06更新: 現行serverではspan lock/chain direct/canonicalize/reconsolidation導入後、repeated/varied/partial-topic/decoy statementのlong noisy history testで20/20 exactだった(research-log #52)。ただしgenerationは末尾64token windowなので、これは真のlong-context能力証明ではなく、近傍distractorに対するpersistent memory優位の確認。残る核心はentry混雑・wrong memory・矛盾する時系列発言。

### Q23追記(同日の切り分け)

fresh memoryでも寿司recallがnoise zeroで失敗(リ司/ケこ——1文字目選択ミスの型)——**蓄積劣化ではなかった**。eval suiteが全てpassするのにserver実会話で失敗する条件の切り分けが必要: (a)test_kanji_copy/realwordには寿司(語彙入り漢字の複合語)が含まれていない——東京は成功するので語彙入り漢字一般ではない (b)evalのcanonical writeとserverのcanonicalize経路の差 (c)ack/noise turnの書き込みがcontinuation keyに与える影響。再現条件の特定が次の第一歩。

### Q23追記2: value類似干渉

write-echo除去後も、値が接頭を共有するfact対(日本の首都/日本一高い山)でcopy continuationが混線する例が残った(出力に両方の断片)。byte-level類似value同士のcopy干渉と見られる。keys側かvalues側かの切り分けが必要。

### Q23追記3: 干渉はrun依存で移動する

fresh memoryでは類似value対も単独では正解。30turn stressでは失敗箇所がrun毎に移動(東京→別runでは富士山と青、青→寿司の誤recall=retrieval混線も確認)。**単一の構造的欠陥ではなく、entry混雑度とcontext長が組み合わさった時の確率的なretrieval/copy混線**が実態らしい。eval suiteが通るのは条件が制御されているためで、実運用の混合環境こそが真のベンチマーク。次期研究の中心課題: 混雑時のentry選択精度(β校正の再検討、key冗長化、またはconsolidation)。

### Q23追記4: byte decode問題はdirect copy decodeで大幅改善、残るのはentry選択

2026-12-06の計装で、長漢字value失敗はretrievalでなくcopy vector→token head写像失敗と確定。推論時にcache winner valueを `cv_tok_proj(tok_emb)` 空間で最近傍decodeしhead logitへ注入するdirect copy decode(hidden-key gate付き)で、長漢字8/8・manyfacts 76/76・全既存ベンチ無退行。hidden gateなしではnoise copyで大退行したため、Q19/Q23とは別に「copy注入の安全性」が重要設計軸。残frontierはepisode境界またぎchain、first-token選択、entry混雑管理。詳細はresearch-log #37。

### Q23追記5: strong direct copy後の主因はfirst-token/episode選択

exact token id付きcache+direct boost16でもwiki80は37/80。失敗の多くはdecodeではなくepisode選択で、類似県topicが全て `日本の近畿地方に位置する県です。` に収束する。shared prefix `日本の` の間にweight 0.11-0.26程度の不安定なwinnerへchainがlock-inするのが危険。次に試す価値があるのは、(a)十分に確信できるまでchainを開始しない、(b)cache_token_idsを使ってprompt完全一致のepisode continuationへbiasをかける、(c)episode idをwrite時に持たせる、のどれか。特に(b)はcacheが「同じpromptの続きを再生する」というcopy memoryの本来動作に近く、学習なしで試せる。


### Q23追記6: exact prompt episode biasは有効、残りはepisode内byte continuation

cache_token_idsでprompt完全一致episodeを特定し、chain開始前だけbiasをかけるとwiki80は58/80。byte-aware directで61/80。dedupeはepisode列を壊すためdefault off。残りはwrong episode選択ではなく、正しいepisode内での地方名byte列劣化・termination・backtracking loop。episode内だけnext-position chainを強めるか、episode idを明示する設計が次候補。

### Q23追記7: episode再生はwiki80満点、残るのはwrong lock-in耐性と長期管理

episode内だけchain強化(ratio4)でwiki80 79/80。残り1件はchunk境界先頭tokenがcausal writeできない構造bugで、1token overlap chunkingで修正した。さらにchain加算だけではcopy cacheの大きなlogit scale下でretrieval競合を逆転できないため、exact prompt episode内ではchain+1 entryのexact token idを直接copyするchain directを採用し、wiki80 **80/80**。controlled benchmarksは無退行。詳細はresearch-log #41。

Q23の「正しいepisode内continuation/termination劣化」は制御ベンチマーク上ほぼ解決した。残る関連リスクは、(a)初手でwrong episodeへlock-inした場合にchain directがwrong factを強く再生する、(b)paraphrase queryでexact prompt episode biasが効かない、(c)長期運用のentry混雑/eviction(Q19)は未解決、の3点。次の主frontierはepisode内copyではなく、wrong lock-in検出/解除とQ19へ移る。

### Q23追記8: paraphraseはspan episode biasで部分改善するが未解決

cache内promptとの最長2token以上span一致でepisodeを推定するfallbackを入れると、wiki20 raw paraphrase `Xは何？` は9/20→19/20。ただし `Xについて教えて`/`Xとは？` はboost4で2/20、boost16でも10/20・9/20止まり。passage QA/scalingは無退行。 bottleneckはepisode特定よりparaphrase末尾hidden/keyとcanonical answer-start keyのずれ。詳細はresearch-log #42。

### Q23追記9: unique span direct lock-inでparaphraseはほぼ解決、wrong lock-inが主frontierへ

topic span matchが一意ならanswer startへ直接lock-inし、chain directをself-sustaining化+effective boost64へ強化すると、wiki80でも `Xは何？` 79/80、`Xについて教えて` 79/80、`Xとは？` 78/80。controlled benchmarkは無退行。詳細はresearch-log #43。

残る問いは2点。(a)wrong episodeへlock-inした場合に正解へ戻る検出/解除机制はあるか、(b)長期運用では一意span match自体が増えて衝突するためQ19のentry管理とどう統合するか。`また` 等のingestion異常topicは簡単なfilterで除外済み。さらに初回generationでspan lockが効かない初期化bugを直した結果、clean wiki80ではcanonical/`は何`/`教えて`/`とは` すべて80/80。詳細はresearch-log #44。特に(a)はchain directの強さと表裏一体で、実運用では事実誤認を強く再生する主リスクになった。#69でretrieval confidenceではwrongを弾けず、serverではquestion-shaped promptに限りexact-match gateを採用した。#81で`って何`/`どんなもの`/`知ってる`系もcanonicalizeした。残るのは未登録の言い換えをregex列挙し続けるかintent分類へ移るか、standalone生成品質、意味的に近い正しいepisodeとの区別。

## Q24: event memoryをどこまで構造化し、どこまで生episodeとして保持するか

2026-12-06にexperience index第一版を実装した(research-log #58)。`XをYました/した/た/だ` の単純な過去文をtopic/actionへ分解し、persistent indexを正本、canonical experience episodeをcopy cache working memoryとしてreconsolidateする。単純な2イベント連結・cache clear後再生・unknown応答は通る。

未解決は、(a) 三人称・未来・複文と、単一で/にて adjunctを超える場所/手段表現をどこまで自然言語parseするか、(b) `最後の2件` のような複数event参照や発話単位履歴をどう扱うか(#282でfull-history直前write/1件回答からのbare correction target復元のみ対応)、(c)古いevent内容をtime query/意味検索でどう選択するか。複数eventの全文連結は40件でrepeat/termination劣化、5件でも高重複suffixでrepeatしたため、index全件保持・同action時間まとめ圧縮を採用した(research-log #59/#60)。topic queryは圧縮後120 token以内なら全件、長い場合は件数+最新5件相当を返す(#108)。時間横断queryは `__order__` とnewline serializationでinterleave 4件exact、canonical aggregateのincremental rewriteもsemantic updateなし+forced copy writeで安定し、同一event反復は `__counts__` で `昨日映画を2回見ました` へcanonical化でき、否定形correction削除と `XをYのでなくZ` 型置換もできる(research-log #61-#70)。文頭/time語直後の一人称主語とtime語直後の `は` も正規化でき、`XをYのはN回だけ` 型correctionで回数を明示更新でき、`XをYのはN回分違う` 型で現在回数から減算できる(#71/#73/#76)。`おととい/一昨日/N日前` はcanonical timeへ正規化でき、day精度のwrite-time絶対日付解決・日別回数・日付別count/delete/replacement correction・bare correctionの参照occurrence dateも実装済みだが、参照は直近1件だけ(#77/#84/#87-#90)。`そのうちN回は違う` はtopic/time queryで参照した直近eventへの減算、`最後のは嘘` は同じ参照eventの削除として扱える。`最後のN件は嘘` も直前回答の参照列末尾N件限定で削除できるが、圧縮表示とindex entryの件数ずれや発話単位履歴の一般化は未解決(#78/#79/#80/#238)。前置き `で/にて` adjunct付きeventはobject-first canonicalへ正規化して正しいtopicへ索引化し、correction/count也表示できる(#107)。ただし `で` は場所/手段/様態を区別しない単一adjunct扱いで、三人称の帰属・未来・複文は未対応。構造化を強めるほど検索しやすいが、小さなLMらしくない複雑な symbolic layerになる。生episode保持は単純だが検索と圧縮が難しい。この境界が次の設計論点。 2026-12-09 #221/#222でday精度negative event(object/movement/intransitive/suru)はnegative surface memory化し、#223でnegative敬常体semantic duplicate、#224でcross-register casual confirmation、#225でwo-drop negative、#226でexact negative correctionのsurface保持、#227でexact polarity conflict、#228でadjunct subset polarity conflictのrecency解消、#229でtimeless negative correctionのtarget date継承、#230でbare negative correction、#231でpositive inverse correction、#232でobject/particle-less suru cross-frame correction、#233でbare suru correction、#234でexplicit subjectのbare correction anaphoraとvoiced godan positive、#236で明示date付きbare delete correction、#237で明示date付きpolarity correction、#238で直前回答参照列への`最後のN件`deleteにも対応したが、quantity/scope/range/habit negativeやcompound multi-topic eventを含むpositive/negative矛盾のtruth-status resolutionは未解決。`は`なしdate-only polarity形(wo-drop correctionとのambiguity)、圧縮表示とindex entryの件数ずれ、同一canonical eventの複数occurrence参照、range timeのoccurrence指定、suru/intransitive ambiguity、range内exact-day occurrenceの横断集計/個別指定は残る。#261で`行かないことになった/ことにした`系は一意future plan限定でcancelできるが、cancel/status履歴保存は未対応。`行くのをやめた`等は#263でmovement/object future plan cancellationへ接続し、#276でobjectless suru cessation、#280でfuture intransitive cessation/negative cancel、#283でdecision adverb付きbare negative cancel、#285でdate-level plan cancellation、#286で全future plan query、#287でexpired planのupcoming除外/過去状態表示にも対応したが、過去eventの中途停止や完了状態を表すcessation semantics本体は未対応。object casual queryはexplicit `を`/wo-less positive queryでaction-aware filter・leading time/adjunct segmentation・range occurrence filtering済みで、`何回/いつ` lead付きqueryもinner queryをaction filteringしnumeric count surfaceを照合できる。negative casual confirmationもoccurrence filtering済みで、同action positiveは反証として残し、wrong-timeはcounterevidenceまたはevent unknownへ分離済み。wo-lessはindexed topic oracle依存でnested/unindexed topicの語彙依存性があり、`覚えてる？`のcoarse matchingは残る。


### Q24追記: `で/にて` adjunct連鎖はtopic分離済み(2026-12-07、research-log #112)

`家で一人でXをYした` のような入力では、単一adjunct前提のため後続adjunctがtopicへ混入していた。object前の `で/にて` 連鎖をcanonical adjunctとして保持し、count/correctionでも連鎖全体を比較するようにした。event suite全bool pass、realworld 26/26・crowding 20/20+7/7維持。残りはcompanion `と` と並列objectのambiguity、`に`系adjunct、三人称/未来/複文。


### Q24追記2: `に/へ/と一緒に` adjunctもtopic分離済み(2026-12-07、research-log #113)

object前のrecipient/manner/direction/explicit companion adjunctを `で/にて` 連鎖へ追加した。`友達に手紙を渡した` は `手紙を友達に渡した`、`駅で友達と一緒に昼食を食べた` は `昼食を駅で友達と一緒に食べた` にcanonical化できる。event suite全113 bool pass、realworld/crowding無退行。bare `と` と並列objectのambiguity、absolute date adjunctのtime構造化、三人称/未来/複文は残件。


## Q26: 単一favorite-schemaへのcanonical化は知識の種類区別を破壊する(2026-12-06 crowding stressで判明)

現行の設計では retrieval schema が「好きなXは？」の1つしかなく、canonical_user_textが全query(犬とは？/Xは何ですか？)をこの形に強制変換する。canonical_fact_textも常に「ユーザー: 好きな{topic}は？」でrenderする。結果として:

- personal preference「好きな野菜はトマトです」とwiki topic「野菜」はknowledge_indexで同一bare key「野菜」に格納され、canonical formでも完全に同一のepisodeになる
- 「好きな野菜は？」(personal)と「野菜とは？」(encyclopedic)はcanonical化後に**文字列として同一**であり、原理的に区別不能
- 知識を増やすほどpersonal memoryが汚染される構造(#102失敗型3: 野菜queryがwiki aspect+トマトを連結して返した)

これはmemory thesisの核心的問い: **知識の種類(personal/encyclopedic/episodic)はretrieval schemaレベルで分離すべきか？** 分離するならencyclopedic用に別schema(例:「ユーザー: 犬とは？」でrender)をchain trainingで学習させる必要がある——現行モデルは好きな-schemaしか知らない。bs32で学習可能な実験: 2 schema混在chain trainingで interference なく共存できるか。

関連する未解決: crowding stressの型1(gibberish)/型2(wrong replay、正しいepisodeがreconsolidate済みでも猫ですと返る)は**cache容量でなくretrieval精度の問題**。30-50 episode程度の小規模crowdingで既に発生しており、scaling 49/49(均質kana kinds)と実fact(漢字かな混在、異種長)の差がkey structureの絡まりを示唆。manyfacts crowding(Q23追記3)の実運用版。

### Q26追記: server側namespace routingを実用解として採用(2026-12-07、research-log #105)

モデル側schema分離(#104)は失敗したが、server側namespace routingで実運用上の混線は解決した。personal preferenceはknowledge_indexで `user:<topic>`、encyclopedic factは従来通りbare topicに格納し、canonical render時だけnamespaceを剥がす。query formでroutingし、`好きなXは？` はuser namespace、`Xとは？/について教えて` 系はencyclopedic namespaceだけをreconsolidateする。canonical surfaceは同一なのでcopy cache内ではnamespaceを区別できないが、episode compactionが同一promptの古いepisodeを除去するため、常に最後にreconsolidateされた該当namespace episodeだけが残る。交互queryでもpersonal/wikiが正しく入れ替わることを確認した。

残った型1/2相当の失敗はretrieval精度ではなく、最終user発話抽出がtokenizer mergeで壊れるserver bugだった。`ユーザー: ` tokenをid検索していたため、`。\nユーザー: ` や `ユーザー: 好き` のようなmerged tokenに吸収され、noise込みの長いpromptへepisode biasをかけていた。text境界で最終user turnを切ってからencodeする修正でcrowding stress recall 20/20。小容量モデルにschema弁別を学習させる線は現時点では追わず、知識種別はserver/system layerで管理する方針。

## Q25: capacity scalingはどの次元が必要か(2026-12-07追加)

N_EMBD 96→160のpadded width transplantをdocumented recipe/bs32で再検証したが、kanji/realword/scaling/multiturn/wiki80/realworld/crowdingは全てwidth96 controlと同じ満点、manyfactsもcap4096 c100-c300・cap8192 c600まで両者exactだった(research-log #109)。fluencyも改善せず、params/checkpointは2.47倍、CPU latencyは約8%増えたためwidth160は不採用。

現行範囲ではcopy retrievalのbottleneckはN_EMBDではない。次に切り分けるべき候補は、(a)memory_dim/copy_dim/hidden_key_dimなどretrieval key側の次元、(b)heterogeneous/shared-prefix factやwiki300+でのentry選択混線、(c)eviction/importance/semantic retrievalの管理レイヤ。random short factは600件でもexactなので、より実運用に近い知識分布でのstressが必要。

### Q25追記: wiki300 shared-prefix stressでもretrieval失敗は出ず(2026-12-07、research-log #110)

heterogeneous real wiki stressをwidth96 bs32 controlで測定した。cap16384でevictionを避けるとwiki300 canonicalは300/300 exact、cache entry数は11,618だった。先頭300件には `年末まであとN日ある` 共有prefix date factが44件あるが、entry選択混線は観測されなかった。wiki80でも3,080 entriesで80/80。

したがって(b)heterogeneous/shared-prefix factでのretrieval失敗は、少なくともcap内300件規模では再現しない。capacity scalingの主論点はretrieval key次元でなく、全entry scanによるCPU costと、cap超過時のeviction/importance/reconsolidation管理へ移った。write+queryはwiki80 51.599sec→wiki300 318.625sec、queryだけでも0.415→0.579sec/queryであり、accuracyより先に実用性costが壁になっている。

### Q25追記2: read側の全位置scanはlast-position化で除去済み(2026-12-07、research-log #111)

generation時のcopy-cache readは、これまで最終logitsだけを使うのに全 `BLOCK_SIZE` 位置について全entry scanしていた。`memory_after_attention=True` でmemory blockが最後のため、read出力を最終位置だけ計算する `last_only` pathへ変えても数学的に同じ。wiki300 canonical exactを保ったままquery 173.584→103.376sec(0.579→0.345sec/query、40.4%削減)、wiki80でも33.226→22.197sec。realworld 26/26・crowding 20/20+7/7・scaling 49/49無退行で採用。

残るcapacity/CPU frontierは、readの無駄な全位置scanではなく、(a)exact prompt照合のcache ids scanとepisode index構造、(b)write/update pathの逐次scan、(c)partial/free-form generation cost、(d)cap超過時のeviction/importance/reconsolidation管理。conv/attention全列再計算は#123でcache化、lock済みepisode continuationは#124-#126でbulk replay化済み。

## Q27: retrieval keyはsurface formにどれくらいbindされるか(2026-12-07第一回答)

controlled probe(#114)では、generationではなく1回目readのcopy softmaxを直接測定した。`ユーザー: 好きなXは？\n応答: ` exactではanswer-start entry weight 0.9975・top 8/8。`ユーザー: `除去でも0.9343・8/8なのでprefix依存は弱い。一方 `\n応答: ` を外すと0.0065・0/8、bare questionでも0.0011・0/8となり、response boundaryがanswer-start retrievalに必須。`Xとは？` schemaでは0.5049・4/8で、tokenization依存の部分転移に留まる。

第一回答: copy retrievalは厳密な全文一致ではないが、trained surface schema特にresponse boundaryへ強くbindされる。server canonicalizationは現行memory利用の必須layer。#251-#255でfact queryの高頻度形(`の意味は？`、`詳しく教えて`、`が知りたい`、`説明してほしい`、`教えてください/くれる/もらえる`、`おしえて`、`とはなんですか`、`知っている？`、`の意味がわからない`等)と末尾ASCII疑問符・感嘆符・空白正規化を追加したが、ambiguousな間接要求や否定/希求/比較/複合質問まで含む自由文理解は未解決。form invariant retrievalが必要なら、さらなるcanonicalization coverage拡張か、別途chain training/architecture実験が必要。
- date依存fact(`今日は火曜日`等)のexpiration/valid-date metadata。#262で曜日query計算とtime word topicのpersistent write防止、#284/#285で週指定曜日・週末date range回答も入ったが、一般のdate依存factは未対応

- `3回戦`/`2時間目`/`3回目のX`のようなcounter compound/ordinal表現は#272でwrong memory防止のためrejectしたが、positive/negative memoryとしては未対応。`3分間`/`2時間半`は#273でpositive durationとして保持し、#277でbare duration correctionにも対応した。残るのはtopic/action付きduration correction、duration+count複合quantity、negative duration semantics。
