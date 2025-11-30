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
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        flash('Akses ditolak: hanya admin.', 'error')
        return redirect(url_for('login'))
    
    return render_template('suppliers.html', title="Supplier Management", active='suppliers')

@supplier_bp.route('/api/suppliers', methods=['GET'])
def api_get_all_suppliers():
    if 'user_id' not in session:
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

@supplier_bp.route('/api/suppliers', methods=['POST'])
def api_create_supplier():
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Hanya admin yang bisa menambah supplier"}), 403
        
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
        return jsonify({"message": "Supplier berhasil ditambahkan"}), 201
        
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@supplier_bp.route('/api/suppliers/<string:kode_supplier>', methods=['PUT'])
def api_update_supplier(kode_supplier):
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Hanya admin yang bisa mengubah supplier"}), 403
        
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
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Hanya admin yang bisa menghapus supplier"}), 403
        
    try:
        mongo.delete(MONGO_COLLECTION_SUPPLIER, {'kode_supplier': kode_supplier})
        return jsonify({"message": "Supplier berhasil dihapus"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400