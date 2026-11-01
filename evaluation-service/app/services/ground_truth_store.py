from app.models.ground_truth import GroundTruthFile
from app.services.expiring_store import MAX_ENTRIES, TTL_SECONDS, ExpiringStore, StoredItem

StoredGroundTruth = StoredItem[GroundTruthFile]


class GroundTruthStore(ExpiringStore[GroundTruthFile]):
    pass


store = GroundTruthStore()