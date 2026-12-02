# UniXNU for the Xiaomi Pad 8 Pro (piano)

| | |
| --- | --- |
| What | [UniXNU](https://github.com/UniXNU/UniXNU) device repository: runs iPadOS on the Pad 8 Pro (SM8750) |
| Goes | Next to a `UniXNU` checkout, as `-D ../android_device_xiaomi_piano-unixnu` |
| Comes from | The UniXNU device template, with the SM8750 support of the OnePlus 13T port ([UniXNU-sm8750-common](https://github.com/IssacL04/UniXNU-sm8750-common)) |
| Firmware | A Mu-Silicium based UEFI build; run its `tools/setup-deps.sh`, then build with `--uefi` pointing at its `deps/Mu-Silicium` (see `[firmware]` in `board.toml`) |
| OS | iPadOS 27.0.1 (24A446), kernel diagnostic bring-up |

## State

The iPadOS 17.7.11 device baseline reads UFS/GPT and mounts APFS root
`04769D26`, then stops at a post-mount RW-lock assertion. That work remains
on `fix/owner-root-lock-diagnostics`.

This branch targets iPadOS 27.0.1. IPSW discovery confirmed kernelcache,
the System volume UUID and both original trust caches. The first payload
job builds an arm64e kernel, fileset prelink and FAT16 payload. It is a
**kernel diagnostic**, without the k27 storage/PMGR/display/HID adapters
or a Data seed; it cannot yet mount the installed root or start launchd.
See [the bring-up record](porting.toml) and [27 plan](docs/ipados-27-plan.md).

## Build

Needs macOS with Xcode. From the UniXNU checkout:

```sh
./unixnu defconfig piano27_payload_defconfig -D ../android_device_xiaomi_piano-unixnu --os 27
./unixnu fetch -D ../android_device_xiaomi_piano-unixnu --os 27
./unixnu build kernel
# Bundle the original StaticTrustCache and Cryptex1,SystemTrustCache, in that
# order, with scripts/bundle-ipsw-trust.py (see the package workflow).
./unixnu build payload --trust-cache out/trust/24A446.bundle
```

Run `package-bare-metal.yml` with `os=27`, `jobs=4` for this diagnostic.
It publishes `piano-ipados-27-payload-diagnostic`, including compiler logs.
A compatible k27 firmware/boot image and root installation are later steps.
See [Build and boot](https://unixnu.com/building).
