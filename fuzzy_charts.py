"""Đặc tả Vega-Lite để hiển thị từng bước suy luận trong Streamlit."""

from fuzzy_engine import INPUT_LEVELS, OUTPUT_LEVELS, FuzzyResult, fuzzify, output_memberships


INPUT_COLORS = ("#2563eb", "#16a34a", "#dc2626")
OUTPUT_COLORS = ("#16a34a", "#2563eb", "#ca8a04", "#ea580c", "#dc2626")


def _base(title: str, domain: list[float], x_title: str) -> dict:
    return {
        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
        "title": {"text": title, "anchor": "start"},
        "height": 230,
        "encoding": {
            "x": {"field": "x", "type": "quantitative", "title": x_title,
                  "scale": {"domain": domain, "nice": False}},
            "y": {"field": "degree", "type": "quantitative", "title": "Độ thuộc μ",
                  "scale": {"domain": [0, 1.05], "nice": False},
                  "axis": {"values": [0, 0.25, 0.5, 0.75, 1]}},
        },
        "layer": [],
    }


def _series(levels: tuple[str, ...], colors: tuple[str, ...]) -> dict:
    return {
        "field": "term", "type": "nominal", "title": None,
        "scale": {"domain": list(levels), "range": list(colors)},
        "legend": {"orient": "bottom", "columns": 3},
    }


def input_membership_chart(title: str, value: float) -> dict:
    """Ba đường thuộc, đường x thực tế, giao điểm và đường chiếu lên trục μ."""
    degrees = fuzzify(value)
    # Đưa chính xác x hiện tại vào đường vẽ, kể cả trung bình 1/3 hoặc 2/3.
    xs = sorted({index / 100 for index in range(301)} | {value})
    curves = [
        {"x": x, "degree": degree, "term": term}
        for x in xs for term, degree in fuzzify(x).items()
    ]
    points = [{"x": value, "degree": degree, "term": term} for term, degree in degrees.items()]
    guides = [{**point, "x": 0, "x_end": value} for point in points if point["degree"] > 0]
    color = _series(INPUT_LEVELS, INPUT_COLORS)
    spec = _base(title, [0, 3], "Điểm trung bình biểu hiện (x)")
    # Đường rule đứng không kế thừa trường y của đường cong.
    spec["layer"] = [
        {"data": {"values": curves}, "mark": {"type": "line", "strokeWidth": 2.5},
         "encoding": {"color": color,
                      "strokeDash": {"field": "term", "type": "nominal",
                                     "scale": {"domain": list(INPUT_LEVELS), "range": [[1, 0], [6, 3], [3, 3]]},
                                     "legend": None}}},
        {"data": {"values": [{"x": value}]},
         "mark": {"type": "rule", "color": "#737373", "strokeDash": [5, 4], "strokeWidth": 2},
         "encoding": {"y": {"value": 0}, "y2": {"value": "height"},
                      "tooltip": [{"field": "x", "type": "quantitative", "title": "Điểm thực tế", "format": ".4f"}]}},
        {"data": {"values": guides}, "mark": {"type": "rule", "strokeDash": [3, 3], "opacity": 0.65},
         "encoding": {"x2": {"field": "x_end"}, "color": color}},
        {"data": {"values": points}, "mark": {"type": "point", "filled": True, "size": 95, "clip": False},
         "encoding": {"color": color, "tooltip": [
             {"field": "term", "type": "nominal", "title": "Tập mờ"},
             {"field": "x", "type": "quantitative", "title": "Điểm thực tế", "format": ".4f"},
             {"field": "degree", "type": "quantitative", "title": "Độ thuộc", "format": ".4f"},
         ]}},
    ]
    return spec


def output_membership_chart(label: str, strength: float) -> dict:
    """Hàm thuộc gốc và diện tích sau cắt min(α, μ) của một mức kết luận."""
    color = OUTPUT_COLORS[OUTPUT_LEVELS.index(label)]
    # Thêm các điểm gãy do phép cắt để đường vẽ giữ đúng hình thang.
    center = OUTPUT_LEVELS.index(label) * 25
    xs = sorted({index / 10 for index in range(1001)} | {
        point for point in (center - 25 * (1 - strength), center + 25 * (1 - strength))
        if 0 <= point <= 100
    })
    rows = []
    for x in xs:
        original = output_memberships(x)[label]
        rows.append({"x": x, "original": original, "degree": min(strength, original)})
    spec = _base(label, [0, 100], "Chỉ số stress (z)")
    spec["layer"] = [
        {"data": {"values": rows},
         "mark": {"type": "line", "color": "#737373", "strokeDash": [6, 4], "strokeWidth": 1.5},
         "encoding": {"y": {"field": "original", "type": "quantitative"}}},
        {"data": {"values": rows}, "mark": {"type": "area", "color": color, "opacity": 0.25}},
        {"data": {"values": rows}, "mark": {"type": "line", "color": color, "strokeWidth": 2.5},
         "encoding": {"tooltip": [
             {"field": "x", "type": "quantitative", "title": "Chỉ số", "format": ".2f"},
             {"field": "original", "type": "quantitative", "title": "Độ thuộc gốc", "format": ".3f"},
             {"field": "degree", "type": "quantitative", "title": "Sau cắt", "format": ".3f"},
         ]}},
        {"data": {"values": [{"degree": strength}]},
         "mark": {"type": "rule", "color": color, "strokeDash": [3, 3], "opacity": 0.8},
         "encoding": {"x": {"value": 0}, "x2": {"value": "width"}}},
    ]
    return spec


def aggregated_output_chart(result: FuzzyResult) -> dict:
    """Năm đường đã cắt, vùng bao max và đường đứng tại trọng tâm."""
    clipped = [
        {"x": x, "degree": min(result.output_strengths[label], degree), "term": label}
        for x in result.universe for label, degree in output_memberships(x).items()
    ]
    envelope = [{"x": x, "degree": degree} for x, degree in zip(result.universe, result.aggregated_output)]
    spec = _base("Vùng tổng hợp chung: max của năm đầu ra đã cắt", [0, 100], "Chỉ số stress (z)")
    spec["height"] = 280
    spec["layer"] = [
        {"data": {"values": envelope}, "mark": {"type": "area", "color": "#2563eb", "opacity": 0.2}},
        {"data": {"values": clipped}, "mark": {"type": "line", "strokeWidth": 1.5, "strokeDash": [5, 3]},
         "encoding": {"color": _series(OUTPUT_LEVELS, OUTPUT_COLORS)}},
        {"data": {"values": envelope}, "mark": {"type": "line", "color": "#2563eb", "strokeWidth": 3},
         "encoding": {"tooltip": [
             {"field": "x", "type": "quantitative", "title": "Chỉ số", "format": ".2f"},
             {"field": "degree", "type": "quantitative", "title": "Độ thuộc tổng hợp", "format": ".3f"},
         ]}},
        {"data": {"values": [{"x": result.score}]},
         "mark": {"type": "rule", "color": "#737373", "strokeDash": [5, 4], "strokeWidth": 2},
         "encoding": {"y": {"value": 0}, "y2": {"value": "height"},
                      "tooltip": [{"field": "x", "type": "quantitative", "title": "Trọng tâm", "format": ".4f"}]}},
    ]
    return spec
