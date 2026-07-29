from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from flipradar_contracts import Money, PriceEvidence

from .evidence_relevance import DeterministicEvidenceRelevanceVerifier
from .evidence_relevance import EvidenceRelevanceVerifierPort

SCHEMA_VERSION = "evidence-relevance-v1"


class EvidenceRelevanceDatasetError(ValueError):
    pass


@dataclass(frozen=True)
class EvidenceRelevanceCase:
    case_id: str
    normalized_identity: str
    source_title: str
    identity_match: float
    evidence_kind: str
    expected_accepted: bool
    amount: str = "12.00"
    peer_amounts: tuple[str, ...] = ()
    expected_rejection_reasons: tuple[str, ...] = ()
    expected_risk_flags: tuple[str, ...] = ()


def load_jsonl(path: Path) -> list[EvidenceRelevanceCase]:
    cases: list[EvidenceRelevanceCase] = []
    seen_ids: set[str] = set()
    with path.open("r", encoding="utf-8") as stream:
        for line_number, raw_line in enumerate(stream, start=1):
            if not raw_line.strip():
                continue
            try:
                item = json.loads(raw_line)
            except json.JSONDecodeError as error:
                raise EvidenceRelevanceDatasetError(
                    f"line {line_number}: invalid JSON"
                ) from error
            case = _parse_case(item, line_number=line_number)
            if case.case_id in seen_ids:
                raise EvidenceRelevanceDatasetError(
                    f"line {line_number}: duplicate case_id"
                )
            seen_ids.add(case.case_id)
            cases.append(case)
    if not cases:
        raise EvidenceRelevanceDatasetError("dataset must contain at least one case")
    return cases


def evaluate_cases(
    cases: list[EvidenceRelevanceCase],
    *,
    verifier: EvidenceRelevanceVerifierPort | None = None,
) -> dict[str, object]:
    if not cases:
        raise EvidenceRelevanceDatasetError("dataset must contain at least one case")
    verifier = verifier or DeterministicEvidenceRelevanceVerifier()
    rows: list[dict[str, object]] = []
    for case in cases:
        evidence = [_price_evidence(case), *_peer_price_evidence(case)]
        result = verifier.verify(
            normalized_identity=case.normalized_identity,
            evidence=evidence,
        )
        target = next(
            item for item in result.items if item.provider_item_ref == case.case_id
        )
        predicted = target.accepted
        rows.append(
            {
                "case_id": case.case_id,
                "expected_accepted": case.expected_accepted,
                "predicted_accepted": predicted,
                "expected_rejection_reasons": list(
                    case.expected_rejection_reasons
                ),
                "predicted_rejection_reasons": list(target.rejection_reasons),
                "expected_risk_flags": list(case.expected_risk_flags),
                "predicted_risk_flags": list(target.risk_flags),
            }
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "verifier_provider": verifier.adapter_id,
        "sample_count": len(rows),
        "acceptance": _axis_report(rows),
        "rejection_reasons": _label_report(
            rows,
            expected_key="expected_rejection_reasons",
            predicted_key="predicted_rejection_reasons",
            applicable=lambda row: not bool(row["expected_accepted"]),
        ),
        "risk_flags": _label_report(
            rows,
            expected_key="expected_risk_flags",
            predicted_key="predicted_risk_flags",
            applicable=lambda row: bool(row["expected_accepted"]),
        ),
    }


def _axis_report(rows: list[dict[str, object]]) -> dict[str, object]:
    true_positive = sum(
        bool(row["expected_accepted"]) and bool(row["predicted_accepted"])
        for row in rows
    )
    false_positive = sum(
        not bool(row["expected_accepted"]) and bool(row["predicted_accepted"])
        for row in rows
    )
    false_negative = sum(
        bool(row["expected_accepted"]) and not bool(row["predicted_accepted"])
        for row in rows
    )
    true_negative = sum(
        not bool(row["expected_accepted"]) and not bool(row["predicted_accepted"])
        for row in rows
    )
    precision = _ratio(true_positive, true_positive + false_positive)
    recall = _ratio(true_positive, true_positive + false_negative)
    f1 = (
        0.0
        if precision + recall == 0
        else round(2 * precision * recall / (precision + recall), 4)
    )
    return {
        "confusion_matrix": {
            "true_positive": true_positive,
            "false_positive": false_positive,
            "false_negative": false_negative,
            "true_negative": true_negative,
        },
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_positive_case_ids": [
            str(row["case_id"])
            for row in rows
            if not bool(row["expected_accepted"]) and bool(row["predicted_accepted"])
        ],
        "false_negative_case_ids": [
            str(row["case_id"])
            for row in rows
            if bool(row["expected_accepted"]) and not bool(row["predicted_accepted"])
        ],
        "valuation_contamination_case_ids": [
            str(row["case_id"])
            for row in rows
            if not bool(row["expected_accepted"]) and bool(row["predicted_accepted"])
        ],
    }


def _label_report(
    rows: list[dict[str, object]],
    *,
    expected_key: str,
    predicted_key: str,
    applicable,
) -> dict[str, object]:
    applicable_rows = [row for row in rows if applicable(row)]
    mismatch_case_ids: list[str] = []
    missing_by_label: dict[str, int] = {}
    unexpected_by_label: dict[str, int] = {}
    labels: set[str] = set()
    exact_match_count = 0
    for row in applicable_rows:
        expected = _string_set(row.get(expected_key))
        predicted = _string_set(row.get(predicted_key))
        labels.update(expected)
        labels.update(predicted)
        missing = expected - predicted
        unexpected = predicted - expected
        if missing or unexpected:
            mismatch_case_ids.append(str(row["case_id"]))
            for label in missing:
                missing_by_label[label] = missing_by_label.get(label, 0) + 1
            for label in unexpected:
                unexpected_by_label[label] = unexpected_by_label.get(label, 0) + 1
        else:
            exact_match_count += 1
    return {
        "applicable_count": len(applicable_rows),
        "exact_match_count": exact_match_count,
        "exact_match_rate": _ratio(exact_match_count, len(applicable_rows)),
        "mismatch_case_ids": mismatch_case_ids,
        "missing_by_label": dict(sorted(missing_by_label.items())),
        "unexpected_by_label": dict(sorted(unexpected_by_label.items())),
        "labels": sorted(labels),
    }


def _string_set(value: object) -> set[str]:
    if not isinstance(value, list):
        return set()
    return {
        item.strip()
        for item in value
        if isinstance(item, str) and item.strip()
    }


def _parse_case(item: object, *, line_number: int) -> EvidenceRelevanceCase:
    if not isinstance(item, dict):
        raise EvidenceRelevanceDatasetError(
            f"line {line_number}: case must be an object"
        )
    if item.get("schema_version") != SCHEMA_VERSION:
        raise EvidenceRelevanceDatasetError(
            f"line {line_number}: unsupported schema_version"
        )
    allowed = {
        "schema_version",
        "case_id",
        "normalized_identity",
        "source_title",
        "identity_match",
        "evidence_kind",
        "expected_accepted",
        "amount",
        "peer_amounts",
        "expected_rejection_reasons",
        "expected_risk_flags",
        "label_notes",
    }
    if set(item) - allowed:
        raise EvidenceRelevanceDatasetError(
            f"line {line_number}: unknown fields are not allowed"
        )
    case_id = item.get("case_id")
    normalized_identity = item.get("normalized_identity")
    source_title = item.get("source_title")
    identity_match = item.get("identity_match")
    evidence_kind = item.get("evidence_kind")
    expected_accepted = item.get("expected_accepted")
    amount = item.get("amount", "12.00")
    peer_amounts = _parse_string_tuple(
        item.get("peer_amounts", []),
        line_number=line_number,
        field_name="peer_amounts",
    )
    expected_rejection_reasons = _parse_string_tuple(
        item.get("expected_rejection_reasons", []),
        line_number=line_number,
        field_name="expected_rejection_reasons",
    )
    expected_risk_flags = _parse_string_tuple(
        item.get("expected_risk_flags", []),
        line_number=line_number,
        field_name="expected_risk_flags",
    )
    if not isinstance(case_id, str) or not case_id.strip():
        raise EvidenceRelevanceDatasetError(f"line {line_number}: invalid case_id")
    if not isinstance(normalized_identity, str) or not normalized_identity.strip():
        raise EvidenceRelevanceDatasetError(
            f"line {line_number}: invalid normalized_identity"
        )
    if not isinstance(source_title, str) or not source_title.strip():
        raise EvidenceRelevanceDatasetError(f"line {line_number}: invalid source_title")
    if not isinstance(identity_match, (int, float)) or not 0 <= identity_match <= 1:
        raise EvidenceRelevanceDatasetError(
            f"line {line_number}: invalid identity_match"
        )
    if evidence_kind not in {"active_listing_proxy", "sold_transaction"}:
        raise EvidenceRelevanceDatasetError(f"line {line_number}: invalid evidence_kind")
    if not isinstance(expected_accepted, bool):
        raise EvidenceRelevanceDatasetError(
            f"line {line_number}: expected_accepted must be boolean"
        )
    if not isinstance(amount, str) or not amount.strip():
        raise EvidenceRelevanceDatasetError(f"line {line_number}: invalid amount")
    if expected_accepted and expected_rejection_reasons:
        raise EvidenceRelevanceDatasetError(
            f"line {line_number}: accepted cases cannot expect rejection reasons"
        )
    if not expected_accepted and expected_risk_flags:
        raise EvidenceRelevanceDatasetError(
            f"line {line_number}: rejected cases cannot expect risk flags"
        )
    return EvidenceRelevanceCase(
        case_id=case_id.strip(),
        normalized_identity=normalized_identity.strip(),
        source_title=source_title.strip(),
        identity_match=float(identity_match),
        evidence_kind=evidence_kind,
        expected_accepted=expected_accepted,
        amount=amount.strip(),
        peer_amounts=peer_amounts,
        expected_rejection_reasons=expected_rejection_reasons,
        expected_risk_flags=expected_risk_flags,
    )


def _parse_string_tuple(
    value: object,
    *,
    line_number: int,
    field_name: str,
) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise EvidenceRelevanceDatasetError(
            f"line {line_number}: {field_name} must be an array"
        )
    items: list[str] = []
    seen: set[str] = set()
    for raw in value:
        if not isinstance(raw, str) or not raw.strip():
            raise EvidenceRelevanceDatasetError(
                f"line {line_number}: {field_name} entries must be non-empty strings"
            )
        item = raw.strip()
        if item in seen:
            raise EvidenceRelevanceDatasetError(
                f"line {line_number}: duplicate {field_name} entry"
            )
        seen.add(item)
        items.append(item)
    return tuple(items)


def _price_evidence(case: EvidenceRelevanceCase) -> PriceEvidence:
    return PriceEvidence(
        evidence_kind=case.evidence_kind,
        price_basis=(
            "sold_item_price"
            if case.evidence_kind == "sold_transaction"
            else "active_asking"
        ),
        amount=Money(amount=case.amount, currency="USD"),
        source="eval_fixture",
        provider_item_ref=case.case_id,
        retrieved_at="2026-07-21T00:00:00Z",
        identity_match=case.identity_match,
        provider_operation="eval",
        provider_endpoint="fixture://evidence-relevance",
        marketplace="fixture",
        source_title=case.source_title,
        sold_at=(
            "2026-07-20T00:00:00Z"
            if case.evidence_kind == "sold_transaction"
            else None
        ),
    )


def _peer_price_evidence(case: EvidenceRelevanceCase) -> list[PriceEvidence]:
    return [
        PriceEvidence(
            evidence_kind="active_listing_proxy",
            price_basis="active_asking",
            amount=Money(amount=amount, currency="USD"),
            source="eval_fixture_peer",
            provider_item_ref=f"{case.case_id}#peer-{index}",
            retrieved_at="2026-07-21T00:00:00Z",
            identity_match=0.95,
            provider_operation="eval",
            provider_endpoint="fixture://evidence-relevance",
            marketplace="fixture",
            source_title=f"{case.normalized_identity} peer reference {index}",
        )
        for index, amount in enumerate(case.peer_amounts, start=1)
    ]


def _ratio(numerator: int, denominator: int) -> float:
    return 0.0 if denominator == 0 else round(numerator / denominator, 4)


def quality_gate_passed(report: dict[str, object]) -> bool:
    acceptance = report.get("acceptance")
    reasons = report.get("rejection_reasons")
    risk_flags = report.get("risk_flags")
    if not isinstance(acceptance, dict):
        return False
    if not isinstance(reasons, dict) or not isinstance(risk_flags, dict):
        return False
    confusion = acceptance.get("confusion_matrix")
    if not isinstance(confusion, dict):
        return False
    return (
        confusion.get("false_positive") == 0
        and confusion.get("false_negative") == 0
        and acceptance.get("valuation_contamination_case_ids") == []
        and reasons.get("mismatch_case_ids") == []
        and risk_flags.get("mismatch_case_ids") == []
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate FlipRadar evidence relevance filtering."
    )
    parser.add_argument("dataset", type=Path)
    arguments = parser.parse_args()
    try:
        report = evaluate_cases(load_jsonl(arguments.dataset))
    except (OSError, EvidenceRelevanceDatasetError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if quality_gate_passed(report) else 1


if __name__ == "__main__":
    raise SystemExit(main())
