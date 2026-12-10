# Aven Link Specification

## Goal

Aven Link is a native Android companion that connects to the existing Aven Core
over localhost or a user-approved local network. It provides battery/charging,
RAM, media state and Aven-to-Aven messages without requiring the Termux:API
helper APK.

## Scope

- Android companion name: `Aven Link`.
- Device names always use the Aven prefix: `Aven Telefon`, `Aven PC`, or
  `Aven Tablet`.
- Aven Core remains the Python/Termux application in this repository.
- Aven Link uses Android APIs for battery, charging, memory and local media.
- Chat messages are Aven messages between paired clients; SMS, WhatsApp and
  other third-party messages are out of scope.
- Pairing is explicit and local. The core keeps the existing token requirement
  for non-loopback addresses; no cloud server is introduced.
- The repository includes clone, build, install and first-pairing instructions.

## Protocol

The link protocol is JSON over the existing Aven HTTP server:

- `GET /api/link/health`: protocol version and core identity.
- `POST /api/link/register`: device id, display name and capabilities.
- `POST /api/link/status`: battery, charging, RAM and media snapshot.
- `GET /api/link/status`: latest paired-device snapshot.
- `POST /api/link/message`: send text to Aven Core and receive the Aven reply.
- `POST /api/link/command`: queue one allowlisted media command for a device.
- `GET /api/link/commands`: fetch queued media commands for a device.
- `POST /api/link/commands/result`: acknowledge a media command.

Every non-loopback request requires `X-Aven-Token`. Payloads are bounded,
validated JSON objects and unknown fields are ignored. The core must never
execute arbitrary shell text received from the companion.

## Android behavior

- `BatteryManager` supplies percentage and charging state.
- `ActivityManager.MemoryInfo` supplies total and available RAM.
- `MediaStore` lists local audio files after the user grants audio access.
- Aven Link owns its playback session for selected local tracks; it does not
  rely on Termux:API or a root/Magisk module.
- A foreground connection service is used only while the user enables the link;
  it shows an Android notification and stops cleanly when disconnected.
- If pairing or permissions are missing, the UI reports the exact next action
  and Aven Core remains usable in terminal mode.

## Non-goals

- No root access, system partition changes or silent APK installation.
- No public internet relay or account service.
- No SMS/WhatsApp integration in the first version.
- No claim that Android restricted data can be read without user permission.
