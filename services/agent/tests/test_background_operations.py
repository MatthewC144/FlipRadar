from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from flipradar_agent.background_operations import (
    STALE_REASON_IDENTITY_VERSION_MISMATCH,
    STALE_REASON_OPERATION_ALREADY_APPLIED,
    STALE_REASON_OPERATION_CONTEXT_INCOMPLETE,
    STALE_REASON_OPERATION_NOT_FOUND,
    STALE_REASON_PRICING_QUERY_MISMATCH,
    BackgroundOperationRecord,
    BackgroundOperationStore,
    background_operation_from_progress,
    pricing_query_fingerprint_from_progress,
    validate_background_write,
)
from flipradar_agent.evidence_relevance import (
    ConditionalEvidenceRelevanceVerifier,
    DeterministicEvidenceRelevanceVerifier,
    EvidenceRelevanceResult,
)
from flipradar_agent.fixtures import FixtureCompAdapter
from flipradar_agent.identity import DeterministicIdentityNormalizer
from flipradar_agent.jobs import ScanJobStore
from flipradar_agent.recognition import DeterministicDemoRecognitionAdapter
from flipradar_agent.scan_service import ScanService
from flipradar_agent.storage import AgentStorage
from flipradar_agent.valuation import SoldFirstValuationPolicy
from flipradar_agent.verification import (
    CandidateVerificationRoutingConfig,
    DeterministicCandidateVerifier,
)
from flipradar_contracts import (
    Candidate,
    Money,
    PriceEvidence,
    PricingQueryPlan,
    ProductIdentity,
    ScanProgressResult,
    ScanRequest,
)


class BackgroundOperationTests(unittest.TestCase):
    def test_pricing_query_fingerprint_is_stable_for_same_context(self) -> None:
        first = progress()
        second = progress()

        self.assertEqual(
            pricing_query_fingerprint_from_progress(first),
            pricing_query_fingerprint_from_progress(second),
        )

    def test_pricing_query_fingerprint_changes_when_identity_changes(self) -> None:
        first = progress(casting="Honda Civic Type R")
        second = progress(casting="Ferrari F40", query="hot wheels ferrari f40")

        self.assertNotEqual(
            pricing_query_fingerprint_from_progress(first),
            pricing_query_fingerprint_from_progress(second),
        )

    def test_validate_accepts_matching_operation_context(self) -> None:
        current = progress(sequence=3)
        operation = background_operation_from_progress(
            operation_id="operation-1",
            operation_type="late_sold_refresh",
            progress=current,
        )

        result = validate_background_write(operation=operation, current=current)

        self.assertTrue(result.accepted)
        self.assertIsNone(result.reason_code)

    def test_validate_rejects_identity_version_mismatch(self) -> None:
        original = progress(identity_version="hotwheels-identity-v1")
        current = progress(identity_version="hotwheels-identity-v2")
        operation = background_operation_from_progress(
            operation_id="operation-1",
            operation_type="ai_evidence_refinement",
            progress=original,
        )

        result = validate_background_write(operation=operation, current=current)

        self.assertFalse(result.accepted)
        self.assertEqual(result.reason_code, STALE_REASON_IDENTITY_VERSION_MISMATCH)

    def test_validate_rejects_pricing_query_fingerprint_mismatch(self) -> None:
        original = progress(query="hot wheels honda civic type r")
        current = progress(query="hot wheels ferrari f40")
        operation = background_operation_from_progress(
            operation_id="operation-1",
            operation_type="late_sold_refresh",
            progress=original,
        )

        result = validate_background_write(operation=operation, current=current)

        self.assertFalse(result.accepted)
        self.assertEqual(result.reason_code, STALE_REASON_PRICING_QUERY_MISMATCH)

    def test_validate_rejects_completed_operation_as_duplicate(self) -> None:
        current = progress()
        operation = background_operation_from_progress(
            operation_id="operation-1",
            operation_type="late_sold_refresh",
            progress=current,
        )
        completed = BackgroundOperationRecord(
            **{
                **operation.__dict__,
                "status": "completed",
            }
        )

        result = validate_background_write(operation=completed, current=current)

        self.assertFalse(result.accepted)
        self.assertEqual(result.reason_code, STALE_REASON_OPERATION_ALREADY_APPLIED)

    def test_store_records_start_complete_and_stale_rejection_events(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            store = BackgroundOperationStore(storage)
            current = progress()
            operation = background_operation_from_progress(
                operation_id="operation-1",
                operation_type="late_sold_refresh",
                progress=current,
                metadata={"provider": "apify"},
            )

            store.start(operation)
            validation = store.validate_before_write(
                operation_id="operation-1",
                current=current,
            )
            store.complete("operation-1", metadata={"accepted_count": 3})

            duplicate_validation = store.validate_before_write(
                operation_id="operation-1",
                current=current,
            )
            store.reject_stale(
                "operation-1",
                reason_code=STALE_REASON_OPERATION_ALREADY_APPLIED,
            )
            record = store.get("operation-1")
            with storage.connect() as connection:
                events = [
                    row["event_type"]
                    for row in connection.execute(
                        """
                        SELECT event_type
                        FROM background_operation_events
                        WHERE operation_id = ?
                        ORDER BY id
                        """,
                        ("operation-1",),
                    )
                ]

        self.assertTrue(validation.accepted)
        self.assertFalse(duplicate_validation.accepted)
        self.assertEqual(
            duplicate_validation.reason_code,
            STALE_REASON_OPERATION_ALREADY_APPLIED,
        )
        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record.status, "stale_rejected")
        self.assertEqual(
            record.stale_rejection_reason,
            STALE_REASON_OPERATION_ALREADY_APPLIED,
        )
        self.assertEqual(
            events,
            ["started", "completed", "stale_write_rejected"],
        )

    def test_store_rejects_missing_or_incomplete_operation_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            store = BackgroundOperationStore(storage)

            missing = store.validate_before_write(
                operation_id="missing-operation",
                current=progress(),
            )
            store.start(
                BackgroundOperationRecord(
                    operation_id="operation-incomplete",
                    scan_id="scan-1",
                    operation_type="ai_evidence_refinement",
                    parent_sequence=2,
                    status="running",
                    started_at="2026-08-04T00:00:00Z",
                    updated_at="2026-08-04T00:00:00Z",
                )
            )
            incomplete = store.validate_before_write(
                operation_id="operation-incomplete",
                current=progress(),
            )

        self.assertFalse(missing.accepted)
        self.assertEqual(missing.reason_code, STALE_REASON_OPERATION_NOT_FOUND)
        self.assertFalse(incomplete.accepted)
        self.assertEqual(
            incomplete.reason_code,
            STALE_REASON_OPERATION_CONTEXT_INCOMPLETE,
        )

    def test_late_sold_runtime_rejects_stale_write_with_event(self) -> None:
        scan_id = "scan-1"
        current = progress(scan_id=scan_id, sequence=2)
        corrected = progress(
            scan_id=scan_id,
            sequence=3,
            query="hot wheels corrected casting",
            casting="Corrected Casting",
        )
        progress_store = {scan_id: current}

        class MutatingSoldProvider:
            adapter_id = "mutating-sold-provider"

            def retrieve(self, query):
                del query
                progress_store[scan_id] = corrected
                return [price_evidence("sold-1", evidence_kind="sold_transaction")]

        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            service = scan_service(progress_store, storage)

            service.refresh_late_sold(
                ScanRequest(
                    scan_id=scan_id,
                    mode="manual",
                    captured_at="2026-08-04T00:00:00Z",
                    execution_mode="live",
                ),
                b"frame",
                late_sold_provider=MutatingSoldProvider(),
            )

            record = BackgroundOperationStore(storage).get(
                f"late-sold-refresh:{scan_id}:2"
            )
            event_type = latest_event_type(storage, f"late-sold-refresh:{scan_id}:2")

        self.assertEqual(progress_store[scan_id], corrected)
        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record.status, "stale_rejected")
        self.assertEqual(
            record.stale_rejection_reason,
            STALE_REASON_PRICING_QUERY_MISMATCH,
        )
        self.assertEqual(event_type, "stale_write_rejected")

    def test_ai_refinement_runtime_rejects_stale_write_with_event(self) -> None:
        scan_id = "scan-1"
        risky = price_evidence("risky", amount="129.99")
        current = progress(
            scan_id=scan_id,
            sequence=3,
            query="hot wheels premium godzilla nissan skyline gt-r bnr34",
            casting="Nissan Skyline GT-R BNR34",
            evidence=[risky],
        )
        corrected = progress(
            scan_id=scan_id,
            sequence=4,
            query="hot wheels corrected skyline",
            casting="Corrected Skyline",
            evidence=[risky],
        )
        progress_store = {scan_id: current}

        class MutatingEvidenceDelegate:
            adapter_id = "mutating-evidence-delegate"

            def verify(
                self,
                *,
                normalized_identity: str | None,
                evidence: list[PriceEvidence],
            ) -> EvidenceRelevanceResult:
                del normalized_identity
                progress_store[scan_id] = corrected
                return DeterministicEvidenceRelevanceVerifier().verify(
                    normalized_identity="hot wheels corrected skyline",
                    evidence=evidence,
                )

        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            service = scan_service(
                progress_store,
                storage,
                evidence_verifier=ConditionalEvidenceRelevanceVerifier(
                    delegate=MutatingEvidenceDelegate()
                ),
            )

            service.refresh_ai_evidence_refinement(
                ScanRequest(
                    scan_id=scan_id,
                    mode="manual",
                    captured_at="2026-08-04T00:00:00Z",
                    execution_mode="live",
                )
            )

            operation_id = f"ai-evidence-refinement:{scan_id}:3"
            record = BackgroundOperationStore(storage).get(operation_id)
            event_type = latest_event_type(storage, operation_id)

        self.assertEqual(progress_store[scan_id], corrected)
        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record.status, "stale_rejected")
        self.assertEqual(
            record.stale_rejection_reason,
            STALE_REASON_PRICING_QUERY_MISMATCH,
        )
        self.assertEqual(event_type, "stale_write_rejected")

    def test_identity_correction_runtime_rejects_stale_write_with_event(self) -> None:
        scan_id = "scan-1"
        current = progress(scan_id=scan_id, sequence=3)
        corrected = progress(
            scan_id=scan_id,
            sequence=4,
            query="hot wheels already corrected",
            casting="Already Corrected",
        )
        progress_store = {scan_id: current}

        class MutatingCompProvider:
            adapter_id = "mutating-comp-provider"

            def retrieve(self, query):
                del query
                progress_store[scan_id] = corrected
                return [
                    price_evidence("active-1", amount="10.00"),
                    price_evidence("active-2", amount="11.00"),
                    price_evidence("active-3", amount="12.00"),
                ]

        target_identity = product_identity("Target Casting")

        with tempfile.TemporaryDirectory() as tmp:
            storage = AgentStorage(Path(tmp) / "agent.db")
            storage.initialize()
            service = scan_service(progress_store, storage, comps=MutatingCompProvider())

            result = service.apply_identity_correction(
                scan_id=scan_id,
                product_identity=target_identity,
            )

            operation_id = latest_operation_id(storage, "identity_correction")
            record = BackgroundOperationStore(storage).get(operation_id)
            event_type = latest_event_type(storage, operation_id)

        self.assertEqual(result, corrected)
        self.assertEqual(progress_store[scan_id], corrected)
        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record.status, "stale_rejected")
        self.assertEqual(
            record.stale_rejection_reason,
            STALE_REASON_PRICING_QUERY_MISMATCH,
        )
        self.assertEqual(event_type, "stale_write_rejected")


def progress(
    *,
    scan_id: str = "scan-1",
    sequence: int = 2,
    casting: str = "Honda Civic Type R",
    query: str = "hot wheels honda civic type r",
    identity_version: str = "hotwheels-identity-v1",
    evidence: list[PriceEvidence] | None = None,
) -> ScanProgressResult:
    product_identity = ProductIdentity(
        category="diecast_vehicle",
        brand="Hot Wheels",
        product_family="Hot Wheels",
        casting=casting,
        model_name=casting,
        release_year=None,
        series=None,
        subseries=None,
        color=None,
        finish=None,
        wheel_variant=None,
        rarity_variant=None,
        packaging="carded",
        condition="carded",
        region=None,
        retailer_exclusive=None,
        identifiers=[],
        source_candidate_ids=["candidate-1"],
        field_confidence={"casting": 0.8},
        uncertain_fields=[],
        normalization_provider="deterministic-identity-normalizer-v1",
        identity_version=identity_version,
    )
    query_plan = PricingQueryPlan(
        primary_query=query,
        fallback_queries=[],
        required_anchors=[casting],
        optional_anchors=[],
        excluded_terms=[],
        packaging_filter="carded",
        condition_filter=None,
        variant_filter=None,
        query_version="pricing-query-v1",
    )
    return ScanProgressResult(
        scan_id=scan_id,
        execution_mode="live",
        state="fast_priced",
        sequence=sequence,
        candidates=[
            Candidate(
                item_id="candidate-1",
                display_name=f"Hot Wheels {casting}",
                condition="carded",
                confidence=0.7,
            )
        ],
        evidence=evidence or [],
        evidence_decisions=[],
        valuation=None,
        error=None,
        warnings=[],
        timings=[],
        trace_summary=None,
        diagnostics=None,
        product_identity=product_identity,
        pricing_query_plan=query_plan,
        candidate_verification=None,
        recognition_mode="live",
        recognition_adapter="test-recognition",
        updated_at="2026-08-04T00:00:00Z",
    )


def product_identity(casting: str) -> ProductIdentity:
    return ProductIdentity(
        category="diecast_vehicle",
        brand="Hot Wheels",
        product_family="Hot Wheels",
        casting=casting,
        model_name=casting,
        release_year=None,
        series=None,
        subseries=None,
        color=None,
        finish=None,
        wheel_variant=None,
        rarity_variant=None,
        packaging="carded",
        condition="carded",
        region=None,
        retailer_exclusive=None,
        identifiers=[],
        source_candidate_ids=["candidate-1"],
        field_confidence={"casting": 0.8},
        uncertain_fields=[],
        normalization_provider="manual-correction",
        identity_version="hotwheels-identity-v1",
    )


def price_evidence(
    reference: str,
    *,
    amount: str = "12.00",
    evidence_kind: str = "active_listing_proxy",
) -> PriceEvidence:
    return PriceEvidence(
        evidence_kind=evidence_kind,
        price_basis=(
            "sold_item_price"
            if evidence_kind == "sold_transaction"
            else "active_asking"
        ),
        amount=Money(amount=amount, currency="USD"),
        source="test",
        provider_item_ref=reference,
        retrieved_at="2026-08-04T00:00:00Z",
        identity_match=0.95,
        provider_operation="test",
        provider_endpoint="/test",
        marketplace="test",
        source_title="Hot Wheels Premium Godzilla Nissan Skyline GT-R BNR34",
    )


def scan_service(
    progress_store: dict[str, ScanProgressResult],
    storage: AgentStorage,
    *,
    evidence_verifier=None,
    comps=None,
) -> ScanService:
    job_store = ScanJobStore(storage)
    return ScanService(
        progress_store=progress_store,
        job_store=job_store,
        recognition=DeterministicDemoRecognitionAdapter(),
        verifier=DeterministicCandidateVerifier(),
        identity_normalizer=DeterministicIdentityNormalizer(),
        evidence_verifier=evidence_verifier or DeterministicEvidenceRelevanceVerifier(),
        verification_routing=CandidateVerificationRoutingConfig(),
        comps=comps or FixtureCompAdapter(),
        valuation_policy=SoldFirstValuationPolicy(),
        provider_selection={},
    )


def latest_event_type(storage: AgentStorage, operation_id: str) -> str | None:
    with storage.connect() as connection:
        row = connection.execute(
            """
            SELECT event_type
            FROM background_operation_events
            WHERE operation_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (operation_id,),
        ).fetchone()
    return None if row is None else row["event_type"]


def latest_operation_id(storage: AgentStorage, operation_type: str) -> str:
    with storage.connect() as connection:
        row = connection.execute(
            """
            SELECT operation_id
            FROM background_operations
            WHERE operation_type = ?
            ORDER BY started_at DESC
            LIMIT 1
            """,
            (operation_type,),
        ).fetchone()
    if row is None:
        raise AssertionError(f"No operation found for {operation_type}")
    return row["operation_id"]


if __name__ == "__main__":
    unittest.main()
