---
draft: true
---

# LLM の文章生成を速くする手法

## 投機的デコーディング

投機的デコーディングは、小さなモデルが数トークン先まで下書きし、大きなモデルがその下書きをまとめて確かめる手法です。

![左は小さなモデルの下書き。「毎朝コーヒーに砂糖とミルク」の続きを「を入れて」「飲む」「習慣」「がある」と4トークン下書きしています。右は大きなモデルの確認。「を入れて」「飲む」「習慣」は合っていて、「がある」は合わなかったので「があります」に直しています](./_assets/llm_speedup_speculative.webp)

図は、sarashina2.2-0.5b の下書きを、大きい [sarashina2.2-1b](https://huggingface.co/sbintuitions/sarashina2.2-1b) が確かめたときのものです。
大きなモデルだけなら4トークンを書くのに4回の計算が必要ですが、図では1回で済んでいます。
大きなモデルが下書きを確かめるので、文章の質は落ちません。

ただし、小さなモデルの下書きがあまり当たらないと、文章を書く速さは上がりません。

## 量子化

量子化は、モデルの中の数値を、16ビットから4ビットなどに粗くする手法です。
LLM が2個目以降のトークンを1つずつ書く段階（decode）では、GPU が1トークンごとにモデル全体をメモリから読みます。
量子化でモデルのデータが小さくなると、GPU がモデルを読む時間が短くなり、LLM は1トークンを速く書けます。

ただし、数値を粗くしすぎると、LLM の答えの質が落ちます。

## バッチ処理

バッチ処理は、複数の人の文章を、GPU でまとめて計算する手法です。
GPU は多くの計算を同時に行うのが得意なので、1人分ずつ計算するより、同じ時間で多くの人の文章を書けます。

sarashina2.2-0.5b に1,000トークンを入力し、続きを100トークン書かせると、1人分では約4秒、8人分をまとめると約5秒かかりました。

ただし、一人ひとりが答えを待つ時間は、1人分だけを計算するときより長くなります。

## 参考文献

- Leviathan, Y., Kalman, M., & Matias, Y. (2023). ["Fast Inference from Transformers via Speculative Decoding."](https://arxiv.org/abs/2211.17192) *ICML*.（投機的デコーディング）
- Frantar, E., et al. (2023). ["GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers."](https://arxiv.org/abs/2210.17323) *ICLR*.（量子化）
- Yu, G.-I., et al. (2022). ["Orca: A Distributed Serving System for Transformer-Based Generative Models."](https://www.usenix.org/conference/osdi22/presentation/yu) *OSDI*.（バッチ処理）
