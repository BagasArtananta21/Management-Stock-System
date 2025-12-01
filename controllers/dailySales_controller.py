"""
Module blueprint Flask untuk mengelola Daily Sales (Stock Out).
fungsi:
-daily_sales
-api_record_sale
-api_get_sales_history
-api_update_sale
"""

from flask import Blueprint, render_template, jsonify, request, redirect, url_for, flash, session
from common.mongo_connection import MongoConnection
from config import MONGO_CONNECTION_STRING, MONGO_DATABASE_NAME, MONGO_COLLECTION_PRODUCT, MONGO_COLLECTION_SALES, MONGO_COLLECTION_NOTIFICATIONS
import datetime
from common.sanitize import sanitize_strict

sales_bp = Blueprint('sales_bp', __name__)

mongo = MongoConnection(
    connection_string=MONGO_CONNECTION_STRING,
    db_name=MONGO_DATABASE_NAME
)

@sales_bp.route('/', methods=['GET'])
def daily_sales():
    """
    Halaman untuk mencatat Daily Sales (Stock Out).
    akses : operator
    returns: render_template ('daily_sales.html')
    """
    if 'user_id' not in session or session.get('role').lower() != 'operator':
        flash('Akses ditolak. Silakan login.', 'error')
        return redirect(url_for('login'))
    
    product_result = mongo.find(MONGO_COLLECTION_PRODUCT, {}, multi=True)
    products = product_result.get('data')
    if products is None: products = []
    
    for p in products: 
        p['_id'] = str(p['_id'])

    return render_template('daily_sales.html', title="Daily Sales", active='daily_sales', products=products)

@sales_bp.route('/api/record-sale', methods=['POST'])
def api_record_sale():
    """
    Fungsi API untuk mencatat penjualan produk.
    akses : hanya operator yang bisa mengakses.
    requests:
    - product_code (str): kode produk yang dijual
    - stock_keluar (int): jumlah produk yang dijual
    returns:
    401 jika akses ditolak
    400 jika stok tidak mencukupi atau data tidak valid
    404 jika produk tidak ditemukan
    201 jika penjualan berhasil dicatat
    """
    if 'user_id' not in session or session.get('role').lower() != 'operator':
        return jsonify({"error": "Akses ditolak"}), 401
    
    try:
        raw_data = request.json
        product_code = sanitize_strict(raw_data['product_code'])
        quantity_out = int(raw_data['stock_keluar']) 

        if quantity_out <= 0:
            return jsonify({"error": "Jumlah harus lebih dari 0"}), 400

        product_result = mongo.find(MONGO_COLLECTION_PRODUCT, {'kode_produk': product_code})
        if not product_result.get('data'):
            return jsonify({"error": "Produk tidak ditemukan"}), 404
        
        product = product_result.get('data')
        
        if product['current_stock'] < quantity_out:
            return jsonify({"error": f"Stok tidak mencukupi. Sisa stok: {product['current_stock']}"}), 400

        new_sale = {
            'kode_produk': product_code,  
            'nama_produk': product.get('nama_produk', 'N/A'),
            'jumlah_keluar': quantity_out,
            'operator_id': session.get('user_id'),
            'created_at': datetime.datetime.now()
        }
        mongo.insert(MONGO_COLLECTION_SALES, new_sale)

        query = {'kode_produk': product_code}
        update = {'$inc': {'current_stock': -quantity_out}} 
        mongo.update(MONGO_COLLECTION_PRODUCT, query, update)

        new_stock = product['current_stock'] - quantity_out
        if new_stock <= product.get('warning_stock', 0):
            notif_message = f"Stok {product.get('nama_produk')} menipis! Sisa {new_stock}."
            notif = {
                'kode_produk': product_code,
                'message': notif_message,
                'is_read': False,
                'created_at': datetime.datetime.now()
            }
            mongo.insert(MONGO_COLLECTION_NOTIFICATIONS, notif)

        return jsonify({"message": f"Penjualan {quantity_out} pcs berhasil dicatat"}), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 400

@sales_bp.route('/api/sales-history', methods=['GET'])
def api_get_sales_history():
    """
    Fungsi API untuk menampilkan log penjualan.
    akses : operator
    returns:
    401 jika akses ditolak
    """
    if 'user_id' not in session or session.get('role').lower() != 'operator':
        return jsonify({"error": "Akses ditolak"}), 401
    
    result = mongo.find(MONGO_COLLECTION_SALES, {}, multi=True, limit=50, sort=[('created_at', -1)])
    sales = result.get('data')
    
    if sales is None: sales = []
        
    for sale in sales:
        sale['_id'] = str(sale['_id'])
        sale['kode_produk'] = str(sale['kode_produk'])
        if sale.get('created_at'):
            sale['created_at'] = sale['created_at'].isoformat()
            
    return jsonify(sales)

@sales_bp.route('/api/sales-history/<string:sale_id>', methods=['PUT'])
def api_update_sale(sale_id):
    """
    Fungsi API untuk memperbarui data penjualan.
    akses : operator
    requests: jumlah_keluar (int): jumlah produk yang dijual
    returns:
    401 jika akses ditolak
    400 jika stok 0 atau data tidak valid
    404 jika data penjualan tidak ditemukan
    200 jika data berhasil diperbarui
    """
    if 'user_id' not in session or session.get('role').lower() != 'operator':
        return jsonify({"error": "Akses ditolak"}), 401
    
    try:
        data = request.json
        new_quantity_out = int(data['jumlah_keluar'])

        if new_quantity_out <= 0:
            return jsonify({"error": "Jumlah baru harus lebih dari 0"}), 400

        sale_result = mongo.find(MONGO_COLLECTION_SALES, {'kode_produk': sale_id})
        if not sale_result.get('data'):
            return jsonify({"error": "Data penjualan tidak ditemukan"}), 404
        
        sale = sale_result.get('data')
        old_quantity_out = sale['jumlah_keluar']

        product_result = mongo.find(MONGO_COLLECTION_PRODUCT, {'kode_produk': sale['product_id']})
        product = product_result.get('data')
        
        if not product:
            return jsonify({"error": "Produk terkait tidak ditemukan"}), 404

        quantity_diff = new_quantity_out - old_quantity_out

        if quantity_diff > 0 and product['current_stock'] < quantity_diff:
            return jsonify({"error": f"Stok tidak mencukupi untuk menambah. Sisa stok: {product['current_stock']}"}), 400

        query = {'kode_produk': sale_id}
        update = {'$set': {'jumlah_keluar': new_quantity_out}}
        mongo.update(MONGO_COLLECTION_SALES, query, update)

        stock_update = {'$inc': {'current_stock': -quantity_diff}}
        mongo.update(MONGO_COLLECTION_PRODUCT, {'_id': product['_id']}, stock_update)

        new_stock = product['current_stock'] - quantity_diff
        if new_stock <= product.get('warning_stock', 0):
            notif_message = f"Stok {product.get('nama_produk')} menipis! Sisa {new_stock}."
            notif = {
                'product_id': product['_id'],
                'message': notif_message,
                'is_read': False,
                'created_at': datetime.datetime.now() 
            }
            mongo.insert(MONGO_COLLECTION_NOTIFICATIONS, notif) 

        return jsonify({"message": "Data penjualan berhasil diperbarui"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 400