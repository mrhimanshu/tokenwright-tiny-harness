import requests


def track(n):
    return requests.get('https://ups.example/' + n).json()
