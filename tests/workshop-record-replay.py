#!/usr/bin/env python3
"""Software integration test only: synthetic data and a fake robot, never motors."""
import gc
import importlib.metadata
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"


def main():
    import numpy as np
    from lerobot.datasets import LeRobotDataset
    from lerobot.robots.so_follower.config_so_follower import SOFollowerRobotConfig
    from lerobot.scripts import lerobot_replay as replay

    version = importlib.metadata.version("lerobot")
    assert version == "0.7.1", f"Expected LeRobot 0.7.1, got {version}"
    names = [f"{joint}.pos" for joint in
             ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper")]
    actions = np.arange(30, dtype=np.float32).reshape(5, 6) / 10
    task = "SYNTHETIC SOFTWARE TEST ONLY - not a human demonstration"
    features = {key: {"dtype": "float32", "shape": (6,), "names": names}
                for key in ("observation.state", "action")}

    class FakeRobot:
        def __init__(self):
            self.events, self.actions = [], []

        def connect(self):
            self.events.append("connect")

        def get_observation(self):
            self.events.append("observe")
            return dict.fromkeys(names, 0.0)

        def send_action(self, action):
            self.events.append("send")
            assert list(action) == names
            self.actions.append([float(action[name]) for name in names])
            return action

        def disconnect(self):
            self.events.append("disconnect")

    with tempfile.TemporaryDirectory(prefix="bhw-record-replay-", ignore_cleanup_errors=True) as temp:
        root = Path(temp) / "episode"
        dataset = LeRobotDataset.create("bhw/synthetic-so101-test", fps=30,
                                        features=features, root=root,
                                        robot_type="so101_follower", use_videos=False)
        try:
            for action in actions:
                dataset.add_frame({"observation.state": np.zeros(6, dtype=np.float32),
                                   "action": action.copy(), "task": task})
            dataset.save_episode()
        finally:
            dataset.finalize()
        loaded = LeRobotDataset("bhw/synthetic-so101-test", root=root, episodes=[0])
        assert loaded.num_frames == len(actions) and loaded.num_episodes == 1
        for index, expected in enumerate(actions):
            np.testing.assert_allclose(np.asarray(loaded[index]["action"]), expected)
            assert loaded[index]["task"] == task
        fake = FakeRobot()
        cfg = replay.ReplayConfig(
            robot=SOFollowerRobotConfig(port="NO-HARDWARE-SOFTWARE-TEST", id="synthetic-test"),
            dataset=replay.DatasetReplayConfig(repo_id="bhw/synthetic-so101-test", root=root, episode=0),
            play_sounds=False)
        with patch.object(replay, "make_robot_from_config", return_value=fake) as factory:
            replay.replay(cfg)
            factory.assert_called_once_with(cfg.robot)
        np.testing.assert_allclose(np.asarray(fake.actions), actions)
        assert fake.events == ["connect"] + ["observe", "send"] * len(actions) + ["disconnect"]
        del loaded, dataset
        gc.collect()
    return {"software_integration": True, "hardware_tested": False,
            "synthetic_test_data": True, "lerobot_version": version,
            "local_episode_roundtrip_passed": True, "official_replay_fake_robot_passed": True,
            "ordered_actions_delivered": len(actions), "disconnect_verified": True,
            "scope": "Dataset write/finalize/reload and official replay with a patched fake robot factory. No ports opened."}


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except Exception as error:
        print(json.dumps({"software_integration": False, "hardware_tested": False,
                          "synthetic_test_data": True, "error": f"{type(error).__name__}: {error}"}))
        raise SystemExit(1)
