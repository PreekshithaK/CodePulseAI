# Mount the feature routers under /api
api_router.include_router(auth_router)
api_router.include_router(interviews_router)
api_router.include_router(student_router)

# Include the router in the main app
app.include_router(api_router)
