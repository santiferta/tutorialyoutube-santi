from pymongo import MongoClient, ASCENDING

MONGO_URI = 'mongodb://localhost:27017/'

def dbConnection():
    try:
        client = MongoClient(MONGO_URI)
        db = client["dbb_products_app"]

        # Índices NoSQL para optimizar búsquedas y garantizar unicidad
        db["carts"].create_index([("user_id", ASCENDING)], unique=True)
        db["products"].create_index([("category", ASCENDING), ("name", ASCENDING)])
        db["notifications"].create_index([("target_role", ASCENDING), ("read", ASCENDING)])
    except ConnectionError:
        print('Error de conexión con la bdd')
    return db