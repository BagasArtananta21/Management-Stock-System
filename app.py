from flask import Flask, render_template, request, jsonify, session, flash, redirect, url_for, make_response, g
from common.mongo_connection import MongoConnection
from common.session_manager import SessionManager
from common.loginmanager import authenticate_user
from config import MONGO_CONNECTION_STRING, MONGO_DATABASE_NAME, MONGO_AUTH_DATABASE, MONGO_COLLECTION_PRODUCT, MONGO_COLLECTION_USERS
from bson import ObjectId


app = Flask(__name__)
app.secret_key = 'demo_session_kapita'
mongo = MongoConnection(
    connection_string=MONGO_CONNECTION_STRING,
    db_name=MONGO_DATABASE_NAME
)

auth_mongo = MongoConnection(
    connection_string=MONGO_CONNECTION_STRING,
    db_name=MONGO_AUTH_DATABASE
)

session_manager = SessionManager()

def check_login():
    """
    Memeriksa apakah pengguna sudah login dengan memverifikasi token dari cookie.
    Jika token tidak ada atau tidak valid, pengguna akan diarahkan ke halaman login.
    Jika token valid, informasi pengguna disimpan di objek `g` untuk digunakan di route berikutnya.
    Returns:
    - None jika pengguna sudah login dan token valid
    """
    token = request.cookies.get('token')
    if not token:
        print("Tidak ada token")
        return redirect(url_for('login'))
    
    session_data = session_manager.verify_token(token)
    if not session_data:
        print("Token tidak valid")
        response = make_response(redirect(url_for('login')))
        response.set_cookie('token', '', expires=0)
        return response

    g.user = session_data    
    return None

def check_admin():
    """
    Memeriksa apakah pengguna yang sedang login memiliki peran 'admin'.
    Jika pengguna tidak memiliki peran 'admin', mengembalikan respons JSON dengan pesan kesalahan dan status 403 (Forbidden).
    Returns:
    - None jika pengguna memiliki peran 'admin'
    - Respons JSON dengan pesan kesalahan dan status 403 jika pengguna tidak memiliki peran 'admin'
    """
    login_check = check_login()
    if login_check:
        return login_check
    if g.user.get('role') != 'admin':
        return jsonify({'error': 'Butuh akses admin!'}), 403
    return None

@app.route('/')
def index():
    """
    Halaman utama aplikasi. Memeriksa apakah pengguna sudah login.
    Jika sudah login, menampilkan halaman utama dengan informasi pengguna.
    Jika belum login, mengarahkan pengguna ke halaman login.
    """
    auth_check = check_login()
    if auth_check:
        return auth_check
    return render_template('index.html', username=g.user['username'], role=g.user['role'])

@app.route("/login", methods=['GET', 'POST'])
def login():
    """
    Halaman login aplikasi. Menangani permintaan GET dan POST.
    - GET: Menampilkan halaman login.
    - POST: Memverifikasi kredensial pengguna. Jika valid, menghasilkan token dan menyimpannya di cookie, lalu mengarahkan ke halaman utama.
    Jika kredensial tidak valid, menampilkan pesan kesalahan.
    """
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = authenticate_user(username, password)
        print(user)

        if user:
            token = session_manager.generate_token(**user)
            response = make_response(redirect(url_for('index')))
            response.set_cookie('token', token)
            return response
        else:
            flash('Username atau password salah!', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    """
    Halaman logout aplikasi. Menghapus token dari cookie dan menghapus sesi dari database.
    Setelah logout, mengarahkan pengguna ke halaman login.
    """
    flash('Logout berhasil!', 'success')
    token = request.cookies.get('token')
    if token:
        session_manager.remove_token(token)
    resp = make_response(redirect(url_for('login')))
    resp.delete_cookie('token')
    return resp

@app.route('/api/products', methods=['GET'])
def get_products():
    """
    Mengambil daftar produk dari database. Memeriksa apakah pengguna sudah login.
    Jika sudah login, mengembalikan daftar produk dalam format JSON.
    Jika belum login, mengarahkan pengguna ke halaman login.
    """
    auth_check = check_login()
    if auth_check:
        return auth_check

    result = mongo.find(MONGO_COLLECTION_PRODUCT, {}, multi=True)
    print(result)

    for item in result['data']:
        item['_id'] = str(item['_id'])

    if result['status']:
        return jsonify(result['data'])
    else:
        return jsonify({"error": result['message']}), 500

@app.route('/api/products/<int:product_id>', methods=['GET'])
def get_product(product_id):
    """
    Mengambil detail produk berdasarkan ID dari database. Memeriksa apakah pengguna sudah login.
    """
    found_product = None
    for product in MONGO_COLLECTION_PRODUCT:
        if product['_id'] == product_id:
            found_product = product
            break
    
    if found_product:
        return jsonify(found_product)
    else:
        return jsonify({"error": "Product not found"}), 404

@app.route('/api/products', methods=['POST'])
def add_product():
    """
    Menambahkan produk baru ke database. Memeriksa apakah pengguna sudah login dan memiliki peran 'admin'.
    Jika pengguna tidak memiliki peran 'admin', mengembalikan respons JSON dengan pesan kesalahan dan status 403 (Forbidden).
    Jika pengguna memiliki peran 'admin', menambahkan produk baru ke database dan mengembalikan detail produk yang ditambahkan dalam format JSON.
    """
    admin_check = check_admin()
    if admin_check:
        return admin_check()
    data = request.get_json()

    result = mongo.find(MONGO_COLLECTION_PRODUCT, {}, multi=True)
    if not result['status']:
        return jsonify({"error": result['message']}), 500

    max_id = max([int(product['id'][3:]) for product in result['data'] if result['data']], default=0)
    new_id = f"PRD{max_id + 1:03d}"
    
    new_product = {
        "id": new_id,
        "name": data['name'],
        "category": data['category'],
        "stock": int(data['stock']),
        "price": int(data['price']),
        "location": data['location']
    }
    insert = mongo.insert(MONGO_COLLECTION_PRODUCT, new_product)

    if not insert['status']:
        return jsonify({"error": insert['message']}), 500
    new_product['_id'] = str(new_product['_id'])
    return jsonify(new_product), 201


@app.route('/api/products/<int:product_id>', methods=['PUT'])
def update_product(product_id):
    """
    Memperbarui detail produk berdasarkan ID di database. Memeriksa apakah pengguna sudah login dan memiliki peran 'admin'.
    Jika pengguna tidak memiliki peran 'admin', mengembalikan respons JSON dengan pesan kesalahan dan status 403 (Forbidden).
    Jika pengguna memiliki peran 'admin', memperbarui detail produk di database dan mengembalikan detail produk yang diperbarui dalam format JSON.
    """
    found_product = None
    for product in products:
        if product['id'] == product_id:
            found_product = product
            break
    
    if found_product is None:
        return jsonify({"error": "Product not found"}), 404
    
    data = request.get_json()
    found_product['name'] = data['name']
    found_product['category'] = data['category']
    found_product['stock'] = int(data['stock'])
    found_product['price'] = int(data['price'])
    found_product['location'] = data['location']
    return jsonify(found_product)

@app.route('/api/products/<int:product_id>', methods=['DELETE'])
def delete_product(product_id):
    """
    Menghapus produk berdasarkan ID dari database. Memeriksa apakah pengguna sudah login dan memiliki peran 'admin'.
    Jika pengguna tidak memiliki peran 'admin', mengembalikan respons JSON dengan pesan kesalahan dan status 403 (Forbidden).
    Jika pengguna memiliki peran 'admin', menghapus produk dari database dan mengembalikan pesan konfirmasi dalam format JSON.
    """
    
    global products
    
    new_products = []
    for product in products:
        if product['id'] != product_id:
            new_products.append(product)
    
    products = new_products
    return jsonify({"message": "Product deleted"})


@app.route('/api/products/<int:product_id>/stock', methods=['PATCH'])
def update_stock(product_id):
    """
    Memperbarui stok produk berdasarkan ID di database. Memeriksa apakah pengguna sudah login dan memiliki peran 'admin'.
    Jika pengguna tidak memiliki peran 'admin', mengembalikan respons JSON dengan pesan kesalahan dan status 403 (Forbidden).
    Jika pengguna memiliki peran 'admin', memperbarui stok produk di database dan mengembalikan detail produk yang diperbarui dalam format JSON.
    """
    data = request.get_json()
    action = data.get('action')
    quantity = int(data.get('quantity', 1))
    for product in products:
        if product['id'] == product_id:
            if action == 'add':
                product['stock'] += quantity
            elif action == 'subtract':
                product['stock'] = max(0, product['stock'] - quantity)
            return jsonify(product)
    return jsonify({"error": "Product not found"}), 404

if __name__ == '__main__':
    app.run(debug=True)