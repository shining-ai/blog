---
draft: true
---

# 残差接続

## 残差接続とは

残差接続（Residual Connection、Skip Connection）とは、

> 層の**入力を、その層の出力に直接足す**つなぎ方

です。

勾配が深い層まで直接流れるので、層を増やしても学習しやすくなる。
ResNet（He et al., 2016）で導入され、100層を超えるネットワークの学習を実現した。今は Transformer でも使われている。

## 残差接続の仕組み

$$
\mathbf{a}^{(l+2)} = F(\mathbf{a}^{(l)}, \{W^{(l)}, W^{(l+1)}\}) + \mathbf{a}^{(l)}
$$

残差接続がある場合の勾配：

$$
\frac{\partial L}{\partial \mathbf{a}^{(l)}} = \frac{\partial L}{\partial \mathbf{a}^{(l+2)}} \left(1 + \frac{\partial F}{\partial \mathbf{a}^{(l)}}\right)
$$

「+1」の項により、後ろの層の勾配がそのまま前の層に伝わるので、層を増やしても勾配が消えにくい。

## PyTorch による実装

```python
import torch
import torch.nn as nn
import torch.nn.functional as F


class ResidualBlock(nn.Module):
    """残差ブロックの実装"""

    def __init__(self, in_channels: int, out_channels: int, stride: int = 1):
        super().__init__()
        self.conv1 = nn.Conv2d(in_channels, out_channels, kernel_size=3,
                               stride=stride, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(out_channels)
        self.conv2 = nn.Conv2d(out_channels, out_channels, kernel_size=3,
                               stride=1, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_channels)

        # 次元が変わる場合はショートカットを射影
        self.shortcut = nn.Sequential()
        if stride != 1 or in_channels != out_channels:
            self.shortcut = nn.Sequential(
                nn.Conv2d(in_channels, out_channels, kernel_size=1,
                          stride=stride, bias=False),
                nn.BatchNorm2d(out_channels),
            )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        identity = x

        out = F.relu(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        out += self.shortcut(identity)   # 残差接続！
        out = F.relu(out)
        return out


class SimpleResNet(nn.Module):
    """シンプルな ResNet"""

    def __init__(self, num_classes: int = 10):
        super().__init__()
        self.conv1 = nn.Conv2d(1, 16, kernel_size=3, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(16)
        self.layer1 = self._make_layer(16, 16, n_blocks=2, stride=1)
        self.layer2 = self._make_layer(16, 32, n_blocks=2, stride=2)
        self.layer3 = self._make_layer(32, 64, n_blocks=2, stride=2)
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.fc = nn.Linear(64, num_classes)

    def _make_layer(self, in_ch, out_ch, n_blocks, stride):
        layers = [ResidualBlock(in_ch, out_ch, stride)]
        for _ in range(1, n_blocks):
            layers.append(ResidualBlock(out_ch, out_ch, stride=1))
        return nn.Sequential(*layers)

    def forward(self, x):
        x = F.relu(self.bn1(self.conv1(x)))
        x = self.layer1(x)
        x = self.layer2(x)
        x = self.layer3(x)
        x = self.pool(x)
        x = x.view(x.size(0), -1)
        return self.fc(x)


model = SimpleResNet(num_classes=10)
x = torch.randn(4, 1, 28, 28)  # MNIST サイズ
print("ResNet 出力形状:", model(x).shape)
print("パラメータ数:", sum(p.numel() for p in model.parameters()))
```

## 使用場面

- **CNN**: ResNet など、層の多いモデル
- **Transformer**: Attention と FFN のそれぞれで、入力を出力に足す

## 参考文献

- He, K., et al. (2016). ["Deep Residual Learning for Image Recognition."](https://arxiv.org/abs/1512.03385) *CVPR*.
- Vaswani, A., et al. (2017). ["Attention Is All You Need."](https://arxiv.org/abs/1706.03762) *NeurIPS*.（Transformer での利用）
