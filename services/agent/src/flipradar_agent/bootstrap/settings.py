from __future__ import annotations

import os
from dataclasses import dataclass


TRUE_VALUES = {"1", "true", "yes", "on"}
FALSE_VALUES = {"0", "false", "no", "off"}


@dataclass(frozen=True)
class AgentSettings:
    """Environment-backed application settings.

    This object intentionally stores raw provider selections and bounded scalar
    configuration only. Provider construction still belongs to the current
    composition root until the next architecture-hardening slice extracts it.
    """

    session_token: str
    extension_origin: str
    sqlite_persistence_enabled: bool
    agent_db_path: str
    recognition_provider: str
    frame_staging_public_base_url: str
    active_price_provider: str
    sold_price_provider: str
    compare_legacy_sold_provider: bool
    apify_async_runs: bool
    apify_sold_timeout_seconds: float | None
    multimodal_verifier_enabled: bool
    verifier_direct_confirm_threshold: float
    verifier_provider: str
    openai_api_key: str
    openai_verifier_model: str
    openai_verifier_timeout_seconds: float
    identity_provider: str
    openai_identity_model: str
    openai_identity_timeout_seconds: float | None
    evidence_verifier_provider: str
    openai_evidence_model: str
    openai_evidence_timeout_seconds: float
    scan_dataset_collection_enabled: bool
    scan_dataset_collection_root: str


def load_agent_settings() -> AgentSettings:
    agent_db_path = env_str("FLIPRADAR_AGENT_DB_PATH")
    sqlite_flag = env_bool("FLIPRADAR_ENABLE_SQLITE_PERSISTENCE")
    return AgentSettings(
        session_token=env_str("FLIPRADAR_SESSION_TOKEN"),
        extension_origin=env_str("FLIPRADAR_EXTENSION_ORIGIN"),
        sqlite_persistence_enabled=(
            sqlite_flag if sqlite_flag is not None else bool(agent_db_path)
        ),
        agent_db_path=agent_db_path,
        recognition_provider=env_str("FLIPRADAR_RECOGNITION_PROVIDER"),
        frame_staging_public_base_url=env_str(
            "FLIPRADAR_FRAME_STAGING_PUBLIC_BASE_URL"
        ),
        active_price_provider=env_str("FLIPRADAR_ACTIVE_PRICE_PROVIDER"),
        sold_price_provider=env_str(
            "FLIPRADAR_SOLD_PRICE_PROVIDER",
            "apify-automation-lab-ebay-sold",
        ),
        compare_legacy_sold_provider=env_bool(
            "FLIPRADAR_COMPARE_LEGACY_SOLD_PROVIDER",
            default=False,
        ),
        apify_async_runs=env_bool("FLIPRADAR_APIFY_ASYNC_RUNS", default=False),
        apify_sold_timeout_seconds=positive_env_float(
            "FLIPRADAR_APIFY_SOLD_TIMEOUT_SECONDS",
            maximum=120.0,
        ),
        multimodal_verifier_enabled=env_bool(
            "FLIPRADAR_ENABLE_MULTIMODAL_VERIFIER",
            default=True,
        ),
        verifier_direct_confirm_threshold=bounded_env_float(
            "FLIPRADAR_VERIFIER_DIRECT_CONFIRM_THRESHOLD",
            default=0.85,
            minimum=0.0,
            maximum=1.0,
        ),
        verifier_provider=env_str(
            "FLIPRADAR_VERIFIER_PROVIDER",
            "deterministic",
        ).lower(),
        openai_api_key=env_str("OPENAI_API_KEY"),
        openai_verifier_model=env_str(
            "FLIPRADAR_OPENAI_VERIFIER_MODEL",
            "gpt-5.6",
        ),
        openai_verifier_timeout_seconds=bounded_env_float(
            "FLIPRADAR_OPENAI_VERIFIER_TIMEOUT_SECONDS",
            default=8.0,
            minimum=1.0,
            maximum=30.0,
        ),
        identity_provider=env_str(
            "FLIPRADAR_IDENTITY_PROVIDER",
            "deterministic",
        ).lower(),
        openai_identity_model=env_str(
            "FLIPRADAR_OPENAI_IDENTITY_MODEL",
            "gpt-5.6",
        ),
        openai_identity_timeout_seconds=optional_positive_env_float(
            "FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS",
            default=4.0,
        ),
        evidence_verifier_provider=env_str(
            "FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER",
            "deterministic",
        ).lower(),
        openai_evidence_model=env_str(
            "FLIPRADAR_OPENAI_EVIDENCE_MODEL",
            "gpt-5.6",
        ),
        openai_evidence_timeout_seconds=bounded_env_float(
            "FLIPRADAR_OPENAI_EVIDENCE_TIMEOUT_SECONDS",
            default=4.0,
            minimum=1.0,
            maximum=15.0,
        ),
        scan_dataset_collection_enabled=env_bool(
            "FLIPRADAR_ENABLE_SCAN_DATASET_COLLECTION",
            default=False,
        )
        or False,
        scan_dataset_collection_root=env_str(
            "FLIPRADAR_SCAN_DATASET_ROOT",
            "services/agent/tests/fixtures/real-noisy-scans",
        ),
    )


def env_str(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def env_bool(name: str, *, default: bool | None = None) -> bool | None:
    raw = env_str(name).lower()
    if not raw:
        return default
    if raw in TRUE_VALUES:
        return True
    if raw in FALSE_VALUES:
        return False
    return default


def bounded_env_float(
    name: str,
    *,
    default: float,
    minimum: float,
    maximum: float,
) -> float:
    raw = env_str(name)
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return min(max(value, minimum), maximum)


def positive_env_float(name: str, *, maximum: float) -> float | None:
    raw = env_str(name)
    if not raw:
        return None
    try:
        value = float(raw)
    except ValueError:
        return None
    if value <= 0:
        return None
    return min(value, maximum)


def optional_positive_env_float(name: str, *, default: float) -> float | None:
    raw = env_str(name).lower()
    if not raw:
        return default
    if raw in {"0", "none", "no-limit", "unlimited", "off"}:
        return None
    try:
        value = float(raw)
    except ValueError:
        return default
    if value <= 0:
        return None
    return value
