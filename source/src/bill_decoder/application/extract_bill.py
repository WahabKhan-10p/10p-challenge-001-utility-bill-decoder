"""Use case: read one bill image into evidence and a Level 1 bill (shared by CLI and app)."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

from bill_decoder.domain.consistency import CheckFailure, check_consistency
from bill_decoder.domain.errors import ConfigError, NotABillError
from bill_decoder.domain.evidence import BillEvidence
from bill_decoder.domain.facts import BillContext, build_context
from bill_decoder.domain.image import PreparedImage
from bill_decoder.domain.level1 import Level1Json, provider_from_bill_id
from bill_decoder.domain.project import Projection, project_level1
from bill_decoder.ports import EvidenceCache, ImagePreparer, VisionExtractor


@dataclass(frozen=True)
class BillReading:
    """The result of reading one bill."""

    bill_id: str
    image_sha256: str
    evidence: BillEvidence
    projection: Projection
    failures: tuple[CheckFailure, ...]
    from_cache: bool

    @property
    def level1_json(self) -> Level1Json:
        """The scored 18-key object."""
        return self.projection.bill.to_json()

    @cached_property
    def context(self) -> BillContext:
        """Inputs for the Level 2 calculators."""
        return build_context(self.evidence, self.projection.bill)

    @property
    def warnings(self) -> tuple[str, ...]:
        """Projection warnings plus failed consistency checks (values are never changed)."""
        checks = tuple(f"{f.check}: {f.detail}" for f in self.failures)
        return self.projection.warnings + checks


class ExtractBill:
    """Prepare the image, reuse cached evidence or call the vision model, then project."""

    def __init__(
        self,
        preparer: ImagePreparer,
        cache: EvidenceCache,
        extractor: VisionExtractor | None,
        cache_namespace: str,
    ) -> None:
        self._preparer = preparer
        self._cache = cache
        self._extractor = extractor
        self._namespace = cache_namespace

    def prepare(self, raw: bytes) -> PreparedImage:
        """Validate and re-encode untrusted bytes without reading the bill (ImageRejectedError)."""
        return self._preparer.prepare(raw)

    def __call__(self, raw: bytes, bill_id: str, *, refresh: bool = False) -> BillReading:
        """Read one bill. Raises ImageRejectedError, ConfigError, NotABillError or model errors."""
        image = self._preparer.prepare(raw)
        key = f"{image.sha256}__{self._namespace}"
        evidence = None if refresh else self._cache.get(key)
        from_cache = evidence is not None
        if evidence is None:
            if self._extractor is None:
                raise ConfigError("no API key and no cached evidence for this image")
            evidence = self._extractor.extract(image, provider_from_bill_id(bill_id))
            self._cache.put(key, evidence)
        if not evidence.is_electricity_bill:
            raise NotABillError(f"model reports image {image.sha256[:12]} is not a bill")
        projection = project_level1(evidence, bill_id=bill_id)
        failures = check_consistency(projection.bill, itemised=projection.itemised)
        return BillReading(
            bill_id=bill_id,
            image_sha256=image.sha256,
            evidence=evidence,
            projection=projection,
            failures=failures,
            from_cache=from_cache,
        )
