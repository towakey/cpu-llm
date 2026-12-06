# cpu-llm 引き継ぎドキュメント(2026-12-06 最新)

このファイルは新しいセッション/担当者が実験を引き継ぐための現状まとめ。
詳細な経緯は `docs/research-log.md`(#1-#73)、未解決課題は `docs/open-questions.md` を読むこと。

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
- knowledge_index: hermes_knowledge.json(topic→aspects)
- experience_index: hermes_experience_index.json(topic→events)。`XをYました/した/た/だ` の単純な過去文だけparseし、文頭一人称主語とtime語直後の `は` は正規化して落とし、`Xの経験は？` canonical episodeへ変換。indexは全件保持、回答episodeは最新5件+同action時間まとめ圧縮。`昨日何をした？` 時間横断queryも固定時間語で対応し、`__order__` でwrite順保持、event serializationはnewline。event write時はindexのみ更新し、canonical episodeはquery時reconsolidateで作る。同一event反復は `__counts__` で保持し `昨日映画を2回見ました` 形式へcanonical化し、否定形correctionで削除、`XをYのでなくZ` 型correctionで置換、`XをYのはN回だけ` 型correctionで回数を明示更新できる。reconsolidationはsemantic memoryを更新せずcopy cache entryのvalidだけ強制する(research-log #58/#60-#73)
- **推論時 chaining: COPY_CHAIN_BOOST=2.0 がserver既定で有効**(Q23対策、後述)
- **推論時 direct copy decode: COPY_DIRECT_BOOST=16/threshold 0.5/hidden_min 0.18 + byte tokenのみ2倍がserver既定で有効**(長byte decode対策、research-log #37/#40)
- **推論時 exact prompt episode bias: COPY_EPISODE_PROMPT_BOOST=4.0 がserver既定で有効**(chain開始前のみ。cache_token_idsでprompt完全一致episodeへbias、research-log #40)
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
- 実語copy 10/10 / 漢字copy 10/10(byte-level fallbackで開語彙)
- 長文value len12-40全て5/5 / 速度 CPU 1.4-2ms/char、応答0.04-0.1秒

## 突破済みの大きな問題

1. 語彙欠損→greedy tokenizer再構築+かな網羅(merge数変化でindex再シャッフル問題に注意、BASE_META pinningで対策済み)
2. 漢字→byte-level fallback(語彙外文字はUTF-8バイト列、copy機構がバイト列をコピー)
3. write-echo干渉(Q23の一部)→fact write turnをpromptから除去
4. **copy continuation混線(Q23核心)→batched読み出しpathへのcontinuation chaining(boost 2.0)で解決**。
   shared-prefixペア(東京/富士山)も正解。計装で判明: 「混線」でなくsoftmax加重平均による「混合」だった
5. fact canonicalize(server側で「XはYです」を学習済みschemaに変換)+複合value蓄積+ground-truth fallback
6. **episode内continuation/termination→exact prompt episode内のchain direct copy + 1token overlap write chunkingでwiki80 80/80**(research-log #41)

<!-- 2026-12-06追記3: bs32採用(#101、throughput 3.2x品質同等)。ただしcopy-cache学習はkernel-launch-boundでGPU並行実行すると効率崩壊——学習は1本ずつserialで。crowding stress(#102)が真のfrontier: personal recall 14/20、失敗3型(gibberish/wrong-replay/schema衝突)。Q26参照。echo2実験(ECHO_RATIO=0.4 documented recipe bs32)はjapanese_bs32_docをctrlとして再測定中 -->
<!-- 2026-12-06追記2: knowledge index1556件(wiki531+pokemon1025、ingest_pokemon.py)。test_server_realworld_stress.py 26/26が実運用bench基準。negative-compound correction対応済。server testは全*_PATH override必須(汚染事故あり)。Q24週/月日付解決実装済 -->
<!-- 2026-12-06追記: #95でquery echo filtering採用(server側)、#96 echo chain trainingはnegative result。#97でwiki569件ingest commit済(hermes_knowledge.json)。hermes_fast_memory.ptはcommitしない設計。validate_knowledge.pyで検証可。MSYS quirk: child bash script内exportはpythonに伝播しない——sourceかinline envで起動すること。evalenv.shをsourceしてからeval -->
## 現在のfrontier(未解決、優先度順)

1. **wrong episode lock-in耐性の残り**: retrieval confidenceではwrongを弾けないことが判明し、serverのquestion-shaped promptではexact-match gateを採用済み。`どういう意味/のこと教えて/何なの` 系もcanonical化済み。残りは助詞省略・音声ゆれ等の未登録言い換え、standalone生成品質、意味的に近いが正しいepisodeとの区別(research-log #69/#81/#91)
2. Q19: 長期運用のentry管理。wiki160 cap4096は107/160でFIFO wall。cap8192はwiki160満点だがscaling 24/49へ退行し不採用。serverではrewrite compaction+episode eviction+index reconsolidation+rewrite importance+canonical write forceを採用し、interleaved important 0/3→3/3、rewrite+crowding testでもforce+boost時のみexact、実HTTP cap90でもboostありだけworking memory残存。persistent importanceをreconsolidate/canonical write時accessへseedするとevict済み高頻度factも残存。importanceは半減期7日・上限8の日単位lazy decay・専用store・10回batch flushへ移行済み。残りはparameter実使用較正・write-back consolidation・大episode monopoly(research-log #46-#49/#74/#75/#82-#86)
3. Q24: event memoryの構造化境界。時間横断query・write順・newline serialization・canonical rewrite安定化・反復回数・否定形削除・置換correction・明示/対象省略の回数差分減算・相対日付表現canonical化・day精度の絶対日付解決・日別回数・日付別count/delete/replacement correction・bare correctionの参照occurrence dateは解決済み。対象省略correctionと`最後のは嘘`はlast referenced eventを使う。残りはtopic queryの全件参照/発話単位履歴、週/月単位の日付解決、三人称/場所/未来/複文などparser拡張、semantic retrieval
4. parametric fluencyは1.46M params級でも意味coherenceが出ないと確認済み——pivot済み、追求しない

copy vector→byte token写像問題は direct copy decode で大きく改善し、boost16で長漢字8/8・manyfacts 76/76・全ベンチ無退行(research-log #37/#39)。exact prompt episode bias+byte-aware directでwiki80 61/80、さらにepisode-aware chain direct+chunk overlapでwiki80 canonical **80/80**、unique span direct lock-in+ingestion修正+初回lock初期化修正でparaphraseも **80/80**(research-log #40/#41/#43/#44)。制御ベンチマーク上のepisode内byte continuation/terminationとparaphrase初手選択問題は解決済み。

## 運用ルール

- 学習はchain training必須(ゼロからはcopy-cache key構造が形成されない。INIT_CHECKPOINT指定)
- 学習scriptは固定ファイル名 checkpoints/japanese_instruction_seed1337.pt に書く→**即座にcpで永久名保存**
- eval scriptはCHECKPOINT env参照。新shellでexportを忘れると旧checkpointを測って虚偽の退行に見える
- heredocでパッチを書くときはreplace適用をassert/確認する(サイレント失敗でcorpus破壊の前例)
- git commit/pushは定期的に。negative resultも正直に研究ログへ
- Issueは時々チェック(#2/#3はtowakey本人、実験コメント投稿済み)
- 意見募集はSlackで行う運用(docs/opinion-solicitation.md がドラフト。投稿はSlack連携済みの新セッションから)

## 実験の進め方の指針

- 小さく検証→スケール測定→採否の判断を速く回す。採用は全ベンチマーク無退行が条件
- 「もし途中で全く新しいアイデア思いついたら迷わず試してみて」(ユーザー)


