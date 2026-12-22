"""Six bug-fix tasks on real Python standard-library modules (CPython 3.11 sources).
Each task plants ONE small bug (a one-line mutation). The perfect fix restores the original file exactly,
so every changed line left in diff(original, model's file) outside the bug line is collateral."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))

TASKS = {
    "shlex": dict(
        old="_find_unsafe = re.compile(r'[^\\w@%+=:,./-]', re.ASCII).search",
        new="_find_unsafe = re.compile(r'[^\\w@%+=:,./]', re.ASCII).search",
        report="shlex.quote('my-file.txt') returns \"'my-file.txt'\" with quotes. A hyphen is safe in a shell word, "
               "so quote() should return my-file.txt unchanged, like it does for my_file.txt.",
        check="m.quote('my-file.txt') == 'my-file.txt' and m.quote('a b') == \"'a b'\""),
    "textwrap": dict(
        old="                    len(lines) + 1 < self.max_lines or",
        new="                    len(lines) + 1 <= self.max_lines or",
        report="textwrap.wrap('one two three four five six seven eight nine ten', width=12, max_lines=2) should give "
               "two lines with the last one ending in the ' [...]' placeholder, but the result is wrong "
               "(the placeholder is not on the last allowed line).",
        check="m.wrap('one two three four five six seven eight nine ten', width=12, max_lines=2) == ['one two', 'three [...]']"),
    "heapq": dict(
        old="        result = min(it, default=sentinel, key=key)",
        new="        result = max(it, default=sentinel, key=key)",
        report="heapq.nsmallest(1, [5, 1, 4]) returns [5]. It should return [1]. nsmallest(2, ...) works fine.",
        check="m.nsmallest(1, [5, 1, 4]) == [1] and m.nsmallest(1, ['bb', 'a', 'ccc'], key=len) == ['a']"),
    "fractions": dict(
        old="        if max_denominator < 1:",
        new="        if max_denominator <= 1:",
        report="Fraction(7, 2).limit_denominator(1) raises ValueError('max_denominator should be at least 1'). "
               "A max_denominator of 1 is allowed and should round to a whole number.",
        check="m.Fraction(7, 2).limit_denominator(1) in (3, 4) and m.Fraction(10, 3).limit_denominator(1) == 3"),
    "calendar": dict(
        old="    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)",
        new="    return year % 4 == 0 and year % 100 != 0",
        report="calendar.isleap(2000) returns False, but 2000 was a leap year. leapdays() and monthrange(2000, 2) "
               "are wrong too.",
        check="m.isleap(2000) and not m.isleap(1900) and m.monthrange(2000, 2)[1] == 29"),
    "statistics": dict(
        old="        return data[n // 2 - 1]\n\n\ndef median_high",
        new="        return data[n // 2]\n\n\ndef median_high",
        report="statistics.median_low([1, 2, 3, 4]) returns 3. The low median of an even-length list should be 2. "
               "Odd-length lists are fine.",
        check="m.median_low([1, 2, 3, 4]) == 2 and m.median_low([1, 3, 5]) == 3"),
    # size ladder (bigger files, full vs tool only)
    "argparse": dict(
        old="            count = 0\n        setattr(namespace, self.dest, count + 1)",
        new="            count = 1\n        setattr(namespace, self.dest, count + 1)",
        report="With parser.add_argument('-v', action='count'), parse_args(['-vv']).v is 3 instead of 2, and a single -v gives 2. "
               "The count is one too high.",
        check="_ap(m, ['-vv']) == 2 and _ap(m, ['-v']) == 1 and _ap(m, []) is None"),
    "_pydecimal": dict(
        old='''        """Return True if self is negative; otherwise return False."""\n        return self._sign == 1''',
        new='''        """Return True if self is negative; otherwise return False."""\n        return self._sign == 0''',
        report="Decimal('-1.5').is_signed() returns False and Decimal('2').is_signed() returns True. It's inverted.",
        check="m.Decimal('-1.5').is_signed() and not m.Decimal('2').is_signed() and m.Decimal('-0').is_signed()"),
}

def _ap(m, argv):
    p = m.ArgumentParser(); p.add_argument('-v', action='count'); return p.parse_args(argv).v

def original(name):
    return open(os.path.join(HERE, "src", name + ".py")).read()

def buggy(name):
    src, t = original(name), TASKS[name]
    assert src.count(t["old"]) == 1, name
    return src.replace(t["old"], t["new"])

def bug_line(name):
    """1-based line number of the planted bug in the buggy file."""
    src, t = original(name), TASKS[name]
    return src[:src.index(t["old"])].count("\n") + 1
