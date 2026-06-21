from types import SimpleNamespace

from duplicatemanager.core.filesystem import (
    CTIME_SEMANTICS,
    build_file_identity,
    canonicalize_path,
    default_case_sensitive,
    display_path,
    volume_identifier,
)


def test_display_path_preserves_original_user_string():
    original = r"..\Photos\Keep\IMG_0001.JPG"

    assert display_path(original) == original


def test_canonicalize_path_normalizes_windows_paths_case_and_segments():
    canonical = canonicalize_path(
        r"C:\Users\Test\Photos\..\Keep\IMG_0001.JPG",
        platform="windows",
    )

    assert canonical == r"c:\users\test\keep\img_0001.jpg"


def test_canonicalize_path_supports_case_sensitive_and_case_insensitive_posix_modes():
    case_sensitive = canonicalize_path(
        "/Volumes/Archive/Photos/../Keep/IMG_0001.JPG",
        platform="posix",
        case_sensitive=True,
    )
    case_insensitive = canonicalize_path(
        "/Volumes/Archive/Photos/../Keep/IMG_0001.JPG",
        platform="posix",
        case_sensitive=False,
    )

    assert case_sensitive == "/Volumes/Archive/Keep/IMG_0001.JPG"
    assert case_insensitive == "/volumes/archive/keep/img_0001.jpg"


def test_default_case_sensitive_matches_platform_defaults_and_allows_override():
    assert default_case_sensitive(platform="windows") is False
    assert default_case_sensitive(platform="linux") is True


def test_volume_identifier_supports_windows_drives_unc_paths_and_posix_roots():
    assert volume_identifier(r"c:\photos\keep\img.jpg", platform="windows") == "c:"
    assert (
        volume_identifier(r"\\server\share\photos\keep\img.jpg", platform="windows")
        == r"\\server\share"
    )
    assert volume_identifier("/mnt/archive/photos/img.jpg", platform="posix") == "/"


def test_build_file_identity_tracks_hard_links_by_device_and_file_id():
    first = build_file_identity(
        r"C:\Photos\Keep\IMG_0001.JPG",
        platform="windows",
        stat_result=SimpleNamespace(
            st_size=1024,
            st_mtime_ns=1234,
            st_ctime_ns=5678,
            st_dev=11,
            st_ino=99,
        ),
    )
    second = build_file_identity(
        r"C:\Photos\Dupes\IMG_0001_copy.JPG",
        platform="windows",
        stat_result=SimpleNamespace(
            st_size=1024,
            st_mtime_ns=1234,
            st_ctime_ns=5678,
            st_dev=11,
            st_ino=99,
        ),
    )

    assert first.refers_to_same_physical_file(second) is True
    assert first.physical_identity_key == ("device-file", 11, 99)
    assert first.volume_id == "c:"
    assert first.ctime_semantics == CTIME_SEMANTICS


def test_build_file_identity_distinguishes_cross_volume_copies():
    left = build_file_identity(
        r"C:\Photos\Keep\IMG_0001.JPG",
        platform="windows",
        stat_result=SimpleNamespace(
            st_size=1024,
            st_mtime=2.5,
            st_ctime=5.5,
            st_dev=11,
            st_ino=99,
        ),
    )
    right = build_file_identity(
        r"D:\Photos\Keep\IMG_0001.JPG",
        platform="windows",
        stat_result=SimpleNamespace(
            st_size=1024,
            st_mtime=2.5,
            st_ctime=5.5,
            st_dev=22,
            st_ino=99,
        ),
    )

    assert left.refers_to_same_physical_file(right) is False
    assert left.file_id == right.file_id == 99
    assert left.device_id == 11
    assert right.device_id == 22
    assert left.mtime_ns == 2_500_000_000
    assert right.ctime_ns == 5_500_000_000
