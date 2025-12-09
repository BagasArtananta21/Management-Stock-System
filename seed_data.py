from common.mongo_connection import MongoConnection
from config import MONGO_CONNECTION_STRING, MONGO_DATABASE_NAME, MONGO_COLLECTION_PRODUCT, MONGO_COLLECTION_SUPPLIER
import datetime
import random
import string

# Inisialisasi Koneksi
mongo = MongoConnection(MONGO_CONNECTION_STRING, MONGO_DATABASE_NAME)

def generate_code(prefix, length=5):
    chars = string.ascii_uppercase + string.digits
    code = ''.join(random.choices(chars, k=length))
    return f"{prefix}-{code}"

def seed_database():
    print("Mulai mengisi data dummy...")

    # --- 1. Buat Data Supplier ---
    print("Membuat Supplier...")
    
    # Hapus data lama (Opsional, aktifkan jika ingin reset total)
    # mongo.db[MONGO_COLLECTION_SUPPLIER].delete_many({})
    # mongo.db[MONGO_COLLECTION_PRODUCT].delete_many({})

    suppliers_data = [
        {
            "nama_supplier": "PT Indofood Sukses Makmur Tbk",
            "contact_person": "Budi Santoso",
            "phone": "021-57958822",
            "alamat": "Sudirman Plaza, Indofood Tower, Jakarta Selatan"
        },
        {
            "nama_supplier": "PT Sinar Sosro",
            "contact_person": "Siti Aminah",
            "phone": "021-8840855",
            "alamat": "Jl. Raya Sultan Agung KM 28, Bekasi"
        },
        {
            "nama_supplier": "PT Mayora Indah Tbk",
            "contact_person": "Hendro Yap",
            "phone": "021-5655320",
            "alamat": "Gedung Mayora, Jl. Tomang Raya 21, Jakarta Barat"
        },
        {
            "nama_supplier": "PT Unilever Indonesia Tbk",
            "contact_person": "Dewi Sartika",
            "phone": "021-80827000",
            "alamat": "Grha Unilever, BSD City, Tangerang"
        },
        {
            "nama_supplier": "PT Ultrajaya Milk Industry",
            "contact_person": "Ahmad Dani",
            "phone": "022-86700700",
            "alamat": "Jl. Raya Cimareme 131, Bandung Barat"
        }
    ]

    # Dictionary untuk memetakan Nama Supplier -> Kode Supplier
    # Contoh: { "PT Indofood...": "SP-A1B2C" }
    supplier_map = {} 
    
    for s in suppliers_data:
        # Generate kode supplier di sini
        kode = generate_code("SP")
        s['kode_supplier'] = kode
        s['created_at'] = datetime.datetime.now()
        
        mongo.insert(MONGO_COLLECTION_SUPPLIER, s)
        
        # Simpan kode ke map agar bisa dipakai di Produk
        supplier_map[s['nama_supplier']] = kode
        print(f"✅ Supplier Created: {s['nama_supplier']} -> {kode}")

    # --- 2. Buat Data Produk ---
    print("\nMembuat Produk...")
    
    # Format: (Nama Produk, Kategori, Unit, Harga, Warning Stock, Nama Supplier Pemilik)
    products_raw = [
        # Indofood
        ("Indomie Goreng Spesial", "Makanan Instan", "pcs", 3500, 50, "PT Indofood Sukses Makmur Tbk"),
        ("Indomie Kuah Ayam Bawang", "Makanan Instan", "pcs", 3500, 50, "PT Indofood Sukses Makmur Tbk"),
        ("Pop Mie Ayam", "Makanan Instan", "cup", 6000, 30, "PT Indofood Sukses Makmur Tbk"),
        ("Chitato Sapi Panggang 68g", "Snack", "pcs", 12000, 20, "PT Indofood Sukses Makmur Tbk"),
        ("Tepung Segitiga Biru 1kg", "Bahan Kue", "pack", 14000, 10, "PT Indofood Sukses Makmur Tbk"),

        # Sosro
        ("Teh Botol Sosro Kotak 250ml", "Minuman", "pcs", 4500, 40, "PT Sinar Sosro"),
        ("Teh Botol Sosro Botol Beling", "Minuman", "crate", 60000, 5, "PT Sinar Sosro"),
        ("Fruit Tea Apel 500ml", "Minuman", "botol", 7000, 25, "PT Sinar Sosro"),
        ("Country Choice Orange", "Minuman", "kotak", 8000, 15, "PT Sinar Sosro"),

        # Mayora
        ("Kopiko 78c Coffee Latte", "Minuman", "botol", 8500, 30, "PT Mayora Indah Tbk"),
        ("Beng Beng Wafer Chocolate", "Snack", "box", 25000, 10, "PT Mayora Indah Tbk"),
        ("Roma Kelapa Biskuit", "Snack", "pack", 9500, 20, "PT Mayora Indah Tbk"),
        ("Torabika Cappuccino", "Minuman Serbuk", "renceng", 18000, 15, "PT Mayora Indah Tbk"),

        # Unilever
        ("Pepsodent Pencegah Gigi Berlubang 190g", "Kesehatan", "tube", 18500, 20, "PT Unilever Indonesia Tbk"),
        ("Lifebuoy Sabun Cair Merah 450ml", "Kesehatan", "pouch", 23000, 15, "PT Unilever Indonesia Tbk"),
        ("Rinso Molto Deterjen Cair 750ml", "Rumah Tangga", "pouch", 25000, 15, "PT Unilever Indonesia Tbk"),
        ("Sunlight Jeruk Nipis 755ml", "Rumah Tangga", "pouch", 19000, 20, "PT Unilever Indonesia Tbk"),

        # Ultrajaya
        ("Ultra Milk Full Cream 1L", "Susu", "kotak", 21000, 12, "PT Ultrajaya Milk Industry"),
        ("Ultra Milk Coklat 250ml", "Susu", "kotak", 6500, 48, "PT Ultrajaya Milk Industry"),
        ("Teh Kotak Jasmine 300ml", "Minuman", "kotak", 4500, 40, "PT Ultrajaya Milk Industry")
    ]

    for p in products_raw:
        nama, kategori, unit, harga, warning, supplier_name = p
        
        # Ambil KODE supplier dari map yang kita buat di langkah 1
        code_supp = supplier_map.get(supplier_name, None)
        
        product_data = {
            "kode_produk": generate_code("PRD"),
            "nama_produk": nama,
            "kategori": kategori,
            "unit": unit,
            "harga_jual": float(harga),
            "supplier_code": code_supp, # Menggunakan kode string, bukan ObjectId
            "current_stock": 0, 
            "warning_stock": warning,
            "created_at": datetime.datetime.now()
        }
        
        mongo.insert(MONGO_COLLECTION_PRODUCT, product_data)
        print(f"   -> Produk Created: {nama} (Supplier Code: {code_supp})")

    print("\n✅ Selesai! 5 Supplier dan 20 Produk berhasil ditambahkan.")

if __name__ == "__main__":
    seed_database()