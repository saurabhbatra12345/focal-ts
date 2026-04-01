import json
from io import BytesIO
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pandas as pd
import requests
import streamlit as st


# ─────────────────────────────────────────────────────────────────────────────
# Page config & MOZN-themed CSS
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(page_title="FOCAL · Payment Screening", layout="wide", page_icon="🛡️")

st.markdown("""
<style>
/* ── Google Font ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ── Root palette (mirrors FOCAL/MOZN teal branding) ── */
:root {
    --mozn-teal:        #0ABFAE;
    --mozn-teal-dark:   #089e90;
    --mozn-bg:          #f5f7fa;
    --mozn-sidebar-bg:  #1a2332;
    --mozn-sidebar-txt: #cbd5e1;
    --mozn-card:        #ffffff;
    --mozn-border:      #e2e8f0;
    --mozn-text:        #1e293b;
    --mozn-muted:       #64748b;
    --mozn-hit-red:     #ef4444;
    --mozn-hit-green:   #22c55e;
    --mozn-hit-amber:   #f59e0b;
}

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif !important;
    color: var(--mozn-text);
}

/* ── App background ── */
.stApp { background: var(--mozn-bg); }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--mozn-sidebar-bg) !important;
    border-right: 1px solid #2d3748;
}
[data-testid="stSidebar"] * { color: var(--mozn-sidebar-txt) !important; }
[data-testid="stSidebar"] input {
    background: #243044 !important;
    border: 1px solid #3d5068 !important;
    color: #e2e8f0 !important;
    border-radius: 6px !important;
}
[data-testid="stSidebar"] .stNumberInput input {
    background: #243044 !important;
    color: #e2e8f0 !important;
}
[data-testid="stSidebar"] label { color: #94a3b8 !important; font-size: 0.78rem !important; }
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: var(--mozn-teal) !important;
    font-size: 0.85rem !important;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 0.5rem;
}

/* ── FOCAL logo-style header ── */
.focal-header {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 24px 0 8px 0;
    border-bottom: 2px solid var(--mozn-border);
    margin-bottom: 24px;
}
.focal-logo-box {
    background: var(--mozn-teal);
    color: white;
    font-weight: 700;
    font-size: 1rem;
    padding: 6px 12px;
    border-radius: 6px;
    letter-spacing: 0.04em;
}
.focal-logo-sub {
    font-size: 0.65rem;
    color: var(--mozn-muted);
    margin-top: 2px;
    letter-spacing: 0.12em;
    text-transform: uppercase;
}
.focal-title {
    font-size: 1.5rem;
    font-weight: 700;
    color: var(--mozn-text);
    margin: 0;
}
.focal-subtitle {
    font-size: 0.82rem;
    color: var(--mozn-muted);
    margin: 0;
}

/* ── Metric cards ── */
.metric-row { display: flex; gap: 16px; margin: 20px 0; flex-wrap: wrap; }
.metric-card {
    background: var(--mozn-card);
    border: 1px solid var(--mozn-border);
    border-radius: 10px;
    padding: 16px 22px;
    flex: 1;
    min-width: 140px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
}
.metric-card .label { font-size: 0.72rem; color: var(--mozn-muted); text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 4px; }
.metric-card .value { font-size: 1.6rem; font-weight: 700; color: var(--mozn-text); }
.metric-card .value.teal  { color: var(--mozn-teal); }
.metric-card .value.red   { color: var(--mozn-hit-red); }
.metric-card .value.green { color: var(--mozn-hit-green); }

/* ── Section headings ── */
.section-heading {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 0.9rem;
    font-weight: 600;
    color: var(--mozn-text);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin: 28px 0 12px 0;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--mozn-border);
}
.section-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--mozn-teal); display: inline-block; }

/* ── Info box ── */
.info-box {
    background: #e6faf8;
    border-left: 4px solid var(--mozn-teal);
    border-radius: 0 8px 8px 0;
    padding: 12px 16px;
    font-size: 0.82rem;
    color: #0f5c55;
    margin-bottom: 20px;
    line-height: 1.6;
}
.info-box code {
    background: #c7f0ec;
    border-radius: 3px;
    padding: 1px 5px;
    font-size: 0.78rem;
}

/* ── Primary button ── */
.stButton > button[kind="primary"] {
    background: var(--mozn-teal) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    letter-spacing: 0.02em !important;
    padding: 0.5rem 1.5rem !important;
    transition: background 0.2s;
}
.stButton > button[kind="primary"]:hover {
    background: var(--mozn-teal-dark) !important;
}

/* ── Download buttons ── */
.stDownloadButton > button {
    border: 1.5px solid var(--mozn-teal) !important;
    color: var(--mozn-teal) !important;
    background: transparent !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}
.stDownloadButton > button:hover {
    background: var(--mozn-teal) !important;
    color: white !important;
}

/* ── Progress bar teal ── */
.stProgress > div > div { background: var(--mozn-teal) !important; }

/* ── Dataframe header ── */
[data-testid="stDataFrame"] th { background: #f1faf9 !important; color: var(--mozn-teal-dark) !important; }

/* ── File uploader ── */
[data-testid="stFileUploader"] {
    border: 2px dashed var(--mozn-teal) !important;
    border-radius: 10px !important;
    background: #f0fdfb !important;
}

/* ── Alerts ── */
.stSuccess { border-left: 4px solid var(--mozn-teal) !important; }
.stWarning { border-left: 4px solid var(--mozn-hit-amber) !important; }
.stError   { border-left: 4px solid var(--mozn-hit-red) !important; }

/* ── Expander ── */
[data-testid="stExpander"] summary {
    font-weight: 600;
    color: var(--mozn-text);
    font-size: 0.85rem;
}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# FOCAL header (mirrors screenshot branding)
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="focal-header">
    <div>
        <div class="focal-logo-box">FOCAL</div>
        <div class="focal-logo-sub">by MOZN&lt;AI&gt;</div>
    </div>
    <div>
        <p class="focal-title">Payment Screening — Batch</p>
        <p class="focal-subtitle">Upload a CSV, map each row to the screening API, run all rows, download consolidated output.</p>
    </div>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Defaults
# ─────────────────────────────────────────────────────────────────────────────
DEFAULT_API_URL       = "https://txs.focal.mozn.sa/api/v1/transactions/screening"
DEFAULT_TEMPLATE_ID   = "af97203a-2fe7-49dd-9388-dd1757996fb8"
TRANSACTION_TYPE      = "LULU Finance"


# ─────────────────────────────────────────────────────────────────────────────
# Utility helpers
# ─────────────────────────────────────────────────────────────────────────────
def clean_text(value: Any) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    text = text.replace("\u00a0", " ")
    text = text.replace("|", "/")
    text = text.replace("\r", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", text).strip()


def load_bearer_token(token_path: str) -> str:
    path = Path(token_path)
    if not path.exists():
        raise FileNotFoundError(f"Bearer token file not found: {token_path}")
    token = path.read_text(encoding="utf-8").strip()
    if not token:
        raise ValueError(f"Bearer token file is empty: {token_path}")
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    return token


def map_row_to_raw_transaction(row: pd.Series) -> str:
    """
    Build the rawTransaction string.

    Format (always first two fields, then conditional fields):
        TransactionType=LULU Finance|TransactionRef=<ID Number>|ReceiverInfo=...|...
    """
    pairs: List[Tuple[str, str]] = []

    def add(key: str, value: Any):
        text = clean_text(value)
        if text:
            pairs.append((key, text))

    # ── Fixed / reference fields ─────────────────────────────────────────────
    pairs.append(("TransactionType", TRANSACTION_TYPE))          # always present
    add("TransactionRef", row.get("ID Number"))                  # from ID Number column

    # ── Payload fields ────────────────────────────────────────────────────────
    add("ReceiverInfo",              row.get("Full Name (Manipulated)"))
    add("ReceiverNationality",       row.get("Nationality"))
    add("ReceiverDOB",               row.get("DOB"))
    add("BeneficiaryInstitution",    row.get("Beni Inst"))
    add("BeneficiaryInstitutionBIC", row.get("BIC"))
    add("HSCodes",                   row.get("HS CODES"))
    add("ReceiverAddress",           row.get("Address"))
    add("Purpose",                   row.get("Free Text"))

    return "|".join(f"{k}={v}" for k, v in pairs)


# ─────────────────────────────────────────────────────────────────────────────
# Response parsers
# ─────────────────────────────────────────────────────────────────────────────
def parse_screening_details(screenings: List[Dict]) -> Dict[str, Any]:
    field_results      = {}
    name_hit_found     = False
    name_hit_caption   = ""
    name_hit_score     = ""
    name_hit_watchlists= ""
    all_hit_fields:    List[str] = []
    all_hit_captions:  List[str] = []
    all_hit_watchlists:List[str] = []

    for screening in screenings:
        field_label = screening.get("screenedFieldLabel", "")
        hits_found  = screening.get("hitsFound", False)
        hits        = screening.get("hits", [])

        if hits_found and hits:
            captions   = [h.get("caption", "") for h in hits]
            scores     = [str(round(h.get("matchScore", 0), 4)) for h in hits]
            watchlists: List[str] = []
            for h in hits:
                watchlists.extend(h.get("matchedWatchListNames", []))

            all_hit_fields.append(field_label)
            all_hit_captions.extend(captions)
            all_hit_watchlists.extend(watchlists)

            field_results[f"{field_label}_hitsFound"]   = "YES"
            field_results[f"{field_label}_hitCount"]    = len(hits)
            field_results[f"{field_label}_topCaption"]  = captions[0] if captions else ""
            field_results[f"{field_label}_topScore"]    = scores[0] if scores else ""
            field_results[f"{field_label}_allCaptions"] = " | ".join(captions)

            if field_label in ("ReceiverInfo", "SenderInfo", "WatchlistName", "OrderingCustomer"):
                name_hit_found      = True
                name_hit_caption    = captions[0] if captions else ""
                name_hit_score      = scores[0] if scores else ""
                name_hit_watchlists = " | ".join(list(dict.fromkeys(watchlists)))
        else:
            field_results[f"{field_label}_hitsFound"]   = "NO"
            field_results[f"{field_label}_hitCount"]    = 0
            field_results[f"{field_label}_topCaption"]  = ""
            field_results[f"{field_label}_topScore"]    = ""
            field_results[f"{field_label}_allCaptions"] = ""

    field_results["NAME_HIT_FOUND"]      = "YES" if name_hit_found else "NO"
    field_results["NAME_HIT_CAPTION"]    = name_hit_caption
    field_results["NAME_HIT_SCORE"]      = name_hit_score
    field_results["NAME_HIT_WATCHLISTS"] = name_hit_watchlists
    field_results["ALL_HIT_FIELDS"]      = " | ".join(dict.fromkeys(x for x in all_hit_fields if x))
    field_results["ALL_HIT_CAPTIONS"]    = " | ".join(dict.fromkeys(all_hit_captions))
    field_results["ALL_HIT_WATCHLISTS"]  = " | ".join(dict.fromkeys(all_hit_watchlists))

    return field_results


def summarize_response(
    input_row: pd.Series,
    payload: Dict[str, Any],
    response_json: Dict[str, Any],
    http_status: int,
) -> Dict[str, Any]:

    row_out = {
        "Input_IDNumber":    clean_text(input_row.get("ID Number", "")),
        "Input_Name":        clean_text(input_row.get("Full Name (Manipulated)", "")),
        "Input_Nationality": clean_text(input_row.get("Nationality", "")),
        "Input_DOB":         clean_text(input_row.get("DOB", "")),
        "Input_BeniInst":    clean_text(input_row.get("Beni Inst", "")),
        "Input_BIC":         clean_text(input_row.get("BIC", "")),
        "Input_HSCodes":     clean_text(input_row.get("HS CODES", "")),
        "Input_Address":     clean_text(input_row.get("Address", "")),
        "Input_FreeText":    clean_text(input_row.get("Free Text", "")),
    }

    data       = response_json.get("data", {}) if isinstance(response_json, dict) else {}
    txh        = data.get("transactionHeader", {}) if isinstance(data, dict) else {}
    screenings = data.get("screenings", []) if isinstance(data, dict) else []

    row_out["http_status"]         = http_status
    row_out["api_success"]         = response_json.get("success") if isinstance(response_json, dict) else None
    row_out["api_message"]         = response_json.get("message") if isinstance(response_json, dict) else None
    row_out["alertId"]             = data.get("alertId")
    row_out["alertUrl"]            = data.get("alertUrl")
    row_out["screeningEngine"]     = data.get("screeningEngine")
    row_out["TOTAL_HITS"]          = data.get("totalHits", 0)
    row_out["ANY_HIT_FOUND"]       = "YES" if data.get("hitsFound") else "NO"
    row_out["standard"]            = txh.get("standard")
    row_out["rawTransaction_sent"] = payload.get("rawTransaction", "")
    row_out["screeningTemplateId"] = payload.get("screeningTemplateId", "")

    field_details = parse_screening_details(screenings)
    row_out.update(field_details)
    row_out["raw_response_json"] = json.dumps(response_json, ensure_ascii=False)

    return row_out


def error_response_row(
    input_row: pd.Series,
    payload: Dict[str, Any],
    http_status: Any,
    error_text: str,
) -> Dict[str, Any]:
    return {
        "Input_IDNumber":      clean_text(input_row.get("ID Number", "")),
        "Input_Name":          clean_text(input_row.get("Full Name (Manipulated)", "")),
        "Input_Nationality":   clean_text(input_row.get("Nationality", "")),
        "Input_DOB":           clean_text(input_row.get("DOB", "")),
        "Input_BeniInst":      clean_text(input_row.get("Beni Inst", "")),
        "Input_BIC":           clean_text(input_row.get("BIC", "")),
        "Input_HSCodes":       clean_text(input_row.get("HS CODES", "")),
        "Input_Address":       clean_text(input_row.get("Address", "")),
        "Input_FreeText":      clean_text(input_row.get("Free Text", "")),
        "http_status":         http_status,
        "api_success":         False,
        "api_message":         error_text,
        "alertId":             None,
        "alertUrl":            None,
        "screeningEngine":     None,
        "TOTAL_HITS":          None,
        "ANY_HIT_FOUND":       "ERROR",
        "standard":            None,
        "NAME_HIT_FOUND":      "ERROR",
        "NAME_HIT_CAPTION":    None,
        "NAME_HIT_SCORE":      None,
        "NAME_HIT_WATCHLISTS": None,
        "ALL_HIT_FIELDS":      None,
        "ALL_HIT_CAPTIONS":    None,
        "ALL_HIT_WATCHLISTS":  None,
        "rawTransaction_sent": payload.get("rawTransaction", ""),
        "screeningTemplateId": payload.get("screeningTemplateId", ""),
        "raw_response_json":   error_text,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar — Connection settings
# ─────────────────────────────────────────────────────────────────────────────
st.sidebar.markdown("### 🔗 Connection")
api_url               = st.sidebar.text_input("API URL", value=DEFAULT_API_URL)
screening_template_id = st.sidebar.text_input("screeningTemplateId", value=DEFAULT_TEMPLATE_ID)
timeout_sec           = st.sidebar.number_input("Timeout (seconds)", min_value=5, max_value=180, value=45)

st.sidebar.markdown("---")
st.sidebar.markdown("### 🏷️ Transaction")
st.sidebar.markdown(
    f"**TransactionType** is fixed to  \n`{TRANSACTION_TYPE}`  \n\n"
    "**TransactionRef** is read from the  \n`ID Number` column of your CSV."
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "<small style='color:#64748b'>WatchlistName, WatchlistId, and PartyType are excluded from "
    "rawTransaction to avoid false positives.</small>",
    unsafe_allow_html=True,
)


# ─────────────────────────────────────────────────────────────────────────────
# Main area
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="info-box">
    <strong>Expected CSV columns:</strong><br>
    <code>Party&nbsp;</code> · <code>List name</code> · <code>ID Number</code> · <code>Full Name (Manipulated)</code> ·
    <code>Nationality</code> · <code>DOB</code> · <code>Beni Inst</code> · <code>BIC</code> ·
    <code>HS CODES</code> · <code>Address</code> · <code>Free Text</code><br><br>
    Each row is submitted as: <code>TransactionType=LULU Finance|TransactionRef=&lt;ID Number&gt;|ReceiverInfo=…|…</code><br>
    Nationality should be ISO 2-letter codes (e.g. <code>ML</code> not <code>Mali</code>) for best matching.
</div>
""", unsafe_allow_html=True)

uploaded_file = st.file_uploader("Upload payment screening CSV", type=["csv"])

if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)

    st.markdown('<div class="section-heading"><span class="section-dot"></span>Input Preview</div>', unsafe_allow_html=True)
    st.dataframe(df, use_container_width=True)
    st.caption(f"{len(df):,} rows loaded")

    # rawTransaction preview
    preview_df = df.copy()
    preview_df["rawTransaction_preview"] = [
        map_row_to_raw_transaction(row) for _, row in preview_df.iterrows()
    ]
    st.markdown('<div class="section-heading"><span class="section-dot"></span>rawTransaction Preview (first 10 rows)</div>', unsafe_allow_html=True)
    st.dataframe(preview_df[["rawTransaction_preview"]].head(10), use_container_width=True)

    col_btn, _ = st.columns([1, 3])
    with col_btn:
        run = st.button("▶  Run Screening", type="primary", use_container_width=True)

    if run:
        required_cols = [
            "Party ", "List name", "ID Number", "Full Name (Manipulated)",
            "Nationality", "DOB", "Beni Inst", "BIC", "HS CODES", "Address", "Free Text",
        ]
        missing_cols = [c for c in required_cols if c not in df.columns]
        if missing_cols:
            st.error(f"Missing required columns: {', '.join(missing_cols)}")
            st.stop()

        try:
            bearer_token = st.sidebar.text_input("Paste Bearer Token here", value="", type="password")
            if not bearer_token:
            	st.warning("Please paste your Bearer token in the sidebar to continue.")
            	st.stop()
        except Exception as e:
            st.error(str(e))
            st.stop()

        headers = {
            "Authorization": f"Bearer {bearer_token}",
            "Content-Type":  "application/json",
            "Accept":        "application/json",
        }

        session    = requests.Session()
        progress   = st.progress(0)
        status_box = st.empty()
        consolidated_rows: List[Dict[str, Any]] = []

        for idx, row in df.iterrows():
            raw_transaction = map_row_to_raw_transaction(row)
            payload = {
                "rawTransaction":      raw_transaction,
                "screeningTemplateId": screening_template_id,
            }
            try:
                response = session.post(api_url, headers=headers, json=payload, timeout=int(timeout_sec))
                try:
                    response_json = response.json()
                except Exception:
                    response_json = None

                if response.ok and isinstance(response_json, dict):
                    consolidated_rows.append(summarize_response(row, payload, response_json, response.status_code))
                else:
                    consolidated_rows.append(
                        error_response_row(row, payload, response.status_code, response.text[:20000])
                    )
            except Exception as e:
                consolidated_rows.append(error_response_row(row, payload, None, str(e)))

            frac = (idx + 1) / len(df)
            progress.progress(frac)
            status_box.info(f"Screened {idx + 1:,} / {len(df):,} rows…")

        status_box.success("✅ Screening complete!")
        result_df = pd.DataFrame(consolidated_rows)

        # ── Metric cards ────────────────────────────────────────────────────
        total     = len(result_df)
        any_hits  = (result_df["ANY_HIT_FOUND"] == "YES").sum() if "ANY_HIT_FOUND" in result_df.columns else 0
        name_hits = (result_df["NAME_HIT_FOUND"] == "YES").sum() if "NAME_HIT_FOUND" in result_df.columns else 0
        errors    = (result_df["ANY_HIT_FOUND"] == "ERROR").sum() if "ANY_HIT_FOUND" in result_df.columns else 0
        clean     = total - any_hits - errors

        st.markdown(f"""
        <div class="metric-row">
            <div class="metric-card">
                <div class="label">Total Screened</div>
                <div class="value teal">{total:,}</div>
            </div>
            <div class="metric-card">
                <div class="label">Any Hit</div>
                <div class="value red">{any_hits:,}</div>
            </div>
            <div class="metric-card">
                <div class="label">Name Hits</div>
                <div class="value red">{name_hits:,}</div>
            </div>
            <div class="metric-card">
                <div class="label">Clean</div>
                <div class="value green">{clean:,}</div>
            </div>
            <div class="metric-card">
                <div class="label">Errors</div>
                <div class="value">{errors:,}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # ── Summary table ────────────────────────────────────────────────────
        summary_cols = [
            "Input_IDNumber",
            "Input_Name",
            "Input_BeniInst",
            "ANY_HIT_FOUND",
            "TOTAL_HITS",
            "NAME_HIT_FOUND",
            "NAME_HIT_CAPTION",
            "NAME_HIT_SCORE",
            "ALL_HIT_FIELDS",
            "ALL_HIT_CAPTIONS",
            "alertId",
            "alertUrl",
        ]
        summary_cols_present = [c for c in summary_cols if c in result_df.columns]

        st.markdown('<div class="section-heading"><span class="section-dot"></span>Results Summary</div>', unsafe_allow_html=True)
        st.dataframe(result_df[summary_cols_present], use_container_width=True)

        # ── Name hits only ───────────────────────────────────────────────────
        name_hits_df = (
            result_df[result_df["NAME_HIT_FOUND"] == "YES"]
            if "NAME_HIT_FOUND" in result_df.columns
            else pd.DataFrame()
        )
        st.markdown(
            f'<div class="section-heading"><span class="section-dot"></span>'
            f'Name Hits — {len(name_hits_df):,} of {total:,} rows</div>',
            unsafe_allow_html=True,
        )
        if not name_hits_df.empty:
            st.dataframe(name_hits_df[summary_cols_present], use_container_width=True)
        else:
            st.info("No name-field hits found across all rows.")

        # ── Full output ──────────────────────────────────────────────────────
        with st.expander("Full consolidated output (all columns)"):
            st.dataframe(result_df, use_container_width=True)

        # ── Downloads ────────────────────────────────────────────────────────
        st.markdown('<div class="section-heading"><span class="section-dot"></span>Downloads</div>', unsafe_allow_html=True)
        dl_col1, dl_col2, _ = st.columns([1, 1, 2])

        csv_bytes = result_df.to_csv(index=False).encode("utf-8")
        with dl_col1:
            st.download_button(
                label="⬇️ Download CSV",
                data=csv_bytes,
                file_name="mozn_payment_screening_output.csv",
                mime="text/csv",
                use_container_width=True,
            )

        excel_buffer = BytesIO()
        with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
            result_df[summary_cols_present].to_excel(writer, index=False, sheet_name="Summary")
            if not name_hits_df.empty:
                name_hits_df[summary_cols_present].to_excel(writer, index=False, sheet_name="Name Hits Only")
            result_df.to_excel(writer, index=False, sheet_name="Full Output")
        excel_buffer.seek(0)

        with dl_col2:
            st.download_button(
                label="⬇️ Download XLSX (3 sheets)",
                data=excel_buffer.getvalue(),
                file_name="mozn_payment_screening_output.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
