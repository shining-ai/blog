---
draft: true
---

import AffiliateBanner from '@site/src/components/AffiliateBanner';

# YOLO

## 1段階で検出する

Faster R-CNN は、候補を選ぶ段階（工程2）と、判定して直す段階（工程3・4）に分かれています。このため**2段階（2-stage）**の検出器と呼ばれます。

これに対し、候補を選ぶための段階を別に設けず、枠とクラスを一度に予測するモデルを**1段階（1-stage）**の検出器と呼びます。候補という考え方がなくなったわけではなく、**あらかじめ決めた位置をすべて候補とみなしています**。

```
入力画像 → バックボーン → 決まった位置ごとに、枠とクラスを一度に予測 → NMS → 検出結果
```

## 最初の YOLO（v1）の仕組み

最初の YOLO（v1）は、画像を 7×7 のマスに分け、物体の中心が入ったマスがその物体を担当します。各マスが予測するのは次の内容です。

- 枠 2個分の位置、大きさ、信頼度：2 × 5 = 10個の値
- 20クラスそれぞれの確率：20個の値

合わせて、出力は 7×7×30 になります。その後の版では、細かさの違う複数の特徴マップを使うなどの改良で、小さな物体も見つけやすくなりました。NMS を使わない版もあります。

## YOLO を学習する

`ultralytics` を使うと、短いコードで学習できます。ここでは動作確認用の小さなデータセット `coco8`（8枚）を使うので、すぐに試せます。

```python
# pip install ultralytics
from ultralytics import YOLO

model = YOLO("yolo11n.pt")  # 学習済みモデルから始める

# 自分のデータで学習するときは、画像の場所とクラス名を書いた yaml に変える
model.train(data="coco8.yaml", epochs=1, imgsz=320)
```

8枚を1回学習するだけなので、精度は上がりません。流れの確認用です。なお、`ultralytics` は AGPL-3.0 ライセンスなので、製品やサービスに組み込む場合は条件を確認してください。

## 参考文献

- Redmon, J., et al. (2016). ["You Only Look Once: Unified, Real-Time Object Detection."](https://arxiv.org/abs/1506.02640) *CVPR*.
- Redmon, J., & Farhadi, A. (2018). ["YOLOv3: An Incremental Improvement."](https://arxiv.org/abs/1804.02767) *arXiv:1804.02767*.
- Ge, Z., et al. (2021). ["YOLOX: Exceeding YOLO Series in 2021."](https://arxiv.org/abs/2107.08430) *arXiv:2107.08430*.
- Wang, A., et al. (2024). ["YOLOv10: Real-Time End-to-End Object Detection."](https://arxiv.org/abs/2405.14458) *NeurIPS*.

<AffiliateBanner site="ml_intro" />
