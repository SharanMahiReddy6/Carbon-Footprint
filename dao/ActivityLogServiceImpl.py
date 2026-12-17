from datetime import date, datetime, time, timezone

from dao.IActivityLogService import IActivityLogService
from exception.DatabaseConnectionException import DatabaseConnectionException
from exception.ValidationException import ValidationException
from util.MongoConnUtil import MongoConnUtil


class ActivityLogServiceImpl(IActivityLogService):
    """MongoDB DAO implementation for the activity_log collection."""

    def __init__(self, collection=None):
        self._collection = collection

    def _get_collection(self):
        if self._collection is not None:
            return self._collection
        return MongoConnUtil.get_collection()

    @staticmethod
    def _to_datetime(value, end_of_day=False):
        if isinstance(value, datetime):
            return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        if isinstance(value, date):
            bound_time = time.max if end_of_day else time.min
            return datetime.combine(value, bound_time, tzinfo=timezone.utc)
        if isinstance(value, str):
            text = value.strip()
            if not text:
                raise ValidationException("Date value cannot be empty.")
            try:
                parsed_date = datetime.strptime(text, "%Y-%m-%d").date()
                bound_time = time.max if end_of_day else time.min
                return datetime.combine(parsed_date, bound_time, tzinfo=timezone.utc)
            except ValueError as ex:
                raise ValidationException(
                    f"Invalid date format '{value}'. Expected YYYY-MM-DD."
                ) from ex
        raise ValidationException("Invalid date value.")

    def log_activity(
        self,
        operation_name: str,
        related_record_id,
        performed_by: str,
        details: dict = None,
    ):
        """Insert one audit document into MongoDB activity_log."""
        if not operation_name or not str(operation_name).strip():
            raise ValidationException("Operation name cannot be empty.")
        if not performed_by or not str(performed_by).strip():
            raise ValidationException("Performed by cannot be empty.")

        document = {
            "operation_name": str(operation_name).strip(),
            "related_record_id": related_record_id,
            "performed_by": str(performed_by).strip(),
            "timestamp": datetime.now(timezone.utc),
            "details": details or {},
        }
        try:
            collection = self._get_collection()
            result = collection.insert_one(document)
            document["_id"] = getattr(result, "inserted_id", None)
            return document
        except DatabaseConnectionException:
            raise
        except Exception as ex:
            raise DatabaseConnectionException(
                f"Failed to write activity log to MongoDB: {ex}"
            ) from ex

    def get_all_logs(self, limit: int = 50) -> list[dict]:
        """Return recent activity log documents ordered newest-first."""
        try:
            collection = self._get_collection()
            cursor = collection.find({}).sort("timestamp", -1).limit(limit)
            return list(cursor)
        except DatabaseConnectionException:
            raise
        except Exception as ex:
            raise DatabaseConnectionException(
                f"Failed to read activity logs from MongoDB: {ex}"
            ) from ex

    def find_logs_by_record_id(self, related_record_id) -> list[dict]:
        """Find activity log documents matching a related record ID."""
        if related_record_id is None or str(related_record_id).strip() == "":
            raise ValidationException("Related record ID cannot be empty.")
        try:
            collection = self._get_collection()
            cursor = collection.find({"related_record_id": related_record_id}).sort(
                "timestamp", -1
            )
            return list(cursor)
        except DatabaseConnectionException:
            raise
        except Exception as ex:
            raise DatabaseConnectionException(
                f"Failed to query activity logs by record ID: {ex}"
            ) from ex

    def find_logs_by_date_range(self, start_date, end_date) -> list[dict]:
        """Find activity log documents within an inclusive date range."""
        start_dt = self._to_datetime(start_date, end_of_day=False)
        end_dt = self._to_datetime(end_date, end_of_day=True)
        if start_dt > end_dt:
            raise ValidationException("Start date cannot be after end date.")
        try:
            collection = self._get_collection()
            cursor = collection.find(
                {"timestamp": {"$gte": start_dt, "$lte": end_dt}}
            ).sort("timestamp", -1)
            return list(cursor)
        except DatabaseConnectionException:
            raise
        except Exception as ex:
            raise DatabaseConnectionException(
                f"Failed to query activity logs by date range: {ex}"
            ) from ex

    def count_operations_by_type(self) -> list[dict]:
        """Aggregate document counts grouped by operation_name."""
        pipeline = [
            {"$group": {"_id": "$operation_name", "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}},
        ]
        try:
            collection = self._get_collection()
            results = list(collection.aggregate(pipeline))
            return [
                {"operation_name": row["_id"], "count": row["count"]}
                for row in results
            ]
        except DatabaseConnectionException:
            raise
        except Exception as ex:
            raise DatabaseConnectionException(
                f"Failed to aggregate activity logs from MongoDB: {ex}"
            ) from ex
