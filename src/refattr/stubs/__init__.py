"""Interface stubs for modules owned by other work orders."""
from .iam import IamStub, Principal
from .crm import CrmStub
from .events import EventBusStub

__all__ = ["IamStub", "Principal", "CrmStub", "EventBusStub"]
