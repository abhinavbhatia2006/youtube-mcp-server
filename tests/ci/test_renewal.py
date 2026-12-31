"""Offline tests for the two Windows renewal paths."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import renew_live as live
import renew_weekly as weekly


class RenewalTest(unittest.TestCase):
    def test_only_explicit_live_installation(self):
        path = Path(__file__).resolve().parents[2] / "scripts/start-mcp.ps1"
        entry = {"args": ["-File", str(path), "-Mode", "live"]}
        self.assertEqual(live.installation(entry), path.parent.parent)
        for args in (["-File", str(path), "-Mode", "fixture"],
                     ["-File", "scripts/start-mcp.ps1", "-Mode", "live"],
                     ["-File", str(path.with_name("other.ps1")), "-Mode", "live"]):
            with self.assertRaises(RuntimeError):
                live.installation({"args": args})

    def test_live_setup_check_never_starts_login_or_database(self):
        with patch.object(live, "settings", return_value=(None, None, {})), \
             patch.object(live.sp, "run", side_effect=AssertionError):
            live.main(check_only=True)

    def test_weekly_setup_check_never_opens_consent_or_writes(self):
        with patch.object(weekly, "client"), patch.object(weekly, "validate"), \
             patch.object(weekly, "authorize", side_effect=AssertionError), \
             patch.object(weekly, "cli", side_effect=AssertionError):
            weekly.run(check_only=True)

    def test_rejects_wrong_grant_and_changed_destination(self):
        good = dict(scope=weekly.READ_SCOPE, token_type="Bearer", refresh_token="synthetic")
        for token in (dict(good, scope=weekly.READ_SCOPE + " extra"),
                      dict(good, refresh_token=""), dict(good, token_type="other"), good):
            with patch.object(weekly, "cli") as cli, patch.object(weekly, "validate", return_value="changed"):
                with self.assertRaises(weekly.ProbeFailure):
                    weekly.rotate(token, "previous")
                cli.assert_not_called()

    def test_only_rotates_one_secret_over_stdin(self):
        name = weekly.SECRET_NAMES["refresh_token"]
        before = {name: "before"}
        with patch.object(weekly, "cli") as cli, \
             patch.object(weekly, "validate", side_effect=[before, {name: "after"}]), \
             patch.object(weekly.time, "sleep"):
            weekly.rotate(dict(scope=weekly.READ_SCOPE, token_type="Bearer", refresh_token="synthetic"), before)
            cli.assert_called_once_with("secret", "set", "CURATOR_LIVE_REFRESH_TOKEN",
                                        "-R", weekly.REPO, "--env", weekly.ENV, value="synthetic")

    def test_require_main_only_and_owner(self):
        for results in (["other"], ["htserhsluk", "{}"],
                        ["htserhsluk", '{"deployment_branch_policy":{"custom_branch_policies":true}}',
                         '{"branch_policies":[{"name":"*","type":"branch"}]}']):
            with patch.object(weekly, "cli", side_effect=results), self.assertRaises(weekly.ProbeFailure):
                weekly.validate()
