from pathlib import Path
import ledger


def test_parse_positive_and_currency():
    assert ledger.parse_amount("¥1,234.50") == 1234.50
    assert ledger.parse_amount("$99.9") == 99.90
    assert ledger.parse_amount("  100 ") == 100.00


def test_parse_negative_currency():
    assert ledger.parse_amount("-¥21.11") == -21.11
    assert ledger.parse_amount("-$42.00") == -42.00
    assert ledger.parse_amount("¥-15.50") == -15.50


def test_summarize_csv_accumulates(tmp_path: Path):
    p = tmp_path / "sample.csv"
    p.write_text(
        "category,amount\n"
        "GPU,-¥2.98\n"
        "gpu,-¥2.98\n"
        "GPU,-¥2.24\n"
        "Storage,¥10.00\n"
        ",\n"
        "storage,-¥3.50\n",
        encoding="utf-8",
    )
    res = ledger.summarize_csv(p)
    assert res == {"gpu": -8.20, "storage": 6.50}
