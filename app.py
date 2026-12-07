# IS445 Final Project, Part 3: Viz for the Public
# Yanxin (Elsie) Chen
#
# Built from the course template (week13/streamlit/part3_template.py):
# The Story -> Explore -> Data -> About  (the "martini glass")
#
# Run locally with:  streamlit run app.py

import pathlib

import altair as alt
import pandas as pd
import streamlit as st

try:  # maidr makes charts explorable by keyboard, text and sound
    from maidr.widget.streamlit import render_maidr
except Exception:  # if maidr is missing, fall back to a normal chart
    def render_maidr(chart):
        st.altair_chart(chart)

# --- Project info --------------------------------------------------------------

TITLE = "Going Hungry, Feeling Worse -- But Not Always Diagnosed"
AUTHORS = "Yanxin (Elsie) Chen"
SOURCE_NAME = "CDC PLACES: County Data (GIS Friendly Format), 2025 release"
SOURCE_URL = "https://data.cdc.gov/d/i46a-9kgh"
REPO_DATA_URL = (
    "https://github.com/YanxinChen0729/is445_final/blob/main/places_county_2025_slim.csv"
)
CODE_URL = "https://github.com/YanxinChen0729/is445_final/blob/main/app.py"
MAP_URL = "https://cdn.jsdelivr.net/npm/vega-datasets@v1.29.0/data/us-10m.json"

DATA_FILE = pathlib.Path(__file__).parent / "places_county_2025_slim.csv"

HIGHLIGHT = "#1f5fa8"  # dark blue: 6.4:1 contrast against white
GRAY = "#a9aeb4"

# Plain-language names for the CDC measure codes. Nobody outside public health
# should have to read "FOODINSECU_AdjPrev".
LABELS = {
    "MHLTH_AdjPrev": "Frequent mental distress (%)",
    "DEPRESSION_AdjPrev": "Ever diagnosed with depression (%)",
    "FOODINSECU_AdjPrev": "Food insecurity (%)",
    "LONELINESS_AdjPrev": "Feeling lonely (%)",
    "ACCESS2_AdjPrev": "No health insurance, ages 18-64 (%)",
    "CHECKUP_AdjPrev": "Routine checkup in past year (%)",
    "HOUSINSECU_AdjPrev": "Housing insecurity (%)",
    "EMOTIONSPT_AdjPrev": "Lacks social and emotional support (%)",
    "LACKTRPT_AdjPrev": "Lacks reliable transportation (%)",
    "SHUTUTILITY_AdjPrev": "Utility shut-off threat (%)",
    "FOODSTAMP_AdjPrev": "Received food stamps / SNAP (%)",
    "CSMOKING_AdjPrev": "Current smoking (%)",
    "SLEEP_AdjPrev": "Short sleep, under 7 hours (%)",
    "OBESITY_AdjPrev": "Obesity (%)",
    "DIABETES_AdjPrev": "Diabetes (%)",
}

st.set_page_config(page_title=TITLE, layout="wide")


def big_fonts(chart):
    """Readable fonts on every chart (the rubric checks *all* plots)."""
    return (
        chart.configure_axis(labelFontSize=13, titleFontSize=14)
        .configure_legend(labelFontSize=13, titleFontSize=14)
        .configure_title(fontSize=18, subtitleFontSize=14, anchor="start")
    )


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_FILE)
    df = df.rename(columns=LABELS)
    df["County"] = df["CountyName"] + ", " + df["StateAbbr"]
    return df


df = load_data()
FOOD, DISTRESS, DEPRESS = LABELS["FOODINSECU_AdjPrev"], LABELS["MHLTH_AdjPrev"], LABELS["DEPRESSION_AdjPrev"]
UNINSURED, CHECKUP = LABELS["ACCESS2_AdjPrev"], LABELS["CHECKUP_AdjPrev"]

# Counties that have both food insecurity and the two mental health measures
both = df.dropna(subset=[FOOD, DISTRESS, DEPRESS])
r_distress = both[FOOD].corr(both[DISTRESS])
r_depress = both[FOOD].corr(both[DEPRESS])
missing_states = sorted(df.loc[df[FOOD].isna(), "StateAbbr"].unique())

# Split counties into five equal-sized groups by food insecurity
both = both.assign(group=pd.qcut(both[FOOD], 5, labels=False))
by_group = both.groupby("group")[[FOOD, DISTRESS, DEPRESS]].mean()
low, high = by_group.iloc[0], by_group.iloc[-1]

st.title(TITLE)
st.markdown(f"**By {AUTHORS}** · IS445 Data Visualization, Fall 2026")
st.caption(f"Data: [{SOURCE_NAME}]({SOURCE_URL}). All numbers are county-level estimates for adults.")

story, explore, data_tab, about = st.tabs(["The Story", "Explore", "Data", "About"])

# =============================================================================
# THE STORY
# =============================================================================
with story:
    st.markdown(
        f"""
### The main point

When people can't count on having enough food, they are more likely to **feel stressed, down or anxious
for most of the month**. But they are **not** more likely to have been **diagnosed with depression**.

- In the fifth of counties with the **least** food insecurity, about **{low[DISTRESS]:.0f}%** of adults feel
  mentally unwell on 14 or more days a month.
- In the fifth with the **most** food insecurity, it's about **{high[DISTRESS]:.0f}%**.
- The share ever diagnosed with depression is about the same in both: **{low[DEPRESS]:.0f}%** and
  **{high[DEPRESS]:.0f}%**.

Feeling unwell and getting a diagnosis are not the same thing.
"""
    )

    st.markdown(
        """
**Two ways of measuring mental health.** The CDC estimates two related things for every county.
*Frequent mental distress* means a person said their mental health was "not good" on 14 or more of the
past 30 days. It is about how people feel. *Depression* here means a doctor or other health professional
has **ever told** the person they have a depressive disorder. It is about getting a diagnosis, and that
usually means someone has to see a health care provider first.
"""
    )

    # --- Central interactive chart ------------------------------------------
    st.markdown("#### Try it: compare the two measures, and find your state")
    c1, c2 = st.columns([1, 1])
    with c1:
        y_choice = st.radio(
            "Mental health measure to show on the vertical axis",
            [DISTRESS, DEPRESS],
            horizontal=True,
        )
    with c2:
        states = ["(none)"] + sorted(both["StateDesc"].unique())
        default_state = states.index("Illinois") if "Illinois" in states else 0
        state_pick = st.selectbox("State to highlight", states, index=default_state)

    r_now = both[FOOD].corr(both[y_choice])
    if y_choice == DISTRESS:
        headline = "Where more people go hungry, more people feel mentally unwell"
    else:
        headline = "Depression diagnoses barely change with food insecurity"

    plot_df = both.assign(
        highlighted=(both["StateDesc"] == state_pick),
    ).sort_values("highlighted")  # draw highlighted dots on top

    points = (
        alt.Chart(plot_df)
        .mark_circle()
        .encode(
            x=alt.X(f"{FOOD}:Q", title=FOOD, scale=alt.Scale(zero=False)),
            y=alt.Y(f"{y_choice}:Q", title=y_choice, scale=alt.Scale(zero=False)),
            color=alt.condition(alt.datum.highlighted, alt.value(HIGHLIGHT), alt.value(GRAY)),
            size=alt.condition(alt.datum.highlighted, alt.value(70), alt.value(18)),
            opacity=alt.condition(alt.datum.highlighted, alt.value(0.95), alt.value(0.45)),
            tooltip=[
                alt.Tooltip("County:N"),
                alt.Tooltip(f"{FOOD}:Q", format=".1f"),
                alt.Tooltip(f"{y_choice}:Q", format=".1f"),
                alt.Tooltip("TotalPopulation:Q", title="Population", format=","),
            ],
        )
    )
    trend = (
        alt.Chart(plot_df)
        .transform_regression(FOOD, y_choice)
        .mark_line(color="black", strokeDash=[6, 4], strokeWidth=2)
        .encode(x=f"{FOOD}:Q", y=f"{y_choice}:Q")
    )
    central = (points + trend).properties(
        title=alt.Title(
            headline,
            subtitle=[
                f"Each dot is one U.S. county (n = {len(plot_df):,}). Dashed line = overall trend, "
                f"correlation r = {r_now:.2f}.",
                "Highlighted dots: the state you picked. Hover over a dot for its numbers.",
            ],
        ),
        height=430,
    )
    st.altair_chart(big_fonts(central), use_container_width=True)
    st.caption(
        f"Alt text: Scatter plot of {len(plot_df):,} counties. Food insecurity on the horizontal axis, "
        f"{y_choice.lower()} on the vertical axis. Correlation r = {r_now:.2f}. "
        + (
            "Dots rise from lower left to upper right."
            if y_choice == DISTRESS
            else "Dots form a flat cloud with no clear trend."
        )
    )

    st.markdown(
        f"""
Switch the chart between the two measures and the difference jumps out. With frequent mental distress, the
cloud of counties tilts upward (correlation **r = {r_distress:.2f}**, a moderate positive relationship).
With depression diagnoses, it is flat (**r = {r_depress:.2f}**, basically no relationship). A correlation (r)
runs from -1 to 1. Zero means no straight-line pattern at all.

The gap matters for anyone who uses diagnosis counts to decide where mental health help is needed. A county
can have a lot of people who are struggling and still not look unusual on paper, if those people have not
seen someone who could diagnose them.
"""
    )

    # --- Contextual visualization 1: map -----------------------------------
    st.markdown("#### Where is mental distress highest?")
    counties = alt.topo_feature(MAP_URL, "counties")
    map_df = df[["CountyFIPS", "County", DISTRESS, FOOD]]
    us_map = (
        alt.Chart(counties)
        .mark_geoshape(stroke="white", strokeWidth=0.15)
        .transform_lookup(
            lookup="id",
            from_=alt.LookupData(map_df, "CountyFIPS", ["County", DISTRESS, FOOD]),
        )
        .encode(
            color=alt.Color(
                f"{DISTRESS}:Q",
                title=["Frequent mental", "distress (%)"],
                scale=alt.Scale(scheme="viridis", reverse=True),
            ),
            tooltip=[
                alt.Tooltip("County:N"),
                alt.Tooltip(f"{DISTRESS}:Q", format=".1f"),
                alt.Tooltip(f"{FOOD}:Q", format=".1f"),
            ],
        )
        .project("albersUsa")
        .properties(
            title=alt.Title(
                "Frequent mental distress is highest in West Virginia, Tennessee and the lower Mississippi Valley",
                subtitle="Share of adults with 14+ poor mental health days a month, by county (darker = higher)",
            ),
            height=460,
        )
    )
    st.altair_chart(big_fonts(us_map), use_container_width=True)
    st.caption(
        "Alt text: U.S. county map of frequent mental distress. The darkest counties are in "
        "West Virginia and eastern Tennessee, with more dark counties in Louisiana and Arkansas. "
        f"I made this map from the same CDC PLACES data ([code]({CODE_URL})); county shapes come from the "
        "[vega-datasets us-10m TopoJSON](https://github.com/vega/vega-datasets). Connecticut appears "
        "blank because its 2025 data uses new planning regions instead of the old county codes, and "
        "Kentucky and Pennsylvania are blank because the CDC has no 2023 survey estimates for them."
    )

    # Hover tooltips only work with a mouse. This lookup gives keyboard and
    # screen reader users the same numbers: Tab to it, type a county name.
    st.markdown(
        "**Look up a county** (works without a mouse: Tab to the box, start typing a county name, "
        "press Enter)."
    )
    county_list = sorted(df["County"].dropna().unique())
    county_pick = st.selectbox(
        "County to look up",
        county_list,
        index=county_list.index("Champaign, IL") if "Champaign, IL" in county_list else 0,
    )
    row = df[df["County"] == county_pick].iloc[0]

    def fmt(v):
        return "no estimate" if pd.isna(v) else f"{v:.1f}%"

    m1, m2, m3 = st.columns(3)
    m1.metric("Frequent mental distress", fmt(row[DISTRESS]))
    m2.metric("Ever diagnosed with depression", fmt(row[DEPRESS]))
    m3.metric("Food insecurity", fmt(row[FOOD]))

    # --- Contextual visualization 2: insurance and diagnosis ----------------
    st.markdown("#### Why might diagnoses lag behind?")
    ins = df.dropna(subset=[UNINSURED, DEPRESS]).copy()
    ins["Group"] = pd.qcut(
        ins[UNINSURED],
        5,
        labels=[
            "Fewest uninsured",
            "Second",
            "Middle",
            "Fourth",
            "Most uninsured",
        ],
    )
    ins_bars = (
        ins.groupby("Group", observed=True)[[UNINSURED, DEPRESS, DISTRESS]].mean().reset_index()
    )
    order = ins_bars["Group"].astype(str).tolist()
    ins_bars["Group"] = ins_bars["Group"].astype(str)
    ins_chart = (
        alt.Chart(ins_bars)
        .mark_bar(color=HIGHLIGHT)
        .encode(
            x=alt.X("Group:O", sort=order, title="Counties grouped by share without health insurance",
                    axis=alt.Axis(labelAngle=0, labelFontSize=13, titleFontSize=14)),
            y=alt.Y(f"{DEPRESS}:Q", title="Ever diagnosed with depression (%)",
                    axis=alt.Axis(labelFontSize=13, titleFontSize=14)),
        )
        .properties(width=650, height=320)
    )
    # The title goes in markdown: maidr's frame cuts off the top of an Altair title.
    st.markdown(
        "**Counties with the most uninsured adults report the fewest depression diagnoses**  \n"
        "Average depression diagnosis rate in five equal-sized groups of counties"
    )
    render_maidr(ins_chart)
    first_dep = ins_bars[DEPRESS].iloc[0]
    last_dep = ins_bars[DEPRESS].iloc[-1]
    first_dis = ins_bars[DISTRESS].iloc[0]
    last_dis = ins_bars[DISTRESS].iloc[-1]
    st.caption(
        f"Alt text: Bar chart of five county groups. Depression diagnoses are about {first_dep:.0f}% in "
        f"the counties with the fewest uninsured adults and drop to about {last_dep:.0f}% in the counties "
        "with the most uninsured adults. This chart can be explored with the keyboard: Tab to it, then use "
        "the arrow keys (T for text, S for sound). "
        f"I made this chart from the CDC PLACES data ([code]({CODE_URL}))."
    )

    st.markdown(
        f"""
One likely reason: a diagnosis needs a visit. In the fifth of counties where the most adults have no
health insurance, the depression diagnosis rate is about **{last_dep:.0f}%**, lower than the
**{first_dep:.0f}%** in the best-insured counties. Fewer diagnoses there probably do not mean people
are doing better. In those same counties, frequent mental distress, which does not need a doctor visit
to be counted, is actually higher (about **{last_dis:.0f}%** vs. **{first_dis:.0f}%**).

**A word of caution.** These numbers are not direct counts. The CDC builds these numbers with a
statistical model from a national phone survey plus Census data, so they are estimates, and every
comparison here is between counties, not individuals. Correlation is not causation: food insecurity and
mental distress may both come from something else, like poverty. Food insecurity estimates are also missing
for {len(missing_states)} states ({", ".join(missing_states)}), so those states are not in the first chart.
"""
    )

# =============================================================================
# EXPLORE
# =============================================================================
with explore:
    st.markdown(
        "Pick any two measures and a state. Each dot is a county. Counties in the state you pick are "
        "highlighted in dark blue, and the table below lists that state's counties."
    )
    measure_names = [v for v in LABELS.values()]
    e1, e2, e3 = st.columns(3)
    with e1:
        x_pick = st.selectbox("Horizontal axis (x)", measure_names, index=measure_names.index(FOOD))
    with e2:
        y_pick = st.selectbox("Vertical axis (y)", measure_names, index=measure_names.index(DISTRESS))
    with e3:
        all_states = sorted(df["StateDesc"].unique())
        st_pick = st.selectbox("State", all_states, index=all_states.index("Illinois"))

    if x_pick == y_pick:
        st.info("Pick two different measures to compare.")
    else:
        sub = df.dropna(subset=[x_pick, y_pick]).copy()
        sub["highlighted"] = sub["StateDesc"] == st_pick
        sub = sub.sort_values("highlighted")
        r = sub[x_pick].corr(sub[y_pick])
        n_state = int(sub["highlighted"].sum())
        if n_state == 0:
            st.warning(f"{st_pick} has no estimates for one of these measures, so no dots are highlighted.")

        explore_chart = (
            alt.Chart(sub)
            .mark_circle()
            .encode(
                x=alt.X(f"{x_pick}:Q", title=x_pick, scale=alt.Scale(zero=False)),
                y=alt.Y(f"{y_pick}:Q", title=y_pick, scale=alt.Scale(zero=False)),
                color=alt.condition(alt.datum.highlighted, alt.value(HIGHLIGHT), alt.value(GRAY)),
                size=alt.condition(alt.datum.highlighted, alt.value(70), alt.value(18)),
                opacity=alt.condition(alt.datum.highlighted, alt.value(0.95), alt.value(0.4)),
                tooltip=[
                    "County:N",
                    alt.Tooltip(f"{x_pick}:Q", format=".1f"),
                    alt.Tooltip(f"{y_pick}:Q", format=".1f"),
                ],
            )
            .properties(
                title=alt.Title(
                    f"{y_pick.replace(' (%)', '')} vs. {x_pick.replace(' (%)', '').lower()}",
                    subtitle=f"{len(sub):,} counties, correlation r = {r:.2f}. "
                    f"{n_state} {st_pick} counties highlighted.",
                ),
                height=420,
            )
        )
        st.altair_chart(big_fonts(explore_chart), use_container_width=True)

        st.markdown(f"**{st_pick} counties** (sorted by {y_pick.lower()}):")
        st.dataframe(
            sub.loc[sub["highlighted"], ["CountyName", "TotalPopulation", x_pick, y_pick]]
            .sort_values(y_pick, ascending=False)
            .rename(columns={"CountyName": "County", "TotalPopulation": "Population"}),
            hide_index=True,
        )

# =============================================================================
# DATA
# =============================================================================
with data_tab:
    st.markdown(
        f"The data behind every chart: one row per county, {len(df):,} counties. "
        f"Original source: [{SOURCE_NAME}]({SOURCE_URL}). "
        f"The trimmed copy used by this app is in [my GitHub repo]({REPO_DATA_URL})."
    )
    show_cols = ["StateDesc", "CountyName", "CountyFIPS", "TotalPopulation"] + list(LABELS.values())
    st.dataframe(df[show_cols], hide_index=True)
    st.download_button(
        "Download this data as CSV",
        df[show_cols].to_csv(index=False),
        file_name="places_county_2025_selected.csv",
        mime="text/csv",
    )

# =============================================================================
# ABOUT
# =============================================================================
with about:
    st.markdown(
        f"""
**Made by:** {AUTHORS} (a group of one), for IS445 Data Visualization, University of Illinois, Fall 2026.

**Data sources**
- Main dataset: Centers for Disease Control and Prevention. *PLACES: Local Data for Better Health, County Data
  (GIS Friendly Format), 2025 release.* {SOURCE_URL}. Measure definitions:
  https://www.cdc.gov/places/measure-definitions/ . Methodology: https://www.cdc.gov/places/methodology/
- County shapes for the map: vega-datasets `us-10m.json` (U.S. Census Bureau boundaries), {MAP_URL}
- Copy of the data used by this app: {REPO_DATA_URL}

**Contextual visualizations:** the map and the health insurance bar chart are my own, made from the same
CDC PLACES file. The code that makes them is in this app's source file: {CODE_URL}

**What I did to the data**
- Kept 15 of the 40 health measures, using the **age-adjusted** versions so counties with older or younger
  populations can be compared fairly.
- Dropped counties with no estimate when a chart needs that measure (food insecurity and other social-needs
  measures are missing for {len(missing_states)} states).
- Grouped counties into five equal-sized groups (quintiles) for the summary numbers and the bar chart.
- Renamed CDC codes like `FOODINSECU` to plain-language names.

**Accessibility**
- The main point is written out in words at the top of The Story.
- Every chart has a sentence title, readable font sizes, and an alt-text caption.
- Color is never the only cue: highlighted counties are also larger and drawn on top.
- The dark blue highlight has a contrast ratio of 6.4:1 against white (above the 3:1 guideline).
- The bar chart uses [maidr](https://py.maidr.ai/), so it can be explored with the keyboard, as text, or as sound.
- All the data is in the Data tab and can be downloaded.

**Use of AI tools:** I used Claude (Anthropic), December 2026, to help write the code for this app
(data loading, the Altair charts, and the page layout) starting from the course template. Prompt, roughly:
"Help me build my Part 3 Streamlit app from the course template using my PLACES data and Part 1 findings."
I checked the numbers in the text against my Part 1 notebook, tested every control, and reviewed and edited the text.
"""
    )
