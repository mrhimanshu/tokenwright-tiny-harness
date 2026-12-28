import itertools

def rle_encode(s: str) -> str:
    """
    Run-length encodes the input string s.
    Each maximal run of the same character is encoded as the character followed by its run length.
    Returns "" for an empty input string.
    """
    
    # itertools.groupby groups consecutive identical elements.
    # For each group (char, group_iterator), we count the elements in the group
    # and format the output as "char" + count.
    return "".join(f"{char}{len(list(group))}" for char, group in itertools.groupby(s))

if __name__ == '__main__':
    # Test cases
    assert rle_encode('aaab') == 'a3b1'
    assert rle_encode('abc') == 'a1b1c1'
    assert rle_encode('') == ''
    assert rle_encode('aaaaa') == 'a5'
    assert rle_encode('aabbaac') == 'a2b2a2c1'
    assert rle_encode('x') == 'x1'
    print("All tests passed.")
