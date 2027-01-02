---
draft: false
---

# Attention

## Attention とは

Attention（注意機構）とは、

> **関係の深いトークンに注目し、その情報を受け取る**仕組み

です。

同じ単語でも、文脈によって意味が変わります。
たとえば「を入れて」の意味は、次のように違います。

- コーヒーに砂糖**を入れて**: 加える
- パソコンの電源**を入れて**: 動かす

「を入れて」だけを見ても、どちらの意味かは分かりません。
Attention を使うと、モデルは文章の中の関係の深いトークンに注目し、文脈に合った意味を読み取れます。
下の図では、「を入れて」が「コーヒー」に注目し、その情報を受け取ることで、「加える」という意味だと分かります。

![左は「毎朝コーヒーに砂糖とミルクを入れて」の「を入れて」が「コーヒー」に注目する様子。右は「コーヒー」の情報を受け取る前と後の比較で、受け取る前は「加える」か「動かす」か分からず、受け取った後は「加える」だと分かります](./_assets/attention_overview.webp)

## Attention の仕組み

### Query・Key・Value

モデルは、各トークンのベクトルから、次の3つのベクトルを計算します。

| ベクトル | 役割 | 「を入れて」の場合 |
|---|---|---|
| **Query** | 探しているもの | 何に入れる？ |
| **Key** | 探してもらうための見出し | 動作 |
| **Value** | 注目されたときに渡す中身 | 「加える」「動かす」などの意味 |

### 情報を受け取る流れ

「を入れて」は、次の3つの手順で、ほかのトークンから情報を受け取ります。

1. 「を入れて」の Query を、すべてのトークンの Key と比べます
2. Query と Key が合うトークンほど、注目の度合い（Attention Weight）を大きくします
3. すべてのトークンの Value を、注目の度合いの割合で足し合わせます

![「を入れて」の Query「何に入れる？」を、すべてのトークンの Key と比べる様子。注目の度合いは「コーヒー」が61%、「に」が21%、「を入れて」が10%で、ほかは5%以下です。この割合で Value を足し合わせ、「コーヒー」の情報を一番多く受け取ります](./_assets/attention_qkv.webp)

図では、「何に入れる？」という Query に「コーヒー」の Key がよく合うので、「を入れて」は「コーヒー」の情報を一番多く受け取ります。

受け取った情報を元の「を入れて」のベクトルに足すと、文脈が反映されたベクトルになります。

図の注目の度合いは、[sarashina2.2-0.5b](https://huggingface.co/sbintuitions/sarashina2.2-0.5b) という小さな日本語の言語モデルで調べたものです。

### 計算式

3つの手順を1つの式にまとめると、次のようになります。
$Q$、$K$、$V$ は、すべてのトークンの Query、Key、Value を並べた行列です。

$$
\mathrm{Attention}(Q, K, V) = \mathrm{softmax}\left(\frac{QK^\top}{\sqrt{d_k}}\right)V
$$

1. $QK^\top$ で、Query と Key を比べます。よく合うほど、大きな値になります
2. $\mathrm{softmax}$ で、合計が100%になる注目の度合いに変えます。その前に、値が大きくなりすぎないように $\sqrt{d_k}$（$d_k$ は Key の次元数）で割ります
3. $V$ を掛けて、注目の度合いの割合で Value を足し合わせます

## Multi-Head Attention

「を入れて」の意味を読み取るには、「何に入れるか」だけでなく、「何を入れるか」も必要です。
しかし、1回の Attention で決まる注目の度合いは、1通りだけです。

そこで、多くのモデルは、何通りもの Attention を並行して計算します。
この1つ1つを**ヘッド**と呼び、ヘッドを複数使う仕組みを **Multi-Head Attention** と呼びます。
同じトークンでも、ヘッドごとに Query、Key、Value は異なります。

![「を入れて」から見た注目の度合いを、2つのヘッドで比べた棒グラフ。Query が「何に入れる？」のヘッドは「コーヒー」が61%、「に」が21%です。Query が「何を入れる？」のヘッドは「砂糖」と「ミルク」が39%ずつです](./_assets/attention_multi_head.webp)

図では、左のヘッドは「コーヒー」に、右のヘッドは「砂糖」と「ミルク」に注目しています。
モデルは、それぞれのヘッドが受け取った情報を1つにまとめ、いろいろな関係を読み取ります。

## Attention の長所と短所

- **長所**: 離れた場所にあるトークンからも、情報を直接受け取れます
- **短所**: すべてのトークンどうしを比べるので、計算量がトークン数 $n$ に対して $O(n^2)$ になります

## Attention の種類

Attention は、どのトークンを見るかによって、主に3つの種類に分かれます。

- **Self-Attention**: 同じ文章の、前と後ろの両方を見ます。文章全体を読んで分類する BERT などが使います
- **Causal Self-Attention**: 同じ文章の、前だけを見ます。文章の続きを書く GPT などが使います。続きを書くときは、後ろのトークンがまだないからです
- **Cross-Attention**: 別の文章を見ます。翻訳では、元の文章を見ながら訳文を書くために使います

Causal Self-Attention は、Masked Self-Attention とも呼ばれます。

![「砂糖」が見るトークンの比較。Self-Attention は同じ文章の前と後ろの両方、Causal Self-Attention は前だけ、Cross-Attention は翻訳する前の英文を見ます](./_assets/attention_types.webp)

## 使用場面

Attention は、いろいろなモデルの部品として使われています。

- **機械翻訳**: 訳文を1語書くたびに、元の文章のどの語に注目するかを決めます。Attention は、もともと機械翻訳のために考えられました
- **言語モデル**: GPT や BERT の土台である [Transformer](../08_モデルアーキテクチャ/50_transformer.md) の中心となる仕組みです
- **画像生成**: 画像の場所ごとに、指示文のどの言葉に注目するかを決めます

## まとめ

Attention は、**関係の深いトークンに注目し、その情報を受け取る**仕組みです。

- **Query** と **Key** を比べて注目の度合いを決め、その割合で **Value** を足し合わせます
- **Multi-Head Attention** は、ヘッドごとに別の Query、Key、Value を使い、「何に」「何を」のような違う関係を読み取ります
- 見るトークンによって、**Self-Attention**、**Causal Self-Attention**、**Cross-Attention** に分かれます

## 参考文献

- Bahdanau, D., Cho, K., & Bengio, Y. (2015). ["Neural Machine Translation by Jointly Learning to Align and Translate."](https://arxiv.org/abs/1409.0473) *ICLR*.（機械翻訳の Attention）
- Vaswani, A., et al. (2017). ["Attention Is All You Need."](https://arxiv.org/abs/1706.03762) *NeurIPS*.（Query・Key・Value、Multi-Head Attention）
- Rombach, R., et al. (2022). ["High-Resolution Image Synthesis with Latent Diffusion Models."](https://arxiv.org/abs/2112.10752) *CVPR*.（画像生成の Cross-Attention）
