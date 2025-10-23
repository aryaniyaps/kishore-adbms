"""
Analytics utilities: clustering, nearest neighbor aggregation, and helpers for dashboarding.
"""
from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.cluster import KMeans


def coords_from_docs(docs: List[Dict[str, Any]]):
    coords = []
    for d in docs:
        try:
            lon, lat = d['location']['coordinates']
            coords.append([lon, lat])
        except Exception:
            continue
    return np.array(coords)


def kmeans_clusters(docs: List[Dict[str, Any]], k: int = 8) -> Dict[str, Any]:
    coords = coords_from_docs(docs)
    if len(coords) == 0:
        return {'labels': [], 'centers': []}
    if len(coords) < k:
        k = max(1, len(coords) // 2)
    kmeans = KMeans(n_clusters=k, random_state=42)
    labels = kmeans.fit_predict(coords)
    centers = kmeans.cluster_centers_.tolist()
    return {'labels': labels.tolist(), 'centers': centers}


def cluster_summary(docs: List[Dict[str, Any]], labels: List[int]) -> List[Dict[str, Any]]:
    # produce counts and avg rating per cluster
    import collections
    clusters = collections.defaultdict(list)
    for d, lab in zip(docs, labels):
        clusters[lab].append(d)
    out = []
    for lab, members in clusters.items():
        avg_rating = sum(m.get('rating', 0) for m in members) / max(1, len(members))
        out.append({'cluster': int(lab), 'count': len(members), 'avg_rating': round(avg_rating, 2)})
    out.sort(key=lambda x: x['count'], reverse=True)
    return out
