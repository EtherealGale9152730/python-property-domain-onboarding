import os
from datetime import date

from infrai_client import InfraiClient
from property_service import InspectionReminder, reminder_is_due


def main() -> None:
    domain = os.environ.get("PROPERTY_DOMAIN", "")
    recipient = os.environ.get("REMINDER_TO", "")
    if not domain or not recipient:
        raise ValueError("PROPERTY_DOMAIN and REMINDER_TO are required")

    client = InfraiClient()
    zone = client.dns_domain_add(domain)
    zone_id = zone["zone_id"]
    client.dns_record_upsert(zone_id, "TXT", domain, "v=spf1 include:infrai.cc ~all", f"spf:{domain}")
    client.dns_record_upsert(zone_id, "TXT", "_dmarc." + domain, "v=DMARC1; p=none", f"dmarc:{domain}")
    dkim = client.rotate_dkim(domain)
    client.dns_record_upsert(zone_id, "TXT", dkim["name"], dkim["content"], f"dkim:{domain}")
    verification = client.verify_domain(domain)
    reminder = InspectionReminder("building-17", recipient, date.today())
    if reminder_is_due(reminder, date.today()):
        sent = client.send_email(recipient, "Inspection reminder", "Your property inspection is scheduled today.", f"reminder:{domain}:{recipient}")
        print({"domain": domain, "verification": verification["verification"]["status"], "message_id": sent["message_id"]})


if __name__ == "__main__":
    main()
