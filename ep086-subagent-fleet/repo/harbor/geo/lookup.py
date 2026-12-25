from urllib.request import urlopen
import json


def geocode(postcode):
    with urlopen("https://geo.example/pc/" + postcode, timeout=5) as r:
        return json.load(r)
