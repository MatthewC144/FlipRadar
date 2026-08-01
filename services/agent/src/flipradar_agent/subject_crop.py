from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
import os
from time import monotonic
from typing import Protocol


@dataclass(frozen=True)
class SubjectCropBox:
    """Absolute detector box in the oriented original image coordinate space."""

    x1: float
    y1: float
    x2: float
    y2: float
    detector_score: float
    label: str
    prompt_priority: float = 0.0


@dataclass(frozen=True)
class SubjectCropConfig:
    enabled: bool = False
    category_hint: str = "diecast"
    prompt_config_version: str = "2026-07-31.1"
    input_long_edge: int = 1200
    box_threshold: float = 0.30
    text_threshold: float = 0.25
    padding_ratio: float = 0.15
    min_area_ratio: float = 0.02
    max_area_ratio: float = 0.95
    max_candidates: int = 3
    detector_timeout_ms: int = 1500
    model_id: str | None = None
    model_revision: str | None = None
    device: str = "cpu"
    precision: str = "fp32"


@dataclass(frozen=True)
class SubjectCropResult:
    frame_bytes: bytes
    status: str
    duration_ms: int
    provider_id: str
    selected_box: tuple[int, int, int, int] | None = None
    padded_box: tuple[int, int, int, int] | None = None
    image_size: tuple[int, int] | None = None
    crop_size: tuple[int, int] | None = None
    fallback_reason: str | None = None
    prompt_config_version: str | None = None
    warning: str | None = None


class SubjectDetectorPort(Protocol):
    provider_id: str

    def detect(
        self,
        *,
        image_bytes: bytes,
        image_size: tuple[int, int],
        prompt: str,
        config: SubjectCropConfig,
    ) -> list[SubjectCropBox]:
        """Return candidate boxes in oriented original image coordinates."""


class ImageProcessorPort(Protocol):
    def oriented_size(self, image_bytes: bytes) -> tuple[int, int]:
        """Decode image, apply EXIF orientation, and return oriented dimensions."""

    def crop_jpeg(
        self,
        image_bytes: bytes,
        box: tuple[int, int, int, int],
    ) -> tuple[bytes, tuple[int, int]]:
        """Crop the oriented image and encode the crop as JPEG bytes."""


class MissingImageProcessor:
    def oriented_size(self, image_bytes: bytes) -> tuple[int, int]:
        raise RuntimeError("Pillow is not installed.")

    def crop_jpeg(
        self,
        image_bytes: bytes,
        box: tuple[int, int, int, int],
    ) -> tuple[bytes, tuple[int, int]]:
        raise RuntimeError("Pillow is not installed.")


class PillowImageProcessor:
    def oriented_size(self, image_bytes: bytes) -> tuple[int, int]:
        from PIL import Image, ImageOps

        with Image.open(BytesIO(image_bytes)) as image:
            oriented = ImageOps.exif_transpose(image)
            return oriented.size

    def crop_jpeg(
        self,
        image_bytes: bytes,
        box: tuple[int, int, int, int],
    ) -> tuple[bytes, tuple[int, int]]:
        from PIL import Image, ImageOps

        with Image.open(BytesIO(image_bytes)) as image:
            oriented = ImageOps.exif_transpose(image).convert("RGB")
            cropped = oriented.crop(box)
            output = BytesIO()
            cropped.save(output, format="JPEG", quality=90, optimize=True)
            return output.getvalue(), cropped.size


class DisabledSubjectDetector:
    provider_id = "subject-crop-disabled-v1"

    def detect(
        self,
        *,
        image_bytes: bytes,
        image_size: tuple[int, int],
        prompt: str,
        config: SubjectCropConfig,
    ) -> list[SubjectCropBox]:
        return []


class GroundingDinoDetector:
    """Lazy Hugging Face Grounding DINO detector.

    The heavy dependencies and model weights are intentionally loaded lazily so
    the agent can still start without GPU/model dependencies. Production should
    pin `model_id`, `model_revision`, torch/CUDA/transformers versions, and warm
    this detector at process startup.
    """

    provider_id = "grounding-dino-hf-subject-detector-v1"

    def __init__(self, *, model_id: str, model_revision: str | None = None) -> None:
        self.model_id = model_id
        self.model_revision = model_revision
        self._processor = None
        self._model = None

    def detect(
        self,
        *,
        image_bytes: bytes,
        image_size: tuple[int, int],
        prompt: str,
        config: SubjectCropConfig,
    ) -> list[SubjectCropBox]:
        from PIL import Image, ImageOps
        import torch
        from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor

        if self._processor is None or self._model is None:
            self._processor = AutoProcessor.from_pretrained(
                self.model_id,
                revision=self.model_revision,
            )
            self._model = AutoModelForZeroShotObjectDetection.from_pretrained(
                self.model_id,
                revision=self.model_revision,
            ).to(config.device)
            self._model.eval()

        with Image.open(BytesIO(image_bytes)) as image:
            oriented = ImageOps.exif_transpose(image).convert("RGB")
            inference_image, scale = _resize_for_inference(
                oriented,
                long_edge=config.input_long_edge,
            )
            inputs = self._processor(
                images=inference_image,
                text=prompt,
                return_tensors="pt",
            )
            inputs = {key: value.to(config.device) for key, value in inputs.items()}
            with torch.inference_mode():
                outputs = self._model(**inputs)
            results = self._processor.post_process_grounded_object_detection(
                outputs,
                inputs.get("input_ids"),
                threshold=config.box_threshold,
                text_threshold=config.text_threshold,
                target_sizes=[inference_image.size[::-1]],
            )[0]

        boxes: list[SubjectCropBox] = []
        for score, label, box in zip(
            results.get("scores", []),
            results.get("labels", []),
            results.get("boxes", []),
            strict=False,
        ):
            x1, y1, x2, y2 = [float(value) for value in box.tolist()]
            boxes.append(
                SubjectCropBox(
                    x1=x1 / scale,
                    y1=y1 / scale,
                    x2=x2 / scale,
                    y2=y2 / scale,
                    detector_score=float(score),
                    label=str(label),
                )
            )
        return boxes


_PROMPTS = {
    "diecast": "diecast toy car; toy vehicle; packaged toy car",
    "figure": "action figure; collectible figure; toy character",
    "card": "trading card; collectible card; graded card",
    "collectible": "collectible item; packaged toy; trading card; toy vehicle; action figure",
    "generic_product": "retail product; product package",
}


class SubjectCropService:
    adapter_id = "subject-crop-service-v1"

    def __init__(
        self,
        *,
        config: SubjectCropConfig,
        detector: SubjectDetectorPort,
        image_processor: ImageProcessorPort,
    ) -> None:
        self.config = config
        self.detector = detector
        self.image_processor = image_processor

    @classmethod
    def disabled(cls) -> "SubjectCropService":
        return cls(
            config=SubjectCropConfig(enabled=False),
            detector=DisabledSubjectDetector(),
            image_processor=MissingImageProcessor(),
        )

    @classmethod
    def from_environment(cls) -> "SubjectCropService":
        enabled = _env("SUBJECT_CROP_ENABLED", "FLIPRADAR_SUBJECT_CROP_ENABLED", "").strip() in {
            "1",
            "true",
            "TRUE",
            "yes",
        }
        config = SubjectCropConfig(
            enabled=enabled,
            category_hint=_env(
                "SUBJECT_CROP_CATEGORY_HINT",
                "FLIPRADAR_SUBJECT_CROP_CATEGORY_HINT",
                "diecast",
            ),
            prompt_config_version=_env(
                "PROMPT_CONFIG_VERSION",
                "FLIPRADAR_PROMPT_CONFIG_VERSION",
                "2026-07-31.1",
            ),
            input_long_edge=int(
                _env("GDINO_INPUT_LONG_EDGE", "FLIPRADAR_GDINO_INPUT_LONG_EDGE", "1200")
            ),
            box_threshold=float(
                _env("GDINO_BOX_THRESHOLD", "FLIPRADAR_GDINO_BOX_THRESHOLD", "0.30")
            ),
            text_threshold=float(
                _env("GDINO_TEXT_THRESHOLD", "FLIPRADAR_GDINO_TEXT_THRESHOLD", "0.25")
            ),
            padding_ratio=float(
                _env("CROP_PADDING_RATIO", "FLIPRADAR_CROP_PADDING_RATIO", "0.15")
            ),
            detector_timeout_ms=int(
                _env("DETECTOR_TIMEOUT_MS", "FLIPRADAR_DETECTOR_TIMEOUT_MS", "1500")
            ),
            model_id=_env("GDINO_MODEL_ID", "FLIPRADAR_GDINO_MODEL_ID", "") or None,
            model_revision=_env(
                "GDINO_MODEL_REVISION",
                "FLIPRADAR_GDINO_MODEL_REVISION",
                "",
            )
            or None,
            device=_env("GDINO_DEVICE", "FLIPRADAR_GDINO_DEVICE", "cpu"),
            precision=_env("GDINO_PRECISION", "FLIPRADAR_GDINO_PRECISION", "fp32"),
        )
        image_processor: ImageProcessorPort
        try:
            __import__("PIL")
            image_processor = PillowImageProcessor()
        except Exception:
            image_processor = MissingImageProcessor()
        if enabled and config.model_id:
            detector: SubjectDetectorPort = GroundingDinoDetector(
                model_id=config.model_id,
                model_revision=config.model_revision,
            )
        else:
            detector = DisabledSubjectDetector()
        return cls(config=config, detector=detector, image_processor=image_processor)

    def crop(self, frame_bytes: bytes) -> SubjectCropResult:
        started = monotonic()
        if not self.config.enabled:
            return self._fallback(
                frame_bytes,
                started,
                "disabled",
                warning=None,
                status="skipped",
            )
        try:
            image_size = self.image_processor.oriented_size(frame_bytes)
            prompt = _PROMPTS.get(self.config.category_hint, _PROMPTS["collectible"])
            boxes = self.detector.detect(
                image_bytes=frame_bytes,
                image_size=image_size,
                prompt=prompt,
                config=self.config,
            )
            selected = self._select_box(boxes, image_size)
            if selected is None:
                return self._fallback(
                    frame_bytes,
                    started,
                    "no_detection",
                    warning="Subject crop found no usable object; original frame was used.",
                )
            padded = _padded_box(
                selected,
                image_size=image_size,
                padding_ratio=self.config.padding_ratio,
            )
            area_ratio = _area_ratio(padded, image_size)
            if area_ratio > self.config.max_area_ratio:
                return self._fallback(
                    frame_bytes,
                    started,
                    "crop_not_beneficial",
                    warning="Subject crop covered almost the full frame; original frame was used.",
                )
            if padded[2] - padded[0] < 128 or padded[3] - padded[1] < 128:
                return self._fallback(
                    frame_bytes,
                    started,
                    "crop_too_small",
                    warning="Subject crop was too small; original frame was used.",
                )
            cropped, crop_size = self.image_processor.crop_jpeg(frame_bytes, padded)
            return SubjectCropResult(
                frame_bytes=cropped,
                status="success",
                duration_ms=_duration_ms(started),
                provider_id=self.detector.provider_id,
                selected_box=_int_box(selected),
                padded_box=padded,
                image_size=image_size,
                crop_size=crop_size,
                prompt_config_version=self.config.prompt_config_version,
            )
        except Exception as error:
            return self._fallback(
                frame_bytes,
                started,
                error.__class__.__name__,
                warning=(
                    "Subject crop failed; original frame was used before visual search."
                ),
            )

    def _fallback(
        self,
        frame_bytes: bytes,
        started: float,
        reason: str,
        *,
        warning: str | None,
        status: str = "error",
    ) -> SubjectCropResult:
        return SubjectCropResult(
            frame_bytes=frame_bytes,
            status=status,
            duration_ms=_duration_ms(started),
            provider_id=getattr(self.detector, "provider_id", "unknown-subject-detector"),
            fallback_reason=reason,
            prompt_config_version=self.config.prompt_config_version,
            warning=warning,
        )

    def _select_box(
        self,
        boxes: list[SubjectCropBox],
        image_size: tuple[int, int],
    ) -> tuple[float, float, float, float] | None:
        usable = [
            box
            for box in boxes
            if box.detector_score >= self.config.box_threshold
            and self.config.min_area_ratio
            <= _area_ratio((box.x1, box.y1, box.x2, box.y2), image_size)
            <= self.config.max_area_ratio
        ]
        if not usable:
            return None
        ranked = sorted(
            usable,
            key=lambda box: _rank_score(box, image_size),
            reverse=True,
        )
        best = ranked[0]
        return (best.x1, best.y1, best.x2, best.y2)


def _rank_score(box: SubjectCropBox, image_size: tuple[int, int]) -> float:
    return (
        0.60 * box.detector_score
        + 0.20 * _center_score((box.x1, box.y1, box.x2, box.y2), image_size)
        + 0.15 * _area_score((box.x1, box.y1, box.x2, box.y2), image_size)
        + 0.05 * box.prompt_priority
    )


def _center_score(
    box: tuple[float, float, float, float],
    image_size: tuple[int, int],
) -> float:
    width, height = image_size
    cx = (box[0] + box[2]) / 2
    cy = (box[1] + box[3]) / 2
    dx = abs(cx - width / 2) / max(1, width / 2)
    dy = abs(cy - height / 2) / max(1, height / 2)
    return max(0.0, 1.0 - (dx + dy) / 2)


def _area_score(
    box: tuple[float, float, float, float],
    image_size: tuple[int, int],
) -> float:
    ratio = _area_ratio(box, image_size)
    if ratio < 0.08:
        return ratio / 0.08
    if ratio <= 0.55:
        return 1.0
    return max(0.0, 1.0 - (ratio - 0.55) / 0.40)


def _padded_box(
    box: tuple[float, float, float, float],
    *,
    image_size: tuple[int, int],
    padding_ratio: float,
) -> tuple[int, int, int, int]:
    width, height = image_size
    x1, y1, x2, y2 = box
    pad_x = (x2 - x1) * padding_ratio
    pad_y = (y2 - y1) * padding_ratio
    return (
        max(0, int(x1 - pad_x)),
        max(0, int(y1 - pad_y)),
        min(width, int(x2 + pad_x + 0.9999)),
        min(height, int(y2 + pad_y + 0.9999)),
    )


def _area_ratio(
    box: tuple[float, float, float, float],
    image_size: tuple[int, int],
) -> float:
    width, height = image_size
    return max(0.0, (box[2] - box[0]) * (box[3] - box[1])) / max(1, width * height)


def _int_box(box: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    return (int(box[0]), int(box[1]), int(box[2]), int(box[3]))


def _duration_ms(started: float) -> int:
    return max(0, int((monotonic() - started) * 1000))


def _env(primary: str, fallback: str, default: str) -> str:
    return os.getenv(primary) or os.getenv(fallback) or default


def _resize_for_inference(image: object, *, long_edge: int) -> tuple[object, float]:
    width, height = image.size
    if long_edge <= 0 or max(width, height) <= long_edge:
        return image, 1.0
    scale = long_edge / max(width, height)
    resized = image.resize((max(1, int(width * scale)), max(1, int(height * scale))))
    return resized, scale
