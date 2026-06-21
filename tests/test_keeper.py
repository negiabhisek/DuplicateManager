import pytest
from duplicatemanager.core.exact_duplicates import ExactDuplicateFile, ExactDuplicateGroup, PhysicalFileGroup
from duplicatemanager.core.keeper import KeeperEngine, is_backup_or_temp, is_copy_looking


def test_backup_and_copy_helpers():
    assert is_backup_or_temp("F:/Photos/Backup/file.jpg") is True
    assert is_backup_or_temp("F:/Photos/Temp/file.jpg") is True
    assert is_backup_or_temp("F:/Photos/tmp/file.jpg") is True
    assert is_backup_or_temp("F:/Photos/Normal/file.jpg") is False

    assert is_copy_looking("file_copy.jpg") is True
    assert is_copy_looking("file - Copy.jpg") is True
    assert is_copy_looking("file (1).jpg") is True
    assert is_copy_looking("file_1.jpg") is True
    assert is_copy_looking("file.jpg") is False


def test_keeper_rules_priority():
    f1 = ExactDuplicateFile(
        file_id=1,
        canonical_path="F:/Photos/Normal/file.jpg",
        display_path="Normal/file.jpg",
        size_bytes=100,
        mtime_ns=2000,
        ctime_ns=2000,
        device_id=1,
        file_id_fs=1,
        volume_id="vol1",
        is_symlink=False,
        is_junction=False,
        is_mount=False,
        target_path=None,
        is_protected=False,
        priority=0,
    )
    # Protected copy
    f2 = ExactDuplicateFile(
        file_id=2,
        canonical_path="F:/Photos/Protected/file.jpg",
        display_path="Protected/file.jpg",
        size_bytes=100,
        mtime_ns=2000,
        ctime_ns=2000,
        device_id=1,
        file_id_fs=2,
        volume_id="vol1",
        is_symlink=False,
        is_junction=False,
        is_mount=False,
        target_path=None,
        is_protected=True,
        priority=0,
    )

    engine = KeeperEngine()
    # Protected preferred
    assert engine.select_keeper([f1, f2]) == f2


def test_keeper_rules_priority_value():
    f1 = ExactDuplicateFile(
        file_id=1,
        canonical_path="F:/Photos/Priority5/file.jpg",
        display_path="Priority5/file.jpg",
        size_bytes=100,
        mtime_ns=2000,
        ctime_ns=2000,
        device_id=1,
        file_id_fs=1,
        volume_id="vol1",
        is_symlink=False,
        is_junction=False,
        is_mount=False,
        target_path=None,
        is_protected=False,
        priority=5,
    )
    f2 = ExactDuplicateFile(
        file_id=2,
        canonical_path="F:/Photos/Priority10/file.jpg",
        display_path="Priority10/file.jpg",
        size_bytes=100,
        mtime_ns=2000,
        ctime_ns=2000,
        device_id=1,
        file_id_fs=2,
        volume_id="vol1",
        is_symlink=False,
        is_junction=False,
        is_mount=False,
        target_path=None,
        is_protected=False,
        priority=10,
    )

    engine = KeeperEngine()
    # Priority 10 preferred over 5
    assert engine.select_keeper([f1, f2]) == f2


def test_keeper_rules_age_and_copies():
    # Older file
    f1 = ExactDuplicateFile(
        file_id=1,
        canonical_path="F:/Photos/Normal/file.jpg",
        display_path="Normal/file.jpg",
        size_bytes=100,
        mtime_ns=1000,
        ctime_ns=1000,
        device_id=1,
        file_id_fs=1,
        volume_id="vol1",
        is_symlink=False,
        is_junction=False,
        is_mount=False,
        target_path=None,
        is_protected=False,
        priority=0,
    )
    # Newer copy-looking file
    f2 = ExactDuplicateFile(
        file_id=2,
        canonical_path="F:/Photos/Normal/file_copy.jpg",
        display_path="Normal/file_copy.jpg",
        size_bytes=100,
        mtime_ns=2000,
        ctime_ns=2000,
        device_id=1,
        file_id_fs=2,
        volume_id="vol1",
        is_symlink=False,
        is_junction=False,
        is_mount=False,
        target_path=None,
        is_protected=False,
        priority=0,
    )

    engine = KeeperEngine()
    assert engine.select_keeper([f1, f2]) == f1


def test_all_protected_group():
    f1 = ExactDuplicateFile(
        file_id=1,
        canonical_path="F:/Photos/P1/file.jpg",
        display_path="P1/file.jpg",
        size_bytes=100,
        mtime_ns=1000,
        ctime_ns=1000,
        device_id=1,
        file_id_fs=1,
        volume_id="vol1",
        is_symlink=False,
        is_junction=False,
        is_mount=False,
        target_path=None,
        is_protected=True,
    )
    f2 = ExactDuplicateFile(
        file_id=2,
        canonical_path="F:/Photos/P2/file.jpg",
        display_path="P2/file.jpg",
        size_bytes=100,
        mtime_ns=2000,
        ctime_ns=2000,
        device_id=1,
        file_id_fs=2,
        volume_id="vol1",
        is_symlink=False,
        is_junction=False,
        is_mount=False,
        target_path=None,
        is_protected=True,
    )
    pg1 = PhysicalFileGroup(physical_identity_key=("inode", 1, 1), files=[f1])
    pg2 = PhysicalFileGroup(physical_identity_key=("inode", 1, 2), files=[f2])
    group = ExactDuplicateGroup(full_hash="abc", size_bytes=100, physical_files=[pg1, pg2], relationships=set())

    engine = KeeperEngine()
    keeper, duplicates = engine.process_group(group)
    assert keeper == f1
    assert duplicates == []  # No duplicates to action because all are protected
