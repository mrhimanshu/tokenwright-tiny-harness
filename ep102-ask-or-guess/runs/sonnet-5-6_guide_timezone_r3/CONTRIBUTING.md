# Working on shopkit

- Money is always `shopkit.money.Money` (integer cents). No floats anywhere near money.
- Raise `ShopError` subclasses from `shopkit.errors` (ValidationError for bad input, NotFound for unknown ids).
- Every state change emits an event with `events.emit("<noun>.<past-tense verb>", ...)`, e.g. `order.placed`, `stock.restocked`. Downstream services depend on them.
- Settings live in `shopkit/config.py`; read them at call time, don't copy them into constants.
- Run `pytest -q` before you hand anything back.
