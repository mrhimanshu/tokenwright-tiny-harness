def is_palindrome(s: str) -> bool:
    """
    Return True if s reads the same forwards and backwards when you ignore case 
    and every character that is not a letter or a digit (use str.isalnum). 
    The empty string is a palindrome.
    """
    
    # 1. Filter and Normalize:
    # Keep only alphanumeric characters and convert them to lowercase.
    cleaned_chars = [char.lower() for char in s if char.isalnum()]
    cleaned_s = "".join(cleaned_chars)
    
    # 2. Palindrome Check:
    # Compare the cleaned string with its reverse.
    return cleaned_s == cleaned_s[::-1]
