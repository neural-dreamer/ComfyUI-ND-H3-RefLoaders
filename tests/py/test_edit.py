"""Regression checks for the mask bundle and AV routing."""
import json

import pytest


def test_state():
    from ndh3rl.media.state import parse_state, partition
    clip = dict(kind="video", nd_edit_version=1, mask="mask.safetensors",
                mask_layers=[{"kind":"brush"}], edit=True)
    items, blocks = parse_state(json.dumps(dict(items=[clip], blocks={"video":False})))
    assert items == [clip]
    assert partition(items, blocks)[1] == []


def test_missing_and_duplicate(comfy):
    from ndh3rl.media.loader_node import NDH3MediaLoader
    clip = dict(kind="video", file="missing.mp4", nd_edit_version=1, edit=True, mask="missing.safetensors")
    assert "Cannot open" in NDH3MediaLoader.VALIDATE_INPUTS(json.dumps([clip]))
    assert "one video" in NDH3MediaLoader.VALIDATE_INPUTS(json.dumps([clip, clip]))


def test_brush_span(comfy):
    from ndh3rl.media.object_mask import _layer_frames
    layer = dict(kind="brush", strokes=[dict(points=[dict(x=.5,y=.5)], time=1/24, r=.1, reach="forward")])
    painted = _layer_frames(layer,0,3,24,24)
    assert not painted[0].any() and painted[1:].any()
    layer["strokes"].append(dict(layer["strokes"][0],erase=True))
    assert not _layer_frames(layer,0,3,24,24).any()


def test_pins(comfy):
    import torch
    from comfy.nested_tensor import NestedTensor
    from ndh3rl.media.pins import NDH3BeforePins, NDH3AfterPins
    v = torch.ones(1,24,3,8,8)
    a = torch.ones(1,32,2,5)
    edit = torch.ones(1,1,3,8,8)
    edit[..., :4] = 0
    src = dict(samples=NestedTensor((v,a)),noise_mask=NestedTensor((edit,a)))
    pin = NDH3BeforePins().split(src)[0]
    assert 'noise_mask' not in pin and 'noise_mask' in src
    mask = torch.ones_like(edit)
    mask[:,:,0] = 0
    pin.update(samples=NestedTensor((v*2,a)),noise_mask=NestedTensor((mask,a*0)))
    merged = NDH3AfterPins().merge(pin,src)[0]
    assert torch.equal(merged['noise_mask'].tensors[0], edit*mask)
    assert not merged['noise_mask'].tensors[1].any()
    assert merged['samples'].tensors[0].min()==2


def test_join(comfy):
    from ndh3rl.media.splitter_node import NDH3MediaJoin, NDH3MediaSplitter
    bundle = NDH3MediaJoin().join(picture_2="p", video_1="v", video_audio_2="a")[0]
    out = NDH3MediaSplitter().split(bundle)
    assert out[0] is None and (out[1],out[9],out[13]) == ("p","v","a")


def test_no_edit(comfy):
    from ndh3rl.media.video_edit import NDH3EditComposite, bundle_edit
    source = object()
    assert bundle_edit({},None,None) is None
    assert NDH3EditComposite().composite(source,{})[0] is source
