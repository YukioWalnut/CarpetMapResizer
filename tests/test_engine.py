import numpy as np
from engine.geometry import target_intermediate_size
from engine.image_analyzer import symmetry_analysis,importance_map
from engine.standard_engine import standard_resize
from engine.hybrid_engine import hybrid_resize
def sample(w=128,h=96):
    y,x=np.mgrid[0:h,0:w];a=np.zeros((h,w,3),np.uint8)
    a[:,:,0]=(x*2)%255;a[:,:,1]=(y*2)%255;a[:,:,2]=100
    m=((x-w/2)**2/(w*.12)**2+(y-h/2)**2/(h*.2)**2)<1;a[m]=[220,180,80]
    return a
def test_geometry_matches_physical_target_without_cap():
    size,warn=target_intermediate_size((128,96),(4,3),(3,3))
    assert abs(size[0] / size[1] - 1.0) < .02
    assert not warn
def test_default_resolution():
    a=sample();assert standard_resize(a,(128,96)).shape==a.shape
def test_importance_range():
    a=importance_map(sample());assert a.shape==(96,128) and a.min()>=0 and a.max()<=1
def test_symmetry():
    a=np.zeros((64,64,3),np.uint8);a[:,20:44]=255
    assert symmetry_analysis(a)["score"]>.95
def test_hybrid_output_size():
    r=hybrid_resize(sample(),(112,112),(4,3),(3,3))
    assert r["image"].shape==(112,112,3) and r["validation"]["dimensions_ok"]
    assert r["geometry_check"]["matches_target"]

def test_hybrid_warns_on_wrong_output_aspect():
    r=hybrid_resize(sample(),(128,96),(4,3),(3,3))
    assert not r["geometry_check"]["matches_target"]
    assert any("نسبت پیکسلی خروجی" in x for x in r["warnings"])

def test_exemplar_repair_small_mask():
    from engine.pattern_reconstruction import exemplar_texture_repair
    a = sample(64, 64)
    mask = np.zeros((64, 64), np.uint8)
    mask[30:33, 30:33] = 1
    out, info = exemplar_texture_repair(a, mask, patch_size=7)
    assert out.shape == a.shape
    assert info["method"] == "exemplar"
    assert np.array_equal(out[mask == 0], a[mask == 0])

def test_exemplar_repair_rejects_large_mask():
    from engine.pattern_reconstruction import exemplar_texture_repair
    a = sample(64, 64)
    mask = np.ones((64, 64), np.uint8)
    try:
        exemplar_texture_repair(a, mask)
    except ValueError:
        return
    assert False, "large masks must be rejected"

def test_validation_reports_exact_pixel_count():
    from engine.validation import validate_result
    a = sample(80, 60)
    r = validate_result(a, a.copy(), (80, 60))
    assert r["accepted"]
    assert r["pixel_count"] == 4800

def test_hybrid_receives_custom_geometry_limit():
    a = sample(160, 80)
    r_default = hybrid_resize(a, (160, 80), (4, 3), (3, 3))
    r_custom = hybrid_resize(a, (160, 80), (4, 3), (3, 3), max_change=0.10)
    assert r_default["intermediate_size"] != r_custom["intermediate_size"]
    assert r_custom["geometric_limit_percent"] == 10
