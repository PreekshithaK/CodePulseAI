# MongoDB connection
from lib.db import client, db, ensure_indexes

from routers.auth import router as auth_router
from routers.interviews import router as interviews_router
from routers.student import router as student_router
