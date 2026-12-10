"""
Azure OpenAI / Foundry Model Upgrade Toolkit

Utilities for moving workloads between model generations (GPT-4o/4.1 →
GPT-5.x → GPT-6.x, or model router), with a capability registry, automatic
Chat Completions → Responses API routing, and migration-quality evaluation.
"""

from src.config import (
    ModelInfo,
    get_model_info,
    load_config,
    is_v1,
    is_reasoning,
    is_o_series,
    is_router,
    uses_developer_role,
    needs_responses_api,
)
from src.clients import create_client, call_model, NormalizedResponse

__all__ = [
    "ModelInfo",
    "get_model_info",
    "load_config",
    "is_v1",
    "is_reasoning",
    "is_o_series",
    "is_router",
    "uses_developer_role",
    "needs_responses_api",
    "create_client",
    "call_model",
    "NormalizedResponse",
]
