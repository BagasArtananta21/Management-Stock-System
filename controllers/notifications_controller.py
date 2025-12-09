from flask import Blueprint, request, jsonify, session, redirect, url_for, flash, render_template
from config import MONGO_CONNECTION_STRING, MONGO_DATABASE_NAME, MONGO_COLLECTION_NOTIFICATIONS
from common.mongo_connection import MongoConnection

notifications_bp = Blueprint('notifications_bp', __name__)

mongo = MongoConnection(
    connection_string=MONGO_CONNECTION_STRING,
    db_name=MONGO_DATABASE_NAME
)

@notifications_bp.route('/', methods=['GET'])
def notifications_page():
    """
    Fungsi untuk menampilkan halaman notifikasi.
    akses : admin
    returns: render_template('notifications.html')
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        flash('Akses ditolak: hanya admin.', 'error'), 401
        return redirect(url_for('index'))
    
    return render_template('notifications.html', title="Notifications", active='notifications')

@notifications_bp.route('/api/notifications', methods=['GET'])
def api_get_notifications():
    """
    Fungsi API untuk mendapatkan semua notifikasi.
    akses : admin
    returns:
    401 jika akses ditolak
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Akses ditolak: hanya admin"}), 401
    
    result = mongo.find(MONGO_COLLECTION_NOTIFICATIONS, {}, multi=True, sort=[('created_at', -1)])
    
    notifications = result.get('data')
    if notifications is None:
        notifications = []

    for n in notifications:
        n['_id'] = str(n['_id'])
        if n.get('created_at'):
            n['created_at'] = n['created_at'].isoformat()
        if n.get('product_id'):
            n['product_id'] = str(n['product_id'])
    
    return jsonify(notifications) 

@notifications_bp.route('/api/notifications/mark-read', methods=['POST'])
def api_mark_all_as_read():
    """
    Fungsi API untuk menandai semua notifikasi sebagai sudah dibaca.
    akses : admin
    returns:
    401 jika akses ditolak
    200 jika berhasil
    400 jika ada kesalahan    
    """
    if 'user_id' not in session or session.get('role').lower() != 'admin':
        return jsonify({"error": "Akses ditolak: hanya admin"}), 401

    try:
        query = {'is_read': False}
        update = {'$set': {'is_read': True}}
        mongo.update(MONGO_COLLECTION_NOTIFICATIONS, query, update, multi=True)
        return jsonify({"message": "Semua notifikasi ditandai dibaca"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400