"""
MongoDB helper utilities: connection, index management, CRUD, and geospatial queries.
"""
from pymongo import MongoClient, GEOSPHERE
from pymongo.errors import DuplicateKeyError
from typing import List, Dict, Any, Optional
import os

MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('MONGO_DB', 'medical_gis')

_client: Optional[MongoClient] = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI)
    return _client


def get_db():
    return get_client()[DB_NAME]


def get_collection(name: str = 'professionals'):
    return get_db()[name]


def ensure_indexes(collection=None):
    coll = collection or get_collection()
    # Unique on professional id
    try:
        coll.create_index('professional_id', unique=True)
    except Exception:
        pass
    # Geospatial index on location
    try:
        coll.create_index([('location', GEOSPHERE)])
    except Exception:
        pass


def insert_many(docs: List[Dict[str, Any]], collection=None) -> int:
    coll = collection or get_collection()
    if not docs:
        return 0
    try:
        res = coll.insert_many(docs, ordered=False)
        return len(res.inserted_ids)
    except Exception as e:
        # fallback: try inserting one-by-one to skip duplicates
        count = 0
        for d in docs:
            try:
                coll.insert_one(d)
                count += 1
            except DuplicateKeyError:
                continue
        return count


def count_docs(collection=None) -> int:
    coll = collection or get_collection()
    return coll.count_documents({})


def find_nearby(lon: float, lat: float, max_distance_meters: int = 5000, limit: int = 100, collection=None):
    coll = collection or get_collection()
    # Mongo expects [lon, lat]
    query = {
        'location': {
            '$near': {
                '$geometry': {'type': 'Point', 'coordinates': [lon, lat]},
                '$maxDistance': max_distance_meters
            }
        }
    }
    return list(coll.find(query).limit(limit))


def aggregate_by_specialty(collection=None):
    coll = collection or get_collection()
    pipeline = [
        {'$group': {'_id': '$specialty', 'count': {'$sum': 1}}},
        {'$sort': {'count': -1}}
    ]
    return list(coll.aggregate(pipeline))


def cluster_by_grid(cell_size_km: float = 5.0, collection=None):
    """
    Simple grid-based clustering (aggregation) using $geoNear-like approach via $geoWithin with hex/grid is complex,
    so here we'll bucket by rounding coordinates to a grid cell.
    Returns aggregated counts per grid cell.
    """
    coll = collection or get_collection()
    # Use $project to compute cell keys by rounding lon/lat
    # convert km to degrees approx (very rough): 1 deg ~ 111 km
    deg = cell_size_km / 111.0
    pipeline = [
        {'$project': {
            'lon': {'$arrayElemAt': ['$location.coordinates', 0]},
            'lat': {'$arrayElemAt': ['$location.coordinates', 1]},
            'specialty': 1
        }},
        {'$project': {
            'cell_lon': {'$round': [{'$divide': ['$lon', deg]}, 0]},
            'cell_lat': {'$round': [{'$divide': ['$lat', deg]}, 0]},
            'specialty': 1
        }},
        {'$group': {
            '_id': {'cell_lon': '$cell_lon', 'cell_lat': '$cell_lat'},
            'count': {'$sum': 1},
            'specialties': {'$addToSet': '$specialty'}
        }},
        {'$limit': 1000}
    ]
    return list(coll.aggregate(pipeline))
*** End Patch