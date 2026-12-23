---
draft: true
---

import AffiliateBanner from '@site/src/components/AffiliateBanner';

# 説明可能なAI（XAI）

## XAI とは

> 説明可能なAI（Explainable Artificial Intelligence, XAI）とは、機械学習モデルの予測根拠を人間が理解できる形で提示する技術の総称。医療・金融・法律など高リスク分野でのAI利用において、モデルの信頼性確認・規制対応・デバッグに不可欠。

| 手法 | 種別 | 説明対象 | 特徴 |
|------|------|----------|------|
| SHAP | モデル非依存 | 個別予測・全体 | Shapley 値に基づく理論的保証 |
| LIME | モデル非依存 | 個別予測 | 局所線形近似・直感的 |
| Grad-CAM | モデル依存（CNN） | 個別予測 | 特徴マップの勾配を可視化 |
| Partial Dependence Plot | モデル非依存 | 全体傾向 | 特徴と予測の関係を可視化 |
| Permutation Importance | モデル非依存 | 全体傾向 | 特徴をシャッフルして重要度測定 |
| Integrated Gradients | モデル依存 | 個別予測 | 入力の勾配積分 |

---

## なぜ説明が必要か

```
モデルの透明性が求められる主な理由:

1. 規制・コンプライアンス
   - EU AI Act / GDPR 第22条（自動意思決定への異議申立権）
   - 金融業界の与信審査における説明義務

2. デバッグ・品質保証
   - データバイアスの発見（特定の属性に依存していないか）
   - 訓練データの漏洩（Data Leakage）の検出

3. 信頼性の構築
   - 医療現場での診断支援モデルの採用
   - 意思決定者への説明責任
```

---

## SHAP（Shapley 値による特徴量重要度）

SHAP（SHapley Additive exPlanations）は協力ゲーム理論のシャプレー値を用いて、各特徴量の予測への貢献度を計算する。

```python
import shap
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split

# データの準備
data = load_breast_cancer()
X = pd.DataFrame(data.data, columns=data.feature_names)
y = data.target

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42)

# モデルの学習
model = GradientBoostingClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# SHAP 値の計算（TreeExplainer は木モデルに最適化）
explainer  = shap.TreeExplainer(model)
shap_values = explainer.shap_values(X_test)

# --- 可視化 ---

# 1. Summary Plot（全サンプルの特徴量重要度）
shap.summary_plot(shap_values, X_test, plot_type="bar", show=False)

# 2. Beeswarm Plot（方向性付き重要度）
shap.summary_plot(shap_values, X_test, show=False)

# 3. 個別予測の説明（Waterfall Plot）
sample_idx = 0
shap.waterfall_plot(
    shap.Explanation(
        values       = shap_values[sample_idx],
        base_values  = explainer.expected_value,
        data         = X_test.iloc[sample_idx],
        feature_names= X_test.columns.tolist(),
    ),
    show=False
)

# 4. 数値での確認
shap_df = pd.DataFrame(
    np.abs(shap_values),
    columns=X_test.columns
).mean().sort_values(ascending=False)
print("特徴量重要度（SHAP 絶対値平均）:")
print(shap_df.head(5))
```

---

## LIME（局所近似）

LIME（Local Interpretable Model-agnostic Explanations）は、予測したいサンプル周辺でデータを摂動させ、局所的に解釈可能な線形モデルを当てはめる。

```python
from lime import lime_tabular
import numpy as np

# LIME Explainer の作成
lime_explainer = lime_tabular.LimeTabularExplainer(
    training_data  = X_train.values,
    feature_names  = X_train.columns.tolist(),
    class_names    = ["Malignant", "Benign"],
    mode           = "classification",
    random_state   = 42,
)

# 個別サンプルの説明
sample = X_test.iloc[0].values
explanation = lime_explainer.explain_instance(
    data_row        = sample,
    predict_fn      = model.predict_proba,
    num_features    = 10,   # 上位 10 特徴量
    num_samples     = 1000, # 摂動サンプル数
)

# 特徴量の寄与を確認
print("クラス 1（Benign）への寄与:")
for feat, weight in explanation.as_list(label=1):
    direction = "+" if weight > 0 else "-"
    print(f"  {direction} {feat}: {weight:.4f}")

# HTML レポートの保存
explanation.save_to_file("lime_explanation.html")

# --- テキスト分類への LIME 適用 ---
from lime import lime_text
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

# テキスト分類パイプライン
text_pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(max_features=5000)),
    ("clf",   LogisticRegression(max_iter=1000)),
])

sample_texts = ["Great product, loved it!", "Terrible quality, waste of money."]
sample_labels = [1, 0]
text_pipeline.fit(sample_texts * 20, sample_labels * 20)  # 簡易デモ

text_explainer = lime_text.LimeTextExplainer(class_names=["Negative", "Positive"])
text_exp = text_explainer.explain_instance(
    sample_texts[0],
    text_pipeline.predict_proba,
    num_features=6,
)
print("\nテキスト分類の説明:", text_exp.as_list(label=1))
```

---

## Grad-CAM（CNN の可視化）

Grad-CAM（Gradient-weighted Class Activation Mapping）は CNN の中間特徴マップに対する勾配を用いて、予測に寄与した画像領域を可視化する。

```python
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np

class GradCAM:
    """Grad-CAM の実装"""

    def __init__(self, model: nn.Module, target_layer: nn.Module):
        self.model        = model
        self.target_layer = target_layer
        self.gradients    = None
        self.activations  = None
        self._register_hooks()

    def _register_hooks(self):
        def forward_hook(module, input, output):
            self.activations = output.detach()

        def backward_hook(module, grad_input, grad_output):
            self.gradients = grad_output[0].detach()

        self.target_layer.register_forward_hook(forward_hook)
        self.target_layer.register_full_backward_hook(backward_hook)

    def generate(self, input_tensor: torch.Tensor,
                 class_idx: int = None) -> np.ndarray:
        self.model.eval()
        output = self.model(input_tensor)

        if class_idx is None:
            class_idx = output.argmax(dim=1).item()

        # 対象クラスのスコアで逆伝播
        self.model.zero_grad()
        one_hot = torch.zeros_like(output)
        one_hot[0, class_idx] = 1.0
        output.backward(gradient=one_hot)

        # チャネル方向に平均を取った勾配をウェイトとして使用
        weights = self.gradients.mean(dim=(2, 3), keepdim=True)  # (1, C, 1, 1)
        cam     = (weights * self.activations).sum(dim=1, keepdim=True)
        cam     = F.relu(cam)

        # 元画像サイズへアップサンプリング
        h, w = input_tensor.shape[-2:]
        cam = F.interpolate(cam, size=(h, w), mode="bilinear", align_corners=False)
        cam = cam.squeeze().cpu().numpy()

        # 正規化 [0, 1]
        cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
        return cam

# 使用例（torchvision の ResNet を使用）
# from torchvision import models
# resnet = models.resnet50(pretrained=True)
# gradcam = GradCAM(resnet, target_layer=resnet.layer4[-1])
# input_img = torch.randn(1, 3, 224, 224)
# heatmap = gradcam.generate(input_img)
# print("ヒートマップ shape:", heatmap.shape)  # (224, 224)
```

---

## Partial Dependence Plot（PDP）

```python
from sklearn.inspection import PartialDependenceDisplay
import matplotlib.pyplot as plt

# 単一特徴量の PDP
features_to_plot = [0, 1, 2]   # 特徴量のインデックス

fig, axes = plt.subplots(1, len(features_to_plot), figsize=(15, 4))
disp = PartialDependenceDisplay.from_estimator(
    model,
    X_train,
    features=features_to_plot,
    feature_names=X_train.columns.tolist(),
    ax=axes,
    kind="both",          # "average"（PDP）+ "individual"（ICE）
    subsample=100,
    random_state=42,
)
plt.suptitle("Partial Dependence Plots", fontsize=14)
plt.tight_layout()
plt.savefig("pdp.png", dpi=120)

# 2 特徴量間の相互作用を見る 2D PDP
fig2, ax2 = plt.subplots(figsize=(6, 5))
PartialDependenceDisplay.from_estimator(
    model, X_train,
    features=[(0, 1)],      # 特徴量ペア
    feature_names=X_train.columns.tolist(),
    ax=ax2,
)
plt.tight_layout()
plt.savefig("pdp_2d.png", dpi=120)
```

---

## 使用場面

- 医療 AI での診断根拠の提示（どの検査値が予測に影響したか）
- 金融機関での与信モデルの規制対応・顧客への説明
- 不正検知モデルのアラート根拠の提示
- モデルのデバッグ・データバイアスの発見
- 新機能開発における特徴量選択の判断材料

---

## 参考文献

- [SHAP ドキュメント](https://shap.readthedocs.io/)
- [LIME GitHub](https://github.com/marcotcr/lime)
- [Grad-CAM 論文（Selvaraju et al., 2017）](https://arxiv.org/abs/1610.02391)
- [Interpretable Machine Learning（Christoph Molnar）](https://christophm.github.io/interpretable-ml-book/)

<AffiliateBanner site="ml_intro" />
