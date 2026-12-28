def is_palindrome(s: str) -> bool:
    """
    Checks if a string is a palindrome, ignoring case and non-alphanumeric characters.
    """
    # Filter the string: keep only letters and digits, and convert to lowercase
    filtered_chars = [char.lower() for char in s if char.isalnum()]
    
    # Join the characters to form the normalized string (optional, but conceptually clear)
    processed_s = "".join(filtered_chars)
    
    # Check if the processed string reads the same forwards and backwards
    return processed_s == processed_s[::-1]
