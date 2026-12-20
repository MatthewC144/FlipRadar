import unittest
from flipradar_agent.decision_eval import Outcome, evaluate


def case(key, **changes):
    values = dict(case_id=key, strategy="pipeline", reference_cents=1000,
                  variant_correct=True, kind="sold", shown_cents=1200,
                  visible_ms=900, cost_usd="0.01", corrected=False)
    return Outcome(**{**values, **changes})


class DecisionEvalTests(unittest.TestCase):
    def test_losses_and_coverage_have_different_denominators(self):
        rows = [
            case("a"), case("b", visible_ms=2000, shown_cents=900),
            case("c", variant_correct=False), case("d", reference_cents=None),
            case("e", shown_cents=None, visible_ms=None, kind="failure"),
        ]
        report = evaluate(rows, 1000)["strategies"]["pipeline"]
        self.assertEqual(report["coverage"], 0.8)
        self.assertEqual(report["timely_comparable_rate"], 0.2)
        self.assertEqual(report["wrong_variant_or_unpriceable"], 2)
        self.assertEqual(report["overvaluation_rate"], 0.5)
        self.assertEqual(report["mae_usd"], 1.5)
        self.assertEqual(report["cost_per_timely_comparable_usd"], 0.05)
        self.assertEqual(report["p95_comparable_visible_ms"], 2000)

    def test_no_price_does_not_imply_zero_error(self):
        row = case("a", shown_cents=None, visible_ms=None, kind="abstain")
        report = evaluate([row], 1000)["strategies"]["pipeline"]
        self.assertIsNone(report["mae_usd"])
        self.assertIsNone(report["cost_per_timely_comparable_usd"])

    def test_rejects_unpaired_or_inconsistent_inputs(self):
        for other in (case("a"), case("b", strategy="manual"),
                      case("a", strategy="manual", reference_cents=1100)):
            with self.assertRaises(ValueError):
                evaluate([case("a"), other], 1000)
        with self.assertRaises(ValueError):
            case("a", variant_correct=None)
