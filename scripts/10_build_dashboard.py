"""STEP 10: write the Power BI dashboard as a project (.pbip) that Power BI Desktop can open.

Usage: python scripts/10_build_dashboard.py "C:/Users/you/Documents/NursingHomeRisk"
Use a short folder path: Power BI cannot open files with very long paths.
"""
import json
import re
import shutil
import sys
from pathlib import Path

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
DEF = SCHEMA + "item/report/definition/"
INK, MUTED, LINE, BLUE, GRAY = "#191919", "#666666", "#e7e7e7", "#257de0", "#8c8c8c"
NOTE = ("Student project using public Medicare data. It predicts what inspectors cite, not how safe a home is. "
        "Not advice for choosing a nursing home.")
T, I, F, DT = "string", "int64", "double", "dateTime"
TABLES = {
    "inspections_2026": {"Home ID": T, "Home": T, "City": T, "State": T, "Inspection date": DT, "Predicted risk": F,
                         "National rank": I, "State rank": I, "Flagged nationally": I, "Flagged in state": I,
                         "Serious violation found": I, "Serious last time": I, "Violations last time": I,
                         "Serious complaints": I, "Residents": F, "Nurse hours": F},
    "states": {"State": T, "State name": T, "Inspections": I, "Serious": I, "Actual rate": F, "Adjusted rate": F,
               "Range low": F, "Range high": F, "Compared with average": T, "Map row": I, "Map column": I},
    "scores": {"Method": T, "Order": I, "Caught nationally": F, "Caught within state": F, "AUC": F},
    "calibration": {"Risk group": T, "Predicted": F, "Actual": F, "Inspections": I},
}
FORMAT = {"Predicted risk": "0.0%", "Actual rate": "0.0%", "Adjusted rate": "0.0%", "Range low": "0.0%", "Range high": "0.0%",
          "Caught nationally": "0.0%", "Caught within state": "0.0%", "Predicted": "0.0%", "Actual": "0.0%",
          "Nurse hours": "0.00", "Residents": "0", "Inspection date": "yyyy-mm-dd"}
M_TYPE = {T: "type text", I: "Int64.Type", F: "type number", DT: "type date"}


# ---------- data model ----------
def measures():
    """Read dashboard/measures.dax into {table: [(name, formula), ...]}."""
    out, table = {}, None
    for block in re.split(r"\n\s*\n", Path("dashboard/measures.dax").read_text(encoding="utf-8")):
        for line in block.splitlines():
            if line.startswith("// table:"):
                table = line.split(":")[1].strip()
        body = "\n".join(l for l in block.splitlines() if not l.startswith("//")).strip()
        if body:
            name, formula = body.split("=", 1)
            out.setdefault(table, []).append((name.strip(), formula.strip()))
    return out


def table_text(name, cols, ms):
    s = [f"table {name}", ""]
    for m, formula in ms:
        s += [f"\tmeasure '{m}' = ```"] + ["\t\t\t" + l for l in formula.splitlines()] + ["\t\t\t```"]
        if "rate" in m or m.startswith("Score ") and "color" not in m or m == "National average":
            s.append("\t\tformatString: 0.0%")
        elif m in ("Inspected", "Flagged", "Flagged and serious"):
            s.append("\t\tformatString: #,0")
        s.append("")
    for c, t in cols.items():
        s += [f"\tcolumn '{c}'", f"\t\tdataType: {t}"]
        if c in FORMAT:
            s.append(f"\t\tformatString: {FORMAT[c]}")
        s += ["\t\tsummarizeBy: none", f"\t\tsourceColumn: {c}"]
        if (name, c) == ("scores", "Method"):
            s.append("\t\tsortByColumn: Order")
        s.append("")
    types = ", ".join(f'{{"{c}", {M_TYPE[t]}}}' for c, t in cols.items())
    s += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
          f'\t\t\t\t\tSource = Csv.Document(File.Contents(DataFolder & "\\{name}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
          "\t\t\t\t\tHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
          '\t\t\t\t\tBlanks = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),',
          f'\t\t\t\t\tTyped = Table.TransformColumnTypes(Blanks, {{{types}}}, "en-US")', "\t\t\t\tin", "\t\t\t\t\tTyped", ""]
    return "\n".join(s)


# ---------- small helpers for the report files ----------
def lit(v):
    if isinstance(v, bool):
        v = str(v).lower()
    elif isinstance(v, (int, float)):
        v = f"{v}D"
    else:
        v = "'" + v.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": v}}}


def color(c):
    return {"solid": {"color": lit(c)}}


def props(**k):
    return [{"properties": {a: (b if isinstance(b, (dict, list)) else lit(b)) for a, b in k.items()}}]


def col(t, c):
    return {"field": {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, "queryRef": f"{t}.{c}", "nativeQueryRef": c}


def mea(t, m, name=None):
    p = {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": t}}, "Property": m}}, "queryRef": f"{t}.{m}", "nativeQueryRef": m}
    return p | ({"displayName": name} if name else {})


def total(t, c, name=None):
    return {"field": {"Aggregation": {"Expression": col(t, c)["field"], "Function": 0}}, "queryRef": f"Sum({t}.{c})",
            "nativeQueryRef": name or c, "displayName": name or c}


def by_measure(t, m):
    return {"solid": {"color": {"expr": mea(t, m)["field"]}}}


def only(t, c, value):
    """A filter: column = value."""
    v = f"{value}L" if isinstance(value, int) else f"'{value}'"
    return {"Version": 2, "From": [{"Name": "x", "Entity": t, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "x"}}, "Property": c}}],
                                            "Values": [[{"Literal": {"Value": v}}]]}}}]}


EACH = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}


def frame(title=None, sub=None, card=True):
    o = {"title": props(show=bool(title)), "background": props(show=card, color=color("#ffffff"), transparency=0),
         "border": props(show=card, color=color(LINE), radius=6), "visualHeader": props(show=False)}
    if title:
        o["title"] = props(show=True, text=title, fontSize=12, bold=True, fontColor=color(INK), titleWrap=True)
    if sub:
        o["subTitle"] = props(show=True, text=sub, fontSize=9, fontColor=color(MUTED), titleWrap=True)
    return o


def visual(kind, box, roles=None, objects=None, outer=None, sort=None, filters=None):
    v = {"visualType": kind, "objects": objects or {}, "visualContainerObjects": outer or frame(), "drillFilterOtherVisuals": True}
    if roles:
        v["query"] = {"queryState": {r: {"projections": p} for r, p in roles.items()}}
        if sort:
            v["query"]["sortDefinition"] = {"sort": [{"field": sort[0]["field"], "direction": sort[1]}]}
    out = {"box": box, "visual": v}
    if filters:
        out["filterConfig"] = {"filters": filters}
    return out


def text(box, *paragraphs, outer=None):
    """Each paragraph is a list of (text, size, color, bold)."""
    ps = [{"textRuns": [{"value": t, "textStyle": {"fontFamily": "Segoe UI", "fontSize": f"{s}pt", "color": c,
                                                   "fontWeight": "bold" if b else "normal"}} for t, s, c, b in p]} for p in paragraphs]
    return visual("textbox", box, objects={"general": [{"properties": {"paragraphs": ps}}]}, outer=outer or frame(card=False))


def shell(title, sub):
    """Header, subtitle and note shared by every page."""
    black = {"background": props(show=True, color=color("#161616"), transparency=0), "title": props(show=False), "visualHeader": props(show=False)}
    return [text((0, 0, 1280, 56), [("Nursing Home Risk Model", 15, "#ffffff", True), ("     " + title, 13, "#cfcfcf", False)], outer=black),
            text((20, 62, 1240, 34), [(sub, 10.5, MUTED, False)]),
            text((20, 686, 1240, 32), [(NOTE, 9, MUTED, False)])]


# ---------- the three pages ----------
def page_homes():
    t = "inspections_2026"
    vs = shell("Which homes to check first", "The riskiest 10% of homes in each state, ranked using only facts known before "
               "each January to July 2026 inspection, next to what inspectors found.")
    vs.append(visual("slicer", (24, 100, 212, 78), {"Values": [col("states", "State name")]},
                     {"data": props(mode="Dropdown"), "selection": props(singleSelect=True, strictSingleSelect=True),
                      "header": props(show=True, text="State"),
                      "general": [{"properties": {"filter": {"filter": only("states", "State name", "Pennsylvania")}}}]}))
    for i, (m, name) in enumerate([("Inspected", "Inspected"), ("Flagged", "Flagged to check first"), ("Flagged and serious", "Flagged and serious"),
                                   ("Flagged hit rate", "Hit rate, flagged homes"), ("Overall serious rate", "Rate, all homes")]):
        vs.append(visual("card", (248 + i * 202, 100, 194, 78), {"Values": [mea(t, m)]},
                         {"labels": props(fontSize=22, color=color(INK), labelDisplayUnits=1), "categoryLabels": props(show=False)}, frame(name)))
    risk = total(t, "Predicted risk")
    vs.append(visual("tableEx", (24, 188, 1232, 494),
                     {"Values": [col(t, "State rank") | {"displayName": "Rank"}, col(t, "Home"), col(t, "City"), risk,
                                 mea(t, "Serious before", "Serious last time"), col(t, "Serious complaints"), col(t, "Residents"),
                                 col(t, "Nurse hours"), mea(t, "Result", "2026 result")]},
                     {"grid": props(gridVertical=False, gridHorizontal=True, gridHorizontalColor=color(LINE), rowPadding=4, textSize=10),
                      "columnHeaders": props(fontColor=color(MUTED), backColor=color("#ffffff"), bold=True),
                      "values": props(fontColorPrimary=color(INK), fontColorSecondary=color(INK), backColorPrimary=color("#ffffff"), backColorSecondary=color("#ffffff")),
                      "total": props(totals=False),
                      "columnFormatting": [{"properties": {"dataBars": {"positiveColor": color("#84b9f3"), "negativeColor": color(GRAY), "axisColor": color("#ffffff"),
                                                                        "reverseDirection": lit(False), "hideText": lit(False)}},
                                            "selector": {"metadata": risk["queryRef"]}}],
                      "columnWidth": [{"properties": {"value": lit(w)}, "selector": {"metadata": q}} for q, w in [
                          (f"{t}.State rank", 50), (f"{t}.Home", 315), (f"{t}.City", 120), (risk["queryRef"], 125), (f"{t}.Serious before", 118),
                          (f"{t}.Serious complaints", 138), (f"{t}.Residents", 80), (f"{t}.Nurse hours", 90), (f"{t}.Result", 135)]]},
                     sort=(col(t, "State rank"), "Ascending"),
                     filters=[{"name": "flagged", "field": col(t, "Flagged in state")["field"], "type": "Categorical", "filter": only(t, "Flagged in state", 1)}]))
    return "Homes to check", vs


def page_states():
    s = "states"
    vs = shell("State gaps", "Share of standard inspections that found a serious violation, 2023 to 2025.")
    hide = dict(fontColor=color("#ffffff"), backColor=color("#ffffff"), fontSize=6)
    label = f"{s}.Map label"
    vs.append(visual("pivotTable", (24, 98, 524, 292), {"Rows": [col(s, "Map row")], "Columns": [col(s, "Map column")], "Values": [mea(s, "Map label")]},
                     {"columnHeaders": props(alignment="Center", autoSizeColumnWidth=False, **hide), "rowHeaders": props(**hide),
                      "subTotals": props(rowSubtotals=False, columnSubtotals=False),
                      "grid": props(gridVertical=True, gridHorizontal=True, gridVerticalColor=color("#ffffff"), gridHorizontalColor=color("#ffffff"),
                                    gridVerticalWeight=3, gridHorizontalWeight=3, outlineColor=color("#ffffff"), rowPadding=2, textSize=10),
                      "columnWidth": [{"properties": {"value": lit(39)}, "selector": {"metadata": label}}, {"properties": {"value": lit(16)}, "selector": {"metadata": f"{s}.Map row"}}],
                      "columnFormatting": [{"properties": {"alignment": lit("Center")}, "selector": {"metadata": label}}],
                      "values": props(bold=True, backColorPrimary=color("#ffffff"), backColorSecondary=color("#ffffff")) + [
                          {"properties": {"backColor": by_measure(s, "Map color"), "fontColor": by_measure(s, "Map text color")}, "selector": EACH | {"metadata": label}}]},
                     frame("From 1.1% in Arizona to 33.6% in Utah", "Actual rate by state")))
    key = [("#cce3fd", "Under 5%"), ("#9dc8f7", "5-10%"), ("#6aabf1", "10-15%"), ("#338ced", "15-20%"), ("#1b64be", "20-25%"), ("#0e3d7e", "25%+"), ("#d0d0d0", "Under 100 inspections")]
    points = [("Where a home is matters a lot. ", "About a third of Utah inspections found a serious violation, against about 1 in 100 in Arizona."),
              ("Size and staffing explain little of it. ", "Comparing the same mix of homes in every state barely changes the gaps."),
              ("It isn't a one-year fluke. ", "States that were high in 2023 and 2024 were mostly high again in 2025."),
              ("The cause isn't proven. ", "Stricter inspectors, worse care, sicker residents or state rules could each play a part. "
               "Utah (143) and Arizona (190) have few inspections, so their exact rates are uncertain.")]
    vs.append(text((560, 98, 696, 232), *[[(h, 11, INK, True), (t, 11, INK, False)] for h, t in points], outer=frame()))
    vs.append(text((560, 336, 696, 54), [("Map colors  ", 9, INK, True)] + [r for c, n in key for r in ((" \u25a0 ", 12, c, False), (n, 9, MUTED, False))], outer=frame()))
    # Power BI needs about 20 pixels per state, or it hides the last ones behind a scroll bar
    act, adj = mea(s, "State actual rate", "Actual rate"), mea(s, "State adjusted rate", "Adjusted for size and staffing")
    vs.append(visual("lineClusteredColumnComboChart", (24, 400, 1232, 284), {"Category": [col(s, "State")], "Y": [act], "Y2": [adj]},
                     {"categoryAxis": props(showAxisTitle=False, fontSize=8, labelColor=color(MUTED), maxMarginFactor=30, preferredCategoryWidth=10, innerPadding=20),
                      "valueAxis": props(start=0, end=0.4, secStart=0, secEnd=0.4, secShow=False, showAxisTitle=False, secShowAxisTitle=False, gridlineColor=color(LINE), gridlineStyle="solid", labelColor=color(MUTED)),
                      "legend": props(show=True, position="Top", labelColor=color(MUTED), showTitle=False), "labels": props(show=False),
                      "dataPoint": [{"properties": {"fill": color(BLUE)}, "selector": {"metadata": act["queryRef"]}}, {"properties": {"fill": color(INK)}, "selector": {"metadata": adj["queryRef"]}}],
                      "lineStyles": props(strokeShow=False, strokeWidth=0, showMarker=True, markerShape="circle", markerSize=6, markerColor=color(INK)),
                      "y1AxisReferenceLine": [{"properties": {"show": lit(True), "displayName": lit("All homes"), "value": {"expr": mea(s, "National average")["field"]}, "lineColor": color(MUTED),
                                                              "style": lit("dashed"), "transparency": lit(0), "position": lit("front")}, "selector": {"id": "1"}}]},
                     frame("Home size and staffing barely explain it", "38 states with at least 100 inspections. Dashed line: all homes, 12.6%"), sort=(act, "Descending"),
                     filters=[{"name": "enough", "field": col(s, "Inspections")["field"], "type": "Advanced", "filter": {
                         "Version": 2, "From": [{"Name": "x", "Entity": s, "Type": 0}], "Where": [{"Condition": {"Comparison": {"ComparisonKind": 2,
                             "Left": {"Column": {"Expression": {"SourceRef": {"Source": "x"}}, "Property": "Inspections"}}, "Right": {"Literal": {"Value": "100L"}}}}}]}}]))
    return "State gaps", vs


def page_model():
    vs = shell("How good is the model?", "One final test on 7,437 inspections from January to July 2026. The top two charts show the share of serious violations caught by checking 10% of homes.")
    for x, m, title, sub in [(24, "Score within state", "Within a state: a clear improvement", "10% of homes picked in each state"),
                             (646, "Score nationally", "Nationally: not clearly better than the state rate", "Gain of 2.2 points, 95% range -0.3 to +5.2")]:
        vs.append(visual("clusteredBarChart", (x, 100, 610, 270), {"Category": [col("scores", "Method")], "Y": [mea("scores", m)]},
                         {"categoryAxis": props(showAxisTitle=False, labelColor=color(INK), fontSize=10, maxMarginFactor=40, innerPadding=45),
                          "valueAxis": props(show=False, start=0, end=0.3, gridlineShow=False), "legend": props(show=False),
                          "labels": props(show=True, color=color(INK), fontSize=10, labelPosition="OutsideEnd"),
                          "dataPoint": [{"properties": {"fill": by_measure("scores", "Score color")}, "selector": EACH}]},
                         frame(title, sub), sort=(col("scores", "Method"), "Ascending")))
    p, a = total("calibration", "Predicted", "Predicted rate"), total("calibration", "Actual", "Actual rate")
    vs.append(visual("clusteredColumnChart", (24, 382, 610, 298), {"Category": [col("calibration", "Risk group")], "Y": [p, a]},
                     {"categoryAxis": props(showAxisTitle=False, labelColor=color(MUTED), innerPadding=45),
                      "valueAxis": props(start=0, end=0.25, showAxisTitle=False, gridlineColor=color(LINE), gridlineStyle="solid", labelColor=color(MUTED)),
                      "legend": props(show=True, position="Top", labelColor=color(MUTED), showTitle=False),
                      "dataPoint": [{"properties": {"fill": color(GRAY)}, "selector": {"metadata": p["queryRef"]}}, {"properties": {"fill": color(BLUE)}, "selector": {"metadata": a["queryRef"]}}]},
                     frame("Predicted risk is close to what happened", "Inspections split into five equal groups, lowest to highest risk"),
                     sort=(col("calibration", "Risk group"), "Ascending")))
    miss = ["Misses about 3 in 4 homes with a serious violation (575 of 779).", "Catches 46% of serious cases in the states with the highest past rates, but 1% in the lowest.",
            "67% of missed homes had no serious violation last time or in recent complaints.", "32% of missed homes had the most severe level, against 23% of caught homes."]
    vs.append(text((646, 382, 610, 298), [("What it gets wrong", 12, INK, True)], *[[("\u2022  " + m, 11, INK, False)] for m in miss], outer=frame()))
    return "Model results", vs


# ---------- write everything ----------
def main():
    root = Path(sys.argv[1]).resolve()
    name = "NursingHomeRisk"
    rep, sem = root / f"{name}.Report", root / f"{name}.SemanticModel"

    def put(path, obj):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(obj if isinstance(obj, str) else json.dumps(obj, indent=2), encoding="utf-8", newline="\n")

    (root / "data").mkdir(parents=True, exist_ok=True)
    for f in Path("dashboard/data").glob("*.csv"):
        shutil.copy2(f, root / "data" / f.name)

    put(root / f"{name}.pbip", {"$schema": SCHEMA + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
                                "artifacts": [{"report": {"path": f"{name}.Report"}}], "settings": {"enableAutoRecovery": True}})
    put(sem / "definition.pbism", {"$schema": SCHEMA + "item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}})
    d = sem / "definition"
    put(d / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    put(d / "model.tmdl", "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\n"
        "\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n" + "".join(f"ref table {t}\n" for t in TABLES))
    put(d / "expressions.tmdl", f'expression DataFolder = "{root / "data"}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n')
    put(d / "relationships.tmdl", "relationship state_link\n\tfromColumn: inspections_2026.State\n\ttoColumn: states.State\n")
    ms = measures()
    for t, cols in TABLES.items():
        put(d / "tables" / f"{t}.tmdl", table_text(t, cols, ms.get(t, [])))

    put(rep / "definition.pbir", {"$schema": SCHEMA + "item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
                                  "datasetReference": {"byPath": {"path": f"../{name}.SemanticModel"}}})
    r = rep / "definition"
    put(rep / "StaticResources" / "RegisteredResources" / "theme.json", Path("dashboard/theme.json").read_text(encoding="utf-8"))
    put(r / "version.json", {"$schema": DEF + "versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    put(r / "report.json", {"$schema": DEF + "report/3.0.0/schema.json",
                            "themeCollection": {"customTheme": {"name": "theme.json", "reportVersionAtImport": {"visual": "2.4.0", "report": "3.0.0", "page": "2.0.0"}, "type": "RegisteredResources"}},
                            "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "theme.json", "path": "theme.json", "type": "CustomTheme"}]}]})
    ids = ["homes", "states", "model"]
    put(r / "pages" / "pages.json", {"$schema": DEF + "pagesMetadata/1.0.0/schema.json", "pageOrder": ids, "activePageName": "homes"})
    for pid, build in zip(ids, [page_homes, page_states, page_model]):
        title, visuals = build()
        put(r / "pages" / pid / "page.json", {"$schema": DEF + "page/2.0.0/schema.json", "name": pid, "displayName": title, "displayOption": "FitToPage",
                                              "height": 720, "width": 1280, "objects": {"background": props(color=color("#f9f9f9"), transparency=0)}})
        for i, v in enumerate(visuals):
            x, y, w, h = v.pop("box")
            vid = f"{pid}{i:02d}"
            put(r / "pages" / pid / "visuals" / vid / "visual.json", {"$schema": DEF + "visualContainer/2.4.0/schema.json", "name": vid,
                "position": {"x": x, "y": y, "z": i * 1000, "width": w, "height": h, "tabOrder": i * 1000}, **v})
    print("wrote", root / f"{name}.pbip")


if __name__ == "__main__":
    main()
