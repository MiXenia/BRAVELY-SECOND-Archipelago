from enum import IntFlag, auto
from time import monotonic as t
from dataclasses import dataclass
from typing import Any
from pathlib import Path
import struct, threading, json, sys

# Finding and importing AzaharRPC #
RPC = "AzaharRPC.py"                           # Default Name for the file
PLACES_TO_CHECK = (
    (Path(__file__).resolve().parent,           "Next to this test script"),
    (Path("C:/Program Files/Azahar/scripting"), "Default install location"),
)

es = 0
for folder, explanation in PLACES_TO_CHECK:
    es = max(es, len(explanation))
    if (folder/RPC).is_file():
        sys.path.append(str(folder))
        break
else:
    gallery = "\n".join(f"x -> {explanation:<{es}} :: {folder}" for folder, explanation in PLACES_TO_CHECK)
    sys.exit(f"{RPC} was not found in any expected location:\n{gallery}\nPlease fetch a copy of {RPC} from Azahar's team\nand place it in an expected location\nor edit this script to add the current real location instead.")

from AzaharRPC import AzaharRPC

# Data Storage and Constants #
jobIDs = {
    0: "Freelancer",    1: "Knight",        2: "Black Mage",
    3: "White Mage",    4: "Monk",          5: "Ranger",
    6: "Ninja",         7: "Time Mage",     8: "Swordmaster",
    9: "Pirate",        10: "Dark Knight",  11: "Templar",
    12: "Summoner",     13: "Valkyrie",     14: "Red Mage",
    15: "Thief",        16: "Merchant",     17: "Performer",
    18: "Fencer",       19: "Bishop",       20: "Wizard",
    21: "Charioteer",   22: "Catmancer",    23: "Astrologian",
    24: "Hawkeye",      25: "Patissier",    26: "Exorcist",
    27: "Guardian",     28: "Youkai",       29: "Kaiser"
}

class JOBS(IntFlag):
    FREELANCER  = auto()
    KNIGHT      = auto()
    BLACKMAGE   = auto()
    WHITEMAGE   = auto()
    MONK        = auto()
    RANGER      = auto()
    NINJA       = auto()
    TIMEMAGE    = auto()
    SWORDMASTER = auto()
    PIRATE      = auto()
    DARKNIGHT   = auto()
    TEMPLAR     = auto()
    SUMMONER    = auto()
    VALKYRIE    = auto()
    REDMAGE     = auto()
    THIEF       = auto()
    MERCHANT    = auto()
    PERFORMER   = auto()
    FENCER      = auto()
    BISHOP      = auto()
    WIZARD      = auto()
    CHARIOTEER  = auto()
    CATMANCER   = auto()
    ASTROLOGIAN = auto()
    HAWKEYE     = auto()
    PATISSIER   = auto()
    EXORCIST    = auto()
    GUARDIAN    = auto()
    YOUKAI      = auto()
    KAISER      = auto()
    SKYKNIGHTS  = KNIGHT     | BLACKMAGE   | WHITEMAGE | MONK
    MERCHANTRY  = TIMEMAGE   | THIEF       | MERCHANT
    BLOODROSE   = RANGER     | SUMMONER    | VALKYRIE  | REDMAGE
    BLACKBLADES = NINJA      | SWORDMASTER | PIRATE    | PERFORMER
    COUNCIL     = DARKNIGHT  | TEMPLAR
    DUCHY       = SKYKNIGHTS | MERCHANTRY  | BLOODROSE | BLACKBLADES | COUNCIL
    TRAITORS    = FENCER     | BISHOP
    FAMILIAR    = WIZARD     | CHARIOTEER
    LOVEBIRDS   = HAWKEYE    | PATISSIER
    GRACES      = EXORCIST   | GUARDIAN
    EMPIRE      = TRAITORS   | FAMILIAR    | CATMANCER | LOVEBIRDS   | GRACES  | KAISER
    RULERS      = TEMPLAR    | KAISER
    NEEDSSPELLS = BLACKMAGE  | WHITEMAGE   | TIMEMAGE  | SUMMONER    | REDMAGE | BISHOP | WIZARD | ASTROLOGIAN | YOUKAI
    NEEDSITEMS  = CATMANCER  | PATISSIER

INT_BLACKLIST = {
    33, # party leader x coord
    34, # party leader y coord
    35, # party leader z coord
    36, # party leader rotation
    37, # 'Might Galleon' x coord
    38, # 'Might Galleon' y coord
    39, # 'Might Galleon' z coord
    40, # 'Might Galleon' rotation
#   41, # Rubadub x coord?
#   42, # Rubadub y coord?
#   43, # Rubadub z coord?
#   44, # Rubadub rotation?
    55, # walk distance for encounters?
    56, # number of encounter rolls
    63, # world clock
#   65, # Single-turn streak
    68, # Unscathed streak
    71, # Sweep streak
}

# Useful Offsets #
SAVE_OFFSET      = 0x007374EC
FLAG_OFFSET      = 0x168
INVENTORY_OFFSET = 0x10340
JOBS_OFFSET      = 0x128FC
ROOM_OFFSET      = 0x68
PG_OFFSET        = 0x11f40

def read_32(rpc: AzaharRPC, fmt: str, addr: int, size = 4) -> int:
    v = rpc.read_memory(addr,size)
    if v: 
        return struct.unpack(fmt,v)[0]
    else:
        raise ValueError("Unable to read bytes or read 0 bytes.")

def get_saveloc(rpc: AzaharRPC):
    return read_32(rpc,"<I", SAVE_OFFSET)

def flaggy(rpc: AzaharRPC, saveloc: int, index: int) -> int:
    flagloc = saveloc + FLAG_OFFSET
    windex = index >> 5 << 2
    word = read_32(rpc,"<I",flagloc + windex)
    woc = (word >> (index & 31)) & 1
    return woc

def deliver_item(rpc: AzaharRPC, saveloc: int, itemid: int, count: int = 1, existcheck: bool = False) -> bool:
    inventory = rpc.read_memory(saveloc + INVENTORY_OFFSET, 5600)
    empy = -1
    if not inventory: raise ValueError("Unable to read Inventory Bytes.")
    for pos, (i,c) in enumerate(struct.iter_unpack("<ii",inventory)):
        if i <= 0 and empy == -1:
            empy = pos
        if i == itemid:
            if existcheck:
                return False
            else:
                if c <= (99-count):
                    return rpc.write_memory(saveloc + INVENTORY_OFFSET + pos * 8,struct.pack("<ii",itemid,c+count))
                else:
                    raise RuntimeError(f"Attempted to deliver {count} of item ID {itemid}, but there's already {c} {i} in the inventory.")
    if empy == -1:
        raise RuntimeError("""
            Yea hi so,
            it look's like mew have filled all 700 slots of mewr pockits with [LEVIATHAN SASHEMI] .
            Thats intchesting
            """)
    else:
        return rpc.write_memory(saveloc + INVENTORY_OFFSET + empy * 8,struct.pack("<ii",itemid,min(99,count)))

def get_inventory(rpc: AzaharRPC, saveloc:int) -> dict[int, int]:
    inventory = rpc.read_memory(saveloc + INVENTORY_OFFSET, 5600)
    if not inventory: raise ValueError("Unable to read Inventory Bytes.")
    inv: dict[int, int] = {}
    for (i,c) in struct.iter_unpack("<ii",inventory):
        if i > 0:
            if i in inv:
                inv[i] += c
            else:
                inv[i] = c
    return inv
    

def get_jobs(rpc: AzaharRPC, saveloc: int):
    job_bits = read_32(rpc, "<I", saveloc + JOBS_OFFSET)
    #print(f"Bit | {'Job':^12} | Flag\n{'+':-^10}----{'+':-^11}")
    #for i in range(30): print(f"{i:2d}  | {jobIDs[i]:12} | {(job_bits>>i)&1}")
    return job_bits

def grant_job(rpc: AzaharRPC, saveloc: int, job: JOBS) -> bool:
    cur = get_jobs(rpc, saveloc)
    if (cur & job.value) == job: print("The player already has the passed Job(s)!")
    job_dat = struct.pack("<I", cur | job.value)
    return rpc.write_memory(saveloc + JOBS_OFFSET, job_dat)

def get_room(rpc: AzaharRPC, saveloc: int):
    raw = rpc.read_memory(saveloc + ROOM_OFFSET, 64)
    if not raw: raise ValueError("Unable to read Location Bytes.")
    return raw.split(b"\x00")[0].decode("ascii")

def get_pg(rpc: AzaharRPC, saveloc: int) -> int:
    return read_32(rpc,"<i",saveloc + PG_OFFSET)

def get_progress(rpc: AzaharRPC, saveloc: int) -> tuple[str, tuple[int, ...], tuple[int, ...]]:
    scene_len, flag_words, int_count = 256, 400, 99
    fmt = f"<{scene_len}s{flag_words}I{int_count}i"
    fmtsize = struct.calcsize(fmt)
    raw = rpc.read_memory(saveloc + ROOM_OFFSET, fmtsize)
    if not raw: raise ValueError("Unable to read Progress Bytes.")
    values = struct.unpack(fmt, raw)
    scene  = values[0].split(b"\x00")[0].decode("ascii")
    flags  = values[1:1+flag_words]
    ints   = values[1+flag_words:]
    return scene, flags, ints

def dump_save(rpc: AzaharRPC, saveloc: int, path: Path, size: int = 0x13000) -> None:
    raw = rpc.read_memory(saveloc, size)
    if not raw: raise ValueError("Unable to read Save Bytes")
    path.write_bytes(raw)

def set_flag(rpc: AzaharRPC, saveloc: int, flag: int, bit: bool = True) -> bool:
    flagloc = saveloc + FLAG_OFFSET
    flagw = flag >> 5 << 2
    word = read_32(rpc, "<I", flagloc + flagw)
    mask = 1 << (flag & 31)
    if bit:
        word |= mask
    else:
        word &= ~mask
    return rpc.write_memory(flagloc + flagw, struct.pack("<I", word))

class DataLogger():
    def __init__(self) -> None:
        self.f = open("log.jsonl", "a", encoding="utf-8")
    def write(self, indat: dict) -> None:
        self.f.write(json.dumps(indat) + "\n")
        self.f.flush()

@dataclass
class Vega:
    sav: int
    scene: str
    prog: int
    flags: tuple[int, ...]
    ints: tuple[int, ...]
    jobs: int
    inv: dict[int,int]
    pg: int

    def __sub__(cur, prev: "Vega") -> dict[str, Any]:
        if not isinstance(prev, Vega):
            return NotImplemented
        d: dict[str, Any] = {}
        if cur.sav != prev.sav:
            d["save location changed"] = {
                "old": prev.sav,
                "new": cur.sav
            }
        if cur.scene != prev.scene:
            d["scene changed"] = {
                "old": prev.scene,
                "new": cur.scene
            }
        if cur.prog != prev.prog:
            d["progression changed"] = {
                "old": prev.prog,
                "new": cur.prog
            }
        if cur.flags != prev.flags:
            lit: list[int] = []
            dim: list[int] = []
            for w in range(len(cur.flags)):
                x = cur.flags[w] ^ prev.flags[w]
                for b in range(32):
                    if (x>>b)&1:
                        i = (w<<5)+b
                        if (cur.flags[w]>>b)&1 == 1:
                            lit.append(i)
                        else:
                            dim.append(i)
            d["flags changed"] = {
                "set": lit,
                "unset": dim
            }
        # This section checks if cur.ints != prev.ints
        c = {
            str(i): {
                "old": prev.ints[i],
                "new": cur.ints[i]
            }
            for i in range(len(cur.ints))
            if i not in INT_BLACKLIST and cur.ints[i] != prev.ints[i]
        }
        if c:
            d["ints changed"] = c
        if cur.jobs != prev.jobs:
            granted: list[str] = []
            revoked: list[str] = []
            x = cur.jobs ^ prev.jobs
            for b in range(30):
                if (x>>b)&1:
                    if (cur.jobs>>b)&1 == 1:
                        granted.append(jobIDs[b])
                    else:
                        revoked.append(jobIDs[b])
            d["jobs changed"] = {
                "granted": granted,
                "revoked": revoked
            }
        if cur.inv != prev.inv:
            st: dict[str, dict[int,int]] = {"new":{},"changed":{},"lost":{}}
            for it, co in cur.inv.items():
                if it not in prev.inv:
                    st["new"][it] = co
                elif co != prev.inv[it]:
                    st["changed"][it] = co - prev.inv[it]
            for it, co in prev.inv.items():
                if it not in cur.inv:
                    st["lost"][it] = co
            d["inventory changed"] = st
        if cur.pg != prev.pg:
            d["pg changed"] = cur.pg - prev.pg
        return d

def call_vega(rpc: AzaharRPC) -> Vega:
    sav: int = get_saveloc(rpc)
    scene, flags, ints = get_progress(rpc, sav)
    job: int = get_jobs(rpc, sav)
    inv: dict[int, int] = get_inventory(rpc, sav)
    pg: int = get_pg(rpc, sav)
    out = Vega(
        sav   = sav,
        scene = scene,
        prog  = ints[5],
        flags = flags,
        ints  = ints,
        jobs  = job,
        inv   = inv,
        pg    = pg
    )
    return out

def altair(rpc: AzaharRPC, apparati: DataLogger, ring: Vega, starttime: float, stop_event: threading.Event):
    home = Path(__file__).resolve().parent
    ssdir = home / "screenshots"
    #dumps = home / "dumps"
    ssdir.mkdir(exist_ok=True)
    #dumps.mkdir(exist_ok=True)
    curring = ring
    #dump_save(rpc, ring.sav, dumps / f"{starttime:012.6f}.bin")
    while not stop_event.is_set():
        stop_event.wait(0.5)
        try:
            newring = call_vega(rpc)
            d = newring - curring
            if d != {}:
                if "scene changed" not in d:
                    d["scene"] = newring.scene
                if "progression changed" not in d:
                    d["progression"] = newring.prog
                curtime = t() - starttime
                d["t"] = curtime
                d["notes"] = ""
                apparati.write(d)
                curring = newring
                #ic = d.get("ints changed", {})
                #if "65" in ic or "68" in ic:
                #    try:
                #        dump_save(rpc, newring.sav, dumps / f"{curtime:013.6f}.bin")
                #    except Exception as e:
                #        apparati.write({"t": curtime, "error": "dump: " + repr(e)})
                try:
                    print("=== Taking a screenshot, please hold! ===")
                    rpc.save_screenshot(ssdir / f"{curtime:013.6f}.png")
                    print("== It is now safe to continue playing! ==")
                except Exception as e:
                    apparati.write({"t": t() - starttime, "error": "screenshot: " + repr(e)})
        except Exception as e:
            apparati.write({"t": t() - starttime, "error": repr(e)})
    endring = call_vega(rpc)
    endlog = {
        "t"       : t() - starttime,
        "scene"   : endring.scene,
        "progress": endring.prog,
        "saveloc" : endring.sav,
        "endflags": endring.flags,
        "endints" : endring.ints,
        "endjobs" : endring.jobs,
        "endinv"  : endring.inv,
        "endpg"   : endring.pg,
    }
    apparati.write(endlog)

def providence():
    eye = AzaharRPC(timeout=1)
    apparati = DataLogger()
    starttime = t()
    try: 
        ring = call_vega(eye)
        startlog = {
            "t"         : t() - starttime,
            "scene"     : ring.scene,
            "progress"  : ring.prog,
            "saveloc"   : ring.sav,
            "startflags": ring.flags,
            "startints" : ring.ints,
            "startjobs" : ring.jobs,
            "startinv"  : ring.inv,
            "startpg"   : ring.pg,
        }
        apparati.write(startlog)
        stop_event = threading.Event()
        call_altair = threading.Thread(target=altair, args=(eye, apparati, ring, starttime, stop_event))
        call_altair.start()
        input("Alt-Tab to this window and press ENTER to stop...\n")
        print("Stopping!")
        stop_event.set()
        call_altair.join()
        print("Done!")
    except (TimeoutError, ConnectionResetError):
        print("Is Azahar's RPC Server Running?")

def gaslight():
    gatekeep = AzaharRPC(timeout=1)
    try:
        girlboss = get_saveloc(gatekeep)
        input("Press enter to unlock exit 1...\n")
        print(set_flag(gatekeep,girlboss,12501))
        input("Press enter to unlock exit 2...\n")
        print(set_flag(gatekeep,girlboss,12502))
        input("Press enter to unlock exit 3...\n")
        print(set_flag(gatekeep,girlboss,12503))
    except (TimeoutError, ConnectionResetError):
        print("Is Azahar's RPC Server Running?")

if "__main__" == __name__:
    providence()
    #gaslight()


# def old_test_script_for_refrerence():
#     meow = AzaharRPC(timeout=1)
#     try:
#         print(meow.read_memory(0x100000,4))
#         print("should be: 07 00 00 eb")
#         saveloc = read_32(meow,"<I",SAVE_OFFSET)
#         print(f"save location at: {hex(saveloc)}")
#         print(f"pg location should be at {hex(saveloc)} + PG_OFFSET = {hex(pgloc:= saveloc + PG_OFFSET)}")
#         pg = read_32(meow,"<i",saveloc + PG_OFFSET)
#         print(f"Currently loaded (new) file has 200pg. Found: {pg}pg!")
#         for i in range(256):
#             v = read_32(meow,"<I",saveloc + FLAG_OFFSET + i*4)
#             if v != 0:
#                 print(f"{i:02x} :: {v:032b}")
#         for i in range(8192):
#             f = flaggy(meow,saveloc,i)
#             if f != 0:
#                 print(f"{i:04d} // {i>>5:02x} .. {i&31:02d} :: {f==1}")
#         print(deliver_item(meow,saveloc,40123,88))
#         print(deliver_item(meow,saveloc,40123,88))
#         print(deliver_item(meow,saveloc,30520,1))
#         print(deliver_item(meow,saveloc,43011,1))
#         print(deliver_item(meow,saveloc,90049,1))
#         print(deliver_item(meow,saveloc,43000,1))
#         print(deliver_item(meow,saveloc,90028,1))
#         for i in range(700):
#             item, count = struct.unpack("<ii",meow.read_memory(saveloc + INVENTORY_OFFSET + i*8,8))
#             if item > 0:
#                 print(f"{item: 10d} : {count}")
#         get_jobs(meow,saveloc)
#         if grant_job(meow,saveloc,JOBS.KAISER) and deliver_item(meow,saveloc,90028,1):
#             print("Granted Kaiser")
#         print(get_room(meow,saveloc))
#         print(read_32(meow,"<IIIIIIIIIIIIIIII",saveloc + ROOM_OFFSET, 64))

#     except (TimeoutError, ConnectionResetError):
#         print("Is Azahar's RPC Server Running?")