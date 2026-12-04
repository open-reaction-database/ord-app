# Copyright 2026 Open Reaction Database Project Authors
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
"""Placeholder reaction IDs for reactions the user has not given a usable ID."""

from uuid import uuid4

# ord-schema's submission update step matches this prefix to tell a placeholder from a
# reaction_id the user entered.
PLACEHOLDER_REACTION_ID_PREFIX = "editor-"


def new_placeholder_reaction_id() -> str:
    """Returns a fresh placeholder reaction_id: ``editor-`` and 32 lowercase hex digits.

    The editor gives one to a reaction that arrives without a reaction_id and to one
    whose reaction_id another reaction in its dataset already has. The hex part is a
    ``uuid4``, so placeholders do not collide across datasets either.
    """
    return f"{PLACEHOLDER_REACTION_ID_PREFIX}{uuid4().hex}"
