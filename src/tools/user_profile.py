"""User profile management backed by local SQLite."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "user_profiles.db"

ACTIVITY_FACTORS = {
    "rest": 1.0,
    "indoor": 1.0,
    "walk": 1.3,
    "commute": 1.2,
    "run": 1.8,
    "cycling": 1.7,
    "sports": 1.8,
}

SENSITIVE_CONDITIONS = {"Asthma", "COPD", "Pregnant", "Elderly", "Cardiovascular"}


@dataclass
class UserProfile:
    user_id: str
    name: str
    age: int
    medical_condition: str  # Healthy, Asthma, COPD, Pregnant, Elderly, Cardiovascular
    default_activity: str = "walk"

    @property
    def is_sensitive(self) -> bool:
        return self.medical_condition in SENSITIVE_CONDITIONS or self.age >= 65 or self.age <= 12


def get_activity_factor(activity: str) -> float:
    return ACTIVITY_FACTORS.get(activity.lower(), 1.2)


class UserProfileStore:
    """Local SQLite store for privacy-preserving user health profiles."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_profiles (
                    user_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    age INTEGER NOT NULL,
                    medical_condition TEXT NOT NULL,
                    default_activity TEXT NOT NULL
                )
                """
            )
            # Seed default demo profiles if empty
            count = conn.execute("SELECT COUNT(*) FROM user_profiles").fetchone()[0]
            if count == 0:
                seeds = [
                    ("demo_asthma", "林先生（氣喘跑者）", 34, "Asthma", "run"),
                    ("demo_elderly", "陳奶奶（長者）", 72, "Elderly", "walk"),
                    ("demo_pregnant", "張小姐（孕婦）", 31, "Pregnant", "walk"),
                    ("demo_healthy", "王同學（一般成人）", 23, "Healthy", "run"),
                ]
                conn.executemany(
                    "INSERT INTO user_profiles VALUES (?, ?, ?, ?, ?)", seeds
                )
            conn.commit()

    def get_profile(self, user_id: str) -> UserProfile:
        with closing(sqlite3.connect(self.db_path)) as conn:
            row = conn.execute(
                "SELECT user_id, name, age, medical_condition, default_activity FROM user_profiles WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        if row is None:
            return UserProfile(
                user_id=user_id,
                name="預設使用者",
                age=30,
                medical_condition="Healthy",
                default_activity="walk",
            )
        return UserProfile(*row)

    def upsert_profile(self, profile: UserProfile) -> None:
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute(
                """
                INSERT INTO user_profiles (user_id, name, age, medical_condition, default_activity)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    name=excluded.name,
                    age=excluded.age,
                    medical_condition=excluded.medical_condition,
                    default_activity=excluded.default_activity
                """,
                (
                    profile.user_id,
                    profile.name,
                    profile.age,
                    profile.medical_condition,
                    profile.default_activity,
                ),
            )
            conn.commit()

    def list_profiles(self) -> list[UserProfile]:
        with closing(sqlite3.connect(self.db_path)) as conn:
            rows = conn.execute(
                "SELECT user_id, name, age, medical_condition, default_activity FROM user_profiles"
            ).fetchall()
        return [UserProfile(*r) for r in rows]
