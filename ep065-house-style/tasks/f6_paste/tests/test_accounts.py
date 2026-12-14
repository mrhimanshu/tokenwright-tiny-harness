from tests.helpers import check, expectError
from ledger.bank import Bank
from ledger.audit import lastEvent


def testDeposit():
  bank = Bank()
  a = bank.openAccount('a1', 'Ana')
  a.deposit(500)
  check('balance', a.balanceCents, 500)
  check('audited', lastEvent()[0], 'deposit')
  expectError('float amount', 'BAD_AMOUNT', a.deposit, 5.0)


def testWithdraw():
  bank = Bank()
  a = bank.openAccount('a1', 'Ana')
  a.deposit(500)
  a.withdraw(200)
  check('balance', a.balanceCents, 300)
  expectError('too much', 'NO_FUNDS', a.withdraw, 1000)


def testTransfer():
  bank = Bank()
  bank.openAccount('a1', 'Ana').deposit(1000)
  bank.openAccount('b2', 'Ben')
  bank.transfer('a1', 'b2', 250)
  check('from', bank.getAccount('a1').balanceCents, 750)
  check('to', bank.getAccount('b2').balanceCents, 250)
  check('audited', lastEvent()[0], 'transfer')
  expectError('unknown', 'NOT_FOUND', bank.getAccount, 'zz')
