# iPadOS 27 bring-up plan (branch `ipados-27-bringup`)

Status: **kernel/prelink/payload CI diagnostic in preparation.** IPSW/root/trust discovery is verified; no k27 hardware boot is claimed. The iPadOS 17.7.11 route stays on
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

## Trust caches and root volume: what is known (2026-12-01)

From the 27.0.1 (24A446) BuildManifest, read by HTTP range requests from the CDN (identity `0x8142` / `0x0C`, `j820ap`, Erase):

| Manifest key | File | Notes |
| --- | --- | --- |
| `StaticTrustCache` | `Firmware/043-68950-668.dmg.aea.trustcache` | Static cache of the OS image `043-68950-668.dmg.aea` (`OS`). UniXNU's `extract-target-volume.py` uses this key name for the static cache. CI hash `dc3642e0…`. |
| `Cryptex1,SystemTrustCache` | `Firmware/043-69086-713.dmg.aea.trustcache` | Cache of `Cryptex1,SystemOS` (`043-69086-713.dmg.aea`). CI hash `34d6186f…`. |
| `RestoreTrustCache` | `Firmware/043-69915-784.dmg.trustcache` | Restore only, not used by the runtime path. |
| `OS` | `043-68950-668.dmg.aea` | AEA-encrypted. Decrypting needs macOS `/usr/bin/aea` and the key from `ipsw fw aea --key` (see `decrypt_aea` in UniXNU's `ipsw.py`). Now in the fetch list. |

**Trust bundle:** the bundle is built independently by `scripts/bundle-ipsw-trust.py`; it does not depend on a kernel or payload build. The previous claim that it could only be obtained after payload construction was incorrect. Its two version-2 modules are the unchanged IM4P payloads, Static first and SystemTrustCache second.

## Root volume UUID (discovery run 46621669129, success, 2026-12-01)

- Decrypted `OS` image `043-68950-668.dmg.aea` with `/usr/bin/aea` on macOS; sha256 of the plain image `8a12cdad43f8f0d33dadcf01a800a560222baf40c05f71374c460ba57ba3a739`.
- `diskutil apfs list`: the image's container lists its System volume (`disk8s1`, role System) with UUID `2F8E6EED-68D5-4261-B8A3-12571BAA2DD4`. This is the value set as `root_match_volume_uuid` in `board.toml`.
- The 17.7.11 value `04769D26-…` came from the same role of the 17.7.11 OS image (`044-76040-038.dmg`), so the field means the same thing on both lines.
- Caveat: the UUID the kernel matches at mount time is the one on the installed partition. The partition is written from this image by the install step, which is not run yet. If the root fails to match on the device, compare this UUID with the one actually on the partition first.

## Payload diagnostic build (2026-12-02)

- UniXNU stays pinned to `95ad78129203442c3c14c02336303adbddf8d0a3`; the earlier table's `d830d23b` is superseded.
- Original caches independently fetched through HTTP ranges and bundled with UniXNU's script: **88308 bytes**, **3547 + 130 entries**, SHA-256 **`dc655bcb2ddfaea214f9ec83659b3fc8d8b658bafac2b5a004fb4179a25c89bf`**. Now pinned in `board.toml`; CI repeats module and bundle verification.
- `package-bare-metal.yml` dispatch `os=27` selects a separate macOS job, `piano27_payload_defconfig` and `out/piano/ipados-27.0.1-24A446/piano27_payload`. The legacy job no longer runs for this input.
- Build order: sources/IPSW, trust bundle, source kernel and LTO RELEASE comparison kernel, fileset prelink, FAT16 payload. No `--skip-prelink`, owner-trust bypass or runtime source rewriting.
- AMFI address, roots and fileset options follow the 27 profile; chip ID is `0x8142`. Entry-probe panic screen is disabled; it has not been qualified on this kernel.
- This is explicitly a **kernel diagnostic**: no UFS/PMGR/display/HID adapter or Data seed yet. The local prelink policy keeps the official missing/stubbed ceilings unchanged; only the two display/HID adapter branch requirements are excluded from this variant. The full profile policy is required when those adapters are integrated.
- No tablet writes, root installation or new boot image are performed by this job. The 17.7.11 mounted-root evidence does not establish a working 27 root.

## Still open

- CI kernel/prelink/payload result and artifact hashes.
- Port source-storage helpers and signed policies to piano; qualify its UFS handoff rather than assuming old Gear-0 failures are still the current stop. The 17 baseline already reached root mounting.
- Integrate k27 display/HID/PMGR and restore the complete profile regression policy.
- Package compatible firmware/boot image, then perform a RAM boot and capture device evidence.
