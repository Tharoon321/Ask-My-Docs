"""The HTTP endpoints. They translate between HTTP and the services, nothing more.

These are plain `def` (not `async def`) because the SDK calls block. FastAPI runs
plain functions in a thread pool, so one slow request doesn't freeze the others.
"""
