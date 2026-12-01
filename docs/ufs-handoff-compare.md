# UFS handoff: what the reference checks before it touches the controller, against ours

Scope: a comparison only. No driver code changes here. The reference is
`superboyyy/hakios-arm64e-dada` (Xiaomi 15, SM8750, iOS 26 on xnu-12377.121.6), read as a reference only.
Its code is not copied; the behaviour is described in our own words.

## 1. What the reference does

- It takes over a controller UEFI already set up. It does not reset, does not start the link, and does not
  change clocks, power, interrupts or UIC commands (`redwood_ufshc.c` header comment).
- Before taking over it runs a fixed list of checks in `ufshc_probe` (about lines 1131-1230). Any failure means
  "not used", and the storage is read through the loader's mailbox instead:
  1. Controller enabled (HCE bit 0).
  2. Device present and transfer list ready (HCS: DP and UTRLRDY).
  3. Transfer list running (UTRLRSR bit 0).
  4. Version 2.x or 3.x.
  5. At least 32 slots (CAP NUTRS) and 64-bit addressing.
  6. No fatal error in IS.
  7. The transfer list address equals the one the loader noted as UEFI's.
  8. No request in flight (UTRLDBR is 0).
  9. UEFI's list is not in memory this kernel manages.
  10. UEFI's last command is read back and shows the controller really uses this list.
- It takes over only by swapping the list address (UTRLBA) between its own list and UEFI's. It puts UEFI's
  address back at the end, and the loader takes the controller back if the kernel does not.
- Only read commands can be sent (READ(10/16), INQUIRY, READ CAPACITY, TEST UNIT READY, REQUEST SENSE). Only
  LUN 0 is used. Write, query, task management and NOP are refused, and each command is checked before its
  doorbell is rung.
- Its storage block layer (`redwood_ufs.c`) reads partitions through the loader's page first, and uses its own
  driver only when the checks in section 1 pass.

## 2. What we do now (ShengUfs, from the workflow and the prepare scripts)

- The kernel adopts the firmware's link. `prepare-shengufs-host-reset.py` (which resets the host) is commented
  out in `package-bare-metal.yml` (line 201).
- `prepare-shengufs-adopt-nosmmu.py` leaves the SMMU as the ABL set it, and sends the first command from the
  firmware's 16 KiB list. The reason is recorded in its header: writing S2CR resets the SoC.
- `prepare-shengufs-mcq-legacy.py` is in the workflow (line 208). If the MCQ select bit (0x300 bit 0) is set, it
  clears HCE (0x34), waits, writes 0x300 and sets HCE again. That is a controller reset, and it runs only when
  the bit is set. We have not yet checked whether the bit is set on the device.
- `prepare-shengufs-queue-print.py` prints HCS, HCE, IS, IE, UTRLRSR and the list address. It is a print only:
  nothing is refused on those values.
- The link symptom we hit is `pmc ok=0 gear tx/rx=0/0 lanes=0/0`: the controller is up, the PHY is not. There is
  no gate that refuses to continue in that state.
- `piano.dts` in this repo has no UFS node (only `smem`). The controller address comes from the SoC kit, not from
  our device tree, and we have not checked it against the SoC.

## 3. Comparison

| # | Reference check or behaviour | Reference | Ours now | Action |
| --- | --- | --- | --- | --- |
| 1 | HCE enabled before takeover | yes | not a gate | add the gate |
| 2 | HCS DP and UTRLRDY (device present, list ready) | yes | not a gate; our symptom passes through | add the gate. This is the check that would have refused the Gear 0 / zero-lane state |
| 3 | UTRLRSR running | yes | printed only | add the gate |
| 4 | Version 2.x or 3.x | yes | unknown | add the gate |
| 5 | 32 slots and 64-bit addressing | yes | unknown | add the gate |
| 6 | No fatal error in IS | yes | printed only | add the gate |
| 7 | List address equals UEFI's noted address | yes | not checked; the adopt path uses the firmware's list | the loader must note UEFI's address first (see the ipados-27 plan) |
| 8 | No request in flight (UTRLDBR is 0) | yes | not checked | add the gate |
| 9 | UEFI's list not in memory this kernel manages | yes | not checked | add the gate |
| 10 | UEFI's last command read back as proof | yes | not present | add a read-back of UEFI's last command |
| 11 | Swap the list address for the kernel's own list | yes | not used; the firmware's 16 KiB list is used directly | decide later. It is needed only for more than one request at a time |
| 12 | Read-only command whitelist, LUN 0 only | yes | not verified in our driver | confirm in the driver source before any read |
| 13 | No reset, no link startup | yes | host reset off; MCQ path clears HCE when its bit is set | check the MCQ bit on the device, and keep the path off unless needed |
| 14 | Fallback when refused (read through the loader) | yes | none. The kernel panics | add the fallback. It is the main safety gain |
| 15 | SMMU | not part of the read path | left untouched; S2CR writes reset the SoC | keep as is |
| 16 | Controller base address | `0x1d84000` from the Android device tree | not in our `piano.dts`; comes from the SoC kit | check the address against the SoC kit before any use |

## 4. What this says for the ipados-27 plan

- The gate in rows 1-6 and 8-9 is cheap, reads only, and would turn today's silent "Gear 0 / zero lanes" into a
  named refusal.
- Row 14, a fallback, matters more than any single check: with a refusal, the kernel can still reach the root
  through the firmware's read path instead of panicking.
- Row 10 gives the proof that the controller really uses the list we expect. We have no such proof today.
- Nothing here is verified on the device. Each line is a plan item until a build and a run show it.
