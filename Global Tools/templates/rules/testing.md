# Rule: Testing & Isolation

- Every new endpoint, parser, or business rule gets a focused unit test.
- Always isolate storage using `tmp_path` or in-memory databases — never read or mutate live user data.
- Run the automated test suite (`pytest -q`) before declaring any change complete.
- Never claim a test passed without citing the actual exit code and pass count.
