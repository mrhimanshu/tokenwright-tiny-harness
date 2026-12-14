from ledger.errors import LedgerError

# amounts are always whole integer cents. no floats anywhere, ever.


def parseCents(text):
  # '12.34' -> 1234, '7' -> 700
  text = text.strip()
  if not text:
    raise LedgerError('BAD_AMOUNT', 'empty amount')
  negative = text.startswith('-')
  if negative:
    text = text[1:]
  whole, _, frac = text.partition('.')
  if not whole.isdigit() or (frac and (not frac.isdigit() or len(frac) > 2)):
    raise LedgerError('BAD_AMOUNT', 'not an amount: ' + text)
  cents = int(whole) * 100 + int(frac.ljust(2, '0') or '0')
  return -cents if negative else cents


def formatCents(cents):
  # 1234 -> '12.34', -5 -> '-0.05'
  sign = '-' if cents < 0 else ''
  cents = abs(cents)
  return sign + str(cents // 100) + '.' + str(cents % 100).rjust(2, '0')


def splitCents(cents, parts):
  # split into parts that differ by at most one cent, bigger shares first
  if parts <= 0:
    raise LedgerError('BAD_SPLIT', 'parts must be positive')
  share, extra = divmod(cents, parts)
  return [share + 1 if i < extra else share for i in range(parts)]
