"""Route a media workload while keeping provider policy in the account control plane."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: dict[str, Any], status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class MediaWorkload:
    asset_id: str
    processing_job: str
    creator_id: str


@dataclass(frozen=True)
class RoutingDecision:
    capability: str
    excluded_provider: str | None
    workload: MediaWorkload


class InfraiAccount:
    """Small account client for the routing calls used by this example."""

    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc") -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        for attempt in range(4):
            request = Request(f"{self.base_url}{path}", data=payload, headers=headers, method=method)
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read()
            except HTTPError as exc:
                status = exc.code
                raw = exc.read()
            except URLError as exc:
                raise RuntimeError(f"transport error: {exc.reason}") from exc
            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status == 429:
                retry_after = envelope.get("metadata", {}).get("retry_after", 0)
                time.sleep(float(retry_after) if retry_after else 2**attempt)
                continue
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def set_routing(self, capability: str, excluded_provider: str | None) -> dict[str, Any]:
        body: dict[str, Any] = {"capability": capability}
        if excluded_provider is not None:
            body["exclude"] = [excluded_provider]
        # Canonical account operation: infrai.account.routing.set
        return self.request("PUT", "/v1/account/routing/set", body)


def choose_media_route(
    workload: MediaWorkload,
    provider_to_exclude: str | None,
    capability: str = "ai.chat",
) -> RoutingDecision:
    return RoutingDecision(capability, provider_to_exclude, workload)


def apply_media_policy(workload: MediaWorkload, provider_to_exclude: str | None) -> RoutingDecision:
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        raise RuntimeError("set INFRAI_API_KEY before applying the account policy")
    decision = choose_media_route(
        workload, provider_to_exclude, os.environ.get("MEDIA_CAPABILITY", "ai.chat")
    )
    InfraiAccount(api_key).set_routing(decision.capability, decision.excluded_provider)
    return decision


def main() -> None:
    workload = MediaWorkload("asset-2026-001", "encode-preview", "creator-17")
    decision = apply_media_policy(workload, os.environ.get("MEDIA_PROVIDER_TO_EXCLUDE"))
    print(json.dumps({"capability": decision.capability, "asset_id": decision.workload.asset_id,
                      "processing_job": decision.workload.processing_job,
                      "creator_id": decision.workload.creator_id,
                      "excluded_provider": decision.excluded_provider}, sort_keys=True))


if __name__ == "__main__":
    main()
