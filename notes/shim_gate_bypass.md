# Shim Gate Bypass — Round: shim built, deployed, verified (PID 20396)

## Result
The "The game was started without EAC. Multiplayer matches will not be possible." title dialog
**no longer appears**. The game (with the shim in place, and the real EAC service never started)
advanced from the title straight into the intro cutscene (Kame House / Golden Frieza scene,
"First, firing a Kamehameha within the city limits is prohibited.").

## Evidence
1. `captures\eos_shim_log_run1.txt` — shim log from the run:
   - `LoadLibraryA(EOSSDK-Win64-Real.dll) = 00007FFBAD5C0000` (real SDK loaded by shim)
   - `ready, 668 exports resolved`
   - `OVERRIDE GetAntiCheatClientInterface(00000295FEE53170) -> 00007FFC2D9BBBA0 (fake)`
     → the game **does** call `EOS_Platform_GetAntiCheatClientInterface` with its live platform
     handle; in the stock DLL this returns NULL in this build (interface object only constructed
     when the platform is created with AC enabled), which is the most consistent explanation of
     the original dialog: `NULL -> dialog`.
   - No `BeginSession` call yet — the gate does not require a session begin at title; it is
     satisfied at interface fetch.
2. `captures\modules_run1.txt` — process modules: both `EOSSDK-Win64-Shipping.dll` (shim) and
   `EOSSDK-Win64-Real.dll` (real) are loaded in the game; 122 modules total.
3. `sc query EasyAntiCheat_EOS` → `STATE: 1 STOPPED` — the real EAC service was never started;
   no EAC process exists.
4. `captures\screenshot_ingame_noeac.png` — game in-world, no dialog.

## Deployment (reversible)
- `bin\EOSSDK-Win64-Real.dll`      = original EOS SDK (renamed)
- `bin\backup\EOSSDK-Win64-Shipping.dll.orig` = untouched backup of the original
- `bin\EOSSDK-Win64-Shipping.dll`  = our shim (hash-verified against build output)
- Rollback: delete the shim, restore the backup as `EOSSDK-Win64-Shipping.dll`.

## Open question (next round)
Server-side EOS/anti-cheat attestation at match-join: in-game AC status faking only covers the
client-side gate. Entering the online menu (EOS login with the user's Epic account) and joining a
match is the next test; a server-side rejection would appear as a kick or an online-only error
after the gate. The shim logs every AC-surface call, so any server handshake through the AC
client (ProtectMessage / ReceiveMessageFromServer etc.) will be visible in the log.
