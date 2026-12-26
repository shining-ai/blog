---
draft: true
---

import AffiliateBanner from '@site/src/components/AffiliateBanner';

# DETR

## NMS を使わない仕組み


DETR は、物体を探す担当を100個用意し、それぞれに「見つけた物体、または物体なし」を答えさせます。この担当を**オブジェクトクエリ**と呼びます。

```
入力画像 → CNN → Transformer（100個のクエリが物体を探す） → クラスと枠 → 検出結果
```

学習では、正解の物体1つに対して、最も合う予測を1つだけ対応づけます。同じ物体を2つのクエリが答えると、片方は間違いとして扱われます。さらに、クエリどうしが互いの情報を見ながら答えを決めるので、担当が重なりにくくなります。このため、NMS で後から消す必要がありません。

## 参考文献

- Carion, N., et al. (2020). ["End-to-End Object Detection with Transformers."](https://arxiv.org/abs/2005.12872) *ECCV*.
- Zhu, X., et al. (2021). ["Deformable DETR: Deformable Transformers for End-to-End Object Detection."](https://arxiv.org/abs/2010.04159) *ICLR*.
- Zhao, Y., et al. (2024). ["DETRs Beat YOLOs on Real-time Object Detection."](https://arxiv.org/abs/2304.08069) *CVPR*.（RT-DETR）

<AffiliateBanner site="ml_intro" />
