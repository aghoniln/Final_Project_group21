"""Unit and integration tests for AI Air Doctor."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.agent.planner import AirDoctorAgent, check_evidence_guardrail, compute_risk_level, get_dynamic_threshold
from src.models.feature_engineering import build_features, generate_taiwan_aq_dataset
from src.models.forecaster import GBDTForecaster, LSTMForecaster, PersistenceForecaster, evaluate_predictions
from src.tools.aq_collector import MeteoDataCollector, calibrate_micro_sensor
from src.tools.rag_kb import MedicalRAGRetriever
from src.tools.user_profile import UserProfile, UserProfileStore


class TestTools(unittest.TestCase):
    def test_humidity_calibration(self) -> None:
        val_dry, cal_dry = calibrate_micro_sensor(25.0, rh=60.0)
        self.assertFalse(cal_dry)
        self.assertEqual(val_dry, 25.0)

        val_wet, cal_wet = calibrate_micro_sensor(110.0, rh=95.0, ref_pm25=18.0)
        self.assertTrue(cal_wet)
        self.assertLess(val_wet, 40.0)

    def test_user_profile_store(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = UserProfileStore(db_path=Path(tmp) / "profiles.db")
            asthma = store.get_profile("demo_asthma")
            self.assertTrue(asthma.is_sensitive)
            healthy = store.get_profile("demo_healthy")
            self.assertFalse(healthy.is_sensitive)

            custom = UserProfile("u_test", "測試者", 68, "Healthy", "walk")
            store.upsert_profile(custom)
            loaded = store.get_profile("u_test")
            self.assertTrue(loaded.is_sensitive)  # age >= 65

    def test_rag_retriever(self) -> None:
        rag = MedicalRAGRetriever()
        docs = rag.search("氣喘 跑步 PM2.5 防護", condition="Asthma", risk_level="高風險", top_k=3)
        self.assertEqual(len(docs), 3)
        ids = {d.id for d in docs}
        self.assertIn("KB-ASTHMA-CLINICAL", ids)


class TestModels(unittest.TestCase):
    def test_feature_engineering_and_models(self) -> None:
        df = generate_taiwan_aq_dataset(start="2024-01-01", end="2024-03-31 23:00:00", seed=7)
        X, y = build_features(df, target_horizon=6)
        split = int(len(X) * 0.8)
        X_train, X_test = X.iloc[:split], X.iloc[split:]
        y_train, y_test = y.iloc[:split], y.iloc[split:]

        p_model = PersistenceForecaster().fit(X_train, y_train)
        g_model = GBDTForecaster(max_iter=50).fit(X_train, y_train)
        l_model = LSTMForecaster(epochs=3, hidden_dim=32).fit(X_train, y_train)

        m_p = evaluate_predictions("Persistence", y_test.to_numpy(), p_model.predict(X_test))
        m_g = evaluate_predictions("GBDT", y_test.to_numpy(), g_model.predict(X_test))
        m_l = evaluate_predictions("LSTM", y_test.to_numpy(), l_model.predict(X_test))

        self.assertLess(m_g.rmse, m_p.rmse)
        self.assertGreater(m_l.r2, 0.0)


class TestAgent(unittest.TestCase):
    def test_agent_forecast_and_guardrail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            collector = MeteoDataCollector(cache_db=Path(tmp) / "cache.db")
            store = UserProfileStore(db_path=Path(tmp) / "profiles.db")
            agent = AirDoctorAgent(collector=collector, profile_store=store)

            res = agent.run("我有慢性氣喘，明天早上 7 點想去大安森林公園跑步，可以嗎？", user_id="demo_asthma")
            self.assertEqual(res.mode, "forecast")
            self.assertEqual(res.location, "大安")
            self.assertEqual(res.activity, "run")
            self.assertTrue(res.guardrail_passed)
            self.assertIn("免責聲明", res.advisory_text)
            self.assertGreaterEqual(len(res.citations), 1)

    def test_folk_remedy_refutation(self) -> None:
        agent = AirDoctorAgent()
        res = agent.run("聽說多吃木耳、喝綠茶可以清除肺部吸入的 PM2.5，這是真的嗎？", user_id="demo_healthy")
        self.assertIn("無臨床實證", res.advisory_text)
        self.assertTrue(check_evidence_guardrail(res.advisory_text, res.station_source, res.citations))

    def test_location_extraction_nchu_and_others(self) -> None:
        agent = AirDoctorAgent()
        res_nchu = agent.run("我現在想去中興大學散步，空氣品質好嗎？", user_id="demo_healthy")
        self.assertEqual(res_nchu.location, "中興大學")
        self.assertIn("大里站", res_nchu.station_source)

        res_sunmoon = agent.run("明天想去日月潭騎車可以嗎？", user_id="demo_healthy")
        self.assertEqual(res_sunmoon.location, "日月潭")
        self.assertIn("埔里站", res_sunmoon.station_source)

        res_hualien = agent.run("明天想去花蓮跑步可以嗎？", user_id="demo_asthma")
        self.assertEqual(res_hualien.location, "花蓮")
        self.assertIn("花蓮站", res_hualien.station_source)

    def test_dynamic_thresholds(self) -> None:
        asthma = UserProfile("a", "A", 30, "Asthma")
        healthy = UserProfile("h", "H", 30, "Healthy")
        self.assertEqual(compute_risk_level(22.0, get_dynamic_threshold(asthma)), "中風險")
        self.assertEqual(compute_risk_level(22.0, get_dynamic_threshold(healthy)), "低風險")


if __name__ == "__main__":
    unittest.main()
