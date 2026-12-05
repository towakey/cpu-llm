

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

## Q18: multi-turn頑健性と200件retrievalのfrontier

prefix学習でmulti-turn化すると200件canonical memoryが194→152に低下(100件は98維持)。
Q15のvariety frontierと同じくkey sharpness問題か。crowd-betaの天井を200件規模で再校正するか、
prefix比率を下げた段階的学習で両立点を探る必要がある。未実験。
