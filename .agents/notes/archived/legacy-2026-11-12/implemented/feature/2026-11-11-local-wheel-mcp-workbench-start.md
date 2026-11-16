# Agent Note: Local wheel starts the workbench through MCP

Status: Implemented

## Problem

The wheel provided both the MCP command and the browser workbench. A new client still needed a separate workspace initialization and start before it could use either product surface.

## Decision

The wheel can be passed directly to `uvx`. The opt-in MCP entry prepares the selected workspace in the background and exposes its startup state and browser URL to the agent. The entry reuses the existing workbench controls and leaves workspace selection for existing clients in place.

## Alternatives considered

- An npm wrapper would add a second launcher around the same Python runtime.
- Synchronous startup before the MCP handshake would make client connection wait for CPU dependency downloads.

## Consequences

The MCP client can connect during first-run setup. Operations that require the workbench report its preparation or failure state until it is ready. The workbench stays available after the MCP session closes and uses the existing explicit stop command.
