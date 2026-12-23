---
draft: true
---

import AffiliateBanner from '@site/src/components/AffiliateBanner';

# 画像分類

## 画像分類とは

> 画像分類（Image Classification）とは、**1枚の画像が何の画像かを、決められた候補の中から選ぶ**タスクである。候補の1つ1つを「クラス」と呼ぶ。

たとえば「犬・猫・鳥」の3クラスを用意しておき、写真を入力すると「猫」と答える。画像から何が写っているかを読み取る「画像認識」の中で、最も基本的なタスクである。

### 物体検出・セグメンテーションとの違い

犬が2匹写った写真を入力すると、答え方は次のように違う。

| タスク | 答えること | 出力の例 |
|---|---|---|
| **画像分類** | 何の画像か | 「犬」 |
| 物体検出 | どこに何があるか | 「左上の枠に犬、右下の枠に犬」 |
| セグメンテーション | どの画素が何か | 「この画素は犬、この画素は背景、...」 |

画像分類は、位置や数は答えない。その代わり、正解データは1枚に1つラベルを付けるだけで作れる。位置や数が必要ないなら、画像分類で済ませるのが手軽である。

---

## 画像分類の種類

| 種類 | 選び方 | 例 |
|---|---|---|
| 二値分類 | 2つから1つ選ぶ | 良品か不良品か |
| 多クラス分類 | 3つ以上から1つ選ぶ | 犬・猫・鳥のどれか |
| マルチラベル分類 | 当てはまるものをすべて選ぶ | 「海」「人」「夕焼け」のタグ付け |

1枚に複数のものが写り、それぞれを答えたい場合はマルチラベル分類を使う。多クラス分類では、必ず1つに絞られてしまう。

---

## コンピュータから見た画像

画像は、画素（ピクセル）の明るさを並べた数値の表である。scikit-learn に付属する、8×8 画素の手書き数字で確かめる。

```python
from sklearn.datasets import load_digits

digits = load_digits()
print(digits.images[0].astype(int))
print("正解ラベル:", digits.target[0])
```

```
[[ 0  0  5 13  9  1  0  0]
 [ 0  0 13 15 10 15  5  0]
 [ 0  3 15  2  0 11  8  0]
 [ 0  4 12  0  0  8  8  0]
 [ 0  5  8  0  0  9  8  0]
 [ 0  4 11  0  1 12  7  0]
 [ 0  2 14  5 10 12  0  0]
 [ 0  0  6 13 10  0  0  0]]
正解ラベル: 0
```

数値が大きいところをたどると「0」の形が見える。カラー画像では、この表が赤・緑・青の3枚分になる。

---

## 画像分類が難しい理由

同じものが写っていても、撮り方が変われば画素の値は大きく変わる。

- **位置や大きさ**: 端に写る、小さく写る
- **明るさ**: 昼と夜、逆光
- **向き**: 正面、横、後ろ
- **隠れ**: 一部が別の物に隠れている
- **見た目の幅**: 同じ「椅子」でも形はさまざま

位置のずれがどれほど影響するか、手書き数字で試す。画素の値をそのまま使うロジスティック回帰を学習し、テスト画像を右にずらして正解率を測る。

```python
import numpy as np
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(
    digits.images, digits.target,
    test_size=0.3, random_state=42, stratify=digits.target,
)


def flatten(images):
    """8×8 の画像を64個の数値に並べ、0〜1 にそろえる"""
    return images.reshape(len(images), -1) / 16.0


model = LogisticRegression(max_iter=1000)
model.fit(flatten(X_train), y_train)

for shift in [0, 1, 2]:
    # 右にずらす（はみ出した列は左端に回り込む）
    shifted = np.roll(X_test, shift, axis=2)
    acc = model.score(flatten(shifted), y_test)
    print(f"右に {shift} 画素ずらす: 正解率 {acc:.3f}")
```

```
右に 0 画素ずらす: 正解率 0.967
右に 1 画素ずらす: 正解率 0.400
右に 2 画素ずらす: 正解率 0.067
```

人間には同じ数字に見えても、1画素ずれただけで正解率は 40% に落ちる。このモデルは数字の「形」ではなく、「どの位置の画素が明るいか」を覚えているためである。位置が変わっても同じ形だと気づける仕組みが必要になる。

---

## 画像分類の仕組み

```
画像 → 前処理 → 特徴を取り出す → クラスごとの確率を出す → 一番高いものを選ぶ
```

1. **前処理**: 画像の大きさや、画素の値の範囲をそろえる
2. **特徴を取り出す**: 線、模様、形など、見分ける手がかりを数値にする
3. **確率を出す**: 特徴から「犬 0.85、猫 0.10、鳥 0.05」のような値を計算する

精度を大きく左右するのは「特徴を取り出す」部分である。やり方は時代とともに変わってきた。

| 時期 | 代表的な方法 | 特徴の決め方 |
|---|---|---|
| 〜2011年ごろ | SIFT や HOG で特徴を計算し、SVM で分類 | 人が計算方法を設計する |
| 2012年〜 | CNN（AlexNet、ResNet など） | データから自動で学ぶ |
| 2020年〜 | Vision Transformer（ViT） | データから自動で学ぶ |

転機は2012年の画像認識コンテスト ILSVRC である。CNN を使った AlexNet が、上位5つの候補に正解が入らない割合（top-5 誤り率）を 15.3% に抑え、2位の 26.2% に大差をつけた。

### CNN がずれに強い理由

CNN は、小さなフィルタを画像全体で使い回して特徴を探す。同じ形なら、どこにあっても同じフィルタが反応する。さらにプーリングで近くの反応をまとめるため、少しのずれは結果に影響しにくい。ただし、どんなずれにも完全に強いわけではない。

---

## 学習済みモデルで画像を分類する

一から学習するには大量の画像が必要なので、実際には学習済みモデルから始めることが多い。ここでは、1000種類の物体を学習した ResNet-50 で、scikit-learn 付属の中国の建物の写真を分類する。

```python
import torch
from PIL import Image
from sklearn.datasets import load_sample_image
from torchvision.models import ResNet50_Weights, resnet50

# 学習済みモデルの読み込み（初回は重みをダウンロードする）
weights = ResNet50_Weights.DEFAULT
model = resnet50(weights=weights)
model.eval()

# 前処理: 学習時と同じ大きさ・正規化にそろえる
image = Image.fromarray(load_sample_image("china.jpg"))
x = weights.transforms()(image).unsqueeze(0)
print("入力の形状:", tuple(x.shape))

# 推論
with torch.no_grad():
    probs = model(x).softmax(dim=1)[0]

# 確率の高い順に3つ表示
top = probs.topk(3)
for p, i in zip(top.values, top.indices):
    print(f"{weights.meta['categories'][int(i)]}: {p.item():.3f}")
```

```
入力の形状: (1, 3, 224, 224)
palace: 0.379
castle: 0.105
monastery: 0.041
```

1位は palace（宮殿）で、2位以下も似た種類の建物が並んだ。

### 学習していないものは答えられない

同じコードの `china.jpg` を `flower.jpg` に変えると、ダリアの花の写真を分類できる。

```
入力の形状: (1, 3, 224, 224)
daisy: 0.084
bee: 0.066
honeycomb: 0.062
```

このモデルが学習した1000種類に、ダリアは含まれていない。それでも必ずどれかを選ぶため、見た目の近い daisy（ヒナギク）などが並んだ。今回は確率が低いので怪しいと気づけるが、間違っていても高い確率が出ることはある。**確率が高くても、正しいとは限らない。**

見分けたいものが学習済みのクラスにない場合は、自分の画像で追加学習（ファインチューニング）を行う。詳しくは「転移学習とファインチューニング」の記事で説明している。

---

## 精度の測り方

最も基本的な指標は、全体のうち何枚当たったかを表す**正解率**である。ただし、クラスの枚数に偏りがあると、正解率だけでは判断を誤る。

たとえば不良品が 1% しかない検査では、すべて「良品」と答えるだけで正解率は 99% になる。しかし、不良品は1つも見つけられていない。このような場合は、次の指標も確認する。

| 指標 | 意味 | 重視する場面 |
|---|---|---|
| 適合率 | 「不良品」と答えたうち、本当に不良品だった割合 | 誤報を減らしたい |
| 再現率 | 実際の不良品のうち、見つけられた割合 | 見逃しを減らしたい |

---

## 実際に使うときの注意点

- **現場に近い画像で学習する**: 明るい場所の写真だけで学習すると、暗い現場では精度が落ちやすい
- **背景で判断していないか確かめる**: 雪の中のオオカミの写真ばかりで学習すると、「雪があればオオカミ」と覚えることがある
- **似た画像を学習用とテスト用に分けない**: 同じ物を連続で撮った写真が両方に入ると、実力より高い精度が出る
- **「どれでもない」を考えておく**: 想定外の画像が来たときに、人が確認するなどの対応を決めておく

---

## 使用場面

- **製造業**: 良品と不良品の判定
- **医療**: X線画像などの診断支援
- **農業**: 葉の写真からの病気の判定
- **写真整理**: 料理、風景、人物などの自動タグ付け
- **Webサービス**: 不適切な画像の判定

---

## まとめ

- 画像分類は、1枚の画像が何の画像かを、決められたクラスから選ぶタスクである
- 画素の値をそのまま比べる方法は、わずかなずれにも弱い
- 今は、特徴をデータから自動で学ぶ CNN や ViT が主流である
- 学習済みモデルですぐに試せるが、学習していないクラスは答えられない

CNN の詳しい仕組みは「畳み込み層とプーリング層」、位置まで知りたい場合は「物体検出」、輪郭まで知りたい場合は「セグメンテーション」の記事に進むとよい。

---

## 参考文献

- Lowe, D. G. (2004). "Distinctive Image Features from Scale-Invariant Keypoints." *IJCV*.
- Dalal, N., & Triggs, B. (2005). "Histograms of Oriented Gradients for Human Detection." *CVPR*.
- Krizhevsky, A., Sutskever, I., & Hinton, G. E. (2012). "ImageNet Classification with Deep Convolutional Neural Networks." *NeurIPS*.
- Russakovsky, O., et al. (2015). "ImageNet Large Scale Visual Recognition Challenge." *IJCV*.
- He, K., et al. (2016). "Deep Residual Learning for Image Recognition." *CVPR*.
- Dosovitskiy, A., et al. (2021). "An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale." *ICLR*.

<AffiliateBanner site="ml_intro" />
