from __future__ import annotations

import argparse
import json
from time import monotonic

from flipradar_agent.apify import (
    ApifyAdapterError,
    ApifyCredentials,
    ApifySoldListingsAdapter,
)
from flipradar_agent.comp import CompQuery
from flipradar_contracts import Candidate


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a bounded Apify sold-data smoke.")
    parser.add_argument("keyword")
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=60.0)
    args = parser.parse_args()

    adapter = ApifySoldListingsAdapter(
        ApifyCredentials.from_environment(),
        result_count=args.count,
        timeout_seconds=args.timeout,
    )
    query = CompQuery(
        frame=b"",
        candidate=Candidate(
            item_id="apify-live-smoke",
            display_name=args.keyword,
            condition="carded",
            confidence=1.0,
        ),
    )

    started = monotonic()
    try:
        evidence = adapter.retrieve(query)
    except ApifyAdapterError as error:
        print(
            json.dumps(
                {
                    "status": "failed",
                    "code": error.code,
                    "elapsed_ms": int((monotonic() - started) * 1000),
                }
            )
        )
        return 1

    amounts = [item.amount.amount for item in evidence]
    print(
        json.dumps(
            {
                "status": "passed",
                "adapter": adapter.adapter_id,
                "elapsed_ms": int((monotonic() - started) * 1000),
                "evidence_count": len(evidence),
                "amounts": amounts,
                "all_sold": all(
                    item.evidence_kind == "sold_transaction" for item in evidence
                ),
                "best_offer_excluded_by_contract": True,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
