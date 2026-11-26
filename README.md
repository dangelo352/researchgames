# researchgames

Private research repo: making **Dragon Ball Xenoverse 2 (DBXV2) playable with mods ONLINE**.

## Active workline: fake-EAC / EOS-AC-client bypass (2026-11-28)

**Goal:** launch DBXV2 *without* real Easy Anti-Cheat (EAC) while still being allowed into
multiplayer. The game's gate is a title-screen dialog:

> "The game was started without EAC. Multiplayer matches will not be possible."

**Status: root cause fully mapped. Next step is a DLL shim at the EOS SDK boundary.**

### Evidence chain

1. **Direct launch** (`bin\DBXV2.exe` from the bin dir, EAC service left Stopped) reaches the
   title screen in ~20–30 s and then shows the dialog above. The title screen is
   **gamepad-only** (keyboard/mouse ignored); a ViGEm virtual X360 pad daemon
   (`scripts/xv2_pad_daemon.py`) drives it — pressing any button advances to the dialog.
2. **Instrumented 60 s relaunch** (`captures/spawn_log_20261128.txt`): the game spawns **no**
   EAC process and the `EasyAntiCheat_EOS` service stays Stopped. The EAC-absence decision is
   made **inside the game process** — via the **EOS SDK Anti-Cheat Client API** (delay-imported
   by name; dormant when offline).
3. **Delay-import block** (live, `captures/eac_block_dump_live.txt`): 38 ASCII names at live RVA
   `0x146a000–0x146a4e6` — 4× OodleNetwork1UDP, BCryptGenRandom, 30× `EOS_*` including 13 AC
   client functions + `EOS_Platform_GetAntiCheatClientInterface`.
4. **Dialog strings** live at RVA `0x1582f8a` (UTF-16, duplicate `0x1583f8a`), 0 absolute
   xrefs — localization-keyed, not a simple call-site patch target.
5. **Real `EOSSDK-Win64-Shipping.dll`** (668 exports, `captures/eos_exports.txt`): all AC client
   functions are **thin vtable dispatchers** (`*Client → S; S[0] = vtable; jmp [vtable+offset]`):
   - `+0x10` AddNotifyMessageToPeer, `+0x20` AddNotifyMessageToServer,
     `+0x30` AddNotifyPeerAuthStatusChanged, `+0x40` AddNotifyClientIntegrityViolated,
     `+0x50` BeginSession, `+0x58` EndSession,
     `+0x98` RegisterPeer, `+0xa0` UnregisterPeer, `+0xa8` ReceiveMessageFromPeer
   (`captures/eos_ac_disasm.txt`). Null Client/Opts → return `0xa`.
   `EOS_Platform_GetAntiCheatClientInterface` in this SDK build only logs + returns 0
   (the interface is constructed only when the platform is created with AC enabled).

### Plan (next step)

- **Shim DLL** named `EOSSDK-Win64-Shipping.dll` (real one renamed alongside, e.g.
  `EOSSDK-Win64-Real.dll`): LoadLibrary the real DLL, forward **all 668 exports** by name
  (generic 4-arg x64 forwarders), override the AC surface:
  - `EOS_Platform_GetAntiCheatClientInterface` → return a pointer to a fake struct whose vtable
    points at our fakes at the offsets above (other slots forward to the real vtable).
  - `BeginSession` → fill the result struct (layout extracted from the *real* BeginSession vtable
    target) and fire the game's callback with success once.
  - `AddNotify*`/`RemoveNotify*`/`RegisterPeer`/`UnregisterPeer`/`ReceiveMessageFromPeer`/
    `PollStatus` → benign success codes; optionally fire `PeerAuthStatusChanged(authed)` for
    registered peers so peers pass auth.
- **Test:** relaunch with shim → dialog must be gone → then user-gated attempt at the online
  menu path (record dialog/kick/hang; before/after diff of modules, threads, network).
- **Risk:** if EOS **server-side** attestation (cloud-signed) rejects at match-join, that's the
  next failure point to chase — not pre-assumed.

### Open items (this round)

- Locate the real AC-client C++ vtable in the EOS DLL (11 624 16+-run candidates; xref filter
  returned 0 — the constructor may store the vptr by a non-LEA path or the object may be
  built at platform-create time). Dump the interface struct global and/or the real
  `BeginSession` implementation to get callback-data field offsets + the success enum value.

### Layout

- `notes/` — evidence notes (this file's details)
- `scripts/` — Python tooling (live memory, on-disk PE analysis, pad daemon)
- `captures/` — raw evidence dumps (spawn log, export maps, disassembly, vtable candidates)
