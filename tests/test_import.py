def test_package_import_has_no_side_effects():
    import duplicatemanager

    assert duplicatemanager.__version__
