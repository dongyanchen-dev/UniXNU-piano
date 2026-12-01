# The reference's UFS block layer, read end to end (reference only, not copied)

Source: `superboyyy/hakios-arm64e-dada`, `base/xnu/files/bsd/dev/redwood_ufs.c` (1619 lines, read in full) and
the handshake in `redwood_ufshc.c`. Read only; nothing here is taken into this repository.

## 1. The main idea: the kernel does not drive the storage by default

- The block layer has no UFS driver. Qualcomm's UFSDxe in UEFI brings the controller up and stays resident.
- The loader (xnuloader, running in UEFI on core 0) serves the kernel: the kernel writes a request into a shared
  page, and core 0 performs `ReadBlocks` into a shared buffer and writes back an answer.
- So the default read path never touches the controller from the kernel. That is why it works on this phone.
- The kernel's own UFS driver (`ufs_native=1`) is an optional second path, described in section 4.

## 2. The shared page (the "mailbox")

- Magic `"RDWBLOCK"`, version 3, `size` checked against the struct. The kernel refuses any other layout.
- Partition table: up to 160 entries, each with `name`, `block_size`, `blocks`, `start_lba`, `unit`, `lun`, `flags`.
  A whole logical unit is an entry with `BLOCK_PART_UNIT` set. Partitions are named as the GPT has them.
- Request and answer: the kernel writes `ask` (part, lba, count, op, sequence number), then the sequence number last
  (with `dmb`). The loader writes `answer` with the same sequence number, a status, counters and its own clock.
- The kernel spins for about 2 ms, then sleeps 1 ms at a time. After 20 s with no answer it marks the storage dead
  and returns `EIO` for every later request.
- Data buffer: one bufferful of memory the loader fills. The kernel maps it cacheable, cleans and invalidates it around
  each copy.

## 3. How the block devices are built

- One block device (`ufs_NAME`) and one character device (`rufs_NAME`) per GPT partition. Units are not exposed.
- Block devices refuse writes in the strategy routine and at open (`FWRITE` is refused).
- Reads are split to the buffer size. Partial blocks are read whole into a bounce buffer and copied out.
- A `ufs_lock` mutex serialises requests. The mailbox is never used while the kernel's own list is in the controller.
- Counters are published as `kern.redwood.*` sysctls (requests, errors, bytes, wait and copy time).

## 4. The optional kernel driver, and how it proves itself

- With `ufs_native=1` the kernel swaps its own transfer list into the controller (section 1 of
  `ufs-handoff-compare.md`) and reads LUN by LUN.
- It maps units to LUNs by reading each unit's GPT header both ways (through the loader and through its own driver),
  and only accepts a unit when the two match. Any mismatch means "not used".
- `ufs_native_check=1` compares, byte for byte, through both paths: every unit's GPT (primary and backup), the
  partitions that are images of the firmware (bluetooth, abl, aop, xbl, tz, hyp, dsp, modem, with an FNV hash),
  the first 8 MB of `super`, and in `darwin` 32 spread megabytes, 256 scattered blocks and 32 unaligned pieces.
- If one native read fails, the kernel turns the native path off for the rest of the run and reads through the
  loader. This is the fallback that matters most.

## 5. Writes (one partition, tightly bounded)

- Only `darwin` takes writes, and only with `ufs_write=1` on both the kernel and the loader command lines.
- The kernel accepts `darwin` only if it matches what the loader offers: index, not a whole unit, first logical unit,
  start LBA 25374720, 5242875 blocks, 4096-byte blocks. Anything else means "no write will be asked for".
- Writes start at block 2042368. Everything before it (the iOS volume and two cryptexes) is refused in the kernel,
  and the loader refuses the same bounds on its own side and reads each write back before it answers.
- One writer at a time: a claim sysctl (`kern.redwood.var_busy`) by process number, with a takeover if the holder is
  gone. The writer must hold the claim, or it gets `EPERM`.
- A hand-shake at the end of a run (`kern.redwood.var_save`) asks a saver for the data volume and waits up to 20 s.

## 6. What this means for our ShengUfs work

| Question | Reference's answer | Our state |
| --- | --- | --- |
| Does the kernel need to touch the controller to read the root? | No. By default it asks the firmware to read. | Yes: ShengUfs drives the controller, and the link is not up after handoff (`pmc ok=0 gear 0/0 lanes 0/0`). |
| What is the safe fallback? | The firmware's read path, always there. | None. The kernel panics instead. |
| How are partitions found? | The loader parses the GPT and publishes names and LBAs. | The window is fixed (`native-ufs-window-lba=55778816`, `blocks=2290688`), set by hand. |
| How are reads proven? | The native path is compared against the firmware's reads, byte for byte. | Not compared. |
| How are writes guarded? | Bounds and GUIDs on both sides, read-back, a single writer. | Not applicable yet (we only read). |

## 7. Practical takeaways (to check, not yet done)

1. The firmware read path is the cheapest route to the ipados window on this phone. The piano firmware's UFSDxe
   already installs DiskIo handles (noted in our `porting.toml`), so a block mailbox in our UEFI would avoid the
   controller problem completely. We would need to write that loader side ourselves: UniXNU's indexed code
   (search) has no such page, only `ReadBlocks` in its own UEFI code (`package/UniXNUPkg/Library/UniXNULib/Slice.c`).
2. If we keep ShengUfs, the fallback in section 4 and the link gate in `ufs-handoff-compare.md` are the first things
   to add.
3. The read-back check (`ufs_native_check`) is a good model for proving our window reads: compare the GPT and the
   window against the firmware's own reads before trusting them.

Nothing here has been run on the device. These are plan items.
