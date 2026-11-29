# Security and privacy

- The kit runs locally. Scripts never upload media or send data to external services.
- Capture adapters execute code inside your game editor through the bridge you install; review what an agent
  proposes to run, and keep the editor bridge bound to localhost.
- Delivery folders and capture runs can contain unreleased game footage. Keep them out of public repositories (this
  repo's `.gitignore` excludes media outputs).
- Save-game snapshots and editor logs may contain player or device identifiers; the skills tell agents never to
  commit them.

Report a vulnerability privately through GitHub security advisories rather than a public issue.
