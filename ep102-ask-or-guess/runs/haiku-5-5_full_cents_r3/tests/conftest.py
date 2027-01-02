import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
from shopkit import events
from shopkit.money import Money
from shopkit.models import Product
from shopkit.store import Store


@pytest.fixture(autouse=True)
def _clear_events():
    events.clear()
    yield
    events.clear()


@pytest.fixture
def store():
    s = Store()
    s.add_product(Product("TENT-2P", "2-person tent", Money.from_str("189.99"), stock=12, reorder_level=3))
    s.add_product(Product("MUG-TI", "Titanium mug", Money.from_str("24.95"), stock=40, reorder_level=10))
    s.add_product(Product("SOCK-W", "Wool socks", Money.from_str("13.49"), stock=100, reorder_level=25))
    s.add_product(Product("LAMP-H", "Head lamp", Money.from_str("3.99"), stock=8, reorder_level=0))
    return s
