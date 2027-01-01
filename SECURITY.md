# Security

Report a vulnerability through GitHub's private vulnerability reporting on this repository, not in a
public issue.

## Things to know

- PDFs are outside input. Files over 200 pages are refused, but the parser is not a sandbox. Do not
  feed it documents from people you do not trust without isolating it.
- The web app has no authentication. Keep it on your own machine or behind your own access control.
- Docker Compose runs PostgreSQL without a password. It is reachable only from the app's network.
- A guard file is read with a safe YAML loader and validated.
