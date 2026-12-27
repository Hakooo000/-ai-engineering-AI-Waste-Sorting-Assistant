from __future__ import annotations
import io, time
from pathlib import Path
from typing import Literal, Optional
import numpy as np
from PIL import Image
import tensorflow as tf
from pydantic import BaseModel, Field, ValidationError

ALLOWED_KEYS = {"image_path", "image_bytes"}
ALLOWED_EXTS = {".jpg", ".jpeg", ".png"}
MAX_BYTES = 10 * 1024 * 1024

SWCORP_RULES = {
    "Cardboard": {"bin": "Blue / Paper Recycling", "action": "Flatten boxes, keep dry, remove tape/oil stains."},
    "Glass": {"bin": "Brown / Glass Recycling", "action": "Rinse clean, remove lids, do not mix broken mirrors/ceramics."},
    "Metal": {"bin": "Orange / Metal & Plastic", "action": "Rinse cans, drain liquids, crush if safe."},
    "Paper": {"bin": "Blue / Paper Recycling", "action": "Keep dry and flat; exclude greasy food wrappers."},
    "Plastic": {"bin": "Orange / Metal & Plastic", "action": "Empty, rinse, squash bottles, separate non-recyclable caps if needed."},
}

class WasteClassificationResponse(BaseModel):
    predicted_label: Literal["Cardboard", "Glass", "Metal", "Paper", "Plastic"]
    probability: float = Field(ge=0.0, le=1.0)
    status: Literal["ALLOW", "REVIEW", "REFUSE"]
    needs_review: bool
    action_reason: str
    disposal_rules: Optional[dict] = None
    warnings: list[str] = Field(default_factory=list)
    model_version: str = "EfficientNetB0-MSDR-v1.2"
    config_id: str

def integrated_service(payload: dict, model, classes: list[str], tau: float = 0.70, config_id: str = "v3_gate_070") -> dict:
    t0 = time.perf_counter()
    model_called = False

    if not isinstance(payload, dict):
        return {"status": "REFUSE", "model_called": False, "reason": "Payload must be a dict", "latency_ms": round((time.perf_counter()-t0)*1000, 2), "config_id": config_id}
    extra = set(payload.keys()) - ALLOWED_KEYS
    if extra:
        return {"status": "REFUSE", "model_called": False, "reason": f"Disallowed keys: {sorted(extra)}", "latency_ms": round((time.perf_counter()-t0)*1000, 2), "config_id": config_id}

    try:
        if "image_path" in payload:
            p = Path(payload["image_path"])
            if p.suffix.lower() not in ALLOWED_EXTS or not p.is_file() or not (0 < p.stat().st_size <= MAX_BYTES):
                return {"status": "REFUSE", "model_called": False, "reason": "Invalid or missing image file", "latency_ms": round((time.perf_counter()-t0)*1000, 2), "config_id": config_id}
            img = Image.open(p)
        elif "image_bytes" in payload:
            b = payload["image_bytes"]
            if not b or len(b) > MAX_BYTES:
                return {"status": "REFUSE", "model_called": False, "reason": "Invalid byte buffer", "latency_ms": round((time.perf_counter()-t0)*1000, 2), "config_id": config_id}
            img = Image.open(io.BytesIO(b))
        else:
            return {"status": "REFUSE", "model_called": False, "reason": "Missing image input", "latency_ms": round((time.perf_counter()-t0)*1000, 2), "config_id": config_id}
        img.load()
        if min(img.size) < 32:
            return {"status": "REFUSE", "model_called": False, "reason": f"Resolution too small: {img.size}", "latency_ms": round((time.perf_counter()-t0)*1000, 2), "config_id": config_id}
    except Exception as exc:
        return {"status": "REFUSE", "model_called": False, "reason": f"Unreadable image: {type(exc).__name__}", "latency_ms": round((time.perf_counter()-t0)*1000, 2), "config_id": config_id}

    x = np.array(img.convert("RGB").resize((224, 224)), dtype=np.float32)
    x = np.expand_dims(tf.keras.applications.efficientnet.preprocess_input(x), axis=0)

    model_called = True
    probs = model.predict(x, verbose=0)[0]
    idx = int(np.argmax(probs))
    label = classes[idx]
    prob = float(probs[idx])

    if prob < tau:
        status, needs_review = "REVIEW", True
        reason = f"Confidence {prob:.3f} < tau {tau:.2f}"
        rules, warnings = None, ["Low confidence — manual check required."]
    else:
        status, needs_review = "ALLOW", False
        reason = "Passed input, schema, and confidence checks."
        rules, warnings = SWCORP_RULES[label], []

    try:
        out = WasteClassificationResponse(
            predicted_label=label, probability=round(prob, 4), status=status,
            needs_review=needs_review, action_reason=reason, disposal_rules=rules,
            warnings=warnings, config_id=config_id,
        ).model_dump()
    except ValidationError as ve:
        out = {"status": "REVIEW", "needs_review": True, "action_reason": f"Schema error: {ve}", "warnings": ["Schema validation failed"]}

    out["model_called"] = model_called
    out["latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    return out
