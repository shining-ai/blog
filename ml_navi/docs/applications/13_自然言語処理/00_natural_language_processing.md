---
draft: false
---

# 自然言語処理

## 自然言語処理とは

自然言語処理（Natural Language Processing、NLP）とは、

> 人が使う**言葉をコンピュータで扱う**技術

です。

自然言語とは、日本語や英語のように、人がふだん使っている言葉のことです。
たとえば下の図では、コーヒーの感想を読み取り、満足しているか、どの商品の話か、何の香りがよいかを答えています。

![左は入力の文章「このコーヒーは香りがよくて、とてもおいしい。」。右は答え。分類は満足、抽出はコーヒー、質問応答は「コーヒーの香りです。」](./_assets/natural_language_processing_overview.webp)

コンピュータが計算できるのは数値だけなので、文章はそのままでは扱えません。
しかも、同じ語でも、前後の語によって意味が変わります。
この2点が、自然言語処理を難しくしています。

## 自然言語処理の5つの工程

自然言語処理は、次の5つの工程に分けて考えると、理解しやすくなります。

| 工程 | やること | 部品の名前 |
|---|---|---|
| 1. トークン化 | 文章を、処理しやすい単位に区切る | トークナイザー |
| 2. ベクトル化 | 区切った単位を、数値の並びに変える | 埋め込み層 |
| 3. 文脈の反映 | 周りの語に合わせて、数値を変える | バックボーン（Transformer など） |
| 4. 出力の予測 | 答えの候補に、確率を付ける | ヘッド |
| 5. 出力の組み立て | 予測をもとに、最終的な答えを作る | 後処理 |

「部品の名前」は、その工程を受け持つ部分の呼び名です。
モデルの解説やプログラムによく出てくるので、知っておくと役立ちます。

ここからは、「コーヒーに砂糖と」という書きかけの文章を例に、続きを書くまでの処理を順に追います。
図と数値は、[sarashina2.2-0.5b](https://huggingface.co/sbintuitions/sarashina2.2-0.5b) という小さな日本語の言語モデルで処理したときのものです。
区切り方やベクトルの次元数などは、モデルによって違います。

![自然言語処理の5つの工程。「コーヒーに砂糖と」を4つのトークンに区切り、それぞれをベクトルに変え、周りの語の情報を加え、次に来るトークンの確率を出し、「ミルクを入れて飲む。」という続きを組み立てます](./_assets/natural_language_processing_steps.webp)

### 工程1：トークン化

![左は入力の文章「コーヒーに砂糖と」、右は区切った結果。「コーヒー」「に」「砂糖」「と」の4つのトークンになっています](./_assets/natural_language_processing_step1.webp)

文章を、処理しやすい単位に区切ります。
区切った1つ1つを**トークン**と呼びます。
モデルは、扱えるトークンの一覧（**語彙**）を持っています。

トークンは、単語と同じとは限りません。
珍しい単語は、さらに細かい部分に区切られます。
こうすると、語彙にない単語も、部分の組み合わせで表せます。

### 工程2：ベクトル化

![左は4つのトークン、右はそれぞれの1,280次元のベクトル。数値の並びと、それを色で表した帯を示しており、帯の長さはどれも同じで、模様はトークンごとに違います](./_assets/natural_language_processing_step2.webp)

トークンごとに決まった数値の並び（**ベクトル**）を割り当てます。
このベクトルを**埋め込み**と呼びます。
この例のモデルでは、1つのトークンを1,280次元のベクトルにします。

ベクトルの中身は学習で決まり、使われ方の似た語ほど、似たベクトルになりやすくなります。
この例のモデルでは、「砂糖」との類似度は「蜂蜜」が 0.38、「電車」が 0.07 でした。
類似度は、2つのベクトルがどれだけ似ているかを表す値で、同じベクトルなら 1.00 です。

### 工程3：文脈の反映

![左は文脈を反映する前の「と」。「コーヒーに砂糖と」と「煮魚に砂糖と」で同じベクトルで、類似度は1.00。右は反映した後で、2つのベクトルは違うものになり、類似度は0.76](./_assets/natural_language_processing_step3.webp)

工程2では文脈を考慮しないので、同じトークンなら同じベクトルになります。
つまり、「コーヒーに砂糖と」の「と」と、「煮魚に砂糖と」の「と」が、同じベクトルになります。
これでは、続きを書き分けられません。

そこで、周りの語の情報を加えて、文脈に合ったベクトルに変えます。
右の図では、2つの「と」が違うベクトルになりました。

### 工程4：出力の予測

![左は「コーヒーに砂糖と」の次が空欄の文章、右は次に来るトークンの確率。ミルク0.18、塩0.10、牛乳0.05、バター0.05、レモン0.04と続きます](./_assets/natural_language_processing_step4.webp)

工程3で作ったベクトルを使って、答えの候補に確率を付けます。
続きを書く場合の候補は、モデルが扱えるすべてのトークン（語彙）です。
この例では、102,400個のトークンの中で「ミルク」の確率が一番高くなりました。

「煮魚に砂糖と」の場合は、「塩」が 0.24、「醤油」が 0.23 で上位に来ます。
工程3で加えた文脈が、予測の違いとして表れています。

候補は、用途によって変わります。
感想を分類する場合は、「満足」「不満」といったクラスが候補になります。

### 工程5：出力の組み立て

![左は1トークンずつ足していく様子。ミルク、を入れて、飲む、句点の順に足しています。右はできあがった「コーヒーに砂糖とミルクを入れて飲む。」](./_assets/natural_language_processing_step5.webp)

工程4で分かるのは、次の1トークンだけです。
文章にするには、選んだトークンを後ろに足し、工程2〜4（ベクトル化、文脈の反映、出力の予測）をもう一度行います。
これを繰り返して、続きを書いていきます。
この例では、「。」が出たところで止めました。

ここでは、確率が一番高いトークンを毎回選びました。
確率に応じてランダムに選ぶ方法もあり、その場合は、同じ入力でも毎回違う文章になることがあります。

分類の場合は繰り返しがなく、確率が一番高いクラスを答えて終わりです。

## 手法ごとの違い

手法の違いは、**それぞれの工程をどうやって行うか**にあります。
次の表は、代表的な4つの手法を、工程ごとに比べたものです。
TF-IDF と BERT は文章の分類、Seq2Seq は翻訳、GPT-3 は続きを書く場合の処理です。

| 工程 | TF-IDF + 分類器 | Seq2Seq（2014） | BERT（2019） | GPT-3（2020） |
|---|---|---|---|---|
| 1. トークン化 | 単語に区切る | 単語に区切る | 単語より細かい単位にも区切る | 単語より細かい単位にも区切る |
| 2. ベクトル化 | 文章ごとに単語を数え、珍しい語ほど重くする（学習しない） | 学習したベクトルを割り当てる | 学習したベクトルを割り当てる | 学習したベクトルを割り当てる |
| 3. 文脈の反映 | 行わない（語順の情報は失われる） | LSTM で1語ずつ順に読み、内容を覚えておく | Transformer で、前と後ろの両方の語を見る | Transformer で、前の語だけを見る |
| 4. 出力の予測 | 分類器で、クラスの確率を出す | 次に来る単語の確率を出す | クラスの確率を出す | 次に来るトークンの確率を出す |
| 5. 出力の組み立て | 確率が一番高いクラスを選ぶ | 単語を1つずつ足していく | 確率が一番高いクラスを選ぶ | トークンを1つずつ足していく |

新しい手法を学ぶときも、5つの工程をそれぞれどう実現しているかに注目すると、理解しやすくなります。

## 自然言語処理技術の推移

自然言語処理では、単語を数える方法から、語の意味や文脈を大量の文章から学習する方法へと移ってきました。
ニューラルネットワークを使う手法は、得意なことによって、大きく3つの系統に分かれます。

- **理解する**: 文章の意味をベクトルで表し、分類や検索に使います
- **変換する**: 文章を読み取り、別の文章に直します。翻訳や要約に向いています
- **続きを書く**: 次のトークンの予測を繰り返して、文章を作ります

![自然言語処理技術の系統図。TF-IDF から Word2Vec、ELMo、BERT へ続く「理解する」系統、RNN / LSTM から Seq2Seq、Attention、Transformer、T5 と続く「変換する」系統、GPT、GPT-3、InstructGPT と続く「続きを書く」系統の3つがあります。ELMo は LSTM の技術を、BERT と GPT は Transformer の技術を取り入れています](./_assets/natural_language_processing_history.webp)

新しい手法は、それまでの手法の課題を解決する形で生まれてきました。
主な課題と、その解決方法は次のとおりです。

| 年 | それまでの課題 | 解決方法 |
|---|---|---|
| 1972 | どの文書にも出る語と、特徴的な語を区別できなかった | 珍しい語ほど重くする IDF が提案され、後に TF-IDF として広まった |
| 1990 | 語の並び順を、ニューラルネットワークで扱いにくかった | RNN が、それまでの内容を覚えながら、語を1つずつ順に読むようにした |
| 1997 | RNN は、離れた語の情報を忘れやすかった | LSTM が、覚えておく情報を調整する仕組みを加えた |
| 2013 | 単語を数えるだけでは、意味の近さが分からなかった | Word2Vec が、周りに出てくる語を手がかりに、語のベクトルを学習した |
| 2014 | 入力と出力の長さが違う変換を、ニューラルネットワークで扱いにくかった | Seq2Seq が、読み取る LSTM と書き出す LSTM に分けた |
| 2015 | Seq2Seq は、長い文章を1つのベクトルに詰め込むので、情報が抜け落ちやすかった | RNN に Attention を加え、書き出すたびに必要な語へ注目するようにした |
| 2017 | RNN / LSTM は語を順番に処理するので、並列に計算しにくかった | Transformer が、RNN / LSTM を使わず、Attention を中心に組み立てた |
| 2018 | 同じ語は、どの文脈でも同じベクトルだった | ELMo が、前向きと後ろ向きの LSTM で、文脈によって変わるベクトルを作った |
| 2018〜2019 | 用途ごとに、正解を付けたデータが大量に必要だった | GPT と BERT が、正解を付けていない大量の文章で先に学習し（事前学習）、少ないデータで用途に合わせた |
| 2020 | 用途ごとに、追加の学習が必要だった | GPT-3 が、入力の中で例をいくつか見せるだけで、多くの用途に対応した |
| 2022 | 続きは書けても、指示どおりに答えるとは限らなかった | InstructGPT が、人の評価を使って、指示に従うように学習した |

InstructGPT の考え方は、ChatGPT のような対話型の AI につながっています。
GPT-3 や InstructGPT のように、大量の文章で学習した大規模なモデルを、**大規模言語モデル（LLM）** と呼びます。

新しい手法が、古い手法をすべて置き換えたわけではありません。
たとえば TF-IDF の考え方は、計算が軽く、結果の理由も分かりやすいので、今も文書の検索などに使われています。

## 使用場面

- **検索**: 質問に合った文書を探す
- **翻訳**: 文章を別の言語に直す
- **要約**: 長い文書や会議の記録を短くまとめる
- **問い合わせ対応**: 質問に自動で答える、内容ごとに担当へ振り分ける
- **感想の分析**: 口コミやアンケートから、満足や不満を読み取る
- **文章やコードの作成**: 下書きを作る、書きかけの続きを補う

文章を作るモデルは、もっともらしい続きを書いているだけなので、事実と違う内容を書くことがあります。
これを**ハルシネーション**と呼びます。
正確さが必要な場面では、内容の確認が欠かせません。

## LLM の文章生成を速くする仕組み

LLM は、文章を1トークンずつ書くので、長い答えほど、書き終わるまでに時間がかかります。
LLM が文章を速く書けるように、次のような手法が使われています。

| 手法 | やること |
|---|---|
| KV キャッシュ | 前のトークンの計算結果を取っておき、次のトークンを書くときに使い回す |
| プレフィックスキャッシュ | 入力の先頭が前の質問と同じなら、その部分の計算結果を使い回す |
| 投機的デコーディング | 小さなモデルが書いた下書きを、大きなモデルがまとめて確かめる |
| 量子化 | モデルの中の数値を粗くして、GPU がメモリから読むデータの量を減らす |
| バッチ処理 | 複数の人の文章を、GPU でまとめて計算する |

基本になるのは KV キャッシュで、ほかの4つの手法は KV キャッシュと組み合わせて使われます。

## まとめ

自然言語処理は、人が使う**言葉をコンピュータで扱う**技術です。
処理の流れは、次の5つの工程に分けられます。

1. **トークン化**: 文章を、処理しやすい単位に区切る
2. **ベクトル化**: 区切った単位を、数値の並びに変える
3. **文脈の反映**: 周りの語に合わせて、数値を変える
4. **出力の予測**: 答えの候補に、確率を付ける
5. **出力の組み立て**: 予測をもとに、最終的な答えを作る

TF-IDF、Seq2Seq、BERT、GPT などの手法は、この工程のやり方が違います。
技術の進歩とともに、単語を数える方法から、語の意味や文脈を大量の文章から学習する方法へと移ってきました。

## 参考文献

- Jurafsky, D., & Martin, J. H. ["Speech and Language Processing."](https://web.stanford.edu/~jurafsky/slp3/)（自然言語処理全体の教科書）
- Spärck Jones, K. (1972). ["A Statistical Interpretation of Term Specificity and Its Application in Retrieval."](https://doi.org/10.1108/eb026526) *Journal of Documentation*.（IDF）
- Elman, J. L. (1990). ["Finding Structure in Time."](https://doi.org/10.1207/s15516709cog1402_1) *Cognitive Science*.（RNN）
- Hochreiter, S., & Schmidhuber, J. (1997). ["Long Short-Term Memory."](https://doi.org/10.1162/neco.1997.9.8.1735) *Neural Computation*.（LSTM）
- Mikolov, T., et al. (2013). ["Efficient Estimation of Word Representations in Vector Space."](https://arxiv.org/abs/1301.3781) *arXiv:1301.3781*.（Word2Vec）
- Sutskever, I., Vinyals, O., & Le, Q. V. (2014). ["Sequence to Sequence Learning with Neural Networks."](https://arxiv.org/abs/1409.3215) *NeurIPS*.（Seq2Seq）
- Bahdanau, D., Cho, K., & Bengio, Y. (2015). ["Neural Machine Translation by Jointly Learning to Align and Translate."](https://arxiv.org/abs/1409.0473) *ICLR*.（Attention）
- Sennrich, R., Haddow, B., & Birch, A. (2016). ["Neural Machine Translation of Rare Words with Subword Units."](https://arxiv.org/abs/1508.07909) *ACL*.（単語より細かい単位への分割）
- Vaswani, A., et al. (2017). ["Attention Is All You Need."](https://arxiv.org/abs/1706.03762) *NeurIPS*.（Transformer）
- Peters, M. E., et al. (2018). ["Deep Contextualized Word Representations."](https://arxiv.org/abs/1802.05365) *NAACL*.（ELMo）
- Radford, A., et al. (2018). ["Improving Language Understanding by Generative Pre-Training."](https://cdn.openai.com/research-covers/language-unsupervised/language_understanding_paper.pdf) *OpenAI*.（GPT）
- Devlin, J., et al. (2019). ["BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding."](https://arxiv.org/abs/1810.04805) *NAACL*.
- Raffel, C., et al. (2020). ["Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer."](https://arxiv.org/abs/1910.10683) *JMLR*.（T5）
- Brown, T. B., et al. (2020). ["Language Models are Few-Shot Learners."](https://arxiv.org/abs/2005.14165) *NeurIPS*.（GPT-3）
- Ouyang, L., et al. (2022). ["Training Language Models to Follow Instructions with Human Feedback."](https://arxiv.org/abs/2203.02155) *NeurIPS*.（InstructGPT）
- Pope, R., et al. (2023). ["Efficiently Scaling Transformer Inference."](https://arxiv.org/abs/2211.05102) *MLSys*.（KV キャッシュ）
- Zheng, L., et al. (2024). ["SGLang: Efficient Execution of Structured Language Model Programs."](https://arxiv.org/abs/2312.07104) *NeurIPS*.（プレフィックスキャッシュ）
- Leviathan, Y., Kalman, M., & Matias, Y. (2023). ["Fast Inference from Transformers via Speculative Decoding."](https://arxiv.org/abs/2211.17192) *ICML*.（投機的デコーディング）
- Frantar, E., et al. (2023). ["GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers."](https://arxiv.org/abs/2210.17323) *ICLR*.（量子化）
- Yu, G.-I., et al. (2022). ["Orca: A Distributed Serving System for Transformer-Based Generative Models."](https://www.usenix.org/conference/osdi22/presentation/yu) *OSDI*.（バッチ処理）
