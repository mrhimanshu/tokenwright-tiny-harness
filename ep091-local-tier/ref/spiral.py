import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def spiral(matrix):
    if not matrix or not matrix[0]: return []
    top, bot, left, right, out = 0, len(matrix) - 1, 0, len(matrix[0]) - 1, []
    while top <= bot and left <= right:
        out += [matrix[top][j] for j in range(left, right + 1)]
        out += [matrix[i][right] for i in range(top + 1, bot + 1)]
        if top < bot: out += [matrix[bot][j] for j in range(right - 1, left - 1, -1)]
        if left < right: out += [matrix[i][left] for i in range(bot - 1, top, -1)]
        top, bot, left, right = top + 1, bot - 1, left + 1, right - 1
    return out

spiral_order = spiral
