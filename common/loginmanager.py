"""
loginmanager.py
--------------------------------
modul untuk mengelola autentikasi pengguna yang akan login ke aplikasi

fungsi:
- authenticate_user(username, password): memverifikasi kredensial pengguna terhadap data di sistem (MongoDB) dan mengembalikan informasi pengguna jika valid
"""

from common.mongo_connection import MongoConnection
from config import MONGO_CONNECTION_STRING, MONGO_DATABASE_NAME, MONGO_AUTH_DATABASE, MONGO_COLLECTION_USERS
from common.session_manager import SessionManager
import bcrypt

mongo = MongoConnection(
    connection_string=MONGO_CONNECTION_STRING,
    db_name=MONGO_DATABASE_NAME
)

auth_mongo = MongoConnection(
    connection_string=MONGO_CONNECTION_STRING,
    db_name=MONGO_AUTH_DATABASE
)

session_manager = SessionManager()

def authenticate_user(username, password):
    """
    Args:
    - username (str): nama pengguna yang akan diverifikasi
    - password (str): kata sandi yang akan diverifikasi
    Returns:
    - user (dict): informasi pengguna jika kredensial valid
    - None jika tidak valid
    """
    user_data = auth_mongo.find(MONGO_COLLECTION_USERS, {'username': username})
    if not user_data.get('status') or not user_data.get('data'):
        return None

    user = user_data.get('data')

    stored_hash = user.get('password')
    if not stored_hash:
        return None

    if bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
        return {'username': user['username'], 'role': user['role']}
    else:
        return None