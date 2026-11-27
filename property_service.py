from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class MaintenanceRequest:
    property_id: str
    tenant_email: str
    description: str


@dataclass(frozen=True)
class TenantDocument:
    tenant_email: str
    document_name: str
    received_on: date


@dataclass(frozen=True)
class InspectionReminder:
    property_id: str
    tenant_email: str
    scheduled_on: date


def reminder_is_due(reminder: InspectionReminder, today: date) -> bool:
    return reminder.scheduled_on <= today
