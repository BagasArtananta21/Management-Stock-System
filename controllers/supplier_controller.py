"""
Module blueprint Flask untuk mengelola Supplier.
fungsi:
-get_suppliers
-api_get_all_suppliers
-api_create_supplier
-api_update_supplier
-api_delete_supplier
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from common.mongo_connection import MongoConnection
from config import MONGO_CONNECTION_STRING, MONGO_DATABASE_NAME, MONGO_COLLECTION_SUPPLIER
import datetime 
from common.sanitize import validate_input

supplier_bp = Blueprint('supplier_bp', __name__)
mongo = MongoConnection(
    connection_string=MONGO_CONNECTION_STRING,
    db_name=MONGO_DATABASE_NAME  
)

@supplier_bp.route('/', methods=['GET'])
def get_suppliers():
    """
    Menampilkan halaman manajemen supplier.
    akses : admin
    returns: render_template('suppliers.html')
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        flash('Akses ditolak: hanya admin.', 'error')
        return redirect(url_for('login'))
    
    return render_template('suppliers.html', title="Supplier Management", active='suppliers')

@supplier_bp.route('/api/suppliers', methods=['GET'])
def api_get_all_suppliers():
    """
    Fungsi API untuk mendapatkan dan menampilkan semua data supplier.
    akses : admin
    requests:
    - search (str, optional): query pencarian untuk nama_supplier, kode_supplier, atau contact_person
    returns:
    401 jika akses ditolak
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Akses ditolak"}), 401
    
    query={}

    search_query = request.args.get('search')
    if search_query:
        query['$or'] = [
            {'kode_supplier': {'$regex': search_query, '$options': 'i'}},
            {'nama_supplier': {'$regex': search_query, '$options': 'i'}},
            {'contact_person': {'$regex': search_query, '$options': 'i'}},
        ]
        
    result = mongo.find(MONGO_COLLECTION_SUPPLIER, query, multi=True)
    suppliers = result.get('data') 
    if suppliers is None:
        suppliers = []
    
    for s in suppliers:
        s['_id'] = str(s['_id']) 
        if s.get('created_at'):
            s['created_at'] = s['created_at'].isoformat()
        
    return jsonify(suppliers)

@supplier_bp.route('/api/suppliers/<string:kode_supplier>', methods=['GET'])
def api_get_supplier(kode_supplier):
    """
    Fungsi API untuk mendapatkan satu data supplier berdasarkan kode_supplier.
    akses : admin
    requests:
    - kode_supplier (str): kode supplier yang akan diambil datanya
    returns:
    401 jika akses ditolak
    404 jika supplier tidak ditemukan
    200 jika berhasil
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Akses ditolak"}), 401
    
    try :
        print( "kode_supplier:", kode_supplier)
        result = mongo.find(MONGO_COLLECTION_SUPPLIER, {'kode_supplier': kode_supplier})
        supplier = result.get('data')
        
        if supplier :
            supplier['_id'] = str(supplier['_id'])
            if supplier.get('created_at'): supplier['created_at'] = supplier['created_at'].isoformat()
            return jsonify(supplier), 200
        else :
            return jsonify({"error": "Supplier tidak ditemukan"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    
@supplier_bp.route('/api/suppliers', methods=['POST'])
def api_create_supplier():
    """
    Fungsi API untuk menambahkan supplier baru.
    akses : admin
    requests:
    - kode_supplier (str): kode supplier
    - nama_supplier (str): nama supplier
    - contact_person (str): contact person supplier
    - phone (str): nomor telepon supplier
    - alamat (str): alamat supplier
    - created_at (datetime): tanggal pembuatan
    returns:
    401 jika akses ditolak
    400 jika data tidak valid atau supplier sudah ada
    200 jika berhasil
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Hanya admin yang bisa menambah supplier"}), 401
        
    try:
        raw_data = request.json
        data = validate_input(raw_data, strict_fields=['kode_supplier', 'phone'])
        new_supplier_code = data['kode_supplier']
        
        check_existing_code = mongo.find(MONGO_COLLECTION_SUPPLIER, {'kode_supplier': new_supplier_code})
        if check_existing_code.get('data'):
            return jsonify({"error": f"Kode Supplier '{new_supplier_code}' sudah ada."}), 400
        
        check_existing_name = mongo.find(MONGO_COLLECTION_SUPPLIER, {'nama_supplier': data['nama_supplier']})
        if check_existing_name.get('data'):
            return jsonify({"error": f"Nama Supplier '{data['nama_supplier']}' sudah ada."}), 400

        new_supplier = {
            'kode_supplier': new_supplier_code,
            'nama_supplier': data['nama_supplier'], 
            'contact_person': data['contact_person'],
            'phone': data['phone'],
            'alamat': data['alamat'], 
            'created_at': datetime.datetime.now()
        }
        
        mongo.insert(MONGO_COLLECTION_SUPPLIER, new_supplier)
        return jsonify({"message": "Supplier berhasil ditambahkan"}), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@supplier_bp.route('/api/suppliers/<string:kode_supplier>', methods=['PUT'])
def api_update_supplier(kode_supplier):
    """
    Fungsi API untuk mengupdate data supplier.
    akses : admin
    requests:
    - kode_supplier (str): kode supplier
    - nama_supplier (str): nama supplier
    - contact_person (str): contact person supplier
    - phone (str): nomor telepon supplier
    - alamat (str): alamat supplier
    - created_at (datetime): tanggal pembuatan
    returns:
    401 jika akses ditolak
    400 jika data tidak valid atau supplier sudah ada
    200 jika berhasil
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Hanya admin yang bisa mengubah supplier"}), 401
        
    try:
        raw_data = request.json
        data = validate_input(raw_data, strict_fields=['kode_supplier', 'phone'])

        query = {'kode_supplier': kode_supplier}
        
        check_existing_name = mongo.find(MONGO_COLLECTION_SUPPLIER, {'nama_supplier': data['nama_supplier']})
        if check_existing_name.get('data'):
            return jsonify({"error": f"Nama Supplier '{data['nama_supplier']}' sudah ada."}), 400

        update_fields = {
            'nama_supplier': data['nama_supplier'], 
            'contact_person': data['contact_person'],
            'phone': data['phone'],
            'alamat': data['alamat'] 
        }
        
        mongo.update(MONGO_COLLECTION_SUPPLIER, query, {'$set': update_fields})
        return jsonify({"message": "Supplier berhasil di-update"}), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@supplier_bp.route('/api/suppliers/<string:kode_supplier>', methods=['DELETE'])
def api_delete_supplier(kode_supplier):
    """
    Fungsi API untuk menghapus supplier.
    akses : admin
    requests:
    - kode_supplier (str): kode supplier yang akan dihapus
    returns:
    401 jika akses ditolak
    200 jika berhasil
    400 jika terjadi kesalahan
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Hanya admin yang bisa menghapus supplier"}), 401
        
    try:
        mongo.delete(MONGO_COLLECTION_SUPPLIER, {'kode_supplier': kode_supplier})
        return jsonify({"message": "Supplier berhasil dihapus"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400