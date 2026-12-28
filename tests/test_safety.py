import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch, Mock

import arm_core as core


class InstallationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.cli = self.folder / core.CLI_NAME
        self.app = self.folder / core.APP_NAME
        self.cli.write_bytes(b"not a real executable")
        self.app.write_bytes(b"not a real executable")

    @patch.object(core.sys, "platform", "win32")
    def test_requires_both_verified_files(self):
        verifier = Mock()
        self.assertEqual(core.validate_installation(self.cli, verifier), self.folder.resolve())
        self.assertEqual([x.args[0].name for x in verifier.call_args_list], [core.CLI_NAME, core.APP_NAME])

    @patch.object(core.sys, "platform", "win32")
    def test_wrong_file_rejected_before_verification(self):
        verifier = Mock()
        with self.assertRaises(core.InstallationError):
            core.validate_installation(self.app, verifier)
        verifier.assert_not_called()

    @patch.object(core.sys, "platform", "win32")
    def test_missing_gui_rejected(self):
        self.app.unlink()
        with self.assertRaises(core.InstallationError):
            core.validate_installation(self.cli, Mock())

    @patch.object(core.sys, "platform", "win32")
    def test_unsigned_file_rejected(self):
        with patch.object(core.subprocess, "run", return_value=Mock(returncode=1)):
            with self.assertRaises(core.InstallationError):
                core.validate_installation(self.cli)

    @patch.object(core.sys, "platform", "win32")
    def test_verifier_error_fails_closed(self):
        for error in (OSError(), subprocess.TimeoutExpired("powershell", 30)):
            with self.subTest(error=type(error).__name__):
                with patch.object(core.subprocess, "run", side_effect=error):
                    with self.assertRaises(core.InstallationError):
                        core.verify_publisher(self.cli)

    @patch.object(core.sys, "platform", "linux")
    def test_unsupported_platform_never_executes(self):
        with patch.object(core.subprocess, "run") as run:
            with self.assertRaises(core.InstallationError):
                core.validate_installation(self.cli)
            run.assert_not_called()

    @patch.object(core.sys, "platform", "win32")
    def test_path_passed_as_data(self):
        with patch.object(core.subprocess, "run", return_value=Mock(returncode=0)) as run:
            core.verify_publisher(Path("a'; Write-Output bad;.exe"))
            args, kwargs = run.call_args
            self.assertNotIn("Write-Output bad", args[0][-1])
            self.assertIn("Write-Output bad", kwargs["env"]["ARM_VERIFY_FILE"])
            self.assertNotIn("shell", kwargs)

    def test_discovery_ignores_invalid_saved_selection(self):
        with patch.object(core, "installation_candidates", return_value=["official"]):
            with patch.object(core, "validate_installation", side_effect=[core.InstallationError(), self.folder]):
                self.assertEqual(core.discover_installation("untrusted"), self.folder)


class StorageTests(unittest.TestCase):
    def test_password_never_serialized(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ARM" / "arm_data.json"
            core.save_config(path, {"accounts": [{"user": "alice", "password": "TOP-SECRET", "email": "a@b"}]})
            self.assertNotIn("TOP-SECRET", path.read_text())
            self.assertNotIn("password", path.read_text())
            self.assertEqual(json.loads(path.read_text())["accounts"][0]["user"], "alice")
            self.assertFalse(path.with_suffix(".tmp").exists())

    def test_malformed_data(self):
        for data in (None, [], "string", {"accounts": 123}, {"accounts": [None, "x", {"user": []}]}):
            with self.subTest(data=data):
                clean = core.sanitize_data(data)
                self.assertIsInstance(clean["accounts"], list)

    def test_limits_untrusted_data(self):
        clean = core.sanitize_data({"accounts": [{"user": "x" * 5000}] * 200})
        self.assertEqual(len(clean["accounts"]), 100)
        self.assertEqual(len(clean["accounts"][0]["user"]), 1024)


class CommandTests(unittest.TestCase):
    def test_login_password_only_on_stdin(self):
        from arm_ctk import ARM
        fake = Mock()
        fake.run.return_value = 0
        with patch("arm_ctk.validate_installation"):
            ARM._login(fake, 1, str(Path("trusted") / core.CLI_NAME), "alice", "secret")
        args, kwargs = fake.run.call_args
        self.assertNotIn("secret", args[0])
        self.assertEqual(kwargs["stdin_text"], "alice\nsecret\n")
        self.assertNotIn("secret", kwargs["label"])

    def test_login_output_not_logged(self):
        from arm_ctk import ARM
        fake = Mock()
        with patch("arm_ctk.subprocess.run", return_value=Mock(returncode=0, stdout="secret", stderr="secret")):
            ARM.run(fake, ["cli", "login"], stdin_text="alice\nsecret\n")
        self.assertFalse(any("secret" in str(call) for call in fake.log.call_args_list))

    def test_open_revalidates_before_launch(self):
        from arm_ctk import ARM
        fake = Mock()
        with patch("arm_ctk.validate_installation", side_effect=core.InstallationError()):
            with patch("arm_ctk.subprocess.Popen") as launch:
                with self.assertRaises(core.InstallationError):
                    ARM._open_app(fake, "untrusted")
                launch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
