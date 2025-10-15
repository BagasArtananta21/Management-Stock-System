"""
session_manager.py
--------------------------------
modul untuk mengelola sesi autentikasi pengguna menggunakan JSON Web Tokens (JWT)

fungsi:
- generate_token(username, role): menghasilkan token JWT untuk pengguna yang berhasil login dan akan disimpan di session Collection di database auth_db
- verify_token(token): memverifikasi token JWT yang diterima dari klien, memastikan token valid dan atau belum kadaluarsa
- remove_token(token): menghapus token dari session Collection di database auth_db saat pengguna logout
"""

import jwt
from common.mongo_connection import MongoConnection
from config import MONGO_CONNECTION_STRING, MONGO_AUTH_DATABASE, MONGO_COLLECTION_SESSIONS
from datetime import datetime, timedelta

class SessionManager:
    def __init__(self):
        self.auth_mongo = MongoConnection(
            connection_string=MONGO_CONNECTION_STRING,
            db_name=MONGO_AUTH_DATABASE
        )
        self.secret_key = "secret_key_kapita_2025"

    def generate_token(self, username, role):
        """
        Args:
        - username (str): nama pengguna yang berhasil login
        - role (str): peran pengguna yang berhasil login (admin atau staff)
        Returns:
        - token (str): token JWT yang dihasilkan
        """
        now = datetime.utcnow()
        payload = {
            "username": username,
            "role": role,
            'exp': now + timedelta(hours=24),
            'iat': now
        }
        token = jwt.encode(payload, self.secret_key, algorithm="HS256")

        session_data = {
            "username": username,
            "role": role,
            "token": token,
            "created_at": now,
            "expires_at": payload['exp']
        }

        self.auth_mongo.insert(MONGO_COLLECTION_SESSIONS, session_data)
        
        return token
    
    def verify_token(self, token):
        """
        Args:
        - token (str): token JWT yang akan diverifikasi
        Returns:
        - payload (dict): data payload dari token jika valid, None jika tidak valid atau kadaluwarsa
        """
        try:
            session = self.auth_mongo.find(MONGO_COLLECTION_SESSIONS, {"token": token})
            
            # Memastikan session masih ada di database
            if not session.get('status') or not session.get('data'):
                print(f"Session not found for token: {token}")
                return None
            
            # Memeriksa apakah token masih valid
            payload = jwt.decode(token, self.secret_key, algorithms=["HS256"])
            return payload
        except jwt.ExpiredSignatureError:
            # Token kadaluarsa, hapus dari database
            self.auth_mongo.delete(MONGO_COLLECTION_SESSIONS, {"token": token})
            print(f"Token expired: {token}")
            return None
        except jwt.InvalidTokenError as invalidError:
            # Token tidak valid
            print(f"Token invalid: {token} | {invalidError}")
            return None
        except Exception as e:
            print(f"Error verifying token: {e}")
            return None
        
    def remove_token(self, token):
        """
        Args:
        - token (str): token JWT yang akan dihapus
        """
        self.auth_mongo.delete(MONGO_COLLECTION_SESSIONS, {"token": token})
        
if __name__ == "__main__":
    pass