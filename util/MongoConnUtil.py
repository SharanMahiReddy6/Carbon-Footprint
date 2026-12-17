from exception.DatabaseConnectionException import DatabaseConnectionException
from util.PropertyUtil import PropertyUtil


class MongoConnUtil:
    """Manages MongoDB database and collection connections from db.properties."""

    _client = None
    _database = None

    @staticmethod
    def get_database():
        """Return the configured MongoDB database object."""
        if MongoConnUtil._database is None:
            try:
                from pymongo import MongoClient
            except ImportError as ex:
                raise DatabaseConnectionException(
                    "pymongo is not installed. Install it with: pip install pymongo"
                ) from ex

            try:
                uri, database_name, _ = PropertyUtil.get_mongo_properties()
                MongoConnUtil._client = MongoClient(uri, serverSelectionTimeoutMS=3000)
                MongoConnUtil._database = MongoConnUtil._client[database_name]
            except DatabaseConnectionException:
                raise
            except Exception as ex:
                raise DatabaseConnectionException(
                    f"Failed to connect to MongoDB: {ex}"
                ) from ex
        return MongoConnUtil._database

    @staticmethod
    def get_collection():
        """Return the configured MongoDB activity log collection."""
        _, _, collection_name = PropertyUtil.get_mongo_properties()
        db = MongoConnUtil.get_database()
        return db[collection_name]

    @staticmethod
    def close_connection():
        """Close the MongoDB client connection if open."""
        if MongoConnUtil._client is not None:
            try:
                MongoConnUtil._client.close()
            except Exception:
                pass
            finally:
                MongoConnUtil._client = None
                MongoConnUtil._database = None
