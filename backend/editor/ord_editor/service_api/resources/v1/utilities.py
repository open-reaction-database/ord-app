# Copyright 2024 Open Reaction Database Project Authors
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

"""Utility API endpoints."""

from fastapi import APIRouter, Request, Response
from ord_schema import resolvers
from ord_schema.message_helpers import create_message, molblock_from_compound
from ord_schema.proto.reaction_pb2 import Compound
from ord_schema.validations import (
    ValidationOptions,
    ValidationOutput,
    validate_message,
)

from ord_editor.service_api.schemas.utilites import (
    ResolveCompoundInputs,
    ResolveCompoundOutputs,
)
from ord_editor.service_api.services.pb_utils import send_message, validation_findings
from ord_editor.service_api.services.resolvers import (
    canonicalize_smiles_cached,
    name_resolve_cached,
)

router = APIRouter(tags=["utilities"])


@router.post("/validate/{message_type}")
async def validate(message_type: str, request: Request) -> dict[str, list[str]]:
    """Validates a protocol buffer message."""
    message = create_message(message_type)
    message.ParseFromString(await request.body())
    if message == type(message)():  # Skip empty messages.
        return validation_findings(ValidationOutput())
    options = ValidationOptions(require_provenance=True)
    output = validate_message(message, raise_on_error=False, options=options)
    return validation_findings(output)


@router.get("/resolve_input", response_model=None)
async def resolve_input(input_string: str) -> str | Response:
    """Resolves an input string into a ReactionInput message."""
    try:
        return send_message(resolvers.resolve_input(input_string))
    except (ValueError, KeyError) as error:
        return Response(str(error), status_code=400)


@router.post("/resolve-compound", response_model=ResolveCompoundOutputs)
async def resolve_compound(inputs: ResolveCompoundInputs) -> dict | Response:
    """Resolves a compound identifier into a SMILES string."""
    try:
        resolver, smiles = await name_resolve_cached(
            inputs.identifier_type, inputs.identifier
        )
        return {"smiles": canonicalize_smiles_cached(smiles), "resolver": resolver}
    except ValueError as error:
        return Response(str(error), status_code=400)


@router.get("/canonicalize-smiles", response_model=None)
async def canonicalize_smiles(smiles: str) -> str | Response:
    """Canonicalizes a SMILES string."""
    try:
        return resolvers.canonicalize_smiles(smiles)
    except ValueError as error:
        return Response(str(error), status_code=400)


@router.post("/get_molblock", response_model=None)
async def get_molblock(request: Request) -> str | Response:
    """Returns a MolBlock for the given Compound message."""
    compound = Compound.FromString(await request.body())
    try:
        return molblock_from_compound(compound)
    except ValueError as error:
        return Response(str(error), status_code=400)
