import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from evaluate import hold_timing


class HoldTimingTests(unittest.TestCase):
    def test_only_matching_successful_hold_counts_towards_protection_timing(self):
        case = {
            "start": 1200,
            "verification": {"verified_minute": 1202},
            "proposals": [{
                "action": "A-04", "status": "approved", "args": {"txn_id": "example"},
                "created_minute": 1203, "decided_minute": 1210,
            }],
            "actions": [{
                "action": "A-04", "by": "human", "ok": True, "repeated": False,
                "target": "other-payment", "minute": 1210,
            }],
        }
        report = hold_timing([case])
        self.assertEqual(report["approval_wait_median"], 7)
        self.assertEqual(report["approvals_with_matching_successful_hold"], 0)
        self.assertIsNone(report["confirmed_median_by_step"])

        case["actions"][0]["target"] = "example"
        report = hold_timing([case])
        self.assertEqual(report["approvals_with_matching_successful_hold"], 1)
        self.assertEqual(report["confirmed_median_by_step"], {
            "start_to_verified": 2, "verified_to_proposal": 1,
            "proposal_to_decision": 7, "start_to_hold": 10,
        })
