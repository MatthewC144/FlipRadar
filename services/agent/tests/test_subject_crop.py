from __future__ import annotations

import time
import unittest
from unittest.mock import patch

from flipradar_agent.subject_crop import (
    MissingImageProcessor,
    SubjectCropBox,
    SubjectCropConfig,
    SubjectCropService,
)


_ORIGINAL_IMPORT = __import__


class FakeImageProcessor:
    def __init__(self, size: tuple[int, int] = (1000, 800)) -> None:
        self.size = size
        self.crops: list[tuple[int, int, int, int]] = []

    def oriented_size(self, image_bytes: bytes) -> tuple[int, int]:
        self.last_size_bytes = image_bytes
        return self.size

    def crop_jpeg(
        self,
        image_bytes: bytes,
        box: tuple[int, int, int, int],
    ) -> tuple[bytes, tuple[int, int]]:
        self.crops.append(box)
        return b"cropped-jpeg", (box[2] - box[0], box[3] - box[1])


class FakeDetector:
    provider_id = "fake-grounding-dino"

    def __init__(self, boxes: list[SubjectCropBox]) -> None:
        self.boxes = boxes
        self.prompts: list[str] = []

    def detect(
        self,
        *,
        image_bytes: bytes,
        image_size: tuple[int, int],
        prompt: str,
        config: SubjectCropConfig,
    ) -> list[SubjectCropBox]:
        del image_bytes, image_size, config
        self.prompts.append(prompt)
        return self.boxes


class SubjectCropServiceTests(unittest.TestCase):
    def test_selects_ranked_detector_box_and_applies_padding(self) -> None:
        image_processor = FakeImageProcessor()
        detector = FakeDetector(
            [
                SubjectCropBox(10, 10, 200, 160, 0.31, "background"),
                SubjectCropBox(300, 250, 700, 550, 0.86, "diecast toy car"),
            ]
        )
        service = SubjectCropService(
            config=SubjectCropConfig(enabled=True, category_hint="diecast"),
            detector=detector,
            image_processor=image_processor,
        )

        result = service.crop(b"original-jpeg")

        self.assertEqual(result.status, "success")
        self.assertEqual(result.frame_bytes, b"cropped-jpeg")
        self.assertEqual(result.provider_id, "fake-grounding-dino")
        self.assertEqual(result.selected_box, (300, 250, 700, 550))
        self.assertEqual(result.padded_box, (240, 205, 760, 595))
        self.assertEqual(result.crop_size, (520, 390))
        self.assertEqual(image_processor.crops, [(240, 205, 760, 595)])
        self.assertIn("diecast toy car", detector.prompts[0])
        self.assertGreaterEqual(result.duration_ms, 0)

    def test_fails_open_to_original_frame_when_detector_has_no_box(self) -> None:
        service = SubjectCropService(
            config=SubjectCropConfig(enabled=True),
            detector=FakeDetector([]),
            image_processor=FakeImageProcessor(),
        )

        result = service.crop(b"original-jpeg")

        self.assertEqual(result.status, "error")
        self.assertEqual(result.frame_bytes, b"original-jpeg")
        self.assertEqual(result.fallback_reason, "no_detection")
        self.assertIn("original frame was used", result.warning or "")

    def test_records_detector_latency(self) -> None:
        class SlowDetector(FakeDetector):
            def detect(self, **kwargs):  # type: ignore[no-untyped-def]
                time.sleep(0.01)
                return super().detect(**kwargs)

        service = SubjectCropService(
            config=SubjectCropConfig(enabled=True),
            detector=SlowDetector([SubjectCropBox(100, 100, 400, 400, 0.9, "toy car")]),
            image_processor=FakeImageProcessor(),
        )

        result = service.crop(b"original-jpeg")

        self.assertEqual(result.status, "success")
        self.assertGreaterEqual(result.duration_ms, 9)

    def test_enabled_environment_without_crop_extra_fails_open(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_SUBJECT_CROP_ENABLED": "1",
                "FLIPRADAR_GDINO_MODEL_ID": "IDEA-Research/grounding-dino-tiny",
            },
            clear=False,
        ), patch("builtins.__import__", side_effect=_missing_crop_extra_import):
            service = SubjectCropService.from_environment()

        self.assertIsInstance(service.image_processor, MissingImageProcessor)
        result = service.crop(b"original-frame")

        self.assertEqual(result.status, "error")
        self.assertEqual(result.frame_bytes, b"original-frame")
        self.assertEqual(result.fallback_reason, "RuntimeError")
        self.assertIn("original frame was used", result.warning or "")


def _missing_crop_extra_import(name, *args, **kwargs):  # type: ignore[no-untyped-def]
    if name in {"PIL", "torch", "transformers"}:
        raise ImportError(name)
    return _ORIGINAL_IMPORT(name, *args, **kwargs)


if __name__ == "__main__":
    unittest.main()
