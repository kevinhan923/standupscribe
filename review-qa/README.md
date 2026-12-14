# StandupScribe verification suite

These supplementary tests accompany a staged review of an existing implementation.
They were prepared with AI assistance. This series introduces them by feature and
exports them to the separate QA package when the original source is delivered.
Their additions and removals are tracked separately from the product changes.
The original tests stay in the project.

## Running the checks

Use a disposable integration copy containing the team's web modules and templates.
The Web tests use the existing conftest.py and its per-test MongoDB databases.
Point MONGO_URI at an isolated local test instance. Do not use production data.

From web-app, install the dependencies in a virtual environment and run

~~~text
python -m pytest --cov=. --cov-fail-under=80
~~~

The shared input for fixture tests is fixtures/meeting.json in the project root.
The tests create synthetic bytes under the pytest temporary directory.
Neither real recordings nor Discord access are needed.

For the JavaScript checks, run from the project root

~~~text
node review-qa/check-review.cjs web-app/static/review.js --copy-only
~~~

Omit --copy-only when the audio player is available. The script uses the
built-in Node.js test runner and a simulated document and media element.
It checks interactions without touching the operating system clipboard.

## Interpreting results

The Flask client exercises real request handlers, redirects and templates.
The database checks use MongoDB and GridFS. Test-only route definitions stand
in for the optional speech subsystem. Media decoding and message delivery
still require the team's complete application and external services.

After extraction, the QA package keeps the same paths relative to the
project root. Its tests can be run again against a temporary copy of the final
source without changing that source or the original ZIP.
