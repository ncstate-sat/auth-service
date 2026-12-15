"""Tests for how RoleMetadata.save reports duplicate-key errors from a concurrent write."""

import pytest
from models.RoleMetadata import DuplicateAliasError, RoleMetadata
from pymongo.errors import DuplicateKeyError

pytestmark = pytest.mark.usefixtures('in_memory_role_collections')

ROLE = 'viewer'


@pytest.fixture(autouse=True)
def existing_role(in_memory_casbin):
    in_memory_casbin.add_policy(ROLE, 'records', 'read')


def fail_writes_with_duplicate_key(monkeypatch, key_pattern):
    """Simulates another request winning the race, as a real MongoDB server reports it."""
    def raise_duplicate_key(*_args, **_kwargs):
        raise DuplicateKeyError('E11000 duplicate key error', 11000,
                                {'keyPattern': key_pattern, 'keyValue': {}})

    monkeypatch.setattr(RoleMetadata.collection, 'update_one', raise_duplicate_key)


def test_alias_index_conflict_is_reported_as_a_duplicate_alias(monkeypatch):
    fail_writes_with_duplicate_key(monkeypatch, {'alias_key': 1})

    with pytest.raises(DuplicateAliasError):
        RoleMetadata.save(ROLE, {'alias': 'Viewer'})


def test_role_index_conflict_is_not_reported_as_a_duplicate_alias(monkeypatch):
    fail_writes_with_duplicate_key(monkeypatch, {'role': 1})

    with pytest.raises(DuplicateKeyError):
        RoleMetadata.save(ROLE, {'description': 'Read-only access'})
