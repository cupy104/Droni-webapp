"""
Database module - Layer database con pool connessioni MySQL
"""

import mysql.connector
from mysql.connector import pooling, Error
from config import Config
import logging

logger = logging.getLogger(__name__)

# Inizializza pool di connessioni
try:
    pool = pooling.MySQLConnectionPool(
        pool_name="droni_pool",
        pool_size=5,
        pool_reset_session=True,
        **Config.DB_CONFIG
    )
except Error as err:
    logger.error(f"Errore inizializzazione pool: {err}")
    pool = None

def get_connection():
    """Restituisce una connessione dal pool"""
    try:
        if not pool:
            raise Error("Pool di connessioni non inizializzato")
        return pool.get_connection()
    except Error as err:
        logger.error(f"Errore connessione database: {err}")
        raise

def execute(query, params=None):
    """Esegue una query INSERT/UPDATE/DELETE"""
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        connection.commit()
        return cursor.rowcount
    except Error as err:
        logger.error(f"Errore execute: {err}")
        if connection:
            connection.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

def query_one(query, params=None):
    """Esegue una query SELECT e restituisce un record"""
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        result = cursor.fetchone()
        return result
    except Error as err:
        logger.error(f"Errore query_one: {err}")
        raise
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

def query_all(query, params=None):
    """Esegue una query SELECT e restituisce tutti i record"""
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        results = cursor.fetchall()
        return results if results else []
    except Error as err:
        logger.error(f"Errore query_all: {err}")
        raise
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

def execute_with_lastid(query, params=None):
    """Esegue una query INSERT e restituisce l'ultimo ID inserito"""
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        connection.commit()
        return cursor.lastrowid
    except Error as err:
        logger.error(f"Errore execute_with_lastid: {err}")
        if connection:
            connection.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()