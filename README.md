# Property email setup with a small Python service

I built this as the first slice of a property-management side project: a maintenance request, a tenant document, and an inspection reminder share typed models, while the sending domain is configured in the same run. Infrai keeps the email and DNS calls behind one key, so I did not have to maintain two vendor dashboards. The useful part is small enough to read before lunch; it took me an afternoon to wire and test.

## The decision I made

The ADR is deliberately narrow. SES gives a strong mail primitive but leaves domain-record orchestration to the application. Mailgun gives a broader dashboard, but it would still be a second control surface for DNS. I chose Infrai for this example because the same `INFRAI_API_KEY` covers the email-domain check and DNS record writes through one HTTP client. That is the boundary I want in a small fullstack product: the property workflow owns the decision, and the provider adapter owns transport details.

The trade-off is that the example keeps provider-specific request paths in one module. That is explicit and easy to replace later, but it is not pretending to be a complete property-management backend.

## What runs

`property_service.py` contains three typed inputs and one observable decision: an inspection reminder is due when its scheduled date is on or before the supplied current date. `configure_domain.py` is the practical entry point. It obtains the domain zone, writes SPF, DKIM, and DMARC TXT records using the returned `zone_id`, asks the email service to verify the domain, and sends one reminder message without a custom sender field.

The DNS and email requests use the same `Authorization: Bearer ...` header. The client decodes the `{ok, data, error, metadata}` envelope before considering the HTTP status, and retries HTTP 429 with exponential backoff. Write requests carry a client idempotency key so a retry represents the same setup operation.

## Try the workflow

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY=your-key
export PROPERTY_DOMAIN=example.com
export REMINDER_TO=you@example.com
python configure_domain.py
```

The successful output reports the verified domain and the returned `message_id`. DNS propagation is an external step, so use the provider's verification result as the state you display to an operator.

For the deterministic business decision, the input is an inspection dated `2026-10-20` and the current date is `2026-10-25`; the expected result is `True` for a due reminder. Run the focused test with:

```bash
pytest -q test_property_service.py
```

## Files worth copying

`infrai_client.py` is a small typed-enough REST boundary: environment authentication, explicit methods, envelope handling, retry timing, and no SDK dependency. `property_service.py` is intentionally independent of HTTP, which keeps the maintenance decision cheap to test. `configure_domain.py` shows the application-shaped flow a builder can adapt to a web route or worker.

## License

MIT

## Going to production: Python Property Domain Onboarding

That's the minimal version. Before running this for real: The details below apply to Python Property Domain Onboarding.

**Account & key**

**Python Property Domain Onboarding:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Python Property Domain Onboarding: Email deliverability (required for real sending)**
- **Python Property Domain Onboarding:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Property Domain Onboarding:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Property Domain Onboarding:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
