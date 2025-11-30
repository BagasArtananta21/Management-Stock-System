import bleach
import re

def sanitize_strict(text):
    """
    Digunakan untuk ID, Username, Kode.
    HANYA mengizinkan: Huruf (a-z, A-Z), Angka (0-9), Underscore (_), dan Strip (-).
    """
    if not isinstance(text, str):
        return str(text)

    safe_text = re.sub(r'[^a-zA-Z0-9_-]', '', text)
    return safe_text

def sanitize_text(text):
    """
    Digunakan untuk Nama Lengkap, Alamat, Deskripsi.
    1. Menghapus tag HTML (Anti-XSS).
    2. Menghapus SEMUA karakter $ dan . di awal string (Anti-NoSQL).
    3. Menghapus karakter $ di mana saja (karena jarang ada nama orang pakai $).
    """
    if not isinstance(text, str):
        return str(text)

    clean_text = bleach.clean(text, tags=[], strip=True)
    clean_text = clean_text.replace('$', '')
    clean_text = clean_text.lstrip('.')
        
    return clean_text.strip()

def validate_input(data, strict_fields=[]):
    """
    Membersihkan seluruh dictionary.
    strict_fields: list nama field yang harus dibersihkan secara KETAT (sanitize_strict).
    """
    cleaned_data = {}
    for key, value in data.items():
        if not isinstance(value, str):
            cleaned_data[key] = value
            continue

        if key in strict_fields:
            cleaned_data[key] = sanitize_strict(value)
        else:
            cleaned_data[key] = sanitize_text(value)
            
    return cleaned_data