
import streamlit as st
import pandas as pd
import plotly.express as px
import json
import io
from pathlib import Path



# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="J&K Election Analysis Dashboard",
    page_icon="📊",
    layout="wide"
)

# =========================================================
# 2. CUSTOM CSS
# =========================================================

st.markdown("""
<style>
.main {
    background-color: #f5f7fb;
}

h1 {
    color: #123b68;
    font-weight: 800;
}

h2, h3 {
    color: #174a7e;
    font-weight: 700;
}

[data-testid="stMetric"] {
    background-color: white;
    border: 1px solid #dce3ed;
    padding: 15px;
    border-radius: 12px;
    box-shadow: 0px 2px 6px rgba(0,0,0,0.06);
}

[data-testid="stMetricLabel"] {
    color: #315b82;
    font-weight: bold;
}

[data-testid="stMetricValue"] {
    color: #123b68;
    font-weight: 800;
}

div.stButton > button {
    background-color: #174a7e;
    color: white;
    border-radius: 8px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# 3. DASHBOARD TITLE
# =========================================================

st.title("📊 JAMMU & KASHMIR ELECTION ANALYSIS")
st.subheader("Assembly Election 2024 – Interactive Dashboard")
st.markdown("---")


# =========================================================
# 4. LOAD JSON FILE
# =========================================================

JSON_FILE = Path(__file__).with_name("input.json")


@st.cache_data
def load_json():

    with JSON_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, list):
        records = data

    elif isinstance(data, dict):

        records = None

        for value in data.values():

            if (
                isinstance(value, list)
                and len(value) > 0
                and isinstance(value[0], dict)
            ):
                records = value
                break

        if records is None:
            raise ValueError(
                "No list of election records found in JSON file."
            )

    else:
        raise ValueError("Invalid JSON structure.")

    return pd.json_normalize(records)


try:
    df = load_json()

except Exception as e:
    st.error(f"Unable to load JSON file: {e}")
    st.stop()


if df.empty:
    st.warning("No election records found in input.json.")
    st.stop()


# =========================================================
# 5. DATA PREPARATION
# =========================================================

numeric_columns = [
    "no", "phase",
    "electors", "electors_men", "electors_women", "electors_tg",
    "service_electors", "overseas_electors",
    "general_electors_men", "general_electors_women",
    "women_per_1000_men",
    "voters", "voters_men", "voters_women", "voters_tg",
    "postal_votes", "turnout_pct", "turnout_men_pct",
    "turnout_women_pct",
    "candidates_filed", "nominations_rejected",
    "withdrawn", "contested", "women_contested", "forfeited",
    "total_valid_votes", "nota", "nota_pct",
    "rejected_postal_and_nota", "evm_deducted",
    "winner_votes", "winner_share_pct",
    "runner_up_votes", "runner_up_share_pct",
    "others_votes", "others_share_pct",
    "margin", "margin_pct", "votes_to_flip",
    "polling_stations", "avg_electors_per_ps"
]

for col in numeric_columns:

    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")


if "poll_date" in df.columns:

    df["poll_date"] = pd.to_datetime(
        df["poll_date"],
        errors="coerce"
    )


categorical_columns = [
    "division",
    "district",
    "constituency",
    "category",
    "winner",
    "winner_party",
    "winner_party_name",
    "runner_up",
    "runner_up_party",
    "contest",
    "margin_band"
]

for col in categorical_columns:

    if col not in df.columns:
        df[col] = "Not Available"

    df[col] = (
        df[col]
        .fillna("Not Available")
        .astype(str)
    )


# =========================================================
# 6. HELPER FUNCTIONS
# =========================================================

def options_for(data, column):

    if column not in data.columns:
        return []

    return sorted(
        data[column].dropna().astype(str).unique().tolist()
    )


def safe_sum(data, column):

    if column not in data.columns:
        return 0

    return pd.to_numeric(
        data[column], errors="coerce"
    ).fillna(0).sum()


def safe_mean(data, column):

    if column not in data.columns:
        return 0

    result = pd.to_numeric(
        data[column], errors="coerce"
    ).mean()

    return 0 if pd.isna(result) else result


def format_number(value):

    if pd.isna(value):
        return "N/A"

    return f"{value:,.0f}"


def format_percentage(value):

    if pd.isna(value):
        return "N/A"

    return f"{value:.2f}%"


def display_chart(fig, height=450):

    fig.update_layout(
        height=height,
        template="plotly_white",
        title_font=dict(size=19, color="#123b68"),
        font=dict(size=12, color="#26384a"),
        margin=dict(l=30, r=30, t=65, b=40),
        legend_title_text=""
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# =========================================================
# 7. SAFE SLIDER FUNCTION
# =========================================================

def safe_sidebar_slider(
    data,
    column,
    label,
    integer=False
):

    if column not in data.columns:
        return data

    values = pd.to_numeric(
        data[column],
        errors="coerce"
    ).dropna()

    if values.empty:
        return data

    minimum = values.min()
    maximum = values.max()

    # IMPORTANT:
    # Streamlit does not allow min_value == max_value.
    # If only one value exists, skip the slider.

    if minimum == maximum:

        if integer:
            display_value = f"{minimum:,.0f}"
        else:
            display_value = f"{minimum:.2f}"

        st.sidebar.caption(
            f"{label}: {display_value} "
            "(only one value available)"
        )

        return data

    if integer:

        minimum = int(minimum)
        maximum = int(maximum)

        selected_range = st.sidebar.slider(
            label,
            min_value=minimum,
            max_value=maximum,
            value=(minimum, maximum),
            key=f"slider_{column}"
        )

    else:

        minimum = float(minimum)
        maximum = float(maximum)

        selected_range = st.sidebar.slider(
            label,
            min_value=minimum,
            max_value=maximum,
            value=(minimum, maximum),
            key=f"slider_{column}"
        )

    numeric_values = pd.to_numeric(
        data[column],
        errors="coerce"
    )

    return data[
        numeric_values.between(
            selected_range[0],
            selected_range[1]
        )
    ]


# =========================================================
# 8. CASCADING LOCATION FILTERS
# =========================================================

st.markdown("## 📍 Select Location")

col1, col2, col3 = st.columns(3)

with col1:

    division_options = ["All"] + options_for(
        df, "division"
    )

    selected_division = st.selectbox(
        "Select Division",
        division_options
    )


division_df = df.copy()

if selected_division != "All":

    division_df = division_df[
        division_df["division"] == selected_division
    ]


with col2:

    district_options = ["All"] + options_for(
        division_df, "district"
    )

    selected_district = st.selectbox(
        "Select District",
        district_options
    )


district_df = division_df.copy()

if selected_district != "All":

    district_df = district_df[
        district_df["district"] == selected_district
    ]


with col3:

    constituency_options = ["All"] + options_for(
        district_df, "constituency"
    )

    selected_constituency = st.selectbox(
        "Select Constituency",
        constituency_options
    )


filtered_df = district_df.copy()

if selected_constituency != "All":

    filtered_df = filtered_df[
        filtered_df["constituency"] == selected_constituency
    ]


st.markdown("---")


# =========================================================
# 9. SIDEBAR FILTERS
# =========================================================

st.sidebar.title("🔎 Election Filters")

st.sidebar.markdown("### Candidate & Election Filters")


# ---------------- CATEGORY FILTER ----------------

category_options = options_for(
    filtered_df, "category"
)

if category_options:

    selected_categories = st.sidebar.multiselect(
        "Constituency Category",
        category_options,
        default=category_options
    )

    filtered_df = filtered_df[
        filtered_df["category"].isin(selected_categories)
    ]


# ---------------- PHASE FILTER ----------------

if "phase" in filtered_df.columns:

    phase_options = sorted(
        filtered_df["phase"].dropna().unique().tolist()
    )

    if phase_options:

        selected_phases = st.sidebar.multiselect(
            "Election Phase",
            phase_options,
            default=phase_options
        )

        filtered_df = filtered_df[
            filtered_df["phase"].isin(selected_phases)
        ]


# ---------------- WINNING PARTY FILTER ----------------

party_options = options_for(
    filtered_df, "winner_party"
)

if party_options:

    selected_parties = st.sidebar.multiselect(
        "Winning Political Party",
        party_options,
        default=party_options
    )

    filtered_df = filtered_df[
        filtered_df["winner_party"].isin(selected_parties)
    ]


# ---------------- RUNNER-UP PARTY FILTER ----------------

runner_options = options_for(
    filtered_df, "runner_up_party"
)

if runner_options:

    selected_runner_parties = st.sidebar.multiselect(
        "Runner-up Political Party",
        runner_options,
        default=runner_options
    )

    filtered_df = filtered_df[
        filtered_df["runner_up_party"].isin(
            selected_runner_parties
        )
    ]


# ---------------- MARGIN BAND FILTER ----------------

margin_options = options_for(
    filtered_df, "margin_band"
)

if margin_options:

    selected_margin = st.sidebar.multiselect(
        "Winning Margin Band",
        margin_options,
        default=margin_options
    )

    filtered_df = filtered_df[
        filtered_df["margin_band"].isin(selected_margin)
    ]


# =========================================================
# 10. NUMERIC FILTERS
# =========================================================

st.sidebar.markdown("---")
st.sidebar.markdown("### Numeric Filters")


# Turnout slider
filtered_df = safe_sidebar_slider(
    filtered_df,
    "turnout_pct",
    "Turnout Percentage",
    integer=False
)


# Winning margin slider
filtered_df = safe_sidebar_slider(
    filtered_df,
    "margin",
    "Winning Margin (Votes)",
    integer=True
)


# NOTA slider
filtered_df = safe_sidebar_slider(
    filtered_df,
    "nota_pct",
    "NOTA Percentage",
    integer=False
)


# =========================================================
# 11. FILTERED RECORD COUNT
# =========================================================

st.markdown("## 📌 Election Summary")

st.info(
    f"Displaying {len(filtered_df)} constituencies "
    f"out of {len(df)} total constituencies."
)

if filtered_df.empty:

    st.warning(
        "No records match the selected filters. "
        "Please change your filter selections."
    )

    st.stop()


# =========================================================
# 12. KPI CALCULATIONS
# =========================================================

total_constituencies = len(filtered_df)

total_electors = safe_sum(
    filtered_df, "electors"
)

total_voters = safe_sum(
    filtered_df, "voters"
)

overall_turnout = (
    total_voters / total_electors * 100
    if total_electors > 0 else 0
)

total_male_electors = safe_sum(
    filtered_df, "electors_men"
)

total_female_electors = safe_sum(
    filtered_df, "electors_women"
)

total_polling_stations = safe_sum(
    filtered_df, "polling_stations"
)

total_candidates = safe_sum(
    filtered_df, "contested"
)

total_nota = safe_sum(
    filtered_df, "nota"
)


# =========================================================
# 13. KPI DASHBOARD
# =========================================================

st.markdown("### 📈 Key Election Indicators")

k1, k2, k3, k4 = st.columns(4)

k1.metric(
    "Constituencies",
    f"{total_constituencies:,}"
)

k2.metric(
    "Total Electors",
    format_number(total_electors)
)

k3.metric(
    "Total Voters",
    format_number(total_voters)
)

k4.metric(
    "Overall Turnout",
    format_percentage(overall_turnout)
)


k5, k6, k7, k8 = st.columns(4)

k5.metric(
    "Male Electors",
    format_number(total_male_electors)
)

k6.metric(
    "Female Electors",
    format_number(total_female_electors)
)

k7.metric(
    "Polling Stations",
    format_number(total_polling_stations)
)

k8.metric(
    "Candidates Contested",
    format_number(total_candidates)
)


st.markdown("---")


# =========================================================
# 14. DASHBOARD TABS
# =========================================================

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Election Overview",
    "🏛 Political Parties",
    "👥 Voter Analysis",
    "🗳 Constituency Analysis",
    "📋 Complete Data"
])


# =========================================================
# TAB 1: ELECTION OVERVIEW
# =========================================================

with tab1:

    st.header("Election Overview")

    chart_col1, chart_col2 = st.columns(2)

    # Electors vs voters
    with chart_col1:

        if {"electors", "voters"}.issubset(filtered_df.columns):

            chart_data = filtered_df[
                ["constituency", "electors", "voters"]
            ].melt(
                id_vars="constituency",
                var_name="Category",
                value_name="Number"
            )

            fig = px.bar(
                chart_data,
                x="constituency",
                y="Number",
                color="Category",
                barmode="group",
                title="Electors vs Voters by Constituency",
                color_discrete_sequence=[
                    "#2878B5",
                    "#F39C35"
                ]
            )

            fig.update_xaxes(tickangle=-45)

            display_chart(fig)


    # Turnout by constituency
    with chart_col2:

        if "turnout_pct" in filtered_df.columns:

            chart_data = filtered_df.sort_values(
                "turnout_pct",
                ascending=True
            )

            fig = px.bar(
                chart_data,
                x="turnout_pct",
                y="constituency",
                orientation="h",
                color="turnout_pct",
                color_continuous_scale="Viridis",
                title="Voter Turnout by Constituency"
            )

            fig.update_layout(
                xaxis_title="Turnout (%)",
                yaxis_title="Constituency"
            )

            display_chart(fig, height=550)


    chart_col3, chart_col4 = st.columns(2)

    # Winning margin
    with chart_col3:

        if "margin" in filtered_df.columns:

            chart_data = filtered_df.sort_values(
                "margin",
                ascending=False
            )

            fig = px.bar(
                chart_data,
                x="constituency",
                y="margin",
                title="Winning Margin by Constituency",
                color="margin",
                color_continuous_scale="Blues"
            )

            fig.update_xaxes(tickangle=-45)

            display_chart(fig)


    # Winner votes
    with chart_col4:

        if "winner_votes" in filtered_df.columns:

            chart_data = filtered_df.sort_values(
                "winner_votes",
                ascending=False
            )

            fig = px.bar(
                chart_data,
                x="constituency",
                y="winner_votes",
                title="Votes Secured by Winning Candidates",
                color="winner_votes",
                color_continuous_scale="Plasma"
            )

            fig.update_xaxes(tickangle=-45)

            display_chart(fig)


# =========================================================
# TAB 2: POLITICAL PARTY ANALYSIS
# =========================================================

with tab2:

    st.header("Political Party Analysis")

    party_data = (
        filtered_df.groupby("winner_party")
        .size()
        .reset_index(name="Seats")
        .sort_values("Seats", ascending=False)
    )

    chart_col1, chart_col2 = st.columns(2)

    # Party seats pie chart
    with chart_col1:

        fig = px.pie(
            party_data,
            names="winner_party",
            values="Seats",
            title="Seats Won by Political Parties",
            hole=0.35,
            color_discrete_sequence=px.colors.qualitative.Bold
        )

        fig.update_traces(
            textposition="inside",
            textinfo="label+percent"
        )

        display_chart(fig)


    # Party seats bar chart
    with chart_col2:

        fig = px.bar(
            party_data,
            x="winner_party",
            y="Seats",
            color="winner_party",
            title="Political Party-wise Seats",
            text="Seats",
            color_discrete_sequence=px.colors.qualitative.Bold
        )

        display_chart(fig)


    # Winning candidates' votes by party
    if "winner_votes" in filtered_df.columns:

        st.subheader(
            "Winning Candidates' Votes by Political Party"
        )

        vote_data = (
            filtered_df.groupby("winner_party")["winner_votes"]
            .sum()
            .reset_index()
            .sort_values("winner_votes", ascending=False)
        )

        fig = px.pie(
            vote_data,
            names="winner_party",
            values="winner_votes",
            title="Votes Secured by Winning Candidates",
            hole=0.35,
            color_discrete_sequence=px.colors.qualitative.Set2
        )

        display_chart(fig)

        st.caption(
            "This chart totals the votes received by winning "
            "candidates in each party. It is not the total votes "
            "received by all candidates of each party."
        )


    st.subheader("Political Party Statistics")

    st.dataframe(
        party_data,
        use_container_width=True,
        hide_index=True
    )


# =========================================================
# TAB 3: VOTER ANALYSIS
# =========================================================

with tab3:

    st.header("Voter Analysis")

    chart_col1, chart_col2 = st.columns(2)

    # Gender-wise electors
    male = safe_sum(filtered_df, "electors_men")
    female = safe_sum(filtered_df, "electors_women")
    third = safe_sum(filtered_df, "electors_tg")

    elector_data = pd.DataFrame({
        "Gender": ["Male", "Female", "Third Gender"],
        "Electors": [male, female, third]
    })

    with chart_col1:

        fig = px.pie(
            elector_data,
            names="Gender",
            values="Electors",
            title="Gender-wise Elector Distribution",
            hole=0.35,
            color_discrete_sequence=[
                "#2878B5",
                "#E75480",
                "#8E44AD"
            ]
        )

        display_chart(fig)


    # Gender-wise voters
    male_voters = safe_sum(filtered_df, "voters_men")
    female_voters = safe_sum(filtered_df, "voters_women")
    third_voters = safe_sum(filtered_df, "voters_tg")

    voter_data = pd.DataFrame({
        "Gender": ["Male", "Female", "Third Gender"],
        "Voters": [
            male_voters,
            female_voters,
            third_voters
        ]
    })

    with chart_col2:

        fig = px.pie(
            voter_data,
            names="Gender",
            values="Voters",
            title="Gender-wise Voter Distribution",
            hole=0.35,
            color_discrete_sequence=[
                "#2878B5",
                "#E75480",
                "#8E44AD"
            ]
        )

        display_chart(fig)


    # Gender-wise turnout
    st.subheader("Gender-wise Voter Turnout")

    male_turnout = safe_mean(
        filtered_df, "turnout_men_pct"
    )

    female_turnout = safe_mean(
        filtered_df, "turnout_women_pct"
    )

    turnout_data = pd.DataFrame({
        "Gender": ["Male", "Female"],
        "Turnout": [
            male_turnout,
            female_turnout
        ]
    })

    fig = px.bar(
        turnout_data,
        x="Gender",
        y="Turnout",
        color="Gender",
        title="Average Gender-wise Turnout",
        text="Turnout",
        color_discrete_map={
            "Male": "#2878B5",
            "Female": "#E75480"
        }
    )

    fig.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside"
    )

    fig.update_layout(
        yaxis_title="Turnout (%)"
    )

    display_chart(fig)


    # NOTA analysis
    st.subheader("NOTA Analysis")

    nota_col1, nota_col2 = st.columns(2)

    with nota_col1:

        st.metric(
            "Total NOTA Votes",
            format_number(total_nota)
        )

    with nota_col2:

        valid_votes = safe_sum(
            filtered_df, "total_valid_votes"
        )

        nota_percentage = (
            total_nota / valid_votes * 100
            if valid_votes > 0 else 0
        )

        st.metric(
            "NOTA as % of Total Valid Votes",
            format_percentage(nota_percentage)
        )


    # NOTA by constituency
    if "nota" in filtered_df.columns:

        fig = px.bar(
            filtered_df.sort_values(
                "nota",
                ascending=False
            ),
            x="constituency",
            y="nota",
            title="NOTA Votes by Constituency",
            color="nota",
            color_continuous_scale="Oranges"
        )

        fig.update_xaxes(tickangle=-45)

        display_chart(fig)


# =========================================================
# TAB 4: CONSTITUENCY ANALYSIS
# =========================================================

with tab4:

    st.header("Constituency-wise Analysis")

    # Winner vs runner-up
    chart_data = filtered_df[
        [
            "constituency",
            "winner_votes",
            "runner_up_votes"
        ]
    ].melt(
        id_vars="constituency",
        var_name="Candidate Position",
        value_name="Votes"
    )

    fig = px.bar(
        chart_data,
        x="constituency",
        y="Votes",
        color="Candidate Position",
        barmode="group",
        title="Winner vs Runner-up Votes",
        color_discrete_sequence=[
            "#239B56",
            "#E67E22"
        ]
    )

    fig.update_xaxes(tickangle=-45)

    display_chart(fig)


    # Detailed constituency information
    st.subheader("Detailed Constituency Information")

    detail_options = options_for(
        filtered_df, "constituency"
    )

    selected_detail = st.selectbox(
        "Choose Constituency for Detailed Analysis",
        detail_options,
        key="detail_constituency"
    )

    if selected_detail:

        record = filtered_df[
            filtered_df["constituency"] == selected_detail
        ].iloc[0]

        detail_col1, detail_col2 = st.columns(2)

        with detail_col1:

            st.markdown("### 📍 Location Details")

            st.write(
                "**Constituency:**",
                record.get("constituency", "N/A")
            )

            st.write(
                "**District:**",
                record.get("district", "N/A")
            )

            st.write(
                "**Division:**",
                record.get("division", "N/A")
            )

            st.write(
                "**Category:**",
                record.get("category", "N/A")
            )

            st.write(
                "**Election Phase:**",
                record.get("phase", "N/A")
            )

            st.write(
                "**Poll Date:**",
                str(record.get("poll_date", "N/A"))
            )


        with detail_col2:

            st.markdown("### 🏆 Result Details")

            st.write(
                "**Winner:**",
                record.get("winner", "N/A")
            )

            st.write(
                "**Winning Party:**",
                record.get("winner_party_name", "N/A")
            )

            st.write(
                "**Winner Votes:**",
                format_number(
                    record.get("winner_votes", float("nan"))
                )
            )

            st.write(
                "**Runner-up:**",
                record.get("runner_up", "N/A")
            )

            st.write(
                "**Runner-up Party:**",
                record.get("runner_up_party", "N/A")
            )

            st.write(
                "**Runner-up Votes:**",
                format_number(
                    record.get("runner_up_votes", float("nan"))
                )
            )


        st.markdown("---")

        d1, d2, d3, d4 = st.columns(4)

        d1.metric(
            "Electors",
            format_number(record.get("electors", float("nan")))
        )

        d2.metric(
            "Voters",
            format_number(record.get("voters", float("nan")))
        )

        d3.metric(
            "Turnout",
            format_percentage(
                record.get("turnout_pct", float("nan"))
            )
        )

        d4.metric(
            "Winning Margin",
            format_number(record.get("margin", float("nan")))
        )


        st.markdown("### Complete Constituency Record")

        st.json(record.to_dict())


# =========================================================
# TAB 5: COMPLETE DATA AND DOWNLOAD
# =========================================================

with tab5:

    st.header("Complete Election Records")

    st.write(
        "All records displayed below reflect the "
        "currently selected filters."
    )

    st.dataframe(
        filtered_df,
        use_container_width=True,
        hide_index=True
    )

    st.markdown("---")

    st.subheader("Download Election Data")

    download_col1, download_col2 = st.columns(2)


    # Excel download
    with download_col1:

        excel_buffer = io.BytesIO()

        with pd.ExcelWriter(
            excel_buffer,
            engine="openpyxl"
        ) as writer:

            filtered_df.to_excel(
                writer,
                index=False,
                sheet_name="Election Data"
            )

        st.download_button(
            label="⬇ Download Excel File",
            data=excel_buffer.getvalue(),
            file_name="JK_Election_Analysis.xlsx",
            mime=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            use_container_width=True
        )


    # CSV download
    with download_col2:

        csv_data = filtered_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="⬇ Download CSV File",
            data=csv_data,
            file_name="JK_Election_Analysis.csv",
            mime="text/csv",
            use_container_width=True
        )


# =========================================================
# 15. FOOTER
# =========================================================

st.markdown("---")

st.markdown("""
<div style="
    text-align:center;
    color:#174a7e;
    font-weight:bold;
    padding:15px;
">
    JAMMU & KASHMIR ELECTION ANALYSIS DASHBOARD
    <br>
    Interactive Data Analysis and Visualization
</div>
""", unsafe_allow_html=True)
