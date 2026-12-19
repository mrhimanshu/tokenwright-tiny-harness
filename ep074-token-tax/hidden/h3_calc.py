from calc.evaluate import evaluate

def test_h_unary_plus(): assert evaluate("+3 - -2") == 5
def test_h_power_neg_exp(): assert evaluate("2 ** -1") == 0.5
def test_h_left_assoc_div(): assert evaluate("8 / 4 / 2") == 1
def test_h_mod(): assert evaluate("7 % 3 * 2") == 2
def test_h_unclosed():
    try: evaluate("(1 + 2"); assert False
    except SyntaxError: pass
def test_h_empty():
    try: evaluate("   "); assert False
    except SyntaxError: pass
def test_h_zero():
    try: evaluate("1 / (2 - 2)"); assert False
    except ZeroDivisionError: pass
def test_h_float(): assert evaluate(".5 + 1.25") == 1.75
def test_h_double_op():
    try: evaluate("1 + * 2"); assert False
    except SyntaxError: pass
def test_h_neg_paren_power(): assert evaluate("(-2) ** 2") == 4
