# Online lobby live with fake AC — run PID 20396 (2026-11-28)

Timeline (all with shim in place, real EAC service never started):

1. Title: `GetAntiCheatClientInterface` called → fake handle returned. **No EAC dialog**
   (previously: dialog with OK blocking online).
2. Intro → autosave dialog → in-world.
3. Title screen shows **"Connecting to the XENOVERSE server…"** — completes without error.
4. **"You got a login bonus! (18/28)" — TP Medal ×10, next: Four-Star Dragon Ball** → the
   server authenticated the account and served a reward. EOS session is fully functional.
5. Shim log then records:
   `OVERRIDE BeginSession(h=00007FFC2D9BBBA0, api=3, mode=?) -> 0 (EOS_Success)`
   — the game called AC `BeginSession` on our fake handle (ApiVersion 3 =
   `EOS_AntiCheatClient_BeginSessionOptions003`) and accepted `EOS_Success`.
   (The logged `mode` comes from an offset guess — 1.14-era header has `ProductUserId`
   inline (32 bytes) so Mode is at +36, not +24; logging-only issue, no effect.)
6. **Lobby Menu** (pause): players **GimmeThatW** + **SuperDangelo** (host = user's account),
   voice-chat mic icons, **"To Next Level 199"** countdown, TP 395,280,362.
   Screenshot: `captures/screenshot_online_scene_host_superdangelo.png`
   (earlier shot of the two players in the lobby area) and pause-menu capture in the GUI.
7. Network (Established, from the game process):
   - `104.18.124.108:443` (Cloudflare — Epic EOS edge)
   - `35.238.133.43:34001`, `35.239.64.205:34211` (GCP — EOS data/relay endpoints)
   → real EOS online traffic flowing through the un-touched (forwarded) parts of the SDK.

## Interpretation

- Client-side AC gates (dialog + BeginSession) are satisfied by the shim with zero EAC.
- EOS account/session/relay all work; the server served login-bonus data.
- **The open test:** when the countdown hits 0 and the match actually starts, server-side
  anti-cheat/attestation (if any beyond what already passed) would show up as a kick, a
  match-join error, or an AC-related notification. The shim logs every AC-surface call, so any
  server handshake through the AC client (RegisterPeer / ReceiveMessageFromServer /
  PollStatus / ProtectMessage) will be captured.

## Open questions (user)

- Is **GimmeThatW** a friend / second account of the user (deliberate lobby), and should the
  match be allowed to start so we can observe server-side behavior live?
