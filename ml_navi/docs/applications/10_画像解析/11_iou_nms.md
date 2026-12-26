---
draft: true
---

import AffiliateBanner from '@site/src/components/AffiliateBanner';

# IoU と NMS

## IoU と NMS とは

物体検出では、同じ物体にいくつもの枠が付きます。これを1つにまとめるために、次の2つを使います。

- **IoU（Intersection over Union）**: 2つの枠の重なり具合を表す値。完全に一致すれば 1、まったく重ならなければ 0 になります
- **NMS（Non-Maximum Suppression）**: 重なりの大きい枠の中から、スコアが一番高いものだけを残す処理

IoU は、次の式で求めます。

$$
\mathrm{IoU} = \frac{\text{2つの枠が重なる部分の面積}}{\text{2つの枠を合わせた部分の面積}}
$$

NMS は、クラスごとに次の手順を繰り返します。

1. スコアが一番高い枠を採用します
2. 採用した枠との IoU がしきい値（0.5 など）を超える枠を、重複とみなして消します
3. 残った枠で 1 に戻ります

---

## IoU と NMS を実装する

仕組みを確かめるため、IoU と NMS を自分で書きます。コーヒーカップの写真のスプーンに付いた、3つの枠で試します。

枠は、左上と右下の座標 `(x1, y1, x2, y2)` で表します。YOLO のデータのように、中心の座標と幅・高さ `(x_center, y_center, width, height)` で表すこともあるので、混同しないように注意してください。

```python
import torch


def compute_iou(box, boxes):
    """1つの枠と、複数の枠それぞれとの IoU を求める"""
    x1 = torch.maximum(box[0], boxes[:, 0])
    y1 = torch.maximum(box[1], boxes[:, 1])
    x2 = torch.minimum(box[2], boxes[:, 2])
    y2 = torch.minimum(box[3], boxes[:, 3])

    # 重ならない場合は 0 にする
    inter = (x2 - x1).clamp(min=0) * (y2 - y1).clamp(min=0)
    area = (box[2] - box[0]) * (box[3] - box[1])
    areas = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
    return inter / (area + areas - inter)


def nms(boxes, scores, iou_threshold=0.5):
    order = scores.argsort(descending=True)
    keep = []
    while len(order) > 0:
        best, rest = order[0], order[1:]
        keep.append(best.item())
        iou = compute_iou(boxes[best], boxes[rest])
        order = rest[iou <= iou_threshold]  # 重なりが大きい枠を消す
    return keep


boxes = torch.tensor([
    [325.0, 67.0, 423.0, 326.0],   # 0: スプーン全体
    [327.0, 70.0, 424.0, 325.0],   # 1: 0 とほぼ同じ枠
    [325.0, 205.0, 406.0, 327.0],  # 2: スプーンの先端だけ
])
scores = torch.tensor([0.99, 0.97, 0.89])

iou = compute_iou(boxes[0], boxes[1:])
print("枠0 との IoU:", [round(v, 3) for v in iou.tolist()])
print("残る枠（しきい値 0.5）:", nms(boxes, scores, 0.5))
print("残る枠（しきい値 0.3）:", nms(boxes, scores, 0.3))
```

```
枠0 との IoU: [0.955, 0.385]
残る枠（しきい値 0.5）: [0, 2]
残る枠（しきい値 0.3）: [0]
```

ほぼ同じ枠は消えますが、先端だけの枠は、しきい値 0.5 では重複とみなされずに残ります。しきい値を 0.3 に下げれば消えますが、下げすぎると、隣り合う別の物体まで消してしまいます。実際に使うときは、高速な `torchvision.ops.nms` を使いましょう。

<AffiliateBanner site="ml_intro" />
