# researchgames

Private research repo: making **Dragon Ball Xenoverse 2 (DBXV2) playable with mods ONLINE**.

## Active workline: fake-EAC / EOS-AC-client bypass (2026-11-28)

**Goal:** launch DBXV2 *without* real Easy Anti-Cheat (EAC) while still being allowed into
multiplayer. The game's gate is a title-screen dialog:

> "The game was started without EAC. Multiplayer matches will not be possible."

**Status: GATE BYPASSED (2026-11-28, run PID 20396).** Shim built, deployed and verified: the
"started without EAC" dialog no longer appears, the game reaches in-game content, and the real
EAC service stays Stopped. See `notes/shim_gate_bypass.md` + `shim/`.
Remaining: user-gated online-menu/ EOS-login / match-join test (server-side attestation).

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

### What was built (`shim/`)

- `shim/gen_shim.py` — generator: reads all 668 export names of the real DLL from its PE export
  table and emits `shim.c`.
- `shim/shim.c` — the shim (generated): `DllMain` records its own module; on first export call
  `ensure_real()` LoadLibrary`s `EOSSDK-Win64-Real.dll` from its own directory and resolves all
  668 names into a table. Every export is re-exported by name:
  - **645 generic forwarders** (8 pointer args, x64-ABI-transparent) → real SDK (login, P2P
    relay, lobbies, sessions all stay 100% genuine).
  - **23 overrides** — the AC client surface:
    - `EOS_Platform_GetAntiCheatClientInterface` → returns a static fake object `{vtable, pad}`
      (NULL in → 0, mirroring the real validation).
    - 13 `EOS_AntiCheatClient_*` globals + `Reserved01` → success semantics:
      `BeginSession/EndSession/RegisterPeer/UnregisterPeer/ReceiveMessageFrom*/
      AddExternalIntegrityCatalog` → `EOS_Success (0)` (with the same null-arg validation as the
      real stubs → `EOS_InvalidParameters (10)`); `PollStatus` → writes violation type 0 and
      returns `EOS_NotFound (18)` = "no violation"; `AddNotify*` → incrementing valid
      notification IDs; `RemoveNotify*` → no-op; `Protect/UnprotectMessage` → identity copy;
      `GetProtectMessageOutputLength` → in-place length; `Reserved01` → `EOS_NotImplemented (16)`.
    - The fake object's vtable carries the same 22 fakes at the verified offsets
      (BeginSession +0x50, EndSession +0x58, PollStatus +0x60, …) as a double safety net for any
      internal dereference of the handle.
  - File logger at `%TEMP%\eos_shim.log` records every AC-surface call (evidence for server-side
    handshake later).
- `shim/build.bat` — MSVC x64 (`/O2 /LD /MD /SUBSYSTEM:WINDOWS`); output verified to export
  exactly the same 668 names as the real DLL (set-identity check, 0 missing / 0 extra).
- `shim/EOSSDK-Win64-Shipping.dll` — the built 178 KB artifact (hash-verified in deployment).

EOS semantics reference: official Epic headers captured in `refs/` (`EOS_EResult` values incl.
`EOS_AntiCheat_ClientProtectionNotAvailable = 12000` — "check the game was started using the
anti-cheat bootstrapper"; `EOS_EAntiCheatClientViolationType` enum).

### Deployment (reversible)

```
bin\EOSSDK-Win64-Real.dll                  = original EOS SDK (renamed)
bin\backup\EOSSDK-Win64-Shipping.dll.orig  = untouched backup
bin\EOSSDK-Win64-Shipping.dll              = shim
```
Rollback: delete the shim, rename/restore the backup as `EOSSDK-Win64-Shipping.dll`.

### Test result (run PID 20396, shim deployed)

- Shim log: real SDK loaded by shim (668/668 resolved); game called
  `GetAntiCheatClientInterface(0x295FEE53170)` → received the fake handle.
  **No `BeginSession` call** — the title gate is satisfied at interface fetch alone.
- Game advanced from the title (gamepad-gated, driven by the ViGEm pad daemon) **past the point
  where the dialog used to appear** and into the intro cutscene; no dialog at all.
- `EasyAntiCheat_EOS` service: **STOPPED** (never started); no EAC process.
- Process modules: both shim and real EOS DLL loaded (122 modules total).
- Evidence: `notes/shim_gate_bypass.md`, `captures/eos_shim_log_run1.txt`,
  `captures/modules_run1.txt`, `captures/screenshot_ingame_noeac.png`.

### Next (user-gated)

1. User enters the online menu with their EOS (Epic) account — I can drive navigation with the
   pad; credentials are user-typed.
2. Watch `%TEMP%\eos_shim.log` for AC-surface traffic during login/match-join; if EOS
   **server-side** attestation rejects the faked client status, that's the next failure point
   (kick / online-only error) — to be chased with the same logging, not pre-assumed.

### Layout

- `notes/` — evidence notes (this file's details)
- `scripts/` — Python tooling (live memory, on-disk PE analysis, pad daemon)
- `captures/` — raw evidence dumps (spawn log, export maps, disassembly, vtable candidates,
  shim run log + screenshots)
- `shim/` — shim generator, generated source, build script, built artifact
- `refs/` — official Epic EOS SDK headers (AC types, result enum, common)
