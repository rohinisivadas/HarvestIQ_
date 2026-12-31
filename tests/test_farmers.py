from farmers import UNIDENTIFIED, assign_farmer_codes, build_code_map, classify_type, clean_mobile


def row(t, code, mob):
    return dict(type=t, party_code=code, mobile=mob)


def test_type_variants():
    assert {classify_type(x) for x in ["Purchase", "PUR", "Buy"]} == {"purchase"}
    assert {classify_type(x) for x in ["Sale", "SALE"]} == {"sale"}
    assert classify_type("Dispatch") == "dispatch"
    assert classify_type("Return") == "unknown"


def test_codes_are_sorted_and_zero_padded():
    m = build_code_map(["F1002", "F1000", "F1001", "F1000"])
    assert m == {"F1000": "F001", "F1001": "F002", "F1002": "F003"}


def test_codes_do_not_depend_on_row_order():
    rows = [row("PUR", "F1002", ""), row("PUR", "F1000", ""), row("Buy", "F1001", "")]
    a, _ = assign_farmer_codes(rows)
    b, _ = assign_farmer_codes(list(reversed(rows)))
    assert a == list(reversed(b))


def test_same_input_gives_same_codes():
    rows = [row("PUR", "F1001", "9000000001"), row("Buy", "", "9000000001"), row("Sale", "K1", "")]
    assert assign_farmer_codes(rows) == assign_farmer_codes(rows)


def test_missing_code_recovered_by_mobile():
    out, _ = assign_farmer_codes([row("PUR", "F1000", "9000000001"), row("Buy", "", "9000000001")])
    assert out == [("F001", "client_code"), ("F001", "mobile_match")]


def test_ambiguous_mobile_is_not_used():
    rows = [row("PUR", "F1000", "9000000001"), row("PUR", "F1001", "9000000001"), row("Buy", "", "9000000001")]
    out, _ = assign_farmer_codes(rows)
    assert out[2] == (UNIDENTIFIED, "unidentified")


def test_unidentified_purchase_is_flagged_not_dropped():
    out, _ = assign_farmer_codes([row("PUR", "F1000", ""), row("Buy", "", "")])
    assert out[1] == (UNIDENTIFIED, "unidentified")


def test_sales_have_no_farmer_code():
    out, _ = assign_farmer_codes([row("SALE", "K01", "9000000001"), row("PUR", "F1000", "")])
    assert out[0] == (None, "not_a_purchase")


def test_sale_party_codes_do_not_use_up_farmer_numbers():
    out, _ = assign_farmer_codes([row("SALE", "A00", ""), row("PUR", "F1000", "")])
    assert out[1][0] == "F001"


def test_mobile_cleaning():
    assert clean_mobile("90000 00001") == "9000000001"
    assert clean_mobile("12345") == ""
