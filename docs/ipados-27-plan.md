# iPadOS 27 bring-up plan (branch `ipados-27-bringup`)

Status: **planning only.** Nothing here has been built or booted. The iPadOS 17.7.11 route stays on
`fix/owner-root-lock-diagnostics`, and the macOS 27.3 route is on `macos-27.3-bringup`.

## Decision

- Owner request (2026-12-01): work on iPadOS. Read as the 27 line, following the earlier "换成27".
- The iPadOS 27 template comes from UniXNU's own profile `profiles/os/ipados-27.0.1-24A446` at `d830d23b`,
  not from a new choice. UniXNU's profile uses `iPad17,3`, not the iPad8,9 I suggested before.
- Reference: `lenzhang/UniXNU-xiaomipad8pro` at `5ba8df8` (macOS 27.3, booted from disk). No LICENSE, so read-only.

## Template IPSW

| Field | Value |
| --- | --- |
| Product | `iPad17,3` (J820AP, device class `j820ap`, chip 33090, board id 12) |
| Version / build | iPadOS 27.0.1 / 24A446 |
| URL | `https://updates.cdn-apple.com/2026FallFCS/6074e110-d48d-40c2-b0e8-b611520941a3/iPad17,1,iPad17,2,iPad17,3,iPad17,4_27.0.1_24A446_Restore.ipsw` (HTTP 200, 11,654,176,243 bytes) |
| Signing | not checked: ipsw.me was unreachable during this session |
| SHA-256 | not recorded yet |

## Pins (shared with the macOS branch; all checked to exist)

| Piece | Pin |
| --- | --- |
| UniXNU core | `d830d23b` |
| XNU | `xnu-12377.121.6` = `ac9718fb` (public Apple tag) |
| trust cache tools | `xnu-8796.101.5` |
| SoC layer (sm8750) | `feaa135d` |
| piano-uefi | `31545f9` |
| Mu-Silicium / DarwinBoot / uefi-sheng | `e51cd877` / `8544957e` / `66421cb7` |

## Gaps, in order

1. **Start from zero on device.** The 17.7.11 work (UFS root window, `lock_rw` shortcut, `root-unverified`) does not
   carry over. The 27 profile has its own prelink regression policy and `early_security_init`.
2. **Root and sealing.** The 27.0.1 image is sealed (SSV). Expect the same `bsd_init` root-auth gate and decide
   how to handle it. Do not reuse the 17.7.11 short-circuit without checking.
3. **Storage window.** The ShengUfs driver is the same SoC, but the ipados window offsets and the root layout must
   be re-derived for the 27.0.1 image.
4. **Download and disk.** The IPSW is 11.65 GB. Confirm disk space on the build host before fetching.
5. **Build host.** UniXNU needs macOS. The machine is still open (see the macOS branch).
6. **Verification.** Until a device is connected, only CI builds count; anything not run on the device is candidate.
