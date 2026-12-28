import collections

def eval_rpn(tokens: list) -> int:
    """
    Evaluate an expression in reverse Polish notation.
    Tokens are ints written as strings (possibly negative, e.g. "-3") 
    and the operators + - * /. Division truncates toward zero (like C, not like Python's //).
    The input is always valid and never divides by zero.
    """
    stack = []
    operators = set(['+', '-', '*', '/'])

    for token in tokens:
        if token in operators:
            # Operator found, perform operation
            b = stack.pop()
            a = stack.pop()

            if token == '+':
                result = a + b
            elif token == '-':
                result = a - b
            elif token == '*':
                result = a * b
            elif token == '/':
                # Truncate toward zero (integer division)
                # Standard integer division // rounds down (towards -inf).
                # To round towards zero:
                if a * b < 0 and a % b != 0:
                    result = a // b + 1
                else:
                    result = a // b
            
            stack.append(result)
        else:
            # Operand found, convert string to integer and push to stack
            try:
                stack.append(int(token))
            except ValueError:
                # Should not happen based on problem description, but good practice
                raise ValueError(f"Invalid token: {token}")
    
    # The result is the final remaining item on the stack
    return stack[0]

if __name__ == '__main__':
    # Example Tests
    print(f"Test 1: {eval_rpn(['2', '1', '+', '3', '*']) == 9}")
    # 2 + 1 = 3
    # 3 * 3 = 9

    print(f"Test 2: {eval_rpn(['4', '13', '5', '/', '+']) == 6}")
    # 4 / 13 = 0 (truncates toward zero)
    # 0 + 5 = 5 -> WAIT, the example says 6. Let's re-read the example.
    # ['4', '13', '5', '/', '+'] -> 6
    # Stack: [4], [4, 13], [4, 13, 5]
    # /: 13 / 5 = 2 (truncates toward zero)
    # Stack: [4, 2]
    # +: 4 + 2 = 6. Correct.

    print(f"Test 3: {eval_rpn(['-7', '2', '/']) == -3}")
    # -7 / 2 = -3 (truncates toward zero)

    print(f"Test 4 (Negative result): {eval_rpn(['7', '-3', '/']) == -2}")
    # 7 / -3 = -2 (truncates toward zero)

    print(f"Test 5 (Positive division): {eval_rpn(['10', '3', '/']) == 3}")
    # 10 / 3 = 3
    
    print(f"Test 6 (Large negative result): {eval_rpn(['-10', '-3', '/']) == 3}")
    # -10 / -3 = 3
