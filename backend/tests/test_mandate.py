"""The mandate with real cryptography (Biscuit, Ed25519): no simulation, no flag.

(a) an honest token passes, (b) a widened or edited token fails, (c) a token narrowed to the expert
grants only the reserved items, and only to the expert role, (d) a revoked token fails, (e) an expired one fails.
"""

import time

import pytest
from biscuit_auth import BiscuitBuilder, KeyPair

from spotreality import mandate
from spotreality.catalogue import RESERVED_FOR_EXPERT

ITEMS = frozenset({"vehicle.plate", "vehicle.damage_report", "health.er_report"})


@pytest.fixture
def auth() -> mandate.Authority:
    return mandate.Authority()


def mint(auth: mandate.Authority, ttl_s: float = 3600) -> str:
    return auth.mint(mandate_id="m1", recipient="insurer", purpose="car_claim", items=ITEMS,
                     reserved=RESERVED_FOR_EXPERT, expires_at=time.time() + ttl_s)


def wrap(token: str) -> dict:
    return {"biscuit": token}


# --- (a) honest -------------------------------------------------------------------------

def test_honest_token_verifies_and_grants_exactly_its_items(auth):
    token = wrap(mint(auth))
    assert auth.verify(token) is None
    assert auth.check_active(token, time.time()) is None
    assert auth.granted(token, "insurer", time.time()) == ITEMS


def test_authority_block_carries_the_mandate_terms(auth):
    source = mandate.authority_source(mint(auth), auth.public_key_hex)
    for term in ['mandate_id("m1")', 'purpose("car_claim")', 'recipient("insurer")', 'right("vehicle.plate")',
                 'reserved("vehicle.odometer")', 'reserved("vehicle.service_history")', "expires_at(",
                 'role("expert")']:
        assert term in source


def test_mint_refuses_items_that_are_never_shareable(auth):
    with pytest.raises(ValueError):
        auth.mint(mandate_id="m1", recipient="insurer", purpose="car_claim", items={"bank.balance"},
                  reserved=frozenset(), expires_at=time.time() + 60)


# --- (b) widened or edited --------------------------------------------------------------

def test_appended_block_adding_a_right_is_refused(auth):
    widened = mandate.widen_attempt(mint(auth), auth.public_key_hex, "bank.balance")
    problem = auth.verify(wrap(widened))
    assert problem and "attenuation" in problem
    assert "bank.balance" not in auth.granted(wrap(widened), "insurer", time.time())  # and Biscuit ignores it anyway


def test_appended_rule_is_refused(auth):
    from biscuit_auth import Algorithm, Biscuit, BlockBuilder, PublicKey
    token = Biscuit.from_base64(mint(auth), PublicKey.from_bytes(bytes.fromhex(auth.public_key_hex), Algorithm.Ed25519))
    with_rule = token.append(BlockBuilder('readable($i) <- right($i);')).to_base64()
    assert "attenuation" in auth.verify(wrap(with_rule))


def test_token_forged_with_another_key_is_refused(auth):
    forged = BiscuitBuilder('mandate_id("m1"); right("bank.balance");').build(KeyPair().private_key).to_base64()
    assert "signature" in auth.verify(wrap(forged))


def test_edited_bytes_break_the_signature(auth):
    token = mint(auth)
    raw = bytearray(mandate.decode(token))
    raw[len(raw) // 2] ^= 0x01
    assert "signature" in auth.verify(wrap(mandate.encode(bytes(raw))))


@pytest.mark.parametrize("bad", [{}, {"biscuit": 1}, {"biscuit": "not a token"}, {"biscuit": "x" * 9000},
                                 {"biscuit": "", "extra": 1}, None, "token"])
def test_malformed_tokens_are_refused(auth, bad):
    assert auth.verify(bad)
    assert auth.check_active(bad, time.time())
    assert auth.granted(bad, "insurer", time.time()) == frozenset()


# --- (c) narrowed to the expert ---------------------------------------------------------

def test_reserved_items_need_the_expert_role(auth):
    token = wrap(mint(auth))
    assert not RESERVED_FOR_EXPERT & auth.granted(token, "insurer", time.time())
    assert RESERVED_FOR_EXPERT <= auth.granted(token, "expert", time.time())


def test_expert_narrowed_token_grants_only_reserved_items_to_the_expert(auth):
    narrowed = wrap(mandate.attenuate(mint(auth), auth.public_key_hex, sorted(RESERVED_FOR_EXPERT)))
    assert auth.verify(narrowed) is None
    assert auth.granted(narrowed, "expert", time.time()) == RESERVED_FOR_EXPERT
    assert auth.granted(narrowed, "insurer", time.time()) == frozenset()


def test_narrowed_token_cannot_add_rights(auth):
    narrowed = mandate.attenuate(mint(auth), auth.public_key_hex, sorted(RESERVED_FOR_EXPERT))
    widened = mandate.widen_attempt(narrowed, auth.public_key_hex, "bank.balance")
    assert "attenuation" in auth.verify(wrap(widened))
    # Narrowing again to an item outside the first narrowing grants nothing: checks only accumulate.
    again = wrap(mandate.attenuate(narrowed, auth.public_key_hex, ["vehicle.plate"]))
    assert auth.verify(again) is None
    assert auth.granted(again, "expert", time.time()) == frozenset()


def test_attenuate_refuses_items_outside_the_catalogue(auth):
    with pytest.raises(ValueError):
        mandate.attenuate(mint(auth), auth.public_key_hex, ["vehicle.*"])


# --- (d) revoked, (e) expired -----------------------------------------------------------

def test_revoked_token_and_its_narrowed_children_fail(auth):
    token = mint(auth)
    narrowed = mandate.attenuate(token, auth.public_key_hex, sorted(RESERVED_FOR_EXPERT))
    auth.revoke(token)
    for t in (token, narrowed):
        assert auth.verify(wrap(t)) is None  # still Dana's signature...
        assert "revoked" in auth.check_active(wrap(t), time.time())  # ...but on the deny list


def test_revoking_one_mandate_leaves_another_valid(auth):
    first, second = mint(auth), mint(auth)
    auth.revoke(first)
    assert auth.check_active(wrap(second), time.time()) is None


def test_expired_token_fails(auth):
    token = wrap(mint(auth, ttl_s=60))
    later = time.time() + 120
    assert "expired" in auth.check_active(token, later)
    assert auth.granted(token, "insurer", later) == frozenset()  # Biscuit's own time check agrees


# --- The root key -----------------------------------------------------------------------

def test_root_key_loaded_from_the_path_in_the_env(tmp_path, monkeypatch):
    key = KeyPair()
    path = tmp_path / "dana-root.key"
    path.write_text(key.private_key.to_bytes().hex())
    monkeypatch.setenv(mandate.ROOT_KEY_ENV, str(path))
    assert mandate.Authority.from_env().public_key_hex == key.public_key.to_bytes().hex()


def test_missing_root_key_file_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setenv(mandate.ROOT_KEY_ENV, str(tmp_path / "absent.key"))
    with pytest.raises(mandate.MandateKeyError):
        mandate.Authority.from_env()


def test_without_env_a_fresh_key_is_generated(monkeypatch):
    monkeypatch.delenv(mandate.ROOT_KEY_ENV, raising=False)
    assert mandate.Authority.from_env().public_key_hex != mandate.Authority.from_env().public_key_hex
