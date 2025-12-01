"""
Modul blueprint Flask untuk mengelola penambahan stok produk (Stock In).
fungsi:
-add_stock
-api_add_stock
-api_get_add_stock_log
-api_update_add_stock
"""

from flask import Blueprint, render_template, jsonify, request, redirect, url_for, flash, session
from common.mongo_connection import MongoConnection
from config import MONGO_CONNECTION_STRING, MONGO_DATABASE_NAME, MONGO_COLLECTION_PRODUCT, MONGO_COLLECTION_ADDSTOCKLOG
import datetime
from bson.objectid import ObjectId
from common.sanitize import sanitize_strict

addstock_bp = Blueprint('addstock_bp', __name__)

mongo = MongoConnection(
    connection_string=MONGO_CONNECTION_STRING,
    db_name=MONGO_DATABASE_NAME
)

@addstock_bp.route('/', methods=['GET'])
def add_stock():
    """
    Fungsi untuk menampilkan Halaman untuk menambah stok produk (Stock In).\
    akses : operator
    returns: render_template ('addstock.html')
    """
    if 'user_id' not in session or session.get('role').lower() != 'operator':
        flash('Akses ditolak. Silakan login.', 'error')
        return redirect(url_for('login'))
    
    product_result = mongo.find(MONGO_COLLECTION_PRODUCT, {}, multi=True)
    products = product_result.get('data')
    if products is None: products = []
    
    for p in products: 
        p['_id'] = str(p['_id'])

    return render_template('addstock.html', title="Tambah Stok (Stock In)", active='add_stock', products=products)

@addstock_bp.route('/api/add-stock', methods=['POST'])
def api_add_stock():
    """
    Fungsi API untuk menambah stok untuk produk.
    akses : operator
    requests:
    - kode_produk (str): kode produk yang akan ditambah stoknya
    - stock_masuk (int): jumlah stok yang akan ditambahkan
    returns:
    401 jika akses ditolak
    400 jika stok tidak mencukupi atau data tidak valid
    404 jika produk tidak ditemukan
    200 jika stok berhasil ditambahkan
    """
    if 'user_id' not in session or session.get('role').lower() != 'operator':
        return jsonify({"error": "Akses ditolak"}), 401
    
    try:
        raw_data = request.json
        product_code = sanitize_strict(raw_data['kode_produk'])
        quantity_in = int(raw_data['stock_masuk']) 

        if quantity_in <= 0:
            return jsonify({"error": "Jumlah harus lebih dari 0"}), 400

        product_result = mongo.find(MONGO_COLLECTION_PRODUCT, {'kode_produk': product_code})
        if not product_result.get('data'):
            return jsonify({"error": "Produk tidak ditemukan"}), 404
        
        product = product_result.get('data')
        
        new_stock_entry = {
            'kode_produk': product_code,
            'nama_produk': product.get('nama_produk', 'N/A'),
            'jumlah_masuk': quantity_in,
            'operator_id': session.get('user_id'),
            'created_at': datetime.datetime.now()
        }
        mongo.insert(MONGO_COLLECTION_ADDSTOCKLOG, new_stock_entry)

        query = {'kode_produk': product_code}
        update = {'$inc': {'current_stock': quantity_in}}
        mongo.update(MONGO_COLLECTION_PRODUCT, query, update)

        return jsonify({"message": "Stok berhasil ditambahkan"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@addstock_bp.route('/api/add-stock-log', methods=['GET'])
def api_get_add_stock_log():
    """
    Fungsi API untuk menampilkan log penambahan stok.
    akses : operator
    returns:
    401 jika akses ditolak
    """
    if 'user_id' not in session or session.get('role').lower() != 'operator':
        return jsonify({"error": "Akses ditolak"}), 401

    result = mongo.find(MONGO_COLLECTION_ADDSTOCKLOG, {}, multi=True, limit=50, sort=[('created_at', -1)])
    stock_logs = result.get('data')
    if stock_logs is None:
        stock_logs = []

    for log in stock_logs:
        log['_id'] = str(log['_id'])
        if log.get('created_at'):
            log['created_at'] = log['created_at'].isoformat()

    return jsonify(stock_logs)

@addstock_bp.route('/api/add-stock/<string:log_id>', methods=['PUT'])
def api_update_add_stock(log_id):
    """
    Fungsi API untuk memperbarui data log penambahan stok.
    akses : operator
    requests: jumlah_masuk (int): jumlah stok yang akan diperbarui
    returns:
    401 jika akses ditolak
    400 jika stok 0 atau data tidak valid
    404 jika log tidak ditemukan
    200 jika data berhasil diperbarui
    """
    if 'user_id' not in session or session.get('role').lower() != 'operator':
        return jsonify({"error": "Akses ditolak"}), 401

    try:
        data = request.json
        new_quantity = int(data['jumlah_masuk'])

        if new_quantity <= 0:
            return jsonify({"error": "Jumlah harus lebih dari 0"}), 400

        log_result = mongo.find(MONGO_COLLECTION_ADDSTOCKLOG, {'_id': ObjectId(log_id)})
        if not log_result.get('data'):
            return jsonify({"error": "Log tidak ditemukan"}), 404
        
        old_log = log_result.get('data')
        old_quantity = int(old_log['jumlah_masuk'])
        product_code = old_log['kode_produk']

        diff = new_quantity - old_quantity

        if diff == 0:
             return jsonify({"message": "Tidak ada perubahan jumlah"}), 200

        query = {'_id': ObjectId(log_id)}
        update = {'$set': {'jumlah_masuk': new_quantity}}
        mongo.update(MONGO_COLLECTION_ADDSTOCKLOG, query, update)

        query = {'kode_produk': product_code}
        update = {'$inc': {'current_stock': diff}}
        mongo.update(MONGO_COLLECTION_PRODUCT, query, update)

        return jsonify({"message": "Data stok masuk berhasil diperbarui"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400