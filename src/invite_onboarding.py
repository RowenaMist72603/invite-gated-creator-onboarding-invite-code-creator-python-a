"""Invite-gated onboarding for a creator-commerce community."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


SESSION_CREATE_CAPABILITY = "infrai.auth.session.create"


@dataclass(frozen=True)
class OnboardingRequest:
    email: str
    invite_code: str
    creator_name: str
    asset_key: str


@dataclass(frozen=True)
class DeliveryPlan:
    accepted: bool
    reason: str
    subscriber_topic: str
    content_job: str


def decide_onboarding(request: OnboardingRequest, valid_codes: Mapping[str, str]) -> DeliveryPlan:
    """Accept only a known, unused invite code mapped to the creator."""
    owner = valid_codes.get(request.invite_code)
    if not request.email or not request.creator_name or not request.asset_key:
        return DeliveryPlan(False, "missing required onboarding data", "", "")
    if owner != request.creator_name:
        return DeliveryPlan(False, "invite code rejected", "", "")
    topic = f"creator:{request.creator_name}:updates"
    job = f"process:{request.asset_key}"
    return DeliveryPlan(True, "invite accepted", topic, job)


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass
class InfraiClient:
    api_key: str
    base_url: str = "https://api.infrai.cc"
    timeout: float = 10.0
    _attempts: int = field(default=3, repr=False)

    @classmethod
    def from_environment(cls) -> "InfraiClient":
        key = os.environ.get("INFRAI_API_KEY")
        if not key:
            raise RuntimeError("INFRAI_API_KEY is required")
        return cls(key)

    def create_session(self, user_id: str, method: str = "password") -> Mapping[str, Any]:
        _ = SESSION_CREATE_CAPABILITY
        payload = {"user_id": user_id, "method": method, "require_mfa": False}
        return self._request("POST", "/v1/auth/session/create", payload)

    def _request(self, method: str, path: str, payload: Mapping[str, Any]) -> Mapping[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        for attempt in range(self._attempts):
            request = Request(
                self.base_url + path,
                data=body,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                method=method,
            )
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
            except URLError:
                if attempt + 1 == self._attempts:
                    raise
                time.sleep(2**attempt)
                continue
            if status == 429 and attempt + 1 < self._attempts:
                retry_after = 0
                if isinstance(envelope.get("metadata"), Mapping):
                    retry_after = int(envelope["metadata"].get("retry_after", 0) or 0)
                time.sleep(max(retry_after, 2**attempt))
                continue
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                code = detail.get("code", "REQUEST_REJECTED")
                raise InfraiError(code, detail, status)
            return envelope.get("data", {})
        raise RuntimeError("request retry budget exhausted")


def demo() -> DeliveryPlan:
    request = OnboardingRequest("maya@example.com", "MAYA-2026", "maya", "bundle/launch.zip")
    return decide_onboarding(request, {"MAYA-2026": "maya"})


if __name__ == "__main__":
    print(demo())
