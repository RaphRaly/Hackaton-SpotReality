"""Spike S4 (throwaway): can our signed request ride inside an official A2A exchange?

Run from backend/ (a2a-sdk is NOT a project dependency, uv fetches it for this run only):
    uv run --with 'a2a-sdk[signing,http-server]' python spikes/a2a_spike.py

Three questions, verdict in docs/research/a2a-spike.md:
  1. Does our Ed25519 signature survive a JSON-RPC round trip through a2a-sdk (server + client in process)?
  2. Is a structured `data` part safe to carry the signed request, or must it travel as text?
  3. Can a2a-sdk sign and verify an A2A AgentCard with our Ed25519 key, against a pinned key?
"""

import asyncio
import json

import httpx
from a2a.client import ClientConfig, create_client
from a2a.helpers.proto_helpers import get_data_parts, get_text_parts, new_data_message, new_text_message
from a2a.server.agent_execution import AgentExecutor
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill, Role, SendMessageRequest
from a2a.utils.signing import create_agent_card_signer, create_signature_verifier
from google.protobuf.json_format import MessageToJson, Parse
from jwt.algorithms import OKPAlgorithm
from jwt.api_jwk import PyJWK
from starlette.applications import Starlette

from spotreality import identity

URL = "http://dana.test"
REQUEST = {"request_id": "spike1", "sender": "insurer", "items": ["vehicle.damage_report"], "note": "",
           "mandate": {"tampered": False, "budget": 20}}  # an int in the body, like a future real mandate


def card(name: str) -> AgentCard:
    return AgentCard(
        name=name, description="spike", version="0.1.0",
        supported_interfaces=[AgentInterface(protocol_binding="JSONRPC", url=URL + "/a2a", protocol_version="1.0")],
        capabilities=AgentCapabilities(streaming=False),
        default_input_modes=["text/plain", "application/json"], default_output_modes=["application/json"],
        skills=[AgentSkill(id="claim_items", name="Claim items", description="spike", tags=["claim"])],
    )


# --- 2. Wire format alone: protobuf JSON round trip ------------------------------------

def wire_round_trip(message) -> object:
    return Parse(MessageToJson(message), type(message)())


def question_2() -> None:
    verifier = identity.Verifier(pins={"insurer": identity.public_key_bytes("insurer")})
    as_data = wire_round_trip(new_data_message(identity.sign_request(REQUEST, "insurer"), role=Role.ROLE_USER))
    got = get_data_parts(as_data.parts)[0]
    print("2a. signed request as a DATA part   ->", verifier.verify(got),
          f"(ts came back as {type(got['auth']['ts']).__name__}, budget as {got['mandate']['budget']!r})")
    as_text = wire_round_trip(new_text_message(json.dumps(identity.sign_request(REQUEST, "insurer")), role=Role.ROLE_USER))
    print("2b. signed request as a TEXT part   ->", verifier.verify(json.loads(get_text_parts(as_text.parts)[0])))


# --- 1. Full JSON-RPC exchange in process ----------------------------------------------

class DanaExecutor(AgentExecutor):
    def __init__(self) -> None:
        self.verifier = identity.Verifier(pins={"insurer": identity.public_key_bytes("insurer")})

    async def execute(self, context, event_queue) -> None:
        request = json.loads(get_text_parts(context.message.parts)[0])
        check = self.verifier.verify(request)
        await event_queue.enqueue_event(new_data_message({"ok": check.ok, "reason": check.reason},
                                                         context_id=context.context_id))

    async def cancel(self, context, event_queue) -> None:
        raise NotImplementedError


async def question_1() -> None:
    dana_card = card("Dana")
    handler = DefaultRequestHandler(DanaExecutor(), InMemoryTaskStore(), dana_card)
    app = Starlette(routes=create_agent_card_routes(dana_card) + create_jsonrpc_routes(handler, "/a2a"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=URL) as http:
        client = await create_client(dana_card, ClientConfig(httpx_client=http, streaming=False))
        signed = identity.sign_request(REQUEST, "insurer")
        for label, payload in [("honest", signed), ("replay", signed),
                               ("impostor", identity.sign_request(REQUEST, "impostor"))]:
            msg = new_text_message(json.dumps(payload), role=Role.ROLE_USER)
            async for response in client.send_message(SendMessageRequest(message=msg)):
                print(f"1.  A2A JSON-RPC {label:8} ->", get_data_parts(response.message.parts)[0])


# --- 3. AgentCard signature (JWS) with our Ed25519 key ---------------------------------

def question_3() -> None:
    def jwk(name: str, private: bool) -> PyJWK:
        key = identity._private_key(name)
        obj = key if private else key.public_key()
        return PyJWK.from_dict(json.loads(OKPAlgorithm.to_jwk(obj)), algorithm="EdDSA")

    signed = create_agent_card_signer(jwk("insurer", True), {"alg": "EdDSA", "kid": "insurer", "typ": "JOSE"})(card("Insurer"))
    pinned = create_signature_verifier(lambda kid, jku: jwk("insurer", False), ["EdDSA"])
    pinned(signed)
    print("3a. insurer card, pinned insurer key -> valid")
    forged = create_agent_card_signer(jwk("impostor", True), {"alg": "EdDSA", "kid": "insurer", "typ": "JOSE"})(card("Insurer"))
    try:
        pinned(forged)
        print("3b. impostor card -> ACCEPTED (bad)")
    except Exception as e:
        print("3b. impostor card, pinned insurer key ->", type(e).__name__)


if __name__ == "__main__":
    question_2()
    asyncio.run(question_1())
    question_3()
