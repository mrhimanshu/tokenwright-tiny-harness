from ledger.errors import LedgerError
from ledger.audit import audit
from ledger.accounts import Account


class Bank:
  def __init__(self):
    self.accounts = {}

  def openAccount(self, accountId, ownerName):
    if accountId in self.accounts:
      raise LedgerError('DUPLICATE', accountId + ' already exists')
    account = Account(accountId, ownerName)
    self.accounts[accountId] = account
    audit('open', accountId=accountId)
    return account

  def getAccount(self, accountId):
    if accountId not in self.accounts:
      raise LedgerError('NOT_FOUND', accountId)
    return self.accounts[accountId]

  def transfer(self, fromId, toId, cents):
    source = self.getAccount(fromId)
    target = self.getAccount(toId)
    source.withdraw(cents)
    target.deposit(cents)
    audit('transfer', fromId=fromId, toId=toId, cents=cents)
