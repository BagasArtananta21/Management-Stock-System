from pymongo import MongoClient

class MongoConnection:
    def __init__ (self, connection_string, db_name):
        self.connection_string = connection_string
        self.db_name = db_name
        self.client = None
        self.db = None
        self.__getconnection__()

    def __getconnection__(self):
        try:
            self.client = MongoClient(self.connection_string)
            self.db = self.client[self.db_name]
            self.client.admin.command("ping")
            print("Berhasil connect ke mongoDB")
        except Exception as e:
            print(f"Gagal connect ke mongoDB : {e}")
    
    def find(self, collection, query, project={}, limit=0, sort={}, multi=False):
        result = {'status': False, 'data' : None, 'message': "Terjadi gagal mengambil data"}
        try:
            if multi == True:
                resultFind = self.db[collection].find(query, projection=project, limit=limit, sort=sort)
                resultFind = list(resultFind)
            else:
                resultFind = self.db[collection].find_one(query, projection=project)
            
            if resultFind:
                result['status'] = True
                result['data'] = resultFind
                result['message'] = "Berhasil mengambil data"

        except Exception as e:
            print(f"error find: {e}")
        
        return result

    def insert(self, collection, data):
        result = {'status': False, 'data' : None, 'message': "Terjadi gagal menambahkan data"}
        try:
            insert = self.db[collection].insert_one(data)
            if insert.inserted_id:
                result['status'] = True
                result['data'] = str(insert.inserted_id)
                result['message'] = "Berhasil menambahkan data"
        except Exception as e:
                print(f"error insert: {e}")
        
        return result 
    
    def update(self, collection, query, data, multi=False):
        result = {'status': False, 'message': 'Terjadi kesalahan saat memperbarui data'}
        try:
            update_result = self.db[collection].update_one(query, data) if not multi else self.db[collection].update_many(query, data)
            if update_result.modified_count > 0 or update_result.matched_count > 0:
                result['status'] = True
                result['message'] = f'Berhasil memperbarui {update_result.modified_count} data.'
        except Exception as e:
            print(f"Error update data: {e}")
        return result

    def delete(self, collection, query):
        result = {'status': False, 'message': 'Gagal menghapus data atau data tidak ditemukan.'}
        try:
            delete_result = self.db[collection].delete_one(query)
            if delete_result.deleted_count > 0:
                result['status'] = True
                result['message'] = 'Berhasil menghapus data.'
        except Exception as e:
            print(f"Error delete data: {e}")
        return result
          
if __name__ == "__main__":
    MONGODB_CONNECTION_STRING = "mongodb+srv://672023163:bagas@kapita-selekta.fco6lhl.mongodb.net/?retryWrites=true&w=majority&appName=Kapita-Selekta"
    MONGODB_DATABASE_NAME = "Kapita"
    MONGODB_COLLECTION_PRODUCT = "Product"
    MONGODB_COLLECTION_USER = "Users"
    mongo = MongoConnection(MONGODB_CONNECTION_STRING, MONGODB_DATABASE_NAME)
    print(mongo.find(MONGODB_COLLECTION_PRODUCT, {}))