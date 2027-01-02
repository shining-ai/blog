---
draft: true
---

# 正規化層（Batch / Layer Normalization）

## 正規化層とは

正規化層とは、

> 層の出力を**平均0・分散1にそろえ、学習を安定させる**部品

です。

## Batch Normalization

ミニバッチ内の各特徴量を正規化し、学習を安定化させる。

$$
\hat{x}_i = \frac{x_i - \mu_B}{\sqrt{\sigma_B^2 + \epsilon}}
$$
$$
y_i = \gamma \hat{x}_i + \beta
$$

- $\mu_B$: ミニバッチの平均、$\sigma_B^2$: ミニバッチの分散
- $\gamma, \beta$: 学習可能なスケールとシフト
- 学習率を大きく設定可能になり、収束が速まる
- 推論時は訓練中に蓄積した移動平均・分散を使用

```python
import torch
import torch.nn as nn
import numpy as np


# ===== Batch Normalization の手動実装 =====
class ManualBatchNorm1d:
    def __init__(self, num_features: int, eps: float = 1e-5, momentum: float = 0.1):
        self.eps = eps
        self.momentum = momentum
        self.gamma = np.ones(num_features)
        self.beta = np.zeros(num_features)
        # 推論時用の移動統計量
        self.running_mean = np.zeros(num_features)
        self.running_var = np.ones(num_features)
        self.training = True

    def forward(self, x: np.ndarray) -> np.ndarray:
        if self.training:
            mean = x.mean(axis=0)
            var = x.var(axis=0)
            # 移動平均の更新
            self.running_mean = (1 - self.momentum) * self.running_mean + self.momentum * mean
            self.running_var = (1 - self.momentum) * self.running_var + self.momentum * var
        else:
            mean = self.running_mean
            var = self.running_var

        x_norm = (x - mean) / np.sqrt(var + self.eps)
        return self.gamma * x_norm + self.beta


# 動作確認
np.random.seed(42)
x = np.random.randn(8, 4) * 5 + 3   # 平均3、標準偏差5のデータ
bn = ManualBatchNorm1d(4)
x_norm = bn.forward(x)
print("BN後の平均:", x_norm.mean(axis=0).round(3))   # ≈ 0
print("BN後の分散:", x_norm.var(axis=0).round(3))    # ≈ 1
```

## Layer Normalization

ミニバッチではなく、1つのサンプルの中で、すべての特徴量を使って正規化する。
バッチの大きさに左右されず、訓練時と推論時で計算が変わらない。

```python
import numpy as np


# ===== Layer Normalization =====
class ManualLayerNorm:
    """Layer Norm: 各サンプルの特徴量次元で正規化"""

    def __init__(self, normalized_shape: int, eps: float = 1e-5):
        self.eps = eps
        self.gamma = np.ones(normalized_shape)
        self.beta = np.zeros(normalized_shape)

    def forward(self, x: np.ndarray) -> np.ndarray:
        mean = x.mean(axis=-1, keepdims=True)
        var = x.var(axis=-1, keepdims=True)
        x_norm = (x - mean) / np.sqrt(var + self.eps)
        return self.gamma * x_norm + self.beta
```

## Batch Normalization と Layer Normalization の違い

| 特性 | Batch Normalization | Layer Normalization |
|------|--------------------|--------------------|
| 正規化方向 | バッチ方向（各特徴量） | 特徴量方向（各サンプル） |
| バッチサイズ依存 | 大きいほど安定 | なし |
| 主な用途 | CNN | Transformer・RNN |
| 推論時の挙動 | 移動平均を使用 | 同じ計算 |

上で実装した2つのクラスに同じデータを入れると、平均が0になる方向が違うことを確かめられる。

```python
# BN vs LN の比較
x = np.random.randn(4, 8)
bn = ManualBatchNorm1d(8)
ln = ManualLayerNorm(8)

print("\nBN後（各特徴量の平均≈0）:", bn.forward(x).mean(axis=0).round(3))
print("LN後（各サンプルの平均≈0）:", ln.forward(x).mean(axis=1).round(3))
```

## 使用場面

| 正規化手法 | 有効な場面 |
|---|---|
| Batch Normalization | CNN、大バッチ学習 |
| Layer Normalization | Transformer、RNN、小バッチ |

## 参考文献

- Ioffe, S., & Szegedy, C. (2015). ["Batch Normalization: Accelerating Deep Network Training by Reducing Internal Covariate Shift."](https://arxiv.org/abs/1502.03167) *ICML*.
- Ba, J. L., Kiros, J. R., & Hinton, G. E. (2016). ["Layer Normalization."](https://arxiv.org/abs/1607.06450) *arXiv:1607.06450*.
