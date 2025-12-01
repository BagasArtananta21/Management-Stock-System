"""
Module untuk mengelola session pengguna menggunakan pyJwt dan MongoDB.
fungsi:
-generate_token
-verify_token
-remove_token
"""

import jwt
from common.mongo_connection import MongoConnection
from config import MONGO_CONNECTION_STRING, MONGO_AUTH_DATABASE, MONGO_COLLECTION_SESSIONS
from datetime import datetime, timedelta

class SessionManager:
    """Kelas untuk mengelola session pengguna menggunakan pyJwt dan MongoDB."""
    def __init__(self):
        self.auth_mongo = MongoConnection(
            connection_string=MONGO_CONNECTION_STRING,
            db_name=MONGO_AUTH_DATABASE
        )
        self.secret_key = 'demo_session_kapita'

    def generate_token(self, username, role):
        """Fungsi untuk menghasilkan token JWT dan menyimpan session pengguna ke MongoDB."""
        now = datetime.utcnow()
        payload = {
            "username": username,
            "role": role,
            'exp': now + timedelta(hours=6),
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
        Fungsi untuk memverifikasi token JWT dan memeriksa keberadaan session di MongoDB.
        args:
        - token (str): token JWT yang akan diverifikasi
        returns:
        - payload (dict) jika token valid, atau None jika tidak valid
        """
        try:
            session = self.auth_mongo.find(MONGO_COLLECTION_SESSIONS, {"token": token})

            if not session.get('status') or not session.get('data'):
                print(f"Session not found for token: {token}")
                return None
            
            payload = jwt.decode(token, self.secret_key, algorithms=["HS256"])
            return payload
        except jwt.ExpiredSignatureError:
            self.auth_mongo.delete(MONGO_COLLECTION_SESSIONS, {"token": token})
            print(f"Token expired: {token}")
            return None
        except jwt.InvalidTokenError as invalidError:
            print(f"Token invalid: {token} | {invalidError}")
            return None
        except Exception as e:
            print(f"Error verifying token: {e}")
            return None
        
    def remove_token(self, token):
        """
        Fungsi untuk menghapus token session dari MongoDB.
        args:
        - token (str): token JWT yang akan dihapus
        """
        self.auth_mongo.delete(MONGO_COLLECTION_SESSIONS, {"token": token})
        
if __name__ == "__main__":
    pass