import configparser
import os

from exception.DatabaseConnectionException import DatabaseConnectionException


class PropertyUtil:
    """Reads SQL Server and MongoDB connection settings from db.properties."""

    DEFAULT_CONFIG_PATH = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "db.properties",
    )

    @staticmethod
    def _load_config(config_path=None):
        path = config_path or PropertyUtil.DEFAULT_CONFIG_PATH
        if not os.path.exists(path):
            raise DatabaseConnectionException(
                f"Database configuration file not found: {path}"
            )
        config = configparser.ConfigParser()
        config.read(path, encoding="utf-8")
        return config

    @staticmethod
    def get_property_string(config_path=None):
        """Return the ODBC connection string for SQL Server from db.properties."""
        config = PropertyUtil._load_config(config_path)
        if not config.has_section("sqlserver"):
            raise DatabaseConnectionException(
                "Missing [sqlserver] section in db.properties."
            )

        section = config["sqlserver"]
        driver = section.get("driver", "ODBC Driver 18 for SQL Server").strip()
        server = section.get("server", "").strip()
        port = section.get("port", "").strip()
        database = section.get("database", "").strip()
        username = section.get("username", "").strip()
        password = section.get("password", "").strip()
        trusted = section.get("trusted_connection", "yes").strip().lower()
        encrypt = section.get("encrypt", "yes").strip()
        trust_cert = section.get("trust_server_certificate", "yes").strip()

        if not server or not database:
            raise DatabaseConnectionException(
                "SQL Server 'server' and 'database' must be set in db.properties."
            )

        # Named instances / LocalDB use instance names rather than TCP port suffixes.
        server_spec = (
            f"{server},{port}"
            if port and "\\" not in server and "," not in server
            else server
        )

        parts = [
            f"DRIVER={{{driver}}}",
            f"SERVER={server_spec}",
            f"DATABASE={database}",
        ]

        if trusted in ("yes", "true", "1"):
            parts.append("Trusted_Connection=yes")
        else:
            parts.append(f"UID={username}")
            parts.append(f"PWD={password}")

        parts.append(f"Encrypt={encrypt}")
        parts.append(f"TrustServerCertificate={trust_cert}")
        return ";".join(parts) + ";"

    @staticmethod
    def get_mongo_properties(config_path=None):
        """Return (uri, database_name, collection_name) for MongoDB from db.properties."""
        config = PropertyUtil._load_config(config_path)
        if not config.has_section("mongodb"):
            raise DatabaseConnectionException(
                "Missing [mongodb] section in db.properties."
            )

        section = config["mongodb"]
        uri = section.get("uri", "").strip()
        database = section.get("database", "").strip()
        collection = section.get("collection", "activity_log").strip()

        if not uri or not database:
            raise DatabaseConnectionException(
                "MongoDB 'uri' and 'database' must be set in db.properties."
            )

        return uri, database, collection
