# Agent Guidelines


# Structure guidelines
1. Always use `app/` for all new backend code.
2. All apis must be present inside app/api/v* folder. v in the path defines the version of the api, for now use v1.
3. Business logic must be implemented in services layer inside app/services/ folder.
4. All pydantic models must be present inside app/models/ folder.
5. All database tables must be present inside app/db/models folder. Every table should have a sqlalchemy model file and a repository file to facilitate db operations.
6. It is not relevant and hence not mandatory to match every db model to a corresponding pydantic model. Rather create new models in `app/models/` for better api request/responses and modularity.
7. Try to reuse same classes as much as possible.
8. Remember less code more work done.


# Tests guidelines
1. All tests must be present inside tests/ folder.
2. Unit test for every service/repository must be present in tests/ folder.
3. Tests must be written in a way that they can be run independently of each other.
4. Tests should not have any external dependencies.
5. 
