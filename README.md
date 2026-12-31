# Educational Video Curator MCP

The Java 21 server provides YouTube discovery, recommendations, engagement analytics and
playlist planning over MCP stdio. The fixture mode uses synthetic data and connects to a local
PostgreSQL database. See [MCP API](docs/mcp-api.md) for tools and response contracts.

## Try the playlist workflow in one command

On the current main branch, install JDK 21 and start Docker with Linux containers.
From the repository root, run the command for your shell. The first run downloads Maven,
dependencies and container images. No Google account, API key or existing database is needed.

| Shell | Command |
| --- | --- |
| PowerShell | `.\mvnw.cmd -q -Pdemo clean verify` |
| Bash | `./mvnw -q -Pdemo clean verify` |

The Java MCP client launches the packaged server over stdio with synthetic videos and
a disposable PostgreSQL database. It discovers 10 tools, reads 5 resources and retrieves
the playlist prompt. The walkthrough prints to the terminal and saves to `target/evidence/demo.md`.

1. **Discover** the closest match to a Fourier transforms introduction, then inspect related
   channels, recommendations and the median runtime of the sample.
2. **Plan** a private English playlist with a 30-minute target. The two videos total 28:20,
   leaving 1:40 unfilled.
3. **Try a write** with only a confirmation flag. The server returns `APPROVAL_REQUIRED`
   and the database records zero writes in the playlist journal.
4. **Replay** after the test simulates local approval. Both calls return the same ordered
   result and the journal stays at three rows, one creation and two additions.
   The test also checks that an exhausted search budget prevents a new draft.

The demo creates no YouTube playlist. The live workflow requires separate human CLI approval.
The demo profile runs a focused subset of the full verification suite. On Windows the MCP
client can log `Process terminated with code 1` when it closes the child process. Check that
Maven exits successfully and that the fresh walkthrough appears after cleanup.

See the [fixture prerelease guide](docs/portfolio-release.md) for the verification steps and a code walkthrough.

## Run the fixture server on Windows

Install JDK 21, Docker Desktop with Linux containers, and Python 3. Set JAVA_HOME to the JDK 21
directory, then run these commands from the project directory:

    .\scripts\start-db.ps1
    .\scripts\build.ps1
    python tests/mcp/smoke.py

Run .\scripts\start-mcp.ps1 -Mode fixture as the stdio command configured in your MCP host.
The fixture smoke test initializes the packaged server and invokes a read-only MCP tool. See
[Windows setup and reproducibility](docs/setup-windows.md) for the full local check, candidate
archive verification, and the evidence to record on a second machine.

## Try a synthetic playlist

Use the fixture server with your MCP host. Ask for an overview of FIXTURE0001 and similar videos.
Confirm Fourier transforms, 30 minutes total, English audio, 20 minutes per item and three items
at most. Inspect the ordered draft before granting approval from a separate terminal.
The [walkthrough](docs/user-guide-mcp-client.md) covers authorization and recovery.

```mermaid
flowchart LR
  H[MCP host] -->|stdio| S[Java curator]
  S --> R[Local ranking and selection]
  S --> D[(PostgreSQL drafts and quota)]
  A[Human approval CLI] --> D
  S --> P{Provider}
  P --> F[Synthetic fixtures]
  P --> Y[YouTube Data API v3]
```

The tested fixture returned an introduction and a numerical example totaling 28:20.
It uses synthetic IDs. Only live mode can create a private playlist on YouTube.
The runtime target is a ceiling. The planner neither guarantees lesson order nor pins a seed.
Live credentials require Windows. Public HTTP, watch history and transcript scraping are out of scope.

## Engineering evidence

- [Architecture](docs/architecture.md), [decisions](docs/adr/) and [requirements](docs/traceability.md)
- [Executed tests](docs/test-results.md), [skill evaluations](docs/skill-evaluations.md) and [CI](docs/ci-local.md)
- [Current acceptance](docs/acceptance-status.md), [maintenance](docs/team.md) and [changelog](CHANGELOG.md)

Ordinary PR checks use synthetic fixtures. A separate main-only workflow checks one read with
dedicated authorization. Run `python scripts/release_gate.py --final` after local packaging
to see what still requires evidence.

## Restore the Windows sign-in shortcuts

After cloning the repository, install Python 3.11+ on PATH. Open the [scripts folder](scripts/)
and use **Send to > Desktop (create shortcut)** on either launcher. Keep the original files
together with the Python helpers. The shortcuts use the current installation and require
your own local settings.

- **Reauthorize YouTube MCP.cmd** starts Docker and PostgreSQL, opens Google consent and
  verifies a public video through the live server. Restart Codex after success.
- **Renew Weekly GitHub YouTube Check.cmd** is for the repository owner. It renews only
  the read-only GitHub grant. It is optional for live demonstrations.

See [recovery and safe setup checks](docs/setup-windows.md#restore-the-renewal-launchers).
OAuth files, database passwords and saved grants are private and must be restored separately.

## Before live use

Read the [privacy notice](docs/privacy.md), [Google setup](docs/google-cloud-setup.md) and
[distribution limits](docs/oauth-scope-review.md). See the [Windows and live evidence](docs/evidence/solo-acceptance.md).
