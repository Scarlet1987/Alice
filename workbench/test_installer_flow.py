import os, tempfile, unittest
from unittest import mock
import install_alice as ia
from sizing import recommended_models, custom_fit

class FlowTest(unittest.TestCase):
    def test_recommendations_6gb_prepicked(self):
        recs = recommended_models(6144, "NVIDIA")
        self.assertEqual(recs[0]["model"], "qwen3:8b"); self.assertTrue(recs[0]["recommended"])
        self.assertEqual(recs[1]["num_ctx"], 8192)
    def test_custom_fit_warns(self):
        self.assertFalse(custom_fit("llama3:70b", 8192)["fits"])
    def test_existing_models_scan(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "manifests", "registry.ollama.ai", "library", "qwen3")
            os.makedirs(p); open(os.path.join(p, "8b"), "w").close()
            self.assertEqual(ia.list_existing_models(d), ["qwen3:8b"])
    def test_flow_order_location_hw_recs_existing(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "manifests", "registry.ollama.ai", "library", "qwen3")
            os.makedirs(p); open(os.path.join(p, "4b"), "w").close()
            with mock.patch.object(ia, "detect", return_value={"gpuName":"RTX 3050","vendor":"NVIDIA","vramMb":6144}):
                flow = ia.choose_flow(d, None, d, None, False)
            self.assertTrue(flow["existing"]); self.assertEqual(flow["model"], "qwen3:4b")
            self.assertEqual(flow["hw"]["gpuName"], "RTX 3050")
    def test_add_model_check_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(ia.main(["--check","--yes","--dest",d,"--add-model","qwen3:4b"]), 0)
            self.assertFalse(os.path.exists(os.path.join(d, "alice-config.json")))
if __name__ == "__main__":
    unittest.main()
