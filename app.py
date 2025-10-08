from flask import Flask, render_template, request, jsonify, session, flash, redirect, url_for
from common.mongo_connection import MongoConnection
from config import MONGO_CONNECTION_STRING, MONGO_DATABASE_NAME, MONGO_COLLECTION_PRODUCT, MONGO_COLLECTION_USERS  

app = Flask(__name__)
app.secret_key = 'demo_session_kapita'
mongo = MongoConnection(MONGO_CONNECTION_STRING, MONGO_DATABASE_NAME)

users = {
    "admin": {'password': 'admin123', 'role': 'admin'},
    "staff": {'password': 'staff123', 'role': 'staff'}
}

def check_login():
    if 'username' not in session:
        return redirect(url_for('login'))
    return None

def check_admin():
    login_check = check_login()
    if login_check:
        return login_check
    
    if session.get('role') != 'admin':
        return jsonify({'message': 'Admin access required.'}), 403
    return None

@app.route('/')
def index():
    auth_check = check_login()
    if auth_check:
        return auth_check
    return render_template('index.html', username=session['username'], role=session['role'])

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = users.get(username)
        if user and user['password'] == password:
            session['username'] = username
            session['role'] = user['role']
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logout successful!', 'success')
    return redirect(url_for('login'))

@app.route('/api/products', methods=['GET'])
def get_products():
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
    global products
    
    
    new_products = []
    for product in products:
        if product['id'] != product_id:
            new_products.append(product)
    
    products = new_products
    return jsonify({"message": "Product deleted"})


@app.route('/api/products/<int:product_id>/stock', methods=['PATCH'])
def update_stock(product_id):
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