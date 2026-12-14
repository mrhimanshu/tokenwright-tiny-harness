from tests.helpers import check, expectError
from ledger.money import parseCents, formatCents, splitCents


def testParse():
  check('whole', parseCents('7'), 700)
  check('cents', parseCents('12.34'), 1234)
  check('one digit', parseCents('0.5'), 50)
  check('negative', parseCents('-1.05'), -105)
  expectError('three digits', 'BAD_AMOUNT', parseCents, '1.234')


def testFormat():
  check('plain', formatCents(1234), '12.34')
  check('small', formatCents(5), '0.05')
  check('negative', formatCents(-5), '-0.05')


def testSplit():
  check('even', splitCents(900, 3), [300, 300, 300])
  check('remainder', splitCents(1000, 3), [334, 333, 333])
  expectError('zero parts', 'BAD_SPLIT', splitCents, 100, 0)
