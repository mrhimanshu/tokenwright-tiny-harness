# every failure in ledger goes through LedgerError with a short upper-case code
class LedgerError(Exception):
  def __init__(self, code, msg):
    Exception.__init__(self, code + ': ' + msg)
    self.code = code
