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

## Discovery results (run 46614869129, 2026-12-01, macos-26, on 68e6db7)

| Item | Value | Status |
| --- | --- | --- |
| IPSW | iPad17,3 27.0.1 (24A446), fetched, 11.65 GB | fetched on the runner |
| `KernelCache` (`kernelcache.decompressed`) | `38e6d9fa5f789b8228f4617ef4c6d2a3fd8ab564abdc9b62920f1db53fc1780a` | matches the UniXNU profile pin; now in `board.toml` |
| `DeviceTree.j820ap.im4p` | `ffdbcd7481ed11069ee6cdb0f8322894c0ec7c49bdedae04b632752047015b90` | recorded, not pinned yet |
| trust cache `043-68950-668.dmg.aea.trustcache` | `dc3642e0b44bcb3912126b19770cffcf07b9fb40f7196df32d54bb54acc0550a` | which role (static or cryptex) is not yet known |
| trust cache `043-69086-713.dmg.aea.trustcache` | `34d6186ffd6278b66ac06c9b86961ba3dd195bd120ce2b8278c0f89d48eda7db` | which role is not yet known |
| Root APFS volume UUID | not read | the `OS` component is not in the fetch list yet |

Still open for `board.toml`: `trust_cache_sha256` (still the 17.7.11 value `7416ca4f…`) and `root_match_volume_uuid`
(still the 17.7.11 value `04769D26…`). Next: read BuildManifest to map the two trust caches to their roles, add `OS` to
the fetch list, and read the root volume UUID from it.
