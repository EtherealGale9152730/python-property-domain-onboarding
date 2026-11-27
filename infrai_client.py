import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected ({code})")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None, opener: Any = urllib.request.urlopen):
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY")
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")
        self.opener = opener

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None,
                query: dict[str, str] | None = None, idempotency_key: str | None = None) -> Any:
        url = f"{BASE_URL}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode("utf-8")
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        for attempt in range(4):
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                code = detail.get("code", "REQUEST_REJECTED") if isinstance(detail, dict) else "REQUEST_REJECTED"
                if status == 429 and attempt < 3:
                    retry_after = float(response.headers.get("Retry-After", "0")) if "response" in locals() else 0
                    time.sleep(max(retry_after, 2 ** attempt))
                    continue
                raise InfraiError(code, detail, status)
            return envelope.get("data")
        raise InfraiError("RATE_LIMITED", {}, 429)

    def dns_domain_add(self, domain: str) -> Any:
        return self.request("POST", "/v1/dns/domain/add", {"domain": domain}, idempotency_key=f"domain:{domain}")

    def dns_record_upsert(self, zone_id: str, record_type: str, name: str, content: str, key: str) -> Any:
        return self.request("PUT", "/v1/dns/record/upsert", {
            "zone_id": zone_id, "record_type": record_type, "name": name, "content": content,
        }, idempotency_key=key)

    def verify_domain(self, domain: str) -> Any:
        return self.request("POST", "/v1/email/domain/verify", {"domain": domain})

    def rotate_dkim(self, domain: str) -> Any:
        return self.request(
            "POST",
            f"/v1/email/domain/rotate_dkim/{urllib.parse.quote(domain, safe='')}",
            {"idempotency_key": f"dkim:{domain}"},
        )

    def send_email(self, to: str, subject: str, body: str, key: str) -> Any:
        return self.request("POST", "/v1/email/send", {"to": to, "subject": subject, "body": body}, idempotency_key=key)
