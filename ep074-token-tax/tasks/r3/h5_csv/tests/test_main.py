from csvlite.parse import parse, write

def test_simple(): assert parse("a,b\nc,d\n") == [["a", "b"], ["c", "d"]]
def test_quoted_comma(): assert parse('"x,y",z') == [["x,y", "z"]]
