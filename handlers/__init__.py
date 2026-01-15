"""Handlers module."""
from .start import router as start_router
from .tests import router as tests_router
from .kbzhu import router as kbzhu_router
from .debq import router as debq_router
from .plans import router as plans_router
from .faq import router as faq_router
from .profile import router as profile_router
from .consultation import router as consultation_router
from .admin import router as admin_router

__all__ = [
    "start_router",
    "tests_router",
    "kbzhu_router",
    "debq_router",
    "plans_router",
    "faq_router",
    "profile_router",
    "consultation_router",
    "admin_router",
]

