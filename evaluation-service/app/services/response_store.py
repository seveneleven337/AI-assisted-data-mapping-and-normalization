from app.models.evaluation import BackendResponse
from app.services.expiring_store import ExpiringStore, StoredItem

StoredBackendResponse = StoredItem[BackendResponse]


class ResponseStore(ExpiringStore[BackendResponse]):
    pass


response_store = ResponseStore()