"""
Generate mock medical professionals with geolocation and realistic fields.
"""
import random
from faker import Faker
from typing import List, Dict, Any
import uuid

fake = Faker()

SPECIALTIES = [
    'General Practitioner', 'Pediatrician', 'Cardiologist', 'Dermatologist', 'Neurologist',
    'Psychiatrist', 'Orthopedist', 'Oncologist', 'Radiologist', 'Endocrinologist',
    'Gynecologist', 'Ophthalmologist', 'ENT', 'Pathologist', 'Urologist'
]

def random_point_within_bbox(bbox):
    """bbox = (min_lon, min_lat, max_lon, max_lat)"""
    min_lon, min_lat, max_lon, max_lat = bbox
    lon = random.uniform(min_lon, max_lon)
    lat = random.uniform(min_lat, max_lat)
    return lon, lat


def generate_professional(professional_id: int, bbox=None) -> Dict[str, Any]:
    lon, lat = random_point_within_bbox(bbox or (-74.25909, 40.477399, -73.700181, 40.917577))
    name = fake.name()
    specialty = random.choice(SPECIALTIES)
    experience = random.randint(1, 40)
    rating = round(random.uniform(2.5, 5.0), 2)
    consultations = random.randint(10, 5000)
    phone = fake.phone_number()
    address = fake.address().replace('\n', ', ')
    doc = {
        'professional_id': f'P{professional_id:06d}',
        'name': name,
        'specialty': specialty,
        'experience_years': experience,
        'rating': rating,
        'consultations': consultations,
        'phone': phone,
        'address': address,
        'location': {
            'type': 'Point',
            'coordinates': [lon, lat]
        }
    }
    return doc


def generate_bulk(n: int = 1000, bbox=None) -> List[Dict[str, Any]]:
    return [generate_professional(i + 1, bbox=bbox) for i in range(n)]
