# The Order 1886 US 1.02 depth of field

The console copy on 2026-12-25 is [CUSA00785.xml](CUSA00785.xml). It preserves all ten parent entries and adds **Disable depth of field** (60f6154b). The original is backed up on the PS5 as CUSA00785.xml.20261225-023129.bak. To restore the effect, disable that one switch with the game closed and relaunch.

Run `python dof/build.py '/mnt/games3/PS4 Roms/CUSA00785-patch/eboot.bin'` from the parent folder after rebuilding the base XML. This only generates the local file. The builder checks the US executable, both render-pass labels, the branch locations and overlap. The enabled path at 0x10a49d0 now jumps to the disabled pass at 0x10a49e1. The console retained the 1440p 16:9 60fps and motion blur switches. Visual verification pending.
