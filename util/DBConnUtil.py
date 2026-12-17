import pyodbc

from exception.DatabaseConnectionException import DatabaseConnectionException
from util.PropertyUtil import PropertyUtil


class DBConnUtil:
    """Manages the static SQL Server pyodbc connection."""

    connection = None

    @staticmethod
    def _is_connection_open(conn):
        if conn is None:
            return False
        try:
            return not getattr(conn, "closed", False)
        except Exception:
            return False

    @staticmethod
    def get_connection():
        """Return an open SQL Server connection, creating it if needed."""
        if not DBConnUtil._is_connection_open(DBConnUtil.connection):
            try:
                connection_string = PropertyUtil.get_property_string()
                DBConnUtil.connection = pyodbc.connect(connection_string)
            except DatabaseConnectionException:
                raise
            except Exception as ex:
                raise DatabaseConnectionException(
                    f"Failed to connect to SQL Server: {ex}"
                ) from ex
        return DBConnUtil.connection

    @staticmethod
    def close_connection():
        """Close the shared SQL Server connection if open."""
        if DBConnUtil.connection is not None:
            try:
                DBConnUtil.connection.close()
            except Exception:
                pass
            finally:
                DBConnUtil.connection = None
