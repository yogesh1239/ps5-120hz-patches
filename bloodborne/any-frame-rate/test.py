"""Runs the patched code natively (x86-64 Linux, gcc). Run: python3 test.py <eboot.bin>"""
import os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import test_patches as t  # also checks the whole patch file

with tempfile.TemporaryDirectory() as d:
    subprocess.run(["gcc", "-O1", "-w", "-o", d + "/run", here + "/run.c", "-lm"], check=True)
    img = bytearray(0x5ad4000 - t.BASE)
    for start, fend, _, off in t.segs:
        img[start - t.BASE:fend - t.BASE] = t.data[off:off + fend - start]
    for a, b in t.patches["Any Frame Rate up to 120 (120 Hz + VRR)"].items():
        img[a - t.BASE] = b
    open(d + "/img", "wb").write(img)
    sys.exit(subprocess.run([d + "/run", "any", d + "/img"]).returncode)
