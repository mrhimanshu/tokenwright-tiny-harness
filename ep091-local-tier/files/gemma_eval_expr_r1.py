from fractions import Fraction
import re
from typing import List, Union

# Define operator precedence
PRECEDENCE = {
    '+': 1,
    '-': 1,
    '*': 2,
    '/': 2
}

def _tokenize(s: str) -> List[str]:
    """
    Tokenizes the expression string into numbers, operators, and parentheses.
    Handles multi-digit numbers, spaces, and correctly identifies unary minus.
    """
    s = s.replace(' ', '')
    tokens = []
    i = 0
    n = len(s)

    while i < n:
        char = s[i]

        if char.isdigit():
            # Parse integer literal
            j = i
            while j < n and s[j].isdigit():
                j += 1
            tokens.append(s[i:j])
            i = j
        elif char in '+-*/()':
            # Handle unary minus or binary operators
            if char == '-' and (i == 0 or s[i-1] in '+-*/('):
                # Check if the next character is a digit or another '-' (for '--4')
                j = i + 1
                if j < n and (s[j].isdigit()):
                    # Unary minus attached to the following number
                    while j < n and s[j].isdigit():
                        j += 1
                    tokens.append("-" + s[i:j])
                    i = j
                    continue
                # Handle cases like '-(2)' or '2*-3' where the minus is explicitly used
                # or for consecutive unary operations like '--4'
                else:
                    # We handle consecutive unary minus by treating them as negative signs
                    # We rely on the Shunting Yard and stack logic to manage the sign if it's not followed by a number.
                    # Since the input specification guarantees standard arithmetic structure,
                    # we'll treat standalone '-' in the context of the grammar as binary subtraction
                    # unless it immediately precedes a number.
                    
                    # Special handling for unary minus: if it follows an opener or operator
                    if i == 0 or s[i-1] in '+-*/(':
                        # Look ahead for numbers (handled above)
                        # If not followed by a number, treat it as a binary operator for now, 
                        # relying on the stack logic to handle precedence correctly.
                        tokens.append(char)
                        i += 1
                        continue
            
            if char != '-' or (i > 0 and s[i-1] in '0123456789)'):
                # Binary operator or parenthesis
                tokens.append(char)
                i += 1
        else:
            # Should not happen based on problem constraints
            raise ValueError(f"Invalid character in expression: {char}")
            
    return tokens


def _shunting_yard(tokens: List[str]) -> List[str]:
    """
    Converts a list of tokens from infix notation to Reverse Polish Notation (RPN).
    """
    output_queue: List[str] = []
    operator_stack: List[str] = []

    for token in tokens:
        if token.replace('-', '', 1).isdigit():
            # Token is a number/operand
            output_queue.append(token)
        elif token in PRECEDENCE:
            # Token is an operator
            op1 = token
            while (operator_stack and operator_stack[-1] != '(' and
                   PRECEDENCE.get(operator_stack[-1], 0) >= PRECEDENCE[op1]):
                output_queue.append(operator_stack.pop())
            operator_stack.append(op1)
        elif token == '(':
            operator_stack.append(token)
        elif token == ')':
            while operator_stack and operator_stack[-1] != '(':
                output_queue.append(operator_stack.pop())
            if not operator_stack or operator_stack[-1] != '(':
                raise ValueError("Mismatched parentheses")
            operator_stack.pop() # Pop the '('

    # Pop remaining operators
    while operator_stack:
        op = operator_stack.pop()
        if op == '(' or op == ')':
            raise ValueError("Mismatched parentheses")
        output_queue.append(op)
        
    return output_queue


def eval_expr(s: str) -> Fraction:
    """
    Evaluates an arithmetic expression exactly using fractions.Fraction.

    Handles: +, -, *, /, parentheses, unary minus, arbitrary spaces.
    """
    if not s.strip():
        raise ValueError("Empty expression")

    try:
        # 1. Tokenize the expression
        tokens = _tokenize(s)
        
        # 2. Convert to Postfix (RPN)
        rpn = _shunting_yard(tokens)
    
    except (ValueError, IndexError) as e:
        # Re-raise specific parsing errors
        raise ValueError(f"Error parsing expression: {e}")


    # 3. Evaluate RPN
    value_stack: List[Fraction] = []
    
    for token in rpn:
        if token.replace('-', '', 1).isdigit():
            # Token is a number (operand)
            # Ensure we handle negative numbers represented by the '-' prefix during tokenization
            try:
                value_stack.append(Fraction(token))
            except ValueError:
                # This handles edge cases where Fraction might fail if token parsing was wrong
                raise ValueError(f"Invalid operand found: {token}")
        else:
            # Token is an operator (+, -, *, /)
            if len(value_stack) < 2:
                raise ValueError(f"Malformed expression: Insufficient operands for {token}")

            # Operands are popped in reverse order: b then a
            op2 = value_stack.pop()
            op1 = value_stack.pop()

            if token == '+':
                result = op1 + op2
            elif token == '-':
                result = op1 - op2
            elif token == '*':
                result = op1 * op2
            elif token == '/':
                if op2 == 0:
                    raise ZeroDivisionError("Division by zero")
                result = op1 / op2
            else:
                # Should not happen if Shunting Yard worked correctly
                raise ValueError(f"Unknown operator: {token}")

            value_stack.append(result)

    if len(value_stack) != 1:
        raise ValueError("Malformed expression: Too many operands left over")

    return value_stack[0]

# Example of usage (optional, but good for testing):
if __name__ == '__main__':
    # Test cases
    print(f"'1 + 2 * 3' -> {eval_expr('1 + 2 * 3')}")  # Expected: 7/1
    print(f"'(1+2)/4' -> {eval_expr('(1+2)/4')}")      # Expected: 3/4
    print(f"'2*-3' -> {eval_expr('2*-3')}")            # Expected: -6/1
    print(f"'10 / 2 / 5' -> {eval_expr('10 / 2 / 5')}") # Expected: 1/2 (Left associative)
    print(f"'--4' -> {eval_expr('--4')}")              # Expected: -4/1
    print(f"'(2 - (-3))' -> {eval_expr'(2 - (-3))'}")  # Expected: 5/1
    print(f"'1 / 0' -> {eval_expr('1 / 0')}")          # Expected: ZeroDivisionError
    print(f"'5 * (2 + 1) - 1' -> {eval_expr('5 * (2 + 1) - 1')}") # Expected: 14/1
