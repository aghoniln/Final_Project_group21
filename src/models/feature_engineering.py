"""Spatio-temporal feature engineering for Taiwan PM2.5 forecasting (Algorithm 2)."""

from __future__ import annotations

import numpy as np
import pandas as pd

FEATURE_COLS = [
    "pm25_lag_1",
    "pm25_lag_2",
    "pm25_lag_3",
    "pm25_lag_6",
    "pm25_lag_12",
    "pm25_lag_24",
    "pm25_roll_mean_6",
    "pm25_roll_mean_24",
    "u_wind",
    "v_wind",
    "wind_speed",
    "rh",
    "temp",
    "inversion_pot",
    "hour_sin",
    "hour_cos",
    "month_sin",
    "month_cos",
]


def generate_taiwan_aq_dataset(
    start: str = "2022-01-01",
    end: str = "2025-12-31 23:00:00",
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate a physically grounded hourly Taiwan air quality & meteorology dataset (2022-2025)
    incorporating winter radiation inversions, northeast monsoon transport, and diurnal traffic peaks.
    """
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start=start, end=end, freq="h")
    n = len(idx)

    hours = idx.hour.to_numpy()
    months = idx.month.to_numpy()

    # Winter factor (Oct-Mar high pollution due to northeast monsoon & lee-side subsidence)
    winter_factor = np.cos(2 * np.pi * (months - 1) / 12.0) * 0.5 + 0.5  # 1 in Jan, 0 in Jul

    # Diurnal temperature & dewpoint -> inversion potential
    temp = (
        23.0
        - 6.5 * winter_factor
        + 4.5 * np.sin(2 * np.pi * (hours - 8) / 24.0)
        + rng.normal(0, 1.2, n)
    )
    dewpoint = temp - (3.5 + 3.0 * np.sin(2 * np.pi * (hours - 9) / 24.0) + rng.normal(0, 0.8, n))
    inversion_pot = np.clip(temp - dewpoint, 0.2, 15.0)

    # Relative humidity (higher at night/early morning)
    rh = np.clip(78.0 - 15.0 * np.sin(2 * np.pi * (hours - 8) / 24.0) + rng.normal(0, 5.0, n), 35.0, 98.0)

    # Wind speed & direction (weaker at night/early morning in winter -> stagnation)
    wind_speed = np.clip(
        2.2 - 0.8 * winter_factor + 0.9 * np.sin(2 * np.pi * (hours - 9) / 24.0) + rng.normal(0, 0.45, n),
        0.2,
        8.5,
    )
    wind_dir = (60.0 + 180.0 * (1 - winter_factor) + rng.normal(0, 25.0, n)) % 360.0

    # Physical PM2.5 dynamics with temporal autocorrelation
    pm25 = np.zeros(n, dtype=float)
    pm25[0] = 24.0
    for t in range(1, n):
        stagnation = max(0.0, 2.0 - wind_speed[t]) * 6.5
        inversion_boost = max(0.0, 4.5 - inversion_pot[t]) * 2.8
        rush_hour = 4.5 if hours[t] in (7, 8, 9, 18, 19, 20) else 0.0
        target = 10.0 + 18.0 * winter_factor[t] + stagnation + inversion_boost + rush_hour
        pm25[t] = np.clip(0.84 * pm25[t - 1] + 0.16 * target + rng.normal(0, 2.2), 3.0, 145.0)

    df = pd.DataFrame(
        {
            "timestamp": idx,
            "pm25": np.round(pm25, 2),
            "temp": np.round(temp, 2),
            "dewpoint": np.round(dewpoint, 2),
            "rh": np.round(rh, 2),
            "wind_speed": np.round(wind_speed, 2),
            "wind_dir": np.round(wind_dir, 2),
        }
    )
    return df


def impute_and_filter(df: pd.DataFrame, rh_threshold: float = 95.0) -> pd.DataFrame:
    """Impute short missing gaps via linear interpolation and cap extreme RH sensor spikes."""
    out = df.copy()
    numeric_cols = ["pm25", "temp", "dewpoint", "rh", "wind_speed", "wind_dir"]
    for col in numeric_cols:
        if col in out.columns:
            out[col] = out[col].interpolate(method="linear", limit_direction="both")

    # Dampen extreme humidity artifacts (> 95% RH)
    high_rh_mask = out["rh"] > rh_threshold
    out.loc[high_rh_mask, "pm25"] = out.loc[high_rh_mask, "pm25"] * 0.88
    return out


def build_features(df: pd.DataFrame, target_horizon: int = 24) -> tuple[pd.DataFrame, pd.Series]:
    """
    Build lag, wind-vector, diurnal, and inversion features for `target_horizon`-hour ahead PM2.5 prediction.
    """
    work = impute_and_filter(df)
    ts = pd.to_datetime(work["timestamp"])

    # Wind vector orthogonal decomposition
    rad = np.deg2rad(work["wind_dir"])
    work["u_wind"] = -work["wind_speed"] * np.sin(rad)
    work["v_wind"] = -work["wind_speed"] * np.cos(rad)

    # Inversion potential
    if "dewpoint" in work.columns:
        work["inversion_pot"] = work["temp"] - work["dewpoint"]
    else:
        work["inversion_pot"] = 5.0

    # Diurnal and seasonal cyclical encodings
    hour = ts.dt.hour
    month = ts.dt.month
    work["hour_sin"] = np.sin(2 * np.pi * hour / 24.0)
    work["hour_cos"] = np.cos(2 * np.pi * hour / 24.0)
    work["month_sin"] = np.sin(2 * np.pi * month / 12.0)
    work["month_cos"] = np.cos(2 * np.pi * month / 12.0)

    # Lag & rolling features
    for lag in [1, 2, 3, 6, 12, 24]:
        work[f"pm25_lag_{lag}"] = work["pm25"].shift(lag)
    work["pm25_roll_mean_6"] = work["pm25"].rolling(6).mean()
    work["pm25_roll_mean_24"] = work["pm25"].rolling(24).mean()

    # Target: PM2.5 at t + target_horizon
    work["target_pm25"] = work["pm25"].shift(-target_horizon)
    work = work.dropna().reset_index(drop=True)

    return work[FEATURE_COLS], work["target_pm25"]
