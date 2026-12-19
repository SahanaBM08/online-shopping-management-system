import mysql.connector
from mysql.connector import Error
from flask import g, current_app


def get_db():
    """Return a MySQL connection stored on the Flask request context."""
    if 'db' not in g:
        g.db = mysql.connector.connect(
            host=current_app.config['DB_HOST'],
            port=current_app.config['DB_PORT'],
            user=current_app.config['DB_USER'],
            password=current_app.config['DB_PASSWORD'],
            database=current_app.config['DB_NAME'],
            autocommit=False
        )
    return g.db


def close_db(e=None):
    """Close the database connection at the end of the request."""
    db = g.pop('db', None)
    if db is not None and db.is_connected():
        db.close()


def query_db(query, params=None, fetchone=False, fetchall=False, commit=False):
    """
    Execute a SQL query with parameters.
    - fetchone: return one row as a dict
    - fetchall: return all rows as a list of dicts
    - commit: commit the transaction and return lastrowid
    """
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())
        if commit:
            db.commit()
            return cursor.lastrowid
        result = None
        if fetchone:
            result = cursor.fetchone()
        elif fetchall:
            result = cursor.fetchall()
        # Consume any additional result sets (e.g. from CALL statements)
        try:
            while cursor.nextset():
                try:
                    cursor.fetchall()
                except Exception:
                    pass
        except Exception:
            pass
        return result
    except Error:
        if commit:
            db.rollback()
        raise
    finally:
        cursor.close()


def execute_many(query, params_list):
    """Execute the same query for many parameter sets."""
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.executemany(query, params_list)
        db.commit()
        return cursor.rowcount
    except Error:
        db.rollback()
        raise
    finally:
        cursor.close()