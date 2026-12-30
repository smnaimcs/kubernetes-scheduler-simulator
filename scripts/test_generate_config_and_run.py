import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

SCRIPT_DIR = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "generate_config_and_run", SCRIPT_DIR / "generate_config_and_run.py"
)
generate_config_and_run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generate_config_and_run)

# Matches simontype.TierBinPackingScorePluginName in pkg/type/const.go,
# the key registered in allocateGpuIdFunc by NewTierBinPackingScorePlugin.
TBP_ALLOCATOR_KEY = "TierBinPackingScore"


class TestGenerateSchedulerConfig(unittest.TestCase):
    def test_tbp_plugin_config_and_open_gpu_share(self):
        argv = [
            "generate_config_and_run.py",
            "-TBP", "1000",
            "--tbp-util-ceiling", "0.90",
            "--tbp-ceiling-penalty", "0.60",
        ]
        with patch.object(sys, "argv", argv):
            args = generate_config_and_run.get_args()

        with tempfile.TemporaryDirectory() as tmpdir:
            outfile = generate_config_and_run.generate_scheduler_config(args, Path(tmpdir))
            with open(outfile) as f:
                config = yaml.safe_load(f)

        plugin_config = config["profiles"][0]["pluginConfig"]

        tbp_entries = [e for e in plugin_config if e["name"] == "TierBinPackingScore"]
        self.assertEqual(len(tbp_entries), 1)
        self.assertEqual(
            tbp_entries[0]["args"], {"utilCeiling": 0.90, "ceilingPenalty": 0.60}
        )

        ogs_entries = [e for e in plugin_config if e["name"] == "Open-Gpu-Share"]
        self.assertEqual(len(ogs_entries), 1)
        ogs_args = ogs_entries[0]["args"]
        self.assertEqual(ogs_args["gpuSelMethod"], TBP_ALLOCATOR_KEY)
        self.assertIsNotNone(ogs_args["dimExtMethod"])
        self.assertIsNotNone(ogs_args["normMethod"])


if __name__ == "__main__":
    unittest.main()
