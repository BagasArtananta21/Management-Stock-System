"""
Module blueprint Flask untuk mengelola Products.
fungsi:
-generate_id
-get_products
-api_get_all_products
-api_get_one_product
-api_create_product
-api_update_product
-api_delete_product
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from common.mongo_connection import MongoConnection
from config import MONGO_CONNECTION_STRING, MONGO_DATABASE_NAME, MONGO_COLLECTION_PRODUCT, MONGO_COLLECTION_SUPPLIER
import datetime 
import random
import string
from common.sanitize import validate_input

product_bp = Blueprint('product_bp', __name__)
mongo = MongoConnection(
    connection_string=MONGO_CONNECTION_STRING,
    db_name=MONGO_DATABASE_NAME
)

def generate_id(prefix="PRD-", length=5):
    """Membuat ranodom id unik untuk kode_produk dengan format PRD-XXXXX"""
    chars = string.ascii_uppercase + string.digits
    code = ''.join(random.choices(chars, k=length))
    return f"{prefix}{code}"

@product_bp.route('/', methods=['GET'])
def get_products():
    """
    Menampilkan halaman manajemen produk.
    akses : admin
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        flash('Akses ditolak. Hanya Admin.', 'error')
        return redirect(url_for('login'))

    supplier_result = mongo.find(MONGO_COLLECTION_SUPPLIER, {}, multi=True)
    suppliers = supplier_result.get('data') or []
    for s in suppliers: s['_id'] = str(s['_id'])

    return render_template('products.html', title="Product Management", active='products', suppliers=suppliers) 

@product_bp.route('/api/products', methods=['GET'])
def api_get_all_products():
    """
    Fungsi Api untuk mendapatkan dan menampilkan semua data produk.
    akses : admin
    requests:
    - search (str, optional): query pencarian untuk nama_produk, kode_produk, atau kategori
    returns:
    401 jika akses ditolak
    """
    if 'user_id' not in session: return jsonify({"error": "Akses ditolak"}), 401

    supplier_result = mongo.find(MONGO_COLLECTION_SUPPLIER, {}, multi=True)
    supplier_data = supplier_result.get('data') or []
    supplier_map = {s.get('kode_supplier'): s.get('nama_supplier') for s in supplier_data}

    query = {}
    search_query = request.args.get('search')
    if search_query:
        query['$or'] = [
            {'nama_produk': {'$regex': search_query, '$options': 'i'}},
            {'kode_produk': {'$regex': search_query, '$options': 'i'}},
            {'kategori': {'$regex': search_query, '$options': 'i'}}
        ]

    result = mongo.find(MONGO_COLLECTION_PRODUCT, query, multi=True)
    products = result.get('data') or []

    for product in products:
        product['_id'] = str(product['_id'])
        if product.get('created_at'): product['created_at'] = product['created_at'].isoformat()

        supplier_code = product.get('supplier_code') 
        product['supplier_name'] = supplier_map.get(supplier_code, 'N/A') if supplier_code else 'N/A'
    
    return jsonify(products)

@product_bp.route('/api/products/<string:kode_produk>', methods=['GET'])
def api_get_one_product(kode_produk):
    """
    Fungsi Api untuk mendapatkan dan menampilkan satu data produk berdasarkan kode_produk.
    akses : admin
    requests:
    - kode_produk (str): kode produk yang akan diambil datanya
    returns:
    401 jika akses ditolak
    404 jika produk tidak ditemukan
    400 jika ada kesalahan
    200 jika berhasil
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin': 
        return jsonify({"error": "Akses ditolak"}), 401
    
    try:
        result = mongo.find(MONGO_COLLECTION_PRODUCT, {'kode_produk': kode_produk})
        product = result.get('data')
        
        if product:
            product['_id'] = str(product['_id'])
            if product.get('created_at'): product['created_at'] = product['created_at'].isoformat()
            return jsonify(product)
        else:
            return jsonify({"error": "Produk tidak ditemukan"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@product_bp.route('/api/products', methods=['POST'])
def api_create_product():
    """
    Fungsi API untuk menambahkan produk baru.
    akses : admin
    requests:
    - kode_produk (str): kode produk
    - nama_produk (str): nama produk
    - kategori (str): kategori produk
    - unit (str): satuan produk
    - harga_jual (float): harga jual produk
    - supplier_code (str, optional): kode supplier produk
    - warning_stock (int): batas stok peringatan
    - current_stock (int): stok saat ini
    - created_at (datetime): tanggal pembuatan
    returns:
    401 jika akses ditolak
    400 jika data tidak valid atau produk sudah ada
    200 jika berhasil

    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Hanya admin yang bisa menambah produk"}), 403
        
    try:
        raw_data = request.json
        data = validate_input(raw_data, strict_fields=['kode_produk', 'unit', 'harga_jual', 'supplier_code'])
        
        try:
            harga_jual = float(data['harga_jual'])
            warning_stock = int(data['warning_stock'])
        except ValueError:
            return jsonify({"error": "Harga jual dan warning stock harus berupa angka"}), 400

        check_existing = mongo.find(MONGO_COLLECTION_PRODUCT, {'nama_produk': data['nama_produk']})
        if check_existing.get('data'):
            return jsonify({"error": f"Nama produk '{data['nama_produk']}' sudah ada."}), 400
        
        new_product = {
            'kode_produk': generate_id(),
            'nama_produk': data['nama_produk'],
            'kategori': data['kategori'],
            'unit': data['unit'],
            'harga_jual': harga_jual,
            'supplier_code': data.get('supplier_code'),
            'current_stock': 0, 
            'warning_stock': warning_stock,
            'created_at': datetime.datetime.now()
        }
        
        mongo.insert(MONGO_COLLECTION_PRODUCT, new_product)
        return jsonify({"message": "Produk berhasil ditambahkan"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@product_bp.route('/api/products/<string:kode_produk>', methods=['PUT'])
def api_update_product(kode_produk): 
    """
    Fungsi API untuk mengupdate data produk.
    akses : admin
    requests:
    - kode_produk (str): kode produk
    - nama_produk (str): nama produk
    - kategori (str): kategori produk
    - unit (str): satuan produk
    - harga_jual (float): harga jual produk
    - supplier_code (str, optional): kode supplier produk
    - warning_stock (int): batas stok peringatan
    returns:
    401 jika akses ditolak
    400 jika data tidak valid atau produk sudah ada
    200 jika berhasil
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Akses Ditolak"}), 403
    try:
        raw_data = request.json
        data = validate_input(raw_data, strict_fields=['kode_produk', 'unit', 'harga_jual', 'supplier_code'])
        
        try:
            harga_jual = float(data['harga_jual'])
            warning_stock = int(data['warning_stock'])
        except ValueError:
            return jsonify({"error": "Harga jual dan warning stock harus berupa angka"}), 400

        query = {'kode_produk': kode_produk} 

        check_existing = mongo.find(MONGO_COLLECTION_PRODUCT, {'nama_produk': data['nama_produk']})
        if check_existing.get('data'):
            return jsonify({"error": f"Nama produk '{data['nama_produk']}' sudah ada."}), 400
        
        update_fields = {
            'nama_produk': data['nama_produk'],
            'kategori': data['kategori'],
            'unit': data['unit'],
            'harga_jual': harga_jual,
            'supplier_code': data.get('supplier_code'),
            'warning_stock': warning_stock
        }
        mongo.update(MONGO_COLLECTION_PRODUCT, query, {'$set': update_fields})
        return jsonify({"message": "Produk berhasil di-update"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@product_bp.route('/api/products/<string:kode_produk>', methods=['DELETE'])
def api_delete_product(kode_produk):
    """
    Fungsi API untuk menghapus produk.
    akses : admin
    requests:
    - kode_produk (str): kode produk yang akan dihapus
    returns:
    401 jika akses ditolak
    200 jika berhasil
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Tidak Punya Akses"}), 403
    try:
        mongo.delete(MONGO_COLLECTION_PRODUCT, {'kode_produk': kode_produk})
        return jsonify({"message": "Produk berhasil dihapus"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400