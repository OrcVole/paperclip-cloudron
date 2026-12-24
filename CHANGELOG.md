# Changelog

[1.0.7]

- Update to Paperclip 2026.1221.0 (upstream releases v2026.1214.0 and v2026.1221.0). The Codex command-line tool moves to
  0.177.4, the version upstream now pins; Claude Code stays at 2.1.328 and OpenCode at 1.18.34.
- **Security hardening from upstream:** credential headers and URL query strings are kept out of logs (#24544); connection sign-in
  tokens can no longer be bound to an agent as a secret (#24550, #24554); signing out clears drafts and saved pages from the
  browser (#24538); the page opened after sign-in is checked more strictly (#24545); dependencies move to patched releases (#24548).
- New: an Emergency STOP and a limit on attempted runs for each company, and an AI billing policy that can refuse paid API keys.
- 19 database migrations (0514 to 0532). None drops a table or column. Several build indexes, so the first start can take longer
  on an instance with a long history. To go back, restore the backup made before the update.
- The experimental Cases feature is gone upstream; its data is kept but no longer shown.
- The package's own hardening of agent launch settings and agent containment is unchanged and still applies.

[1.0.6]

- **Installing a plugin works.** Up to 1.0.5 every plugin install from npm failed, because the server's home directory was on the
  read-only part of the file system. The server now has its own home, `/app/data/server-home`, so plugins survive restarts and
  updates and are included in backups. Agents cannot read or change it. Thank you to the user who reported this.
- A plugin's code runs as the Paperclip server and could read this app's secrets, so install only plugins you trust. Only an
  instance admin can install one.
- Paperclip itself is unchanged (2026.1207.0), and there are no database migrations.

[1.0.5]

- **Security: the automatic sign-up setting now fails closed.** Up to 1.0.4, if the database did not answer while the app was
  starting, the package took that for "no admin yet" and left sign-up open on an instance that already had one, until the next
  clean restart. A stranger could then create an account (with no company and no admin role). Now sign-up opens only when the
  database has answered that no admin exists. The app waits up to 60 seconds for that answer, keeps sign-up closed without it,
  and writes the database error to its log.
- Once an admin has been seen, `/app/data/.secrets/.admin-seen` records it and sign-up stays closed at every later start.
  `PAPERCLIP_AUTH_DISABLE_SIGN_UP` in `/app/data/env` still wins.
- Base image cloudron/base 6.0.3. Paperclip itself is unchanged (2026.1207.0), and there are no database migrations.
- Worth doing after this update: look through your users for an account you do not recognise. The update removes none.

[1.0.4]

- Base image cloudron/base 6.0.2 (Ubuntu security updates).
- Node.js 24.24.0 (upstream security release of 7 December 2026).
- Update to Paperclip 2026.1207.0 (upstream releases v2026.1202.0 and v2026.1207.0, 2026-12-03 and 2026-12-08). The agent
  command-line tools move to the versions upstream now pins: Claude Code 2.1.328 and Codex 0.170.0 (OpenCode stays at 1.18.34).
  The package's own hardening of agent launch settings (1.0.3) still applies to every route it covered, including company
  import and join requests.
- **Take a backup before updating, and go back to 1.0.3 only by restoring it.** About 60 database migrations (0452 to 0513)
  run on the first start after the update, so allow longer for it. Upstream says none drops a table. `0466` and `0467`
  briefly lock the projects table, `0500` gives each responsibility area one owner (an area shared by several people is copied
  per owner) and makes some tasks private to their person, and several index builds on run, task and cost tables can take a
  while on a large history.
- Security items in upstream's notes. Better Auth moves to the 1.7.16 security release (#18906, #20839); migration `0465`
  adds a unique index on sign-in accounts and stops if duplicate accounts exist, so there must be none. Agents no longer
  receive gateway token values (#20581, #20613), cannot change budgets through side routes (#20213) or create unauthenticated
  routine webhooks (#21006); invitation tokens and tool-call request bodies are kept out of logs (#20343, #20360, #22635);
  agent inbox reads and artifact lists respect private tasks (#21092, #20595); tool gateway responses no longer carry
  internal details (#21464); secret values are masked in agent output and Claude MCP tokens are no longer passed as process
  arguments (#21341, #21330, #22206); connected-app resource reads get prompt-injection screening (#21999); links from chat
  and plugins open only for http(s) or same-origin addresses (#22639); approving a tool review in a chat is limited to the
  chat's owner (#22656); per-agent connection installs are enforced on every transport (#22967); a gateway session acts only
  with the opening person's own grants (#22643); token-shaped variable names are rejected (#22982, #23139); and a
  deployment-wide OAuth client is sent only to the provider it is set for (#22649).
- **Assistant connections (MCP) are now always on.** Any signed-in instance with a public URL serves `/mcp/paperclip`
  (discovery, OAuth and tools). A connection exists only after a person approves OAuth consent for one company, and that
  person or an admin can revoke it, but there is no setting to switch the endpoint off.
- Behaviour changes that can affect an operator: the server refuses to start ACPX agents if any `ACPX_AUTH_*` variable is
  set in the app's environment (remove it; this package sets none); projects can no longer choose where runs execute (set it
  on the agent); agent processes in `local_trusted` mode no longer get implicit board access (this package runs in
  authenticated mode, so it is unaffected); agents lose Claude's built-in scheduling tools and the `PAPERCLIP_NATIVE_MCP_*`
  variables; agents reach plugin tools only through an installed connection; tasks whose deliverable is a pull request stay
  open until it is merged; Paperclip's own Google sign-in is offered only on Paperclip Cloud, so self-hosted instances use
  their own Google OAuth client.
- New: tasks continue in a fresh run after an interruption and restarts no longer spend the failure budget; connected apps
  render in task chat; Tailscale networks for SSH environments; Fable 5.2 and GPT-6.2 models; per-agent interaction
  permissions; headless channels and task queues with a `pc` command; Google Antigravity as a harness. The Antigravity agent
program is not part of this image; upstream provisions it through the Paperclip Runner, which this package keeps disabled.

[1.0.3]

- **Security fix in this package: please update.** Agent keys must not be able to choose what program an agent
  launches. Earlier versions of this package enforced that on some routes only. It is now enforced as well on company
  import, the adapter environment test and join requests. If your agents have read content from people you do not
  trust, check each agent's launch settings after updating and consider replacing the instance's secrets.
- Update to Paperclip 2026.1117.0 (upstream release v2026.1117.0, 2026-11-17). The agent command-line tools stay at the
  versions upstream pins (Claude Code 2.1.286, Codex 0.160.0, OpenCode 1.18.34).
- Security items in upstream's notes: changing an agent's status through the update route no longer gets around the
  board-only pause and terminate actions (#19955, #20164), switching off agent creation for a CEO agent now also stops
  hiring (#20041), the default tool grant no longer turns on actions that a connection's profile left off (#20160),
  plugin logs and dashboard data return only the caller's companies (#17435), a credential field is redacted from HTTP
  logs (#13742), and agents read only their own commentary unless granted the new permission (#19842).
- Database migrations 0375 to 0451 run on the first start after the update, so allow a little longer for it. Upstream
  says none drops a table or column. They grant existing standard agents permission to read the other agents'
  configuration (`agents:read`); remove it from any agent that should not have it.
- **Take a backup before updating, and go back to 1.0.2 only by restoring it.** After the update, skill package
  contents move from the database to the app's file storage, and upstream names this release as the oldest one that
  can be rolled back to.
- Upstream changes you may notice: every person starts on the new Coordinator layout (Classic workspace is under
  Experimental settings), Enter now submits task replies, every subtask gets its own workspace, and the Google
  Workspace connector is off until you turn it on under Settings, Experimental.

[1.0.2]

- **Fixed: agents and secrets can be created again.** Packages 1.0.0 and 1.0.1 wrote the secrets master key in a form
  the server rejects, so creating an agent or a secret failed with "Invalid secrets master key". New installs now get a
  valid key, and on update an invalid key is set aside (`/app/data/.secrets/master.key.invalid-<time>`) and replaced. No
  secret could have been stored under the old key, so nothing is lost.
- Update to Paperclip 2026.1106.0 (upstream release v2026.1106.0, 2026-11-06). The agent command-line tools stay at the
  versions upstream pins (Claude Code 2.1.286, Codex 0.160.0, OpenCode 1.18.34).
- The security hardening of agent adapter settings is carried over unchanged: an agent key still cannot change an
  adapter's launch command or environment.
- Upstream now creates new agents on its native Runner by default on supported hosts. This package does not ship the native
  Runner, so it switches the Runner adapter off at every start and new agents use the contained legacy adapters.
- The new GitHub Copilot harness is disabled in this package because it cannot yet be contained: its bundled command-line
  tool is removed from the image, and the native Runner adapter that carries it is switched off at every start.
- Database migrations 0334 to 0374 run on the first start after the update, so allow a little longer for it.

[1.0.1]

- The operator settings file `/app/data/env` is made readable by root only at every start. A file created in the Web
  Terminal was readable by the agent user, and some `PAPERCLIP_*` settings are secrets.

[1.0.0]

- First release. Paperclip 2026.1023.0 (upstream release v2026.1023.0, 2026-10-24), built from source
  on `cloudron/base:6.0.1` with Node.js 24.22.1 (security release).
- Sign-up is open only until the first admin has claimed the instance, and is closed automatically at the next start after
  that. Restart the app once after claiming it. An explicit `PAPERCLIP_AUTH_DISABLE_SIGN_UP` in `/app/data/env` wins.
- The operator's `/app/data/env` file is read line by line and never executed.
- Local coding agents (Claude Code, Codex, OpenCode) run as a separate, unprivileged user, reached
  only through a wrapper that firewalls their outbound network and strips server secrets from their
  environment. This holds for Paperclip's ACP engine too (its bundled agent binaries are routed back
  through the wrapper). See the package `docs/decisions/0002-agent-containment.md` for what this does and does
  not protect against.
- Agent workspaces are kept outside Cloudron's backup, because they are large, change constantly,
  and are git checkouts that Paperclip rebuilds from your repositories. Anything an agent has not
  committed and pushed is not backed up.
- No single sign-on: Paperclip supports email and password sign-in only. There is no password reset
  by email; recovery needs an administrator.
