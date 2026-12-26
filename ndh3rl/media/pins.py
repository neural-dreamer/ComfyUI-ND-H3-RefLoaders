# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Neural Dreamer
"""Keep the edit mask outside a pin processor that only accepts unmasked inputs."""
from .. import CATEGORY


class NDH3BeforePins:
    CATEGORY = CATEGORY
    RETURN_NAMES = ("latent",)
    RETURN_TYPES = ("LATENT",)
    FUNCTION = "split"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"latent": ("LATENT",)}}

    def split(self, latent):
        if "noise_mask" not in latent:
            return (latent,)
        return ({k: v for k, v in latent.items() if k != "noise_mask"},)


class NDH3AfterPins:
    CATEGORY = CATEGORY
    RETURN_TYPES = ("LATENT",)
    RETURN_NAMES = ("latent",)
    FUNCTION = "merge"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"pinned": ("LATENT",), "source": ("LATENT",)}}

    def merge(self, pinned, source):
        import torch
        from comfy.nested_tensor import NestedTensor
        edit, pins = source.get("noise_mask"), pinned.get("noise_mask")
        if edit is None:
            return (pinned,)
        if pins is None:
            return (dict(pinned, noise_mask=edit),)
        # Preserve samples written by pins. Both masks use zero for held cells.
        masks = []
        for sample, a, b in zip(pinned["samples"].tensors, edit.tensors, pins.tensors, strict=True):
            if torch.broadcast_shapes(a.shape, b.shape, sample.shape) != sample.shape:
                raise ValueError("Pin and edit dimensions differ.")
            masks.append(torch.minimum(a, b.to(a)))
        return (dict(pinned, noise_mask=NestedTensor(tuple(masks))),)


NODE_CLASS_MAPPINGS = {"NDH3BeforePins": NDH3BeforePins, "NDH3AfterPins": NDH3AfterPins}


class NDH3ReferenceOnly:
    """Keep references for the audio helper, without a second video edit."""
    CATEGORY = CATEGORY
    RETURN_TYPES = ("ND_H3_REFS",)
    RETURN_NAMES = ("refs",)
    FUNCTION = "strip"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"refs": ("ND_H3_REFS",)}}

    def strip(self, refs):
        media = refs.get("media") or {}
        if not media.get("edit"):
            return (refs,)
        copy = dict(media)
        copy.pop("edit")
        return (dict(refs, media=copy),)


NODE_CLASS_MAPPINGS["NDH3ReferenceOnly"] = NDH3ReferenceOnly

NODE_DISPLAY_NAME_MAPPINGS = {
    "NDH3BeforePins": "ND H3 Before Pins",
    "NDH3AfterPins": "ND H3 After Pins",
    "NDH3ReferenceOnly": "ND H3 Reference Only",
}
