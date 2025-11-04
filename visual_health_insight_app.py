# -----------------------------------------------------
# Visual Health Insight App — Diagnostic + Medication Integration + Local LLM (No API Keys)
# -----------------------------------------------------
# Run locally:
#   pip install streamlit pandas numpy matplotlib python-dateutil
#   # Optional local fallback (no keys): pip install transformers torch sentencepiece safetensors
#   # (The app runs fine without transformers; it's just a fallback if Ollama is missing)
#
# Optional local LLM (recommended, no keys):
#   1) Install Ollama: https://ollama.ai
#   2) In terminal: ollama pull llama3.2:3b-instruct
#
#   streamlit run visual_health_insight_app.py
# -----------------------------------------------------

from __future__ import annotations
import os, json, base64, subprocess, shutil
import pandas as pd
import streamlit as st
from xml.etree import ElementTree as ET

# -----------------------------------------------------
# Streamlit Setup
# -----------------------------------------------------
st.set_page_config(page_title="Visual Health Insight Web App", layout="wide")
st.title("🩺 Visual Health Insight App — Diagnostic + Medication Mode")

# -----------------------------------------------------
# Helper Functions
# -----------------------------------------------------
def file_exists(p):
    return os.path.exists(p) and os.path.getsize(p) > 0

def load_json(p):
    return json.load(open(p)) if file_exists(p) else None

def set_fill(el, clr, opacity=1.0):
    style = el.attrib.get("style", "")
    if "fill:" in style:
        parts = [s for s in style.split(";") if not s.strip().startswith("fill:")]
        el.set("style", ";".join(parts))
    el.set("fill", clr)
    el.set("fill-opacity", str(opacity))
    el.set("stroke", "#000000")
    el.set("stroke-width", "0.4")

def state(val, lo, hi):
    if val is None or pd.isna(val):
        return "unknown"
    if val < lo:
        return "low"
    if val > hi:
        return "high"
    return "normal"

def highlight_svg(svg_text, affected_systems, med_systems, body_map):
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError:
        st.error("❌ SVG parse error.")
        return svg_text

    for sys_name, meta in body_map.items():
        if sys_name in affected_systems or sys_name in med_systems:
            clr = meta.get("color", "#ef5350")
            opacity = 1.0 if sys_name in affected_systems else 0.4
            for sid in meta.get("svg_ids", []):
                sid_lower = sid.lower()
                for el in root.findall(".//{*}*"):
                    for child in el:
                        if child.tag.endswith("title") and child.text:
                            title_text = child.text.strip().lower()
                            if sid_lower in title_text:
                                for sub in el.findall(".//*"):
                                    if sub.tag.endswith("path"):
                                        set_fill(sub, clr, opacity)
                                if el.tag.endswith("path"):
                                    set_fill(el, clr, opacity)
                                break
    return ET.tostring(root, encoding="unicode")

import re
import streamlit as st
import re
import streamlit as st

import base64
import streamlit as st

import re
import streamlit as st

import base64
import re
import streamlit as st

import streamlit as st
import base64

import streamlit as st
import base64, re
from streamlit_js_eval import streamlit_js_eval

import base64, re
import streamlit as st
from streamlit_js_eval import streamlit_js_eval
import streamlit as st
import base64, re
from streamlit_js_eval import streamlit_js_eval

import base64
import streamlit as st
# Approximate pixel/coordinate ranges based on the body SVG viewBox (adjust if needed)
BODY_COORD_MAP = [
    # Reference zones (rectangular, not yet clickable)
    {"name": "Brain", "x1": 250, "x2": 420, "y1": 50,  "y2": 130},
    {"name": "Heart", "x1": 310, "x2": 420, "y1": 230, "y2": 310},
    {"name": "Lungs", "x1": 260, "x2": 470, "y1": 150, "y2": 240},
    {"name": "Liver", "x1": 280, "x2": 460, "y1": 320, "y2": 390},
    {"name": "Stomach", "x1": 270, "x2": 480, "y1": 360, "y2": 430},
    {"name": "Kidneys", "x1": 290, "x2": 470, "y1": 430, "y2": 500},
    {"name": "Intestines", "x1": 250, "x2": 480, "y1": 500, "y2": 650},

    # 🦴 Bone zones
    {
        "name": "Upper Bones",
        "x": 194,
        "y": 360,
        "radius": 90,
        "message": "🦴 Bones are under medication — check Medication tab for more info."
    },
    {
        "name": "Lower Bones",
        "x": 130,
        "y": 500,
        "radius": 100,
        "message": "🦴 Bones are under medication — check Medication tab for more info."
    },

    # ❤️ Heart abnormal
    {
        "name": "Heart",
        "x": 163,
        "y": 144,
        "radius": 60,
        "message": "❤️ Heart shows abnormal test conditions — see Health Report for more info."
    },

    # 🩸 Pancreas abnormal
    {
        "name": "Pancreas",
        "x": 165,
        "y": 211,
        "radius": 60,
        "message": "🩸 Pancreas shows abnormal test conditions — see Health Report for more info."
    },

    # 🫀 Liver under medication risk
    {
        "name": "Liver",
        "x": 145,
        "y": 185,
        "radius": 70,
        "message": "🫀 Liver medications may increase risk of other health conditions — see Health Report for more info."
    },

    # 🧬 Kidneys abnormal
    {
        "name": "Kidneys",
        "x": 159,
        "y": 270,
        "radius": 65,
        "message": "🧬 Kidneys had abnormal test conditions — see Health Report for more info."
    },
]

def render_svg_clickable(svg_text: str, affected_systems: set, med_systems: set, height: int = 600):
    """
    Renders the SVG and detects clicks near relevant regions.
    - Works only for colored systems (abnormal or medication-monitored)
    - Always keeps bones clickable
    - Shows 'Normal health conditions' if no match
    """
    import base64, json

    # Build clickable zones
    clickable_zones = []
    for entry in BODY_COORD_MAP:
        if not all(k in entry for k in ("x", "y", "radius")):
            continue
        sys_name = entry["name"].lower()

        # Always allow bones
        if "bone" in sys_name:
            clickable_zones.append({
                "name": entry["name"],
                "x": entry["x"],
                "y": entry["y"],
                "radius": min(entry.get("radius", 60), 40),
                "message": entry.get("message", "🦴 Bones are under medication — check Medication tab for more info.")
            })
        # Only include colored regions for other systems
        elif any(sys_name in s.lower() for s in affected_systems.union(med_systems)):
            clickable_zones.append({
                "name": entry["name"],
                "x": entry["x"],
                "y": entry["y"],
                "radius": min(entry.get("radius", 60), 40),
                "message": entry.get("message", f"ℹ️ {entry['name']} selected.")
            })

    # Encode SVG and pass zones to JS
    b64_svg = base64.b64encode(svg_text.encode("utf-8")).decode("utf-8")
    zones_json = json.dumps(clickable_zones)

    html = f"""
    <div style="text-align:center; position:relative;">
        <img id="bodyImg"
             src="data:image/svg+xml;base64,{b64_svg}"
             alt="Body Scan"
             height="{height}px"
             style="display:block; margin:auto; cursor:pointer;">
        <div id="clickOutput"
             style="margin-top:10px; font-size:16px; font-family:sans-serif;">
             🧍 Click any colored region or bones...
        </div>

        <script>
        const img = document.getElementById("bodyImg");
        const output = document.getElementById("clickOutput");
        const zones = {zones_json};

        img.addEventListener("click", function(e) {{
            const rect = img.getBoundingClientRect();
            const x = e.clientX - rect.left;
            const y = e.clientY - rect.top;

            let detected = null;

            for (const zone of zones) {{
                const dx = x - zone.x;
                const dy = y - zone.y;
                const dist = Math.sqrt(dx*dx + dy*dy);
                if (dist <= zone.radius) {{
                    detected = zone;
                    break;
                }}
            }}

            if (detected) {{
                output.innerText = detected.message;
            }} else {{
                output.innerText = "🩶 Normal health conditions";
            }}
        }});
        </script>
    </div>
    """

    st.components.v1.html(html, height=height + 120)






# -----------------------------------------------------
# Local LLM (No Key) — Primary: Ollama, Secondary: transformers (optional)
# -----------------------------------------------------
OLLAMA_CMD = shutil.which("ollama")
OLLAMA_MODEL = "llama3.2"
# small-ish, instruction-tuned

def ollama_available() -> bool:
    return OLLAMA_CMD is not None

def ollama_generate(prompt: str, model: str = OLLAMA_MODEL, timeout: int = 60) -> str:
    """
    Call a local Ollama model. Returns generated text or raises on failure.
    """
    result = subprocess.run(
        ["ollama", "run", model, prompt],
        capture_output=True, text=True, timeout=timeout
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Ollama generation failed")
    return result.stdout.strip()

def try_transformers_generate(prompt: str, max_new_tokens: int = 180) -> str | None:
    """
    Optional local fallback using transformers (no key).
    Requires local packages + first-run model download.
    """
    try:
        from transformers import pipeline
        # Use a small instruction-tuned model; no device_map to avoid accelerate/device issues.
        gen = pipeline("text2text-generation", model="google/flan-t5-small")
        out = gen(prompt, max_new_tokens=max_new_tokens)
        text = out[0].get("generated_text", "").strip()
        return text or None
    except Exception:
        return None  # silently fail to let template fallback run

def summarize_medication_locally(mname: str, base_info: dict) -> str:
    """
    Generate a concise, patient-friendly 5-bullet summary using local LLM if available.
    1) Try Ollama (no key)
    2) Try transformers (no key)
    3) Fallback to a structured template using local metadata
    """
    # Build a stable, instruct prompt
    uses = ", ".join(base_info.get("uses", [])) or "—"
    monitoring = ", ".join(base_info.get("monitoring_required", [])) or "—"
    med_class = base_info.get("class", "—")

    prompt = f"""You are a clinical educator. Write exactly 5 short bullet points (no intro, no outro) for a patient about:
Medication: {mname}
Class: {med_class}
Typical uses: {uses}
Monitoring: {monitoring}

Each bullet should be brief and easy to read.
Cover: (1) what it does, (2) common side effects, (3) serious but rare risks, (4) practical adherence tips, (5) one safety note.
Avoid duplication and medical jargon. Do not mention that you are an AI."""
    # 1) Ollama (preferred)
    if ollama_available():
        try:
            text = ollama_generate(prompt)
            return text
        except Exception as e:
            st.warning(f"Ollama generation issue: {e}")

    # 2) transformers fallback (optional, no key)
    text2 = try_transformers_generate(prompt)
    if text2:
        return text2

    # 3) Template fallback so UI never breaks
    tips = [
        f"• {mname} helps with its intended effect (class: {med_class}).",
        "• Common side effects may include mild stomach upset or headache.",
        "• Rare but serious risks are possible; seek care for severe symptoms.",
        "• Take as directed, at the same time daily; don’t double dose if missed.",
        f"• Safety: follow your provider’s advice; monitoring: {monitoring if monitoring!='—' else 'as directed by your provider'}."
    ]
    return "\n".join(tips)

# -----------------------------------------------------
# Load Core Data
# -----------------------------------------------------
DATA_DIR = "SampleData"
def path(filename): return os.path.join(DATA_DIR, filename)

patients_data = load_json(path("patients.json"))
ranges = load_json(path("test_reference_ranges.json"))
body_map = load_json(path("body_system_mapping.json"))
med_db = load_json(path("medications_database.json"))
if med_db and "medications" in med_db:
    med_db = med_db["medications"]

if not patients_data or "patients" not in patients_data:
    st.error("❌ Missing or invalid patients.json"); st.stop()
if not ranges or not body_map or not med_db:
    st.error("❌ Missing one of: test_reference_ranges.json, body_system_mapping.json, or medications_database.json"); st.stop()

patients = patients_data["patients"]
labs = pd.read_csv(path("patient_labs.csv"))
meds = pd.read_csv(path("patient_medications.csv"))

labs.rename(columns={"test_date": "date", "test_value": "value"}, inplace=True)
labs["test_name"] = labs["test_name"].str.strip().str.lower()
labs["value"] = pd.to_numeric(labs["value"], errors="coerce")

male_svg = open(path("homo_sapiens_male.svg")).read() if file_exists(path("homo_sapiens_male.svg")) else ""
female_svg = open(path("homo_sapiens_female.svg")).read() if file_exists(path("homo_sapiens_female.svg")) else ""
if not male_svg and not female_svg:
    st.error("❌ Missing SVG files in SampleData."); st.stop()
# -----------------------------------------------------
# 🧭 Two-Tab Layout (Patient Selector inside each)
# -----------------------------------------------------
tabs = st.tabs([
    "🧍 Diagnostic Body Scan",
    "💊 Medication Risks & Suggestions",
    "📋 Health History & Insights",
    "🔮 Future Risk Assessment"
])

# -----------------------------------------------------
# 🩺 TAB 1 — Diagnostic Visualization
# -----------------------------------------------------
with tabs[0]:
    st.header("🧍 Diagnostic Visualization & Monitoring")

    # Patient selector
    patient_names = {f"{p['name']} ({pid})": pid for pid, p in patients.items()}
    selected = st.selectbox("Select a patient:", list(patient_names.keys()), key="diagnostic_select")
    pid = patient_names[selected]
    pinfo = patients[pid]
    gi = pinfo["general_info"]

    st.markdown(
        f"**Patient:** {pinfo['name']} | **Age:** {gi['age']} | **Gender:** {gi['gender']} | "
        f"**Height:** {gi['height_cm']} cm | **Weight:** {gi['weight_kg']} kg | **BMI:** {gi['bmi']}"
    )
    st.divider()

    # Patient-specific data
    labs_p = labs[labs["patient_id"] == pid].sort_values("date")
    meds_p = meds[meds["patient_id"] == pid]

    # Identify affected systems
    affected_systems = set()
    for sys_name, meta in body_map.items():
        for t in meta.get("tests", []):
            df = labs_p[labs_p["test_name"] == t.lower()]
            if df.empty:
                continue
            val = df["value"].iloc[-1]
            key_match = next((k for k in ranges if k.lower() == t.lower()), None)
            if not key_match:
                continue
            lo, hi = ranges[key_match]["low"], ranges[key_match]["high"]
            s = state(val, lo, hi)
            if s in ["high", "low"]:
                affected_systems.add(sys_name)

    # Identify medication-monitored systems
    med_systems = set()
    for _, mrow in meds_p.iterrows():
        mname = mrow["medication_name"]
        if mname not in med_db:
            continue
        m_info = med_db[mname]
        for monitored in m_info.get("monitoring_required", []):
            monitored_lower = monitored.lower()
            for sys_name, meta in body_map.items():
                for t in meta.get("tests", []):
                    if t.lower() in monitored_lower:
                        med_systems.add(sys_name)

    med_systems -= affected_systems

    # Summary section
    if affected_systems:
        st.write("⚠️ **Abnormal systems detected:**", ", ".join(sorted(affected_systems)))
    else:
        st.success("✅ No abnormal systems detected.")

    if med_systems:
        st.info("💊 **Systems under medication monitoring:** " + ", ".join(sorted(med_systems)))

    st.divider()

    # SVG visualization
    gender = gi["gender"].lower()
    svg = female_svg if gender == "female" else male_svg
    colored_svg = highlight_svg(svg, affected_systems, med_systems, body_map)
    render_svg_clickable(colored_svg, affected_systems, med_systems)





    st.caption("Solid = abnormal system; translucent = monitored by medication.")


# -----------------------------------------------------
# 💊 TAB 2 — Medication Insights (LLM Summaries)
# -----------------------------------------------------
with tabs[1]:
    st.header("💊 Medication Risks & AI Suggestions")

    if ollama_available():
        st.caption(f"Local LLM active: `{OLLAMA_MODEL}` (no API keys).")
    else:
        st.caption("Local LLM not found — using fallback summaries.")

    st.divider()

    # Patient selector (independent)
    selected_llm = st.selectbox("Select a patient:", list(patient_names.keys()), key="llm_select")
    pid = patient_names[selected_llm]
    pinfo = patients[pid]
    gi = pinfo["general_info"]

    st.markdown(
        f"**Patient:** {pinfo['name']} | **Age:** {gi['age']} | **Gender:** {gi['gender']}"
    )
    st.divider()

    meds_p = meds[meds["patient_id"] == pid]
    if meds_p.empty:
        st.info("No medications found for this patient.")
    else:
        for _, mrow in meds_p.iterrows():
            mname = mrow["medication_name"]
            base_info = med_db.get(mname, {})

            st.subheader(f"💊 {mname}")
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**Class:** {base_info.get('class', 'Unknown')}")
                st.markdown(f"**Uses:** {', '.join(base_info.get('uses', [])) or 'Unknown'}")
            with col2:
                st.markdown(f"**Monitoring:** {', '.join(base_info.get('monitoring_required', [])) or 'None specified'}")

            with st.spinner("Generating local summary..."):
                summary = summarize_medication_locally(mname, base_info)
                if summary and not summary.strip().startswith("•"):
                    summary = "\n".join("• " + line.strip(" -•") for line in summary.splitlines() if line.strip())
                st.markdown(summary)
            st.divider()
# -----------------------------------------------------
# 📋 TAB 3 — Health History & Insights
# -----------------------------------------------------
with tabs[2]:
    st.header("📋 Patient Health History & Insights")

    # Initialize database
    @st.cache_resource
    def init_db():
        from health_history_db import HealthHistoryDB
        return HealthHistoryDB()

    db = init_db()

    # Get list of patients
    patients = db.patients
    patient_options = {f"{p['name']} ({pid})": pid for pid, p in patients.items()}

    # Patient selector
    selected = st.selectbox("Select Patient", options=list(patient_options.keys()), key="history_select")
    patient_id = patient_options[selected]

    # Get patient data
    patient_info = db.get_patient_info(patient_id)
    summary = db.generate_health_summary(patient_id)

    st.divider()

    # ======================
    # SECTION 1: Patient Overview
    # ======================
    st.header(f"🧍 {summary['patient_name']}")

    col1, col2, col3, col4 = st.columns(4)
    with col1: st.metric("Age", summary['age'])
    with col2: st.metric("Gender", summary['gender'])
    with col3: st.metric("Active Medications", summary['total_medications'])
    with col4: st.metric("Abnormal Tests", summary['abnormal_lab_count'])

    st.divider()

    # ======================
    # SECTION 2: Health Summary & Risk Factors
    # ======================
    st.header("⚠️ Health Summary & Risk Factors")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Risk Factors")
        for risk in summary['risk_factors']:
            if "No significant" in risk:
                st.success(f"✅ {risk}")
            else:
                st.warning(f"⚠️ {risk}")
    with col2:
        st.subheader("Abnormal Tests Detected")
        if summary['abnormal_tests']:
            for test in summary['abnormal_tests']:
                st.error(f"🔴 {test.upper()}")
        else:
            st.success("✅ All tests within normal range")

    st.divider()

    # ======================
    # SECTION 3: Medications
    # ======================
    st.header("💊 Current Medications")
    meds_df = db.get_patient_medications(patient_id)
    if not meds_df.empty:
        for _, row in meds_df.iterrows():
            with st.expander(f"**{row['medication_name']}** - {row['dosage']}"):
                st.write(f"**Purpose:** {row['purpose']}")
                st.write(f"**Frequency:** {row['frequency']}")
                st.write(f"**Started:** {row['start_date'].strftime('%Y-%m-%d')}")
                st.write(f"**Common Side Effects:** {row['side_effects']}")
                st.write(f"**Monitoring Required:** {row['monitoring']}")
        st.info("💡 **Medication Adherence Tips:** Take meds consistently, use reminders, and consult your provider before changes.")
    else:
        st.info("No current medications on record.")

    st.divider()

    # ======================
    # SECTION 4: Lab Results
    # ======================
    st.header("🧪 Lab Results History")
    labs_df = db.get_patient_labs(patient_id)
    if not labs_df.empty:
        col1, col2 = st.columns([3, 1])
        with col1:
            show_all = st.checkbox("Show all results", value=True, key="show_all_labs")
        with col2:
            if not show_all:
                st.write("Showing abnormal only")
        display_df = labs_df if show_all else db.get_abnormal_labs(patient_id)

        display_cols = ["date", "test_name", "value", "unit", "status"]
        display_table = display_df[display_cols].copy()
        display_table["date"] = display_table["date"].dt.strftime("%Y-%m-%d")
        display_table.columns = ["Date", "Test Name", "Value", "Unit", "Status"]
        st.dataframe(display_table, use_container_width=True, height=400)

        st.subheader("📊 Lab Trends Over Time")
        available_tests = sorted(labs_df["test_name"].unique())
        selected_test = st.selectbox("Select test to visualize", available_tests, key="trend_test_select")
        if selected_test:
            trend_data = db.get_lab_trends(patient_id, selected_test)
            if not trend_data.empty:
                import plotly.graph_objects as go
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=trend_data["date"], y=trend_data["value"],
                    mode='lines+markers', name='Actual Value',
                    line=dict(color='blue', width=2),
                    marker=dict(size=8)
                ))
                range_key = next((k for k in db.ranges if k.lower() == selected_test), None)
                if range_key:
                    ref_range = db.ranges[range_key]
                    fig.add_hrect(y0=ref_range["low"], y1=ref_range["high"],
                                  fillcolor="green", opacity=0.1, line_width=0)
                fig.update_layout(
                    title=f"{selected_test.upper()} Trend",
                    xaxis_title="Date", yaxis_title=f"Value ({trend_data['unit'].iloc[0]})",
                    hovermode='x unified', height=400
                )
                st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No lab results on record.")

    st.divider()

    # ======================
    # SECTION 5: Health Timeline
    # ======================
    st.header("📅 Health Timeline")
    timeline = db.get_health_timeline(patient_id)
    if timeline:
        for event in timeline[:20]:
            date_str = event["date"].strftime("%Y-%m-%d")
            if event["type"] == "Lab Test":
                if "HIGH" in event["status"] or "LOW" in event["status"]:
                    st.error(f"**{date_str}** - {event['type']}: {event['description']} - {event['status']}")
                else:
                    st.success(f"**{date_str}** - {event['type']}: {event['description']} - {event['status']}")
            else:
                st.info(f"**{date_str}** - {event['type']}: {event['description']}")
        if len(timeline) > 20:
            st.caption(f"Showing 20 of {len(timeline)} total events")
    else:
        st.info("No health events recorded.")

    st.divider()

    # ======================
    # SECTION 6: Comprehensive Report
    # ======================
    st.header("📄 Comprehensive Health Report")
    with st.expander("📥 View/Download Comprehensive Report"):
         st.markdown("""
    ---
    
    ## Recommendations
    1. Continue taking all prescribed medications as directed
    2. Follow up with healthcare provider for abnormal results
    3. Maintain regular monitoring schedule
    4. Report any new symptoms immediately
    5. Keep all follow-up appointments
    
    **Note:** This report is for informational purposes only. Always consult with your healthcare provider for medical advice.
    """)

st.divider()
st.caption("Visual Health Insight App - Health History Module | Data is for demonstration purposes only")
# -----------------------------------------------------
# 🔮 TAB 4 — Future Health Risk Assessment
# -----------------------------------------------------
with tabs[3]:
    st.header("🔮 Future Health Risk Assessment")

    # Initialize systems
    @st.cache_resource
    def init_systems():
        from health_history_db import HealthHistoryDB
        from future_risk_predictor import FutureRiskPredictor
        from ai_risk_summarizer import AIRiskSummarizer
        db = HealthHistoryDB()
        predictor = FutureRiskPredictor(db)
        ai_summarizer = AIRiskSummarizer()
        return db, predictor, ai_summarizer

    db, predictor, ai_summarizer = init_systems()

    # Patient selector
    patients = db.patients
    patient_options = {f"{p['name']} ({pid})": pid for pid, p in patients.items()}
    selected = st.selectbox("Select Patient", options=list(patient_options.keys()), key="future_risk_select")
    patient_id = patient_options[selected]

    # Get patient info and risks
    patient_info = db.get_patient_info(patient_id)
    risks = predictor.predict_all_risks(patient_id)

    st.divider()

    # ======================
    # SECTION 1: Overall Risk Score
    # ======================
    st.header("📊 Overall Health Risk Assessment")

    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        import plotly.graph_objects as go
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=risks["overall_score"],
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': "Overall Risk Score"},
            gauge={
                'axis': {'range': [None, 100]},
                'bar': {'color': "darkblue"},
                'steps': [
                    {'range': [0, 30], 'color': "lightgreen"},
                    {'range': [30, 60], 'color': "yellow"},
                    {'range': [60, 100], 'color': "red"}
                ],
                'threshold': {
                    'line': {'color': "black", 'width': 4},
                    'thickness': 0.75,
                    'value': risks["overall_score"]
                }
            }
        ))
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.metric("Risk Level", risks["risk_level"])
    with col3:
        st.metric("Patient Age", patient_info.get("general_info", {}).get("age", "N/A"))

    # Interpretation
    score = risks["overall_score"]
    if score > 60:
        st.error("⚠️ **High Risk**: Immediate medical attention recommended.")
    elif score > 30:
        st.warning("⚠️ **Moderate Risk**: Some concerns detected. Monitor closely.")
    elif score > 10:
        st.info("ℹ️ **Low Risk**: Minor concerns. Maintain healthy habits.")
    else:
        st.success("✅ **Minimal Risk**: Great! Maintain current health practices.")

    st.divider()

    # ======================
    # SECTION 1.5: AI-Generated Summary
    # ======================
    st.header("🤖 AI Health Summary")
    with st.spinner("Generating personalized AI summary..."):
        ai_summary = ai_summarizer.generate_patient_summary(
            patient_info.get("name", "Patient"),
            patient_info.get("general_info", {}).get("age", 0),
            patient_info.get("general_info", {}).get("gender", ""),
            risks
        )
    st.markdown(ai_summary)

    st.divider()

    # ======================
    # SECTION 2: Individual Risk Categories
    # ======================
    st.header("🎯 Specific Risk Categories")

    risk_tabs = st.tabs([
        "💓 Cardiovascular", "🩸 Diabetes", "🫘 Kidney",
        "🫀 Liver", "🦋 Thyroid", "💊 Medication", "📈 Trends"
    ])

    def display_risk(risk, name, color_map=None):
        color_map = color_map or {"High": "🔴", "Moderate": "🟡", "Low": "🟢"}
        col1, col2 = st.columns([1, 2])
        with col1:
            icon = color_map.get(risk["risk_level"], "🟢")
            st.metric("Risk Level", f"{icon} {risk['risk_level']}")
            st.metric("Risk Score", f"{risk['risk_score']}/100")
            st.metric("Timeframe", risk["timeframe"])
        with col2:
            st.subheader("Risk Factors")
            for f in risk["risk_factors"]:
                if "no significant" in f.lower() or "optimal" in f.lower():
                    st.success(f"✅ {f}")
                else:
                    st.warning(f"⚠️ {f}")
        st.subheader("📋 Recommendations")
        for rec in risk["recommendations"]:
            st.info(f"• {rec}")

    # Assign each risk tab
    with risk_tabs[0]: display_risk(risks["cardiovascular"], "Cardiovascular")
    with risk_tabs[1]: display_risk(risks["diabetes"], "Diabetes")
    with risk_tabs[2]: display_risk(risks["kidney"], "Kidney")
    with risk_tabs[3]: display_risk(risks["liver"], "Liver")
    with risk_tabs[4]: display_risk(risks["thyroid"], "Thyroid")
    with risk_tabs[5]: display_risk(risks["medication_related"], "Medication")
    with risk_tabs[6]: display_risk(risks["trend_based"], "Trends")

    st.divider()

    # ======================
    # SECTION 3: Risk Summary & Action Plan
    # ======================
    st.header("📝 Personalized Action Plan")

    priority_actions = []
    for cat, r in risks.items():
        if isinstance(r, dict) and "risk_level" in r:
            if r["risk_level"] in ["High", "Moderate"]:
                priority_actions.append({
                    "category": cat.replace("_", " ").title(),
                    "level": r["risk_level"],
                    "score": r["risk_score"],
                    "recommendations": r["recommendations"]
                })
    priority_actions.sort(key=lambda x: x["score"], reverse=True)

    if priority_actions:
        st.subheader("🎯 Priority Actions (Highest Risk First)")
        for i, act in enumerate(priority_actions, 1):
            with st.expander(f"**{i}. {act['category']}** - {act['level']} ({act['score']}/100)"):
                for rec in act['recommendations']:
                    st.markdown(f"- {rec}")
    else:
        st.success("✅ No high or moderate risks detected. Excellent work!")

    st.divider()

    # ======================
    # SECTION 4: Prevention Tips
    # ======================
    st.header("💡 General Prevention Tips")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("🥗 Lifestyle Modifications")
        st.markdown("""
        - **Diet:** Follow a Mediterranean-style plan, limit processed foods  
        - **Exercise:** 150 min moderate activity weekly  
        - **Sleep:** 7–9 hours nightly  
        - **Stress:** Use mindfulness, deep breathing  
        - **Hydration:** ~8 cups of water daily
        """)
    with col2:
        st.subheader("🏥 Regular Monitoring")
        st.markdown("""
        - **Annual Checkup:** Physical + lab review  
        - **Blood Work:** Every 6–12 months  
        - **BP Checks:** Monthly if at risk  
        - **Weight Tracking:** Weekly  
        - **Report:** Any new symptoms immediately
        """)
    st.caption("⚠️ *Disclaimer: Informational use only. Always consult your healthcare provider.*")

