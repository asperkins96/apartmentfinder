from apartmentfinder.agents.amenity import detect_in_unit_wd


def test_in_unit_wd_positive():
    wd, conf = detect_in_unit_wd("Beautiful 2BR with washer/dryer in unit and balcony")
    assert wd is True
    assert conf is not None and conf > 0.5


def test_in_unit_wd_negative():
    wd, conf = detect_in_unit_wd("Shared laundry in building only")
    assert wd is False
    assert conf is not None and conf > 0.5
