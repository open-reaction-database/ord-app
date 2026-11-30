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
from ord_schema.proto.reaction_pb2 import Reaction, ReactionNotes


def test_validate_skips_an_empty_message(api_client):
    response = api_client.post("/api/v1/validate/Reaction", content=b"")
    assert response.raise_for_status().json() == {
        "errors": [],
        "warnings": [],
        "info": [],
    }


def test_validate_reports_errors_and_info(api_client):
    reaction = Reaction(notes=ReactionNotes(procedure_details="Stir."))
    response = api_client.post(
        "/api/v1/validate/Reaction", content=reaction.SerializeToString()
    )
    validation = response.raise_for_status().json()
    assert "Reaction requires provenance" in validation["errors"]
    assert validation["info"] == [
        "Suggestion: add a doi, patent, or publication_url to the reaction provenance"
    ]
