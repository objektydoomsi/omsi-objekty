import math, struct, io, zipfile
from pathlib import Path
import engine

def check(raw):
    assert raw[:4]==bytes([132,25,1,23])
    n=struct.unpack_from("<H",raw,4)[0]
    v=list(struct.iter_unpack("<8f",raw[6:6+32*n]))
    assert all(math.isfinite(x) for vert in v for x in vert)
    off=6+32*n
    assert raw[off]==73
    count=struct.unpack_from("<H",raw,off+1)[0]
    end=off+3+8*count
    assert raw[end]==38 and raw[-65]==121
    m=struct.unpack_from("<H",raw,end+1)[0]
    for a,b,c,i in struct.iter_unpack("<4H",raw[off+3:end]):
        assert max(a,b,c)<n and i<m
    return v

if __name__=="__main__":
    assert len({r["id"] for r in engine.CAT})==55
    for r in engine.CAT:
        plain,entry=engine.geometry(r,None,None)
        assert not entry["facade"] and not entry["roof_image"] and b".jpg" not in plain
        check(plain)
        data,info=engine.geometry(r,bool(r["sha256"]),bool(r.get("roof_hash")))
        assert info["facade"]==r["page"]
        assert bool(info["roof_image"])==bool(r.get("roof_hash"))
        assert all(-.0001<=c<=1.0001 for v in check(data) for c in v[6:] if v[4]>0 and info["roof_image"])
        assert all(0<=c<=1 for pair in r["uv"] for c in pair)
    with io.BytesIO() as path:
        with zipfile.ZipFile(path,"w") as z:z.writestr("vyber.json","[123]")
        try:engine.selected(path,True)
        except ValueError:pass
        else:raise AssertionError("Cizí ID")
        from unittest.mock import patch
        bad="0"*64
        with patch.object(Path,"is_file",return_value=True), patch.object(Path,"read_bytes",return_value=b"unapproved"):
            assert engine.fetch(engine.CAT[0]["url"],bad) is None
    print("OK: 55 models, geometry, UV, missing images, unapproved images, foreign IDs")

