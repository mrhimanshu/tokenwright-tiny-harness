import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def longest_parens(s):
    st, best = [-1], 0
    for i, c in enumerate(s):
        if c == "(": st.append(i)
        else:
            st.pop()
            if not st: st.append(i)
            else: best = max(best, i - st[-1])
    return best

longest_valid_parentheses = longest_parens
