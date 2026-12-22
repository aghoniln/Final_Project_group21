"""PM2.5 forecasting models (Persistence, Linear, GBDT, PyTorch LSTM) & SHAP-style attribution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler

from src.models.feature_engineering import FEATURE_COLS


@dataclass
class EvalMetrics:
    model_name: str
    mae: float
    rmse: float
    r2: float


def evaluate_predictions(model_name: str, y_true: np.ndarray, y_pred: np.ndarray) -> EvalMetrics:
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred))
    return EvalMetrics(model_name=model_name, mae=round(mae, 3), rmse=round(rmse, 3), r2=round(r2, 4))


class PersistenceForecaster:
    """Baseline: predicts future PM2.5 equals current PM2.5 (pm25_lag_1)."""

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "PersistenceForecaster":
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return X["pm25_lag_1"].to_numpy(dtype=float)


class GBDTForecaster:
    """Gradient Boosted Decision Tree regressor (XGBoost-equivalent HistGradientBoosting)."""

    def __init__(self, max_iter: int = 300, max_depth: int = 6, learning_rate: float = 0.04, seed: int = 42) -> None:
        self.model = HistGradientBoostingRegressor(
            max_iter=max_iter,
            max_depth=max_depth,
            learning_rate=learning_rate,
            random_state=seed,
        )

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "GBDTForecaster":
        self.model.fit(X[FEATURE_COLS], y)
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return self.model.predict(X[FEATURE_COLS])


class _LSTMNet(nn.Module):
    def __init__(self, input_dim: int, hidden_dim: int = 64, num_layers: int = 2, dropout: float = 0.2) -> None:
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.fc = nn.Linear(hidden_dim, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.lstm(x)
        return self.fc(out[:, -1, :]).squeeze(-1)


class LSTMForecaster:
    """2-layer PyTorch LSTM forecaster over standardized feature & target vectors."""

    def __init__(self, hidden_dim: int = 64, epochs: int = 12, batch_size: int = 256, lr: float = 3e-3, seed: int = 42) -> None:
        torch.manual_seed(seed)
        self.hidden_dim = hidden_dim
        self.epochs = epochs
        self.batch_size = batch_size
        self.lr = lr
        self.scaler = StandardScaler()
        self.y_scaler = StandardScaler()
        self.net = _LSTMNet(input_dim=len(FEATURE_COLS), hidden_dim=hidden_dim)

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "LSTMForecaster":
        X_scaled = self.scaler.fit_transform(X[FEATURE_COLS].to_numpy(dtype=np.float32))
        y_scaled = self.y_scaler.fit_transform(y.to_numpy(dtype=np.float32).reshape(-1, 1)).ravel()
        X_tensor = torch.tensor(X_scaled[:, None, :], dtype=torch.float32)
        y_tensor = torch.tensor(y_scaled, dtype=torch.float32)

        dataset = torch.utils.data.TensorDataset(X_tensor, y_tensor)
        loader = torch.utils.data.DataLoader(dataset, batch_size=self.batch_size, shuffle=True)

        optimizer = torch.optim.Adam(self.net.parameters(), lr=self.lr)
        loss_fn = nn.MSELoss()

        self.net.train()
        for _ in range(self.epochs):
            for bx, by in loader:
                optimizer.zero_grad()
                pred = self.net(bx)
                loss = loss_fn(pred, by)
                loss.backward()
                optimizer.step()
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        self.net.eval()
        X_scaled = self.scaler.transform(X[FEATURE_COLS].to_numpy(dtype=np.float32))
        X_tensor = torch.tensor(X_scaled[:, None, :], dtype=torch.float32)
        with torch.no_grad():
            preds_scaled = self.net(X_tensor).numpy()
        return self.y_scaler.inverse_transform(preds_scaled.reshape(-1, 1)).ravel()


def compute_atmospheric_attribution(
    model: Any,
    row: pd.DataFrame,
    baseline_row: pd.DataFrame,
) -> list[dict[str, Any]]:
    """
    Compute Shapley-style marginal feature attribution by comparing `row` against `baseline_row`.
    Returns top contributing atmospheric factors in human-readable Traditional Chinese.
    """
    pred_actual = float(model.predict(row)[0])
    pred_base = float(model.predict(baseline_row)[0])

    labels = {
        "pm25_lag_1": "前期 PM2.5 累積濃度",
        "pm25_roll_mean_6": "近 6 小時污染趨勢",
        "wind_speed": "地面風速擴散條件",
        "u_wind": "東西向風場傳輸",
        "v_wind": "南北向季風傳輸",
        "inversion_pot": "逆溫層垂直穩定度",
        "rh": "相對濕度水氣效應",
        "temp": "氣溫與混合層高度",
    }

    contributions = []
    for col, zh_name in labels.items():
        perturbed = baseline_row.copy()
        perturbed[col] = row[col].values[0]
        delta = float(model.predict(perturbed)[0]) - pred_base
        contributions.append(
            {
                "feature": col,
                "label": zh_name,
                "value": round(float(row[col].values[0]), 2),
                "contribution_ugm3": round(delta, 2),
            }
        )

    contributions.sort(key=lambda c: abs(c["contribution_ugm3"]), reverse=True)
    return contributions[:4]
