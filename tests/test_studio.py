from studio import finish, survey


def test_caption_filter_writes_lf_text_and_counter(tmp_path):
    f = tmp_path / "c.txt"
    flt = finish.caption_filter({"text": "a\nb", "t": 1, "dur": 3}, 1080, 1920, f)
    assert f.read_bytes() == b"a\nb"          # CRLF would draw a blank line in drawtext
    assert flt.startswith("drawtext=") and "between(t,1,4)" in flt
    finish.caption_filter({"text": "", "t": 2, "dur": 4, "counter": {"from": 3, "to": 87, "fmt": " km/h"}}, 1080, 1920, f)
    assert f.read_text() == "%{eif:3+(87-3)*min(1,max(0,(t-2)/3.75)):d} km/h"


def test_parse_views():
    assert survey.parse_views("front:0:0:90,up:0:80:100")[1] == ("up", 0.0, 80.0, 100.0)
    assert survey.hms(75) == "1:15" or survey.hms(75).endswith("1:15")
