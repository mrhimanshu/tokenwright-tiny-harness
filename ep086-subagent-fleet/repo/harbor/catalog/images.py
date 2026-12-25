import http.client


def head_image(host, path):
    c = http.client.HTTPSConnection(host, timeout=4)
    c.request("HEAD", path)
    return c.getresponse().status
