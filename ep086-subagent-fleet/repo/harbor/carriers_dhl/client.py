import requests as rq

BASE = "https://api.dhl.example/v2"


def create_shipment(body):
    r = rq.post(BASE + "/shipments", json=body, timeout=10)
    return r.json()
