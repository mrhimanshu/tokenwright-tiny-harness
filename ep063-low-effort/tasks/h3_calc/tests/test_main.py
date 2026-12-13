from calc.evaluate import evaluate

def test_add(): assert evaluate("1 + 2 * 3") == 7
def test_parens(): assert evaluate("(1 + 2) * 3") == 9
def test_unary_power(): assert evaluate("-2 ** 2") == -4
def test_right_assoc(): assert evaluate("2 ** 3 ** 2") == 512
def test_trailing_garbage():
    try: evaluate("1 + 2 )"); assert False
    except SyntaxError: pass
