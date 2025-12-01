"""
Module blueprint Flask untuk mengelola User.
fungsi:
-get_users
-api_get_all_users
-api_get_one_user
-api_create_user
-api_update_user
-api_delete_user
"""

from flask import Blueprint, flash, render_template, request, redirect, url_for, session, jsonify
from common.mongo_connection import MongoConnection
from config import MONGO_CONNECTION_STRING, MONGO_AUTH_DATABASE, MONGO_COLLECTION_USER
from bson.objectid import ObjectId 
import datetime 
from common.sanitize import sanitize_strict, validate_input

user_bp = Blueprint('user_bp', __name__)
auth_mongo = MongoConnection(
    connection_string=MONGO_CONNECTION_STRING,
    db_name=MONGO_AUTH_DATABASE
)

@user_bp.route('/', methods=['GET'])
def get_users():
    """
    Fungsi untuk menampilkan halaman manajemen user.
    akses : admin
    returns: render_template('user_management.html')
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        flash('Akses ditolak. Hanya Admin.', 'error')
        return redirect(url_for('login'))
    
    return render_template('user_management.html', title="User Management", active='users')

@user_bp.route('/api/users', methods=['GET'])
def api_get_all_users():
    """
    Fungsi API untuk mendapatkan dan menampilkan semua data user.
    akses : admin
    requests:
    - role (str, optional): filter berdasarkan role user
    - search (str, optional): query pencarian untuk username atau name
    returns:
    401 jika akses ditolak
    """
    if 'user_id' not in session:
        return jsonify({"error": "Akses ditolak"}), 401
    
    query = {}
    role_filter = request.args.get('role')
    
    if role_filter:
        query['role'] = role_filter
    
    search_query = request.args.get('search')
    if search_query:
        query['$or'] = [
            {'username': {'$regex': search_query, '$options': 'i'}},
            {'name': {'$regex': search_query, '$options': 'i'}}
        ]

    result = auth_mongo.find(MONGO_COLLECTION_USER, query, multi=True)
    users = result.get('data', [])
    if users is None:
        users = []

    for user in users:
        user['_id'] = str(user['_id'])
        if user.get('created_at'): 
             user['created_at'] = user['created_at'].isoformat()
        
    return jsonify(users)

@user_bp.route('/api/users/<string:user_id>', methods=['GET'])
def api_get_one_user(user_id):
    """
    Fungsi API untuk mendapatkan dan menampilkan satu data user berdasarkan user_id.
    akses : admin
    requests:
    - _id (ObjectId): ID user yang akan diambil datanya
    returns:
    401 jika akses ditolak
    404 jika user tidak ditemukan
    400 jika ada kesalahan
    """
    if 'user_id' not in session:
        return jsonify({"error": "Akses ditolak"}), 401
    
    try:
        result = auth_mongo.find(MONGO_COLLECTION_USER, {'_id': ObjectId(user_id)})
        user = result.get('data')
        
        if user:
            user['_id'] = str(user['_id']) 
            return jsonify(user)
        else:
            return jsonify({"error": "User tidak ditemukan"}), 404
            
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@user_bp.route('/api/users', methods=['POST'])
def api_create_user():
    """
    Fungsi API untuk membuat user baru.
    akses : admin
    requests:
    - username (str): username user
    - password (str): password user
    - name (str): nama user
    - role (str): role user (admin/operator)
    returns:
    401 jika akses ditolak
    400 jika data tidak valid atau username sudah ada
    200 jika user berhasil dibuat
    """
    from app import bcrypt  
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Akses ditolak"}), 401
        
    try:
        raw_data = request.json
        raw_username = raw_data.get('username', '')
        clean_username = sanitize_strict(raw_username)

        if raw_username != clean_username:
            return jsonify({"error": "Username mengandung karakter tidak valid."}), 400

        data = validate_input(raw_data, strict_fields=['username', 'role'])
        
        raw_password = str(raw_data.get('password', ''))

        check_existing = auth_mongo.find(MONGO_COLLECTION_USER, {'username': data['username']})
        if check_existing.get('data'):
            return jsonify({"error": f"Username '{data['username']}' sudah ada."}), 400
            
        hashed_password = bcrypt.generate_password_hash(raw_password).decode('utf-8')

        new_user = {
            'username': data['username'],
            'password': hashed_password,
            'name': data['name'],
            'role': data['role'].lower(),
            'created_at': datetime.datetime.now()
        }
        
        auth_mongo.insert(MONGO_COLLECTION_USER, new_user)
        return jsonify({"message": "User berhasil ditambahkan"}), 200
        
        
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@user_bp.route('/api/users/<string:user_id>', methods=['PUT'])
def api_update_user(user_id):
    """
    Fungsi API untuk mengupdate data user.
    akses : admin
    requests:
    - username (str): username user
    - password (str, optional): password user
    - name (str): nama user
    - role (str): role user (admin/operator)
    returns:
    401 jika akses ditolak
    400 jika data tidak valid atau username sudah ada
    200 jika user berhasil di-update
    """
    from app import bcrypt
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Akses ditolak"}), 401
        
    try:
        raw_data = request.json
        data = validate_input(raw_data, strict_fields=['role'])

        query = {'_id': ObjectId(user_id)}
        
        update_fields = {
            'name': data['name'],
            'role': data['role'].lower()
        }
        
        raw_password = str(raw_data.get('password', ''))

        if raw_password != '':
            update_fields['password'] = bcrypt.generate_password_hash(raw_password).decode('utf-8')
            
        auth_mongo.update(MONGO_COLLECTION_USER, query, {'$set': update_fields})
        return jsonify({"message": "User berhasil di-update"}), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@user_bp.route('/api/users/<string:user_id>', methods=['DELETE'])
def api_delete_user(user_id):
    """
    Fungsi API untuk menghapus user.
    akses : admin
    requests:
    - _id (ObjectId): ID user yang akan dihapus
    returns:
    401 jika akses ditolak
    400 jika ada kesalahan
    200 jika user berhasil dihapus
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Akses ditolak"}), 401
        
    try:
        auth_mongo.delete(MONGO_COLLECTION_USER, {'_id': ObjectId(user_id)})
        return jsonify({"message": "User berhasil dihapus"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400