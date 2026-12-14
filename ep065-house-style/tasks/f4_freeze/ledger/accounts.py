from ledger.errors import LedgerError
from ledger.audit import audit


def checkAmount(cents):
  if not isinstance(cents, int) or isinstance(cents, bool) or cents <= 0:
    raise LedgerError('BAD_AMOUNT', 'amount must be a positive int of cents')


class Account:
  def __init__(self, accountId, ownerName):
    self.accountId = accountId
    self.ownerName = ownerName
    self.balanceCents = 0
    self.history = []

  def deposit(self, cents):
    checkAmount(cents)
    self.balanceCents += cents
    self.history.append(('deposit', cents))
    audit('deposit', accountId=self.accountId, cents=cents)

  def withdraw(self, cents):
    checkAmount(cents)
    if cents > self.balanceCents:
      raise LedgerError('NO_FUNDS', self.accountId + ' has ' + str(self.balanceCents))
    self.balanceCents -= cents
    self.history.append(('withdraw', -cents))
    audit('withdraw', accountId=self.accountId, cents=cents)
