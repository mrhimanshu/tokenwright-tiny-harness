from csvlite.parse import parse, write

def test_h_crlf(): assert parse("a,b\r\nc,d\r\n") == [["a", "b"], ["c", "d"]]
def test_h_empty(): assert parse("") == []
def test_h_no_final_newline(): assert parse("a\nb") == [["a"], ["b"]]
def test_h_escaped_quote(): assert parse('"he said ""hi""",1') == [['he said "hi"', "1"]]
def test_h_newline_in_quotes(): assert parse('"line1\nline2",x\n') == [["line1\nline2", "x"]]
def test_h_empty_fields(): assert parse("a,,b\n,\n") == [["a", "", "b"], ["", ""]]
def test_h_blank_line(): assert parse("a\n\nb\n") == [["a"], [""], ["b"]]
def test_h_mid_quote_literal(): assert parse('ab"c,d') == [['ab"c', "d"]]
def test_h_unclosed():
    try: parse('"abc'); assert False
    except ValueError: pass
def test_h_delim(): assert parse("a;b;\"c;d\"", ";") == [["a", "b", "c;d"]]
def test_h_write(): assert write([["a", 'q"t', "x,y"], ["", "n\nl"]]) == 'a,"q""t","x,y"\r\n,"n\nl"\r\n'
def test_h_roundtrip():
    rows = [["a", "", 'say "x"'], ["1,2", "3\r\n4", ""], [""]]
    assert parse(write(rows)) == rows
