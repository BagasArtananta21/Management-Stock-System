"""
Module untuk mengelola autentikasi pengguna.
fungsi:
-authenticate_user
"""

from config import MONGO_CONNECTION_STRING, MONGO_AUTH_DATABASE, MONGO_COLLECTION_USER
from common.mongo_connection import MongoConnection
import bcrypt
from common.sanitize import sanitize_strict

auth_mongo = MongoConnection(
    connection_string=MONGO_CONNECTION_STRING,
    db_name=MONGO_AUTH_DATABASE
)


def authenticate_user(username, password):
    """"
    Fungsi untuk mengautentikasi pengguna berdasarkan username dan password yang diberikan.
    args:
    - username (str): nama pengguna
    - password (str): kata sandi pengguna
    """
    safe_username = sanitize_strict(username)
    safe_password = str(password)

    result = auth_mongo.find(MONGO_COLLECTION_USER, {'username': safe_username})

    if not result['status'] or not result['data']:
        return None

    user = result['data']
    stored_hash = user.get('password')

    if not stored_hash:
        return None

    if bcrypt.checkpw(safe_password.encode('utf-8'), stored_hash.encode('utf-8')):
        return {
            'username': user['username'],
            'role': user.get('role', 'User'),
            '_id': str(user.get('_id'))
        }
    else:
        return None