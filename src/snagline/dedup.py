# Copyright 2026 SNAGLINE contributors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Fingerprint deduplication for event payloads.

Maintains an in-memory hash set of normalized payload digests to suppress
duplicate consecutive transmissions.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def _typed_key(value: Any) -> tuple[str, str, Any]:
    """Encode non-JSON payloads without conflating bytes, paths and text."""
    if isinstance(value, dict):
        data: Any = sorted((_typed_key(k), _typed_key(v)) for k, v in value.items())
    elif isinstance(value, (set, frozenset)):
        data = sorted(_typed_key(item) for item in value)
    elif isinstance(value, (tuple, list)):
        data = [_typed_key(item) for item in value]
    elif isinstance(value, (bytes, bytearray)):
        data = value.hex()
    else:
        data = str(value)
    cls = type(value)
    return cls.__module__, cls.__qualname__, data


class EventDeduplicator:
    """In-memory payload deduplication filter."""

    def __init__(self) -> None:
        self._seen_hashes: set[str] = set()

    def is_duplicate(self, payload: Any) -> bool:
        """Check if payload digest has already been observed."""
        try:
            normalized = json.dumps(payload, sort_keys=True)
        except TypeError:
            # Separate fallback keys from ordinary JSON, including lookalike lists.
            normalized = "typed:" + json.dumps(_typed_key(payload))
        h = hashlib.sha256(normalized.encode()).hexdigest()
        if h in self._seen_hashes:
            return True
        self._seen_hashes.add(h)
        return False

    def clear(self) -> None:
        """Reset seen hashes to release fingerprint cache memory."""
        self._seen_hashes.clear()
