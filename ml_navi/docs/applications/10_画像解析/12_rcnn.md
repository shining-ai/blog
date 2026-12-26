---
draft: true
---

import AffiliateBanner from '@site/src/components/AffiliateBanner';

# R-CNN 系（R-CNN・Fast R-CNN・Faster R-CNN）

## 特徴と候補の順番が入れ替わった

R-CNN から Faster R-CNN までの間に、特徴を取り出す工程と候補を出す工程の順番が入れ替わりました。

```
R-CNN:         候補を約2000個出す → 候補ごとに CNN で特徴を取り出す → 判定・補正
Faster R-CNN:  画像全体の特徴マップを作る → 特徴マップから候補を出す → 判定・補正
```

R-CNN は、候補の数だけ CNN を動かすので時間がかかります。そこで次の Fast R-CNN は、画像全体の特徴マップを1回だけ作り、すべての候補で使い回すようにしました。ただし候補は、まだ CNN とは別の Selective Search で出していました。Faster R-CNN は候補も特徴マップから出すようにして、**「特徴マップを作ってから候補を出す」**という流れになりました。

## Faster R-CNN の各工程の仕組み

[物体検出](./10_object_detection.md)の5つの工程を、Faster R-CNN がどう行うかを説明します。数値は、物体検出の記事と同じコーヒーカップの写真を処理したときのものです。

### 特徴抽出：バックボーン

ResNet などの CNN で特徴マップを作ります。この例の特徴マップは、1か所につき256個の値を持ちます。

### 候補の生成：RPN

**RPN（Region Proposal Network）** という小さなネットワークを使います。特徴マップの各位置に、大きさや縦横比の違う枠のひな形（**アンカーボックス**）を置き、物体がありそうなものを選びます。この例では、約24万個のアンカーから954個に絞っています。このとき、枠の位置も一度大まかに直します。

### クラスの判定と位置の補正：ヘッド

候補の大きさはばらばらなので、判定の前に **RoI Pooling** という処理で、候補の範囲の特徴を 7×7 などの同じ大きさにそろえます。現在の実装では、位置のずれを減らした **RoI Align** がよく使われます。

クラスの選択肢には「背景」も含まれます。何もない候補は、背景と判定されて捨てられます。

位置の補正で予測するのは、座標そのものではなく**今の枠からの差**です。たとえば「右に幅の 10%、下に高さの 5% ずらし、幅を 1.2 倍にする」のような値です。おおよその位置は分かっているので、残りのずれだけを答えれば済みます。

### 重複の解消：NMS

位置を直すと、同じ物体を指していた候補はほぼ同じ場所に集まります。この例では、スコアが 0.5 を超える枠だけで71個ありました。これを NMS で減らします。

## Faster R-CNN を動かす

学習済みモデルを使い、コーヒーカップの写真から物体を検出します。`torchvision` と `scikit-image` が必要です。

```python
import torch
from skimage import data
from torchvision.models.detection import (
    FasterRCNN_ResNet50_FPN_V2_Weights,
    fasterrcnn_resnet50_fpn_v2,
)

# 学習済みモデルの読み込み（初回は重みをダウンロードする）
weights = FasterRCNN_ResNet50_FPN_V2_Weights.DEFAULT
model = fasterrcnn_resnet50_fpn_v2(weights=weights)
model.eval()

# 画像を [色, 高さ, 幅] の順に並べ、0〜1 にそろえる
image = data.coffee()
x = torch.from_numpy(image.copy()).permute(2, 0, 1) / 255

# 推論（候補を出すところから NMS まで、モデルの中で行われる）
with torch.no_grad():
    result = model([x])[0]

# スコアが 0.5 を超えるものだけ表示
for box, label, score in zip(result["boxes"], result["labels"], result["scores"]):
    if score > 0.5:
        name = weights.meta["categories"][int(label)]
        print(f"{name}: {score:.2f} {[round(v) for v in box.tolist()]}")
```

```
spoon: 1.00 [325, 67, 423, 326]
cup: 0.99 [171, 18, 408, 317]
dining table: 0.98 [21, 4, 598, 398]
spoon: 0.89 [325, 205, 406, 327]
```

カップとテーブルは1つずつですが、スプーンは2つ出ています。スプーン全体の枠と、先端だけの枠です（物体検出の記事の図では、全体の枠だけを示しています）。この2つは IoU が 0.385 で、NMS のしきい値 0.5 に届かないため、重複とみなされずに残りました。このように、NMS だけでは重複を消しきれないことがあります。

枠は、左上と右下の座標 `(x1, y1, x2, y2)` で返ります。

スコアのしきい値（ここでは 0.5）を上げると誤検出は減りますが、見逃しは増えます。

## 参考文献

- Girshick, R., et al. (2014). ["Rich Feature Hierarchies for Accurate Object Detection and Semantic Segmentation."](https://arxiv.org/abs/1311.2524) *CVPR*.（R-CNN）
- Girshick, R. (2015). ["Fast R-CNN."](https://arxiv.org/abs/1504.08083) *ICCV*.
- Ren, S., He, K., Girshick, R., & Sun, J. (2015). ["Faster R-CNN: Towards Real-Time Object Detection with Region Proposal Networks."](https://arxiv.org/abs/1506.01497) *NeurIPS*.
- He, K., et al. (2017). ["Mask R-CNN."](https://arxiv.org/abs/1703.06870) *ICCV*.（RoI Align）

<AffiliateBanner site="ml_intro" />
