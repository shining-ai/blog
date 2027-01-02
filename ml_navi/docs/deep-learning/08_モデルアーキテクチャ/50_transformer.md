---
draft: false
---

# Transformer

## Transformer とは

Transformer とは、

> **Attention を使う層を何層も重ねて、文脈を読み取る**モデルの構造

です。

Attention は、関係の深いトークンに注目し、その情報を受け取る仕組みです。
詳しくは、[Attention](../07_モデルの部品/40_attention.md) の記事で説明しています。

GPT をはじめ、主な言語モデルは Transformer を土台に作られています（2026年12月時点）。
たとえば下の図の Transformer は、Attention を使う層を24層重ねて文脈を読み取り、「毎朝コーヒーに砂糖とミルクを入れて」の続きを「飲む」と予測しています。

![左は、Attention を使う層が24層重なっている様子。「毎朝コーヒーに砂糖とミルクを入れて」を1層目に入力し、24層目まで順に計算します。右は続きの予測で、「飲む」が0.29、「飲み」と「飲んで」が0.10です](./_assets/transformer_overview.webp)

図は、[sarashina2.2-0.5b](https://huggingface.co/sbintuitions/sarashina2.2-0.5b) という小さな日本語の言語モデルで調べた例です。
文章から続きを予測するまでの全体の流れは、[自然言語処理](../../applications/13_自然言語処理/00_natural_language_processing.md)の記事で説明しています。

## Transformer の構造

1つの層は、Attention と FFN（Feed Forward Network）の組でできています。

Attention は、ほかのトークンから情報を受け取ります。
FFN は、受け取った情報と学習した知識を結び付け、新しい意味を読み取ります。
たとえば、「を入れて」が「コーヒー」と「砂糖」の情報を受け取ると、FFN は、文章に書かれていない「飲む」という意味を読み取ります。

Transformer は、この組を何層も重ねます。

![Transformer の1つの層の構造。入力はトークンのベクトル。Attention でほかのトークンから情報を受け取り、FFN で受け取った情報から新しい意味を読み取ります。この組を24回繰り返し、文脈を反映したベクトルを出力します](./_assets/transformer_structure.webp)

層を何層も重ねると、学習がうまく進まなくなることがあります。
そのため、実際の層には、計算した結果を元のベクトルに足す**残差接続**と、ベクトルの大きさをそろえる**正規化**も入っています。

モデルは、最後の層が出力したベクトルを使って、続きを予測したり、文章を分類したりします。

### 層を重ねる理由

層を重ねるのは、前の層で読み取った文脈を使って、さらに複雑な文脈を読み取るためです。

たとえば「コーヒーを買って、それに砂糖を入れて」では、先に「それに」の意味が分からないと、何に砂糖を入れるのかも分かりません。
そこで、Transformer は、次のように2つの層で順に意味を読み取ります。

- **1層目**: 「それに」が「コーヒー」に注目し、「コーヒーに」という意味だと分かります。「を入れて」も「それに」に注目しますが、同じ層で分かったばかりの意味はまだ使えないので、何に入れるのかは分かりません
- **2層目**: 「を入れて」がもう一度「それに」に注目します。1層目で分かった「それに」の意味を使えるので、「コーヒーに入れる」という意味だと分かります

![左は1層目。「それに」は「コーヒー」に注目し、「コーヒーに」という意味だと分かります。「を入れて」は「それに」に注目しますが、何に入れるのかはまだ分かりません。右は2層目。「を入れて」は、「コーヒーに」という意味だと分かった「それに」に注目し、「コーヒーに入れる」という意味だと分かります](./_assets/transformer_layers.webp)

図は、2層に簡略化した例です。
実際のモデルは、もっと多くの層を重ねて、文章全体の文脈を読み取ります。

### 位置の情報を加える理由

文章の意味は、トークンの順番によって変わります。
たとえば、次の2つの文章は、使っているトークンは同じですが、入れるものと入れる先が逆です。

- コーヒーに砂糖を入れて
- 砂糖にコーヒーを入れて

ところが、Attention が比べるのはトークンの意味だけで、順番は見ていません。
そのため、このままでは2つの文章を区別できません。

そこで、Transformer は、Attention で比べる前に、何番目のトークンかという**位置の情報**を、それぞれのトークンのベクトルに加えます。
この仕組みを、位置エンコーディング（Positional Encoding）と呼びます。

![「を入れて」が受け取る情報の比較。左は位置の情報がない場合。「コーヒーに砂糖を入れて」でも「砂糖にコーヒーを入れて」でも、受け取る情報は「コーヒー」「に」「砂糖」で同じになり、区別できません。右は位置の情報がある場合。「コーヒー」が1番目か3番目かが違うので、区別できます](./_assets/transformer_position.webp)

位置の情報があると、「に」のすぐ前にあるのが「コーヒー」か「砂糖」かが分かるので、何に入れるのかを読み取れます。

位置の情報を加える場所は、モデルによって違います。
BERT は1層目に入力する前に1回だけ、Llama は各層の Attention の中で加えます。

## GPT 型と BERT 型

Transformer は、Attention で見るトークンの範囲によって、主に2つの型に分かれます。

| 型 | 見る範囲 | 得意なこと | モデルの例 |
|---|---|---|---|
| GPT 型（デコーダ型） | 前のトークンだけ | 文章の続きを書く | GPT、Llama |
| BERT 型（エンコーダ型） | 前と後ろの両方 | 文章を分類する、検索する | BERT |

![「砂糖」の計算で見るトークンの範囲。左の GPT 型は「砂糖」より前の「毎朝」「コーヒー」「に」だけを見ます。右の BERT 型は、後ろの「と」「ミルク」「を入れて」も見ます](./_assets/transformer_types.webp)

GPT 型が前のトークンだけを見るのは、続きを書くときに、後ろのトークンがまだないからです。

エンコーダとデコーダの両方を持つ**エンコーダ・デコーダ型**もあります。
エンコーダが元の文章を読み、デコーダが新しい文章を書くので、翻訳や要約に使われます。
T5 などが該当します。

## RNN との違い

Transformer が登場する前は、文章を前から1トークンずつ順に読む RNN（Recurrent Neural Network）がよく使われていました。
Transformer が RNN に代わって使われるようになったのは、次の2つの点で優れているからです。

- **離れたトークンの情報**: RNN では、間のトークンを順に通って届くので、途中で薄れやすくなります。Transformer では、離れていても、Attention で直接受け取れます
- **学習の速さ**: RNN は、前のトークンの計算が終わるまで、次のトークンを計算できません。Transformer は、すべてのトークンを同時に計算できるので、学習が速くなります

![「毎朝コーヒーに砂糖とミルクを入れて」を計算する様子の比較。左の RNN は、7つのトークンを1番目から7番目まで順に計算します。「コーヒー」の情報は、となりのトークンへ1つずつ渡されるので、途中で薄れやすくなります。右の Transformer は、すべてのトークンを同時に計算し、「を入れて」が「コーヒー」の情報を直接受け取れます](./_assets/transformer_rnn.webp)

次の図は、RNN と Transformer の1層で、1つの文章を学習する時間を測った結果です（GPU は NVIDIA GeForce RTX 3070）。

![1つの文章を学習する時間の折れ線グラフ。横軸は文章の長さで、1,000トークンから8,000トークンまで。RNN の時間は文章の長さに比例して増え、8,000トークンで214ミリ秒です。Transformer の時間は、どの長さでも RNN より短く、8,000トークンで64ミリ秒です](./_assets/transformer_speed.webp)

時間に差が出るのは、GPU の使い方が違うためです。
GPU には、計算を行う**コア**がたくさんあり、多くの計算を同時にできます。

- **RNN**: 前のトークンの計算が終わるのを待つので、一度に少しのコアしか使えません。計算の回数はトークンの数と同じで、文章が2倍になると、回数も2倍になります
- **Transformer**: すべてのトークンをまとめて計算し、多くのコアを同時に使います。そのため、計算量は RNN より多くても、少ない回数で終わります。ただし、文章が2倍になると、Attention で行うトークンどうしの比較は4倍に増えます。1回では計算しきれなくなるので、長い文章では回数が増えていきます

![GPU の使い方の比較。4トークンの文章では、RNN はコアを1つだけ使う計算を4回くり返し、Transformer はすべてのコアを使って1回で計算します。2倍の8トークンの文章では、RNN は2倍の8回、Transformer は4倍の4回に増えますが、Transformer のほうが少ない回数で終わります](./_assets/transformer_gpu.webp)

図は、コアを16個に簡略化した例です。
実際の RTX 3070 には、5,888個のコアがあります。

RNN より学習が速くなったことで、大量の文章を使って、大規模な言語モデルを作れるようになりました。

## 使用場面

Transformer は、文章のほか、画像や音声にも使われています。

| 分野 | 使いみち | モデルの例 |
|---|---|---|
| 文章 | 続きを書く、分類する、翻訳する | GPT、BERT、T5 |
| 画像 | 画像を小さく区切り、何が写っているかを見分ける | Vision Transformer（ViT） |
| 音声 | 話した言葉を文字にする | Whisper |

## まとめ

Transformer は、**Attention を使う層を何層も重ねて、文脈を読み取る**モデルの構造です。

- 1つの層は、情報を受け取る **Attention** と、新しい意味を読み取る **FFN** の組でできています
- 前の層で読み取った文脈を次の層で使うので、**層を重ねる**ほど、複雑な文脈を読み取れます
- トークンのベクトルに**位置の情報**を加えて、順番の違いを区別します
- **GPT 型**は前のトークンだけを見て続きを書き、**BERT 型**は前と後ろの両方を見て文章を分類します
- **RNN** と違い、離れたトークンの情報を直接受け取れます。すべてのトークンを同時に計算できるので、学習も速くなります

## 参考文献

- Vaswani, A., et al. (2017). ["Attention Is All You Need."](https://arxiv.org/abs/1706.03762) *NeurIPS*.（Transformer）
- Radford, A., et al. (2018). ["Improving Language Understanding by Generative Pre-Training."](https://cdn.openai.com/research-covers/language-unsupervised/language_understanding_paper.pdf) *OpenAI*.（GPT）
- Devlin, J., et al. (2019). ["BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding."](https://arxiv.org/abs/1810.04805) *NAACL*.
- Raffel, C., et al. (2020). ["Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer."](https://arxiv.org/abs/1910.10683) *JMLR*.（T5）
- Dosovitskiy, A., et al. (2021). ["An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale."](https://arxiv.org/abs/2010.11929) *ICLR*.（Vision Transformer）
- Geva, M., et al. (2021). ["Transformer Feed-Forward Layers Are Key-Value Memories."](https://arxiv.org/abs/2012.14913) *EMNLP*.（FFN の役割）
- Elhage, N., et al. (2021). ["A Mathematical Framework for Transformer Circuits."](https://transformer-circuits.pub/2021/framework/index.html) *Transformer Circuits Thread*.（層を重ねる理由）
- Touvron, H., et al. (2023). ["LLaMA: Open and Efficient Foundation Language Models."](https://arxiv.org/abs/2302.13971) *arXiv*.（Llama）
- Radford, A., et al. (2023). ["Robust Speech Recognition via Large-Scale Weak Supervision."](https://arxiv.org/abs/2212.04356) *ICML*.（Whisper）
