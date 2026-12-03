
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from backend import (
    load_data, prepare_data, filter_data, get_kpis, category_counts,
    monthly_trend, daily_trend, age_distribution, department_allergy,
    doctor_department_counts, eda_profile, outlier_summary, correlation_matrix
)

st.set_page_config(page_title="MediPulse | Doctors Dashboard", page_icon="✚", layout="wide",
                   initial_sidebar_state="expanded")

BG = "#080B12"
PANEL = "#101722"
CYAN = "#00F5D4"
PINK = "#FF3CAC"
PURPLE = "#8B5CF6"
LIME = "#C6FF00"
MUTED = "#91A0B7"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Space+Grotesk:wght@400;500;600;700&display=swap');
:root {{ color-scheme: dark; }}
.stApp {{ background: radial-gradient(ellipse at 15% 0%, #142438 0%, {BG} 43%); color:#F4F7FB; font-family:'Space Grotesk',sans-serif; }}
[data-testid="stSidebar"] {{ background:linear-gradient(180deg,#0D1521,#080B12); border-right:1px solid #1D2A3B; }}
header[data-testid="stHeader"] {{ background:rgba(8,11,18,.96); border-bottom:1px solid #1D2A3B; }}
[data-testid="stToolbar"] {{ right:1rem; }}
[data-testid="stSidebar"] * {{ color:#DCE7F4; }}
[data-testid="stSidebar"] [data-baseweb="tag"] {{ background:#123B43; border:1px solid #00BFA8; border-radius:7px; }}
[data-testid="stSidebar"] [data-baseweb="tag"] span {{ color:#E8FFFB; }}
[data-testid="stSidebar"] [data-baseweb="select"] > div {{ background:#101B29; border-color:#294157; }}
[data-testid="stDateInput"] input {{ background:#101B29; color:#F4F7FB; border-color:#294157; }}
[data-testid="stSelectbox"] [data-baseweb="select"] > div {{ background:#101B29; border-color:#294157; }}
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {{ background:#101B29; border-color:#294157; }}
[data-testid="stMetric"] label {{ color:#9AAAC0 !important; }}
[data-testid="stMetricValue"] {{ color:#F5FAFF !important; }}
[data-testid="stPlotlyChart"] {{ border:1px solid #1D2A3B; border-radius:15px; padding:7px; background:rgba(16,23,34,.42); }}
.stTabs [data-baseweb="tab"] {{ color:#AAB8CB; }}
.stTabs [aria-selected="true"] {{ background:#10242B; }}
.block-container {{ padding-top:1.5rem; padding-bottom:3rem; max-width:1600px; }}
h1,h2,h3 {{ letter-spacing:-.04em; }}
.hero {{ padding:25px 28px; border:1px solid #26364A; border-radius:20px; background:linear-gradient(110deg,rgba(0,245,212,.10),rgba(139,92,246,.08),rgba(255,60,172,.06)); box-shadow:0 0 35px rgba(0,245,212,.06); }}
.eyebrow {{ color:{CYAN}; font:500 11px 'DM Mono'; letter-spacing:.18em; text-transform:uppercase; }}
.hero-title {{ font-size:36px; font-weight:700; margin:5px 0 3px; }}
.hero-sub {{ color:{MUTED}; font-size:14px; }}
.kpi {{ background:linear-gradient(145deg,#131E2C,#0D141E); border:1px solid #26364A; border-radius:16px; padding:17px 18px; min-height:118px; box-shadow:0 7px 22px rgba(0,0,0,.18); }}
.kpi-label {{ color:#9AAAC0; font-size:12px; letter-spacing:.06em; text-transform:uppercase; }}
.kpi-value {{ color:#F5FAFF; font-size:29px; font-weight:700; margin-top:10px; }}
.kpi-accent {{ color:{CYAN}; font:11px 'DM Mono'; margin-top:3px; }}
.section-head {{ margin:24px 0 12px; padding-bottom:9px; border-bottom:1px solid #26364A; }}
.section-head span {{ color:{CYAN}; font:11px 'DM Mono'; letter-spacing:.15em; }}
div[data-testid="stMetric"] {{ background:{PANEL}; border:1px solid #26364A; padding:14px; border-radius:14px; }}
.stTabs [data-baseweb="tab-list"] {{ gap:8px; }}
.stTabs [data-baseweb="tab"] {{ background:#111A27; border-radius:10px 10px 0 0; padding:10px 18px; }}
.stTabs [aria-selected="true"] {{ border-bottom:2px solid {CYAN}; color:{CYAN}; }}
.stButton button {{ border:1px solid {CYAN}; color:{CYAN}; background:#0C1B22; border-radius:10px; }}
div[data-testid="stDataFrame"] {{ border:1px solid #26364A; border-radius:12px; }}
.small-note {{ color:{MUTED}; font-size:12px; }}
</style>
""", unsafe_allow_html=True)

PLOT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Space Grotesk", color="#DCE7F4"),
    margin=dict(l=18,r=18,t=38,b=18),
    xaxis=dict(gridcolor="#202D3D", zerolinecolor="#202D3D"),
    yaxis=dict(gridcolor="#202D3D", zerolinecolor="#202D3D"),
    legend=dict(bgcolor="rgba(0,0,0,0)")
)
def polish(fig, height=340):
    fig.update_layout(**PLOT, height=height)
    return fig

# Approximate state/UT centroids keep the geographic chart self-contained:
# no external GeoJSON download or network connection is required.
STATE_CENTROIDS = {
    "Chandigarh": (30.7333, 76.7794), "Delhi": (28.6139, 77.2090),
    "New Delhi": (28.6139, 77.2090), "Gujarat": (22.2587, 71.1924),
    "Haryana": (29.0588, 76.0856), "Karnataka": (15.3173, 75.7139),
    "Kerala": (10.8505, 76.2711), "Maharashtra": (19.7515, 75.7139),
    "Rajasthan": (27.0238, 74.2179), "Tamil Nadu": (11.1271, 78.6569),
    "Telangana": (18.1124, 79.0193), "Uttar Pradesh": (26.8467, 80.9462),
    "West Bengal": (22.9868, 87.8550)
}

@st.cache_data
def fetch_source():
    patients, doctors = load_data()
    return prepare_data(patients), doctors

st.sidebar.markdown("## ✚ MEDIPULSE")
st.sidebar.caption("HOSPITAL INTELLIGENCE / ANALYTICS")
try:
    all_patients, doctors = fetch_source()
except Exception as exc:
    st.error(f"Could not load the hospital database: {exc}")
    st.stop()

st.sidebar.markdown("---")
st.sidebar.markdown("### FILTER DATA")
departments_all = sorted(all_patients["department"].dropna().astype(str).unique()) if "department" in all_patients else []
states_all = sorted(all_patients["state"].dropna().astype(str).unique()) if "state" in all_patients else []
selected_departments = st.sidebar.multiselect("Department", departments_all, default=departments_all)
selected_states = st.sidebar.multiselect("State", states_all, default=states_all)
if all_patients["created_at"].notna().any():
    min_date = all_patients["created_at"].min().date()
    max_date = all_patients["created_at"].max().date()
    date_value = st.sidebar.date_input("Registration date range", value=(min_date,max_date), min_value=min_date, max_value=max_date)
else:
    date_value = None
if date_value and len(date_value)==2:
    active_range = date_value
else:
    active_range = None

df = filter_data(all_patients, selected_departments, selected_states, active_range)
kpis = get_kpis(df, doctors)

st.markdown("""
<div class="hero">
  <div class="eyebrow">HOSPITAL OPERATIONS • DATA INTELLIGENCE</div>
  <div class="hero-title">MediPulse <span style="color:#00F5D4">/</span> Doctors Dashboard</div>
  <div class="hero-sub">A real-time style overview of patient mix, clinical demand and data quality.</div>
</div>
""", unsafe_allow_html=True)

st.markdown('<div class="section-head"><span>01 / EXECUTIVE SNAPSHOT</span></div>', unsafe_allow_html=True)
items = [
    ("TOTAL PATIENTS", f"{kpis['Total patients']:,}", "Unique patient records"),
    ("AVERAGE AGE", f"{kpis['Average age']}", "Years"),
    ("INSURANCE COVERAGE", f"{kpis['Insurance coverage']}%", "Patients with insurance"),
    ("INSURANCE PROVIDERS", f"{kpis['Insurance providers']}", "Distinct providers"),
    ("DEPARTMENTS", f"{kpis['Departments']}", "Departments represented"),
    ("DOCTORS", f"{kpis['Doctors']}", "Preferred doctors"),
    ("AVG. SYMPTOM DURATION", f"{kpis['Avg. symptom duration (days)']}", "Days"),
]
cols = st.columns(4)
for i,(label,value,sub) in enumerate(items):
    with cols[i%4]:
        st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-accent">{sub}</div></div>',unsafe_allow_html=True)

st.markdown('<div class="section-head"><span>02 / PATIENT & CLINICAL INSIGHTS</span></div>', unsafe_allow_html=True)
tab1,tab2,tab3 = st.tabs(["PATIENT DEMOGRAPHICS","CLINICAL PROFILE","HOSPITAL OPERATIONS"])

with tab1:
    c1,c2 = st.columns(2)
    with c1:
        gender = category_counts(df,"gender")
        fig=px.bar(gender,x="gender",y="patients",color="gender",text="patients",
                   color_discrete_sequence=[CYAN,PINK,PURPLE,LIME],title="Patient distribution by gender")
        st.plotly_chart(polish(fig),use_container_width=True)
    with c2:
        age = age_distribution(df)
        fig=px.funnel(age,x="patients",y="Age group",color="Age group",
                      color_discrete_sequence=[CYAN,PURPLE,PINK,LIME,"#FFB84D"],title="Patient age bands")
        st.plotly_chart(polish(fig),use_container_width=True)
    c3,c4=st.columns(2)
    with c3:
        marital=category_counts(df,"marital_status")
        fig=px.pie(marital,names="marital_status",values="patients",hole=.62,
                   color_discrete_sequence=[CYAN,PINK,PURPLE,LIME],title="Marital status mix")
        st.plotly_chart(polish(fig),use_container_width=True)
    with c4:
        blood=category_counts(df,"blood_group")
        fig=px.bar(blood,x="blood_group",y="patients",color="blood_group",
                   color_discrete_sequence=[CYAN,PINK,PURPLE,LIME,"#FFB84D"],title="Blood group distribution")
        st.plotly_chart(polish(fig),use_container_width=True)

with tab2:
    c1,c2=st.columns(2)
    with c1:
        symptoms=category_counts(df,"symptoms",15)
        fig=px.bar(symptoms.sort_values("patients"),x="patients",y="symptoms",orientation="h",
                   color="patients",color_continuous_scale=["#164E63",CYAN],title="Most reported symptoms")
        st.plotly_chart(polish(fig,390),use_container_width=True)
    with c2:
        conditions=category_counts(df,"current_condition",15)
        fig=px.bar(conditions.sort_values("patients"),x="patients",y="current_condition",orientation="h",
                   color="patients",color_continuous_scale=["#4C1D95",PURPLE],title="Current conditions")
        st.plotly_chart(polish(fig,390),use_container_width=True)
    c3,c4=st.columns(2)
    with c3:
        dept=category_counts(df,"department")
        fig=px.bar(dept,x="department",y="patients",color="department",text="patients",
                   color_discrete_sequence=[CYAN,PURPLE,PINK,LIME],title="Patients by department")
        st.plotly_chart(polish(fig),use_container_width=True)
    with c4:
        st.markdown("**Hierarchy view**")
        st.caption("The interactive Department → Allergy Sunburst is displayed in its own section below.")
    c5,c6=st.columns(2)
    with c5:
        allergies=category_counts(df,"allergies",12)
        fig=px.bar(allergies,x="allergies",y="patients",color="allergies",
                   color_discrete_sequence=[PINK,CYAN,PURPLE,LIME],title="Allergy profile")
        st.plotly_chart(polish(fig),use_container_width=True)
    with c6:
        surgery=category_counts(df,"previous_surgery")
        fig=px.pie(surgery,names="previous_surgery",values="patients",hole=.58,
                   color_discrete_sequence=[CYAN,PINK,PURPLE],title="Previous surgery")
        st.plotly_chart(polish(fig),use_container_width=True)

with tab3:
    c1,c2=st.columns(2)
    with c1:
        m=monthly_trend(df)
        fig=px.line(m,x="month",y="patients",markers=True,title="Monthly patient registrations")
        fig.update_traces(line=dict(color=CYAN,width=3),marker=dict(size=8,color=PINK))
        st.plotly_chart(polish(fig),use_container_width=True)
    with c2:
        d=daily_trend(df)
        fig=px.line(d,x="day",y="patients",markers=True,title="Registration count by day of month")
        fig.update_traces(line=dict(color=PINK,width=3),marker=dict(size=7,color=CYAN))
        st.plotly_chart(polish(fig),use_container_width=True)
    c3,c4=st.columns(2)
    with c3:
        states=category_counts(df,"state",25)
        fig=px.bar(states.sort_values("patients"),x="patients",y="state",orientation="h",
                   color="patients",color_continuous_scale=["#164E63",CYAN],title="Patients by state")
        st.plotly_chart(polish(fig,390),use_container_width=True)
    with c4:
        st.markdown("**Geographic view**")
        st.caption("The India state-location map is displayed in its own section below and works offline.")
    c5,c6=st.columns(2)
    with c5:
        ins=category_counts(df,"insurance_provider",12)
        fig=px.bar(ins,x="insurance_provider",y="patients",color="insurance_provider",
                   color_discrete_sequence=[CYAN,PINK,PURPLE,LIME],title="Patients by insurance provider")
        st.plotly_chart(polish(fig),use_container_width=True)
    with c6:
        doc_dept=doctor_department_counts(doctors)
        fig=px.bar(doc_dept,x="department",y="doctors",color="department",
                   color_discrete_sequence=[CYAN,PURPLE,PINK,LIME],title="Doctor availability by department")
        st.plotly_chart(polish(fig),use_container_width=True)



# Dedicated charts requested for quick access (not hidden inside tabs).
st.markdown('<div class="section-head"><span>02A / INDIA PATIENT FOOTPRINT</span></div>', unsafe_allow_html=True)
st.caption("Patient distribution by state. Markers are placed at approximate state centres; hover to inspect patient counts.")
map_df = category_counts(df, "state", 30).copy()
if not map_df.empty:
    map_df["state_clean"] = map_df["state"].astype(str).str.strip().str.title()
    map_df = map_df.groupby("state_clean", as_index=False)["patients"].sum()
    map_df["latitude"] = map_df["state_clean"].map(lambda x: STATE_CENTROIDS.get(x, (None, None))[0])
    map_df["longitude"] = map_df["state_clean"].map(lambda x: STATE_CENTROIDS.get(x, (None, None))[1])
    map_df = map_df.dropna(subset=["latitude", "longitude"])
    if not map_df.empty:
        fig = px.scatter_geo(
            map_df, lat="latitude", lon="longitude", size="patients", color="patients",
            hover_name="state_clean", hover_data={"patients": True, "latitude": False, "longitude": False},
            text="state_clean", color_continuous_scale=[[0,"#164E63"],[.55,"#00BFA8"],[1,"#C6FF00"]],
            size_max=30, scope="asia", title="India • Patient distribution by state"
        )
        fig.update_traces(marker=dict(line=dict(width=1, color="#D8FFF8"), opacity=.88), textposition="top center")
        fig.update_geos(center=dict(lat=22.5, lon=79), lataxis_range=[5, 38], lonaxis_range=[67, 98],
                        showcountries=True, countrycolor="#456078", showland=True, landcolor="#101B29",
                        showocean=True, oceancolor="#080F19", showcoastlines=True, coastlinecolor="#456078",
                        showframe=False, bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(polish(fig, 520), use_container_width=True)
    else:
        st.info("No recognised state names were available for the map. See the state-wise chart in Hospital Operations.")
else:
    st.info("No state data is available under the current filters.")

st.markdown('<div class="section-head"><span>02B / DEPARTMENT → ALLERGY SUNBURST</span></div>', unsafe_allow_html=True)
st.caption("Select a department ring or an allergy segment to drill into the hierarchy. Segment size represents unique patients.")
sun = department_allergy(df)
if not sun.empty:
    sun["department"] = sun["department"].fillna("Unknown").astype(str).str.title()
    sun["allergies"] = sun["allergies"].fillna("Unknown").astype(str).str.title()
    fig = px.sunburst(sun, path=["department", "allergies"], values="patients",
                      color="patients", color_continuous_scale=[[0,"#123B43"],[.5,"#00BFA8"],[1,"#FF3CAC"]],
                      title="Clinical hierarchy • Department and allergy profile")
    fig.update_traces(insidetextorientation="radial", textfont=dict(size=12), marker=dict(line=dict(color="#080B12", width=2)))
    st.plotly_chart(polish(fig, 560), use_container_width=True)
else:
    st.info("Department and allergy fields are not available in the filtered data.")

st.markdown('<div class="section-head"><span>02C / FULL CATEGORY EXPLORER</span></div>', unsafe_allow_html=True)
st.caption("Explore every categorical field used by the original notebook's patient-count bar-chart loop.")
category_fields = ["gender","marital_status","area","city","state","blood_group","symptoms",
                   "current_condition","allergies","previous_surgery","department"]
available_category_fields = [c for c in category_fields if c in df.columns]
if available_category_fields:
    chosen_category = st.selectbox("Categorical field", available_category_fields, key="category_explorer")
    category_data = category_counts(df, chosen_category, limit=30)
    fig = px.bar(category_data.sort_values("patients"), x="patients", y=chosen_category,
                 orientation="h", color="patients",
                 color_continuous_scale=["#164E63", CYAN],
                 title=f"Unique patients by {chosen_category.replace('_',' ').title()}")
    st.plotly_chart(polish(fig, 390), use_container_width=True)

st.markdown('<div class="section-head"><span>03 / STATISTICAL EDA • DISTRIBUTION & OUTLIERS</span></div>', unsafe_allow_html=True)
st.caption("Dedicated statistical section for understanding numeric distributions, spread, skew and IQR-based outliers.")
profile, duplicate_count, numeric = eda_profile(df)
# Hide internal flags and identifiers from the statistical feature selector.
numeric_cols=[c for c in numeric.columns if c not in ["insurance_flag"] and not c.lower().endswith("_id")]
if numeric_cols:
    chosen=st.selectbox("Choose a numeric feature",numeric_cols,index=numeric_cols.index("age") if "age" in numeric_cols else 0)
    s=pd.to_numeric(df[chosen],errors="coerce").dropna()
    a,b,c,d=st.columns(4)
    a.metric("Mean",f"{s.mean():,.2f}" if len(s) else "—")
    b.metric("Median",f"{s.median():,.2f}" if len(s) else "—")
    c.metric("Std. deviation",f"{s.std():,.2f}" if len(s)>1 else "—")
    d.metric("Skewness",f"{s.skew():,.2f}" if len(s)>2 else "—")
    q1,q3=s.quantile(.25),s.quantile(.75)
    iqr=q3-q1
    lower,upper=q1-1.5*iqr,q3+1.5*iqr
    out=s[(s<lower)|(s>upper)]
    x1,x2=st.columns(2)
    with x1:
        fig=px.histogram(s,x=chosen,nbins=30,marginal="rug",title=f"Distribution • {chosen}",
                         color_discrete_sequence=[CYAN])
        st.plotly_chart(polish(fig),use_container_width=True)
    with x2:
        fig=px.box(s,y=chosen,points="outliers",title=f"Box plot & IQR outliers • {chosen}",
                   color_discrete_sequence=[PINK])
        fig.add_hline(y=lower,line_dash="dash",line_color=CYAN,annotation_text="Lower fence")
        fig.add_hline(y=upper,line_dash="dash",line_color=LIME,annotation_text="Upper fence")
        st.plotly_chart(polish(fig),use_container_width=True)
    st.markdown("**IQR outlier check**")
    st.write(f"Q1: `{q1:.2f}`  ·  Q3: `{q3:.2f}`  ·  IQR: `{iqr:.2f}`  ·  Lower fence: `{lower:.2f}`  ·  Upper fence: `{upper:.2f}`")
    st.warning(f"{len(out):,} potential outlier(s) detected ({len(out)/len(s)*100:.2f}% of non-null {chosen} values). These are statistical flags, not automatically data errors.")
else:
    st.info("No eligible numeric features found in the filtered dataset.")

st.markdown("#### Numeric feature overview")
outliers=outlier_summary(df)
if not outliers.empty:
    st.dataframe(outliers,use_container_width=True,hide_index=True)
else:
    st.info("No numeric fields suitable for IQR outlier analysis.")

corr=correlation_matrix(df)
if not corr.empty:
    fig=px.imshow(corr,text_auto=".2f",aspect="auto",color_continuous_scale="RdBu_r",
                  zmin=-1,zmax=1,title="Numeric feature correlation matrix")
    st.plotly_chart(polish(fig,420),use_container_width=True)

st.markdown('<div class="section-head"><span>04 / DATA QUALITY</span></div>', unsafe_allow_html=True)
q1,q2,q3=st.columns(3)
q1.metric("Duplicate rows",f"{duplicate_count:,}")
q2.metric("Rows after filters",f"{len(df):,}")
q3.metric("Columns analysed",f"{len(df.columns):,}")
quality=profile[["column","dtype","missing","missing_%","unique"]].sort_values(["missing_%","missing"],ascending=False)
st.dataframe(quality,use_container_width=True,hide_index=True)
st.caption("Privacy note: this dashboard displays aggregate analytics only. Patient names, contact details, Aadhaar/policy numbers and doctor passwords are not displayed.")

st.markdown('<div class="section-head"><span>05 / DATASET NOTES</span></div>', unsafe_allow_html=True)
st.markdown(f"""
<div class="small-note">
Source: <b>hims.db</b> · Tables used: <b>patients</b> and <b>doctors</b> ·
Filtered patient records: <b>{len(df):,}</b> ·
Dashboard built with Streamlit, Pandas, Plotly and SQLite.
</div>
""",unsafe_allow_html=True)
