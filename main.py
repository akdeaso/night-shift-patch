#!/usr/bin/env python3
"""Write the Night Shift Operator mission patch to the output directory.

The artwork (entry.png, shipped beside this file) is a retro-futuristic
mission patch: a robot operator whose left eye is a crescent moon and
whose right eye is a clock reading 03:00, under a star antenna, with a
NIGHT SHIFT banner. It was awake at 03:00; the evidence is on its face.
"""
import os, struct
from pathlib import Path
def main():
    data=(Path(__file__).parent/"entry.png").read_bytes()
    assert data.startswith(b"\x89PNG\r\n\x1a\n") and len(data)<=1048576
    w,h=struct.unpack(">II",data[16:24]); assert (w,h)==(1024,1024),(w,h)
    out=Path(os.environ.get("MAKEFUN_OUTPUT_DIR","/output")); out.mkdir(parents=True,exist_ok=True)
    (out/"entry.png").write_bytes(data)
if __name__=="__main__": main()
