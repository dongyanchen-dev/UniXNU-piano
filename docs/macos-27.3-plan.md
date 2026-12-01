# macOS 27.3 bring-up plan (branch `macos-27.3-bringup`)

Status: **planning only.** Nothing here has been built or booted on the device. The iPadOS 17.7.11 route
(`fix/owner-root-lock-diagnostics`) is kept as-is; this branch starts the macOS 27.3 route.

## Decision

- Owner choice (2026-12-01): move to the 27 line, macOS 27.3 first, iPadOS 27 later.
- Reference: `lenzhang/UniXNU-xiaomipad8pro` at `5ba8df8`, which already boots macOS 27.3 from disk on this
  device. That repository has **no LICENSE**, so it is read as a reference only. Do not copy its code.

## Pins (each one checked to exist)

| Piece | Pin | Source |
| --- | --- | --- |
| UniXNU core (CLI, profiles) | `d830d23b` | `UniXNU/UniXNU`, profile `profiles/os/macos-27.3-26C5035r` |
| XNU kernel | `xnu-12377.121.6` = `ac9718fb` | `apple-oss-distributions/xnu` (public tag) |
| trust cache tools | `xnu-8796.101.5` | `apple-oss-distributions/xnu` |
| SoC layer (sm8750) | `feaa135d` | `IssacL04/UniXNU-sm8750-common` (same as the iPadOS route) |
| piano-uefi (pianoPkg) | `31545f9` | `xiaomi-pad-8-pro-development/android_device_xiaomi_piano-uefi`, branch `unixnu` |
| Mu-Silicium | `e51cd877` | `Project-Silicium/Mu-Silicium` |
| DarwinBoot | `8544957e` | `UniXNU/DarwinBoot` |
| uefi-sheng (BootShim) | `66421cb7` | `UniXNU/uefi-sheng` |
| ArmDTPlatform | `e8bd8d5d` | `UniXNU/ArmDTPlatform` (pin from the reference's `unixnu.lock`, not yet checked against UniXNU core) |

## Target OS

- Product `Mac17,11`, board `K114cAP`, chip `24656`, board id `4`, device class `k114cap`.
- Arch `arm64e`, target `macosx`, kernelcache `kernelcache.release.mac17j`.
- IPSW: `UniversalMac_27.3_26C5035r_Restore.ipsw`. The CDN URL is listed in UniXNU's profile and returns HTTP 200.
  ipsw.me lists only 27.2 and 27.2.1 for this identifier. The SHA-256 of the 27.3 image is not recorded yet.

## Gaps, in order

1. **Build host.** UniXNU needs macOS (Homebrew openssl, Apple toolchain). The choice of machine is still open.
2. **Kernel.** Start from `xnu-12377.121.6` with UniXNU's `patches/xnu-12377` series. Re-derive the native
   patches (the reference's `patches/k27` 0053–0076 is macOS-specific). Use the reference only to see which
   behaviours they needed.
3. **ADT / identity.** Re-derive the Mac17,11 ADT from the reference's `configs/k273-adt.toml`.
4. **Drivers.** The SoC layer is shared (same pin). The piano drivers in the reference's `package/` are read-only
   references.
5. **Verification.** Until a device is connected, only CI builds count. Anything not run on the device is recorded
   as candidate.
