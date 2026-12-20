import mysql.connector
from mysql.connector import Error
from flask import g, current_app


def get_db():
    """Return a MySQL connection stored on the Flask request context."""
    if 'db' not in g:
        cfg = current_app.config
        connect_kwargs = dict(
            host=cfg['DB_HOST'],
            port=cfg['DB_PORT'],
            user=cfg['DB_USER'],
            password=cfg['DB_PASSWORD'],
            database=cfg['DB_NAME'],
            autocommit=False,
            connection_timeout=15,
        )
        if cfg.get('DB_SSL'):
            connect_kwargs['ssl_disabled'] = False
        g.db = mysql.connector.connect(**connect_kwargs)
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