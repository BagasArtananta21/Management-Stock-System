"""
Module untuk sanitasi input pengguna.
fungsi:
-sanitize_strict
-sanitize_text
-validate_input
"""

import bleach
import re

def sanitize_strict(text):
    """
    Digunakan untuk sanitasi input Kode, Username, No Telepon, etc.
    HANYA mengizinkan: Huruf (a-z, A-Z), Angka (0-9), Underscore (_), dan Strip (-).
    args: text (str): teks yang akan disanitasi
    returns: safe_text (str): teks yang sudah disanitasi
    """
    if not isinstance(text, str):
        return str(text)

    safe_text = re.sub(r'[^a-zA-Z0-9_-]', '', text)
    return safe_text

def sanitize_text(text):
    """
    Digunakan untuk sanitasi input Nama Lengkap, Alamat, Deskripsi, etc.
    1. Menghapus tag HTML (Anti-XSS).
    2. Menghapus SEMUA karakter $ dan . di awal string (Anti-NoSQL).
    3. Menghapus karakter $ di mana saja (karena jarang ada nama orang pakai $).
    args: text (str): teks yang akan disanitasi
    returns: clean_text (str): teks yang sudah disanitasi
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
    args:
    - data (dict): dictionary yang akan dibersihkan
    - strict_fields (list, optional): list nama field yang harus dibersihkan secara KETAT (sanitize_strict).
    returns:
    - cleaned_data (dict): dictionary yang sudah dibersihkan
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