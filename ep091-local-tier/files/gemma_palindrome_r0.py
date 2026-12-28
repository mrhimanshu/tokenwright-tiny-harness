import typing

def is_palindrome(s: str) -> bool:
    """
    Returns True if s reads the same forwards and backwards when you ignore case 
    and every character that is not a letter or a digit (use str.isalnum).
    The empty string is a palindrome.
    """
    
    # Filter and normalize the string: keep only alphanumeric characters and convert to lowercase
    clean_chars = [char.lower() for char in s if char.isalnum()]
    
    # Join the characters to form the cleaned string
    clean_s = "".join(clean_chars)
    
    # Check if the cleaned string is equal to its reverse
    return clean_s == clean_s[::-1]
