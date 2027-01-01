# Local build verification report

Date: 2027-01-01 (build environment)

## Checks performed here
- Python bytecode compilation across all project `.py` files: **PASS** (44 Python files).
- Project file layout and source archive creation: **PASS**.

## Django test suite
- Command attempted: `python manage.py test tests`
- Result: **NOT RUN**. The execution environment does not have Django installed (`ModuleNotFoundError: No module named 'django'`) and package installation was unavailable because this environment could not reach the package index.
- Therefore no claim is made that Django migrations, API tests, database behavior, or HTTP delivery integration tests passed in this environment.

## Run on your Windows machine
1. Create/activate a virtual environment and run `pip install -r requirements.txt`.
2. Copy `.env.example` to `.env`.
3. Run `python manage.py makemigrations` and `python manage.py migrate`.
4. Run `python manage.py test tests`.
5. Run `python manage.py check`.

If a Django test fails, share the full traceback; the suite is included to verify registration/JWT, endpoint isolation, idempotency, retry scheduling and delivery state changes.
