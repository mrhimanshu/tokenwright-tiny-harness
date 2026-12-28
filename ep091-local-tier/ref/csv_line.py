import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def csv_line(line):
    out, i, n = [], 0, len(line)
    while True:
        if i < n and line[i] == '"':
            i += 1; buf = []
            while True:
                if i >= n: raise ValueError("unterminated")
                if line[i] == '"':
                    if i + 1 < n and line[i + 1] == '"': buf.append('"'); i += 2; continue
                    i += 1; break
                buf.append(line[i]); i += 1
            out.append("".join(buf))
            if i == n: return out
            if line[i] != ",": raise ValueError("junk after quote")
            i += 1
        else:
            j = line.find(",", i)
            if j < 0: out.append(line[i:]); return out
            out.append(line[i:j]); i = j + 1

parse_csv_line = csv_line
