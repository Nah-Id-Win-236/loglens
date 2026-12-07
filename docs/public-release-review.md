# Public-source review

Reviewed 7 December 2026; repeated before public-source publication.

- The repeated review inspected four existing commits and 81 unique historical file blobs, as well as current source and generated evaluation files. A pattern scan found no token-shaped working-credential candidates or unexpected database/document artifacts in Git history. This is a limited review, not a security certification.
- API keys, passwords and a deliberately invalid private-key sentinel in tests/examples are synthetic test data. No downloaded model, Python environment, `.env`, local database or CV is part of the repository.
- Generated demo tracebacks replace absolute project/interpreter paths with portable labels. Actual app screenshots use demo input and demo fixes.
- Existing commit metadata retains the author's email address. The owner authorised publication with the existing history after this disclosure; public access includes history as well as current files.
- There is no active `.github/workflows` configuration, paid API integration or hosted deployment. Source publication does not start a server or cloud runner.
- The app binds to loopback, has host/origin and input boundaries, and labels model output unverified. Redaction is best effort. Local databases remain plaintext. The app has no multi-user authentication and should not be exposed as an internet service.
- The project is MIT licensed and discloses Codex assistance. Controlled evaluations and agent reviews are distinguished from external feedback and real-world performance.
- Direct runtime/development dependency notices are collected in [third-party notices](../THIRD_PARTY_NOTICES.md). Upstream packages and optional AI software/models keep their separate licences; their binaries and model weights are not redistributed in this source repository.

Before later releases, repeat the review on newly added files and history, inspect screenshots/reports for personal data, and confirm that any deployment remains within the intended cost and access boundaries.
