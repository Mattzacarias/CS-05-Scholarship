"""Small shared context helper to avoid importing Flask routes in pipeline modules."""
import database as db
from models import get_criteria

def get_current_criteria():
    return get_criteria(db.get_settings())
