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
from ord_editor.conftest import is_placeholder_reaction_id
from ord_editor.service_api.services.reaction_ids import new_placeholder_reaction_id


def test_new_placeholder_reaction_id():
    placeholders = {new_placeholder_reaction_id() for _ in range(100)}
    assert len(placeholders) == 100
    assert all(is_placeholder_reaction_id(placeholder) for placeholder in placeholders)
