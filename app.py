import html
import streamlit as st
from main import ask, MODELS, PRICES

st.set_page_config(
    page_title="Multi-Model Comparison Tool",
    page_icon="🤖",
    layout="wide",
)

CARD_COLORS = [
    "#1B3A4B",
    "#1B4332",
    "#4A4519",
    "#6B1A1A",
]

CSS = """
<style>

/* ---------- Main Page ---------- */


.block-container {
    max-width: 1600px;
    margin: 0 auto;
    padding: 1rem 2rem;
}

/* ---------- Header ---------- */

.title{
    text-align:center;
    font-size:42px;
    font-weight:800;
    margin-bottom:6px;
}

.subtitle{
    text-align:center;
    color:#bfbfbf;
    margin-bottom:28px;
}

/* ---------- Input Panel ---------- */

.input-panel{
    background:rgba(255,255,255,.04);
    border:1px solid rgba(255,255,255,.08);
    border-radius:20px;
    padding:28px;
    margin-bottom:35px;
    box-shadow:0 12px 30px rgba(0,0,0,.20);
}

/* ---------- Cards ---------- */

.card{
    border-radius:18px;
    overflow:hidden;
    box-shadow:0 8px 24px rgba(0,0,0,.15);
    display:flex;
    flex-direction:column;
    transition:0.25s;
    height:100%;
}

.card:hover{
    transform:translateY(-6px);
    box-shadow:0 18px 36px rgba(0,0,0,.25);
}

.card-header{
    padding:16px;
    color:white;
    font-size:15px;
    font-weight:700;
}

.card-body{
    background:white;
    color:#222;
    padding:18px;
    font-size:14px;
    line-height:1.7;
    min-height:280px;
}

.card-error{
    background:#fff5f5;
    color:#c0392b;
    text-align:center;
    padding:40px 20px;
    min-height:280px;
}

.card-error .icon{
    font-size:34px;
    margin-bottom:12px;
}

.card-metrics{
    background:#f5f7f8;
    padding:12px 18px;
}

.metric-row{
    display:flex;
    justify-content:space-between;
    padding:8px 0;
    border-bottom:1px solid #e5e5e5;
}

.metric-row:last-child{
    border-bottom:none;
}

.metric-label{
    color:#666;
}

.metric-value{
    font-weight:bold;
    color:#111;
}

/* ---------- Button ---------- */

.stButton>button{
    width:100%;
    height:48px;
    font-size:17px;
    font-weight:bold;
    border-radius:12px;
}
header {
    visibility: hidden;
}

[data-testid="stHeader"] {
    display: none;
}

[data-testid="stToolbar"] {
    display: none;
}

/* ---------- Footer ---------- */

.footer{
    text-align:center;
    color:#aaa;
    margin-top:20px;
}

</style>
"""

st.markdown(CSS, unsafe_allow_html=True)

container = st.container(border=True)

with container:

    st.markdown(
        '<div class="title">🤖 Multi-Model Comparison Tool</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="subtitle">Compare responses from multiple AI models side by side.</div>',
        unsafe_allow_html=True,
    )

    question = st.text_area(
        "Your Question",
        placeholder="e.g. Explain the difference between supervised and unsupervised learning...",
        height=140,
    )

    selected_models = st.multiselect(
        "Models to Compare",
        options=MODELS,
        default=MODELS,
    )

    running = st.session_state.get("running", False)

    run = st.button(
        "🚀 Compare Models",
        type="primary",
        disabled=running,
    )
if run:

    if not question.strip():
        st.warning("⚠ Please enter a question.")

    elif not selected_models:
        st.warning("⚠ Please select at least one model.")

    else:

        st.session_state["running"] = True
        results = {}

        with st.status("🤖 Querying AI Models...", expanded=True) as status:

            for model in selected_models:

                st.write(f"🔹 {model}")

                try:
                    results[model] = ask(question, model)

                except Exception as e:

                    results[model] = {
                        "error": str(e),
                        "latency": 0,
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "cost_usd": 0,
                    }

            status.update(
                label="✅ Comparison Complete",
                state="complete",
            )

        st.session_state["running"] = False

        st.markdown("---")

        st.subheader("📊 Results")

        n = len(selected_models)

        # Center the cards depending on how many models are selected
        if n == 1:
            layout = st.columns([2, 4, 2])
            cols = [layout[1]]

        elif n == 2:
            layout = st.columns([1, 3, 3, 1])
            cols = [layout[1], layout[2]]

        elif n == 3:
            layout = st.columns([0.5, 3, 3, 3, 0.5])
            cols = [layout[1], layout[2], layout[3]]

        else:
            cols = st.columns(n)

        for i, (col, model) in enumerate(zip(cols, selected_models)):

            result = results[model]
            color = CARD_COLORS[i % len(CARD_COLORS)]

            if "error" in result:

                body = f"""
                <div class="card-error">
                    <div class="icon">⚠️</div>
                    <b>Request Failed</b>
                    <br><br>
                    {html.escape(result["error"])}
                </div>
                """

                metrics = ""

            else:

                answer = html.escape(
                    result["answer"]
                ).replace("\n", "<br>")

                body = f"""
                <div class="card-body">
                    {answer}
                </div>
                """

                metrics = f"""
                <div class="card-metrics">

                    <div class="metric-row">
                        <span class="metric-label">⚡ Latency</span>
                        <span class="metric-value">
                            {result["latency"]:.2f}s
                        </span>
                    </div>

                    <div class="metric-row">
                        <span class="metric-label">💲 Cost</span>
                        <span class="metric-value">
                            ${result["cost_usd"]:.4f}
                        </span>
                    </div>

                    <div class="metric-row">
                        <span class="metric-label">📥 Input Tokens</span>
                        <span class="metric-value">
                            {result["input_tokens"]}
                        </span>
                    </div>

                    <div class="metric-row">
                        <span class="metric-label">📤 Output Tokens</span>
                        <span class="metric-value">
                            {result["output_tokens"]}
                        </span>
                    </div>

                </div>
                """

            card = f"""
            <div class="card">

                <div
                    class="card-header"
                    style="background:{color};"
                >
                    🤖 {html.escape(model)}
                </div>

                {body}

                {metrics}

            </div>
            """

            with col:
                st.markdown(card, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        st.markdown(
            """
            <div class="footer">
            💡 Cost estimates are based on published OpenRouter pricing.
            Actual charges may vary depending on your subscription plan.
            </div>
            """,
            unsafe_allow_html=True,
        )