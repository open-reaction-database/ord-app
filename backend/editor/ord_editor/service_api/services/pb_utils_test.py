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
"""Unit tests for the protobuf helpers: (de)serialization and validation."""

import pyarrow
import pytest
from google.protobuf import text_format
from ord_schema.proto.dataset_pb2 import Dataset
from ord_schema.proto.reaction_pb2 import Reaction, ReactionNotes
from ord_schema.validations import ValidationOutput

from ord_editor.conftest import read_testdata_text
from ord_editor.service_api.services.pb_utils import (
    MAP_FILE_EXT_TO_DATASET_KIND,
    MAP_FILE_EXT_TO_PB_KIND,
    load_dataset_message,
    load_message,
    validate_pb_kind_by_file_ext,
    validate_pb_reaction,
    validation_findings,
    write_dataset_message,
    write_message,
)

SUGGEST_SOURCE = (
    "Suggestion: add a doi, patent, or publication_url to the reaction provenance"
)


def _example_dataset() -> Dataset:
    dataset = Dataset()
    text_format.Parse(read_testdata_text("full.txtpb"), dataset)
    dataset.name = dataset.name or "full"
    dataset.description = dataset.description or "A test dataset"
    return dataset


def test_validate_pb_kind_parquet_only_for_dataset_map():
    # Parquet is dataset-level; it is not a valid kind for the per-message (Reaction) map.
    assert validate_pb_kind_by_file_ext("dataset.parquet") is None
    assert (
        validate_pb_kind_by_file_ext("dataset.parquet", MAP_FILE_EXT_TO_DATASET_KIND)
        == "parquet"
    )
    # The per-message protobuf kinds remain valid under both maps.
    assert validate_pb_kind_by_file_ext("dataset.binpb") == "binpb"
    assert ".parquet" not in MAP_FILE_EXT_TO_PB_KIND


def test_parquet_round_trip_preserves_dataset():
    dataset = _example_dataset()
    parquet_bytes = write_dataset_message(dataset, "parquet")

    loaded = load_dataset_message(parquet_bytes, "parquet")
    assert loaded.name == dataset.name
    assert loaded.description == dataset.description
    assert len(loaded.reactions) == len(dataset.reactions)
    # Reaction payloads survive the columnar round-trip byte-for-byte.
    assert [r.SerializeToString() for r in loaded.reactions] == [
        r.SerializeToString() for r in dataset.reactions
    ]


@pytest.mark.parametrize("kind", ("binpb", "json", "txtpb"))
def test_dataset_helpers_delegate_for_non_parquet_kinds(kind):
    dataset = _example_dataset()
    loaded = load_dataset_message(write_dataset_message(dataset, kind), kind)
    assert loaded.name == dataset.name
    assert len(loaded.reactions) == len(dataset.reactions)


@pytest.mark.parametrize("kind", ("binpb", "json", "txtpb"))
def test_write_message_round_trips_non_ascii_text(kind):
    reaction = Reaction(
        notes=ReactionNotes(procedure_details="Stirred in 5 µL THF at 25 °C – 2 h")
    )
    assert load_message(write_message(reaction, kind), Reaction, kind) == reaction


def test_load_malformed_parquet_raises():
    with pytest.raises(
        (ValueError, pyarrow.ArrowException), match="Parquet magic bytes not found"
    ):
        load_dataset_message(b"this is not a parquet file", "parquet")


def test_write_parquet_requires_reactions_and_description():
    # ord-schema's Parquet writer requires a non-empty description and at least one reaction.
    no_reactions = Dataset(name="n", description="d")
    with pytest.raises(ValueError, match="Dataset has no reactions"):
        write_dataset_message(no_reactions, "parquet")


def _example_reaction() -> Reaction:
    dataset = Dataset()
    text_format.Parse(read_testdata_text("ord-nielsen-example.txtpb"), dataset)
    return dataset.reactions[0]


def test_validation_findings_strips_message_names():
    output = ValidationOutput(
        errors=['Reaction.inputs["base"].components[0]: Compounds require an amount'],
        warnings=["Reaction.notes: Consider adding notes"],
        info=[f"Reaction: {SUGGEST_SOURCE}"],
    )
    assert validation_findings(output) == {
        "errors": ['inputs["base"].components[0]: Compounds require an amount'],
        "warnings": ["notes: Consider adding notes"],
        "info": [SUGGEST_SOURCE],
    }


def test_validate_pb_reaction_without_a_reaction():
    assert validate_pb_reaction(None) == (
        None,
        {"errors": [], "warnings": [], "info": []},
    )


def test_validate_pb_reaction_reports_info_without_invalidating():
    reaction = _example_reaction()
    reaction.provenance.ClearField("doi")
    reaction.provenance.ClearField("publication_url")
    assert validate_pb_reaction(reaction) == (
        True,
        {"errors": [], "warnings": [], "info": [SUGGEST_SOURCE]},
    )


def test_validate_pb_reaction_reports_errors_beside_info():
    is_valid, validation = validate_pb_reaction(Reaction())
    assert is_valid is False
    assert "Reaction requires provenance" in validation["errors"]
    assert validation["info"] == [SUGGEST_SOURCE]


def test_validate_pb_reaction_reports_a_raised_error_alone():
    is_valid, validation = validate_pb_reaction(Reaction(), raise_on_error=True)
    assert is_valid is False
    assert len(validation["errors"]) == 1
    assert validation["warnings"] == validation["info"] == []
