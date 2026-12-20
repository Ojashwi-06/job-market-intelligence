import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard.database import (
    get_pipeline_monitoring,
    get_market_overview,
)

from dashboard.components.charts import (
    PALETTE,
    style_chart,
)


def render():

    st.header("Pipeline Health")

    st.caption(
        "Ingestion performance, data quality, "
        "batch processing and pipeline reliability."
    )

    batches = get_pipeline_monitoring().copy()
    overview = get_market_overview()

    if batches.empty:
        st.warning("No processed batches available.")
        return

    # ----------------------------------
    # Prepare monitoring data
    # ----------------------------------

    numeric_columns = [
        "raw_count",
        "accepted_count",
        "rejected_count",
        "duplicates_removed",
        "processed_count",
        "acceptance_rate",
        "duplicate_rate",
        "cumulative_processed",
    ]

    for column in numeric_columns:

        batches[column] = pd.to_numeric(
            batches[column],
            errors="coerce",
        )

    for column in ["ingested_at", "loaded_at"]:

        batches[column] = pd.to_datetime(
            batches[column],
            errors="coerce",
            utc=True,
        )

    batches = (
        batches.sort_values("ingested_at")
        .reset_index(drop=True)
    )

    batches["batch_label"] = [
        f"Batch {i + 1}"
        for i in range(len(batches))
    ]

    batches["ingested_ist"] = (
        batches["ingested_at"]
        .dt.tz_convert("Asia/Kolkata")
    )

    batches["loaded_ist"] = (
        batches["loaded_at"]
        .dt.tz_convert("Asia/Kolkata")
    )

    latest = batches.iloc[-1]

    total_raw = int(batches["raw_count"].sum())

    total_accepted = int(
        batches["accepted_count"].sum()
    )

    total_rejected = int(
        batches["rejected_count"].sum()
    )

    total_duplicates = int(
        batches["duplicates_removed"].sum()
    )

    total_processed = int(
        batches["processed_count"].sum()
    )

    acceptance_rate = (
        total_accepted / total_raw * 100
        if total_raw > 0
        else 0
    )

    unique_jobs = (
        int(overview.iloc[0]["total_jobs"])
        if not overview.empty
        else 0
    )

    # ----------------------------------
    # KPI metrics
    # ----------------------------------

    columns = st.columns(5)

    columns[0].metric(
        "Loaded Batches",
        len(batches),
        border=True,
    )

    columns[1].metric(
        "Raw Records",
        f"{total_raw:,}",
        border=True,
    )

    columns[2].metric(
        "Unique Jobs",
        f"{unique_jobs:,}",
        border=True,
    )

    columns[3].metric(
        "Acceptance Rate",
        f"{acceptance_rate:.1f}%",
        border=True,
    )

    columns[4].metric(
        "Latest Quality",
        str(latest["quality_status"]),
        border=True,
    )

    # ----------------------------------
    # Latest batch summary
    # ----------------------------------

    st.divider()
    st.subheader("Latest Loaded Batch")

    with st.container(border=True):

        st.caption(str(latest["batch_id"]))

        columns = st.columns(4)

        columns[0].metric(
            "Raw Records",
            int(latest["raw_count"]),
        )

        columns[1].metric(
            "Rejected",
            int(latest["rejected_count"]),
        )

        columns[2].metric(
            "Duplicates Removed",
            int(latest["duplicates_removed"]),
        )

        columns[3].metric(
            "Processed",
            int(latest["processed_count"]),
        )

        loaded_at = latest["loaded_ist"]

        if pd.notna(loaded_at):

            st.caption(
                "Last database load: "
                + loaded_at.strftime(
                    "%d %b %Y, %I:%M %p IST"
                )
            )

        quality = latest["quality_status"]

        if quality == "PASS":

            st.success(
                "Latest loaded batch passed "
                "the data quality checks."
            )

        elif quality == "PASS_WITH_WARNINGS":

            st.warning(
                "Latest loaded batch passed "
                "with quality warnings."
            )

        else:

            st.error(
                f"Latest recorded quality status: {quality}"
            )

    # ----------------------------------
    # Batch processing history
    # ----------------------------------

    st.divider()
    st.subheader("Batch Processing History")

    fig = go.Figure()

    processing_categories = [
        (
            "processed_count",
            "Processed records",
            PALETTE[2],
        ),
        (
            "duplicates_removed",
            "Duplicates removed",
            PALETTE[1],
        ),
        (
            "rejected_count",
            "Rejected records",
            "#D68E8E",
        ),
    ]

    for column, label, color in processing_categories:

        fig.add_trace(
            go.Bar(
                x=batches["batch_label"],
                y=batches[column],
                name=label,
                marker_color=color,
                customdata=batches["batch_id"],
                hovertemplate=(
                    "%{x}<br>"
                    + label
                    + ": %{y}<br>"
                    "%{customdata}"
                    "<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        title="Record Reconciliation by Batch",
        barmode="stack",
        xaxis_title=None,
        yaxis_title="Records",
        bargap=0.35,
        legend_title_text="",
    )

    fig.update_xaxes(showgrid=False)

    st.plotly_chart(
        style_chart(fig, height=420),
        use_container_width=True,
        theme=None,
    )

    st.caption(
        "Raw records = processed records + "
        "duplicates removed + rejected records."
    )

    # ----------------------------------
    # Quality and cumulative processing
    # ----------------------------------

    st.divider()
    st.subheader("Pipeline Performance Trends")

    left, right = st.columns(2)

    with left:

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=batches["batch_label"],
                y=batches["acceptance_rate"],
                name="Acceptance rate",
                mode="lines+markers",
                line=dict(
                    color=PALETTE[2],
                    width=2.5,
                ),
                marker=dict(size=8),
                hovertemplate=(
                    "%{x}<br>"
                    "Acceptance: %{y:.1f}%"
                    "<extra></extra>"
                ),
            )
        )

        fig.add_trace(
            go.Scatter(
                x=batches["batch_label"],
                y=batches["duplicate_rate"],
                name="Duplicate rate",
                mode="lines+markers",
                line=dict(
                    color=PALETTE[1],
                    width=2.5,
                ),
                marker=dict(size=8),
                hovertemplate=(
                    "%{x}<br>"
                    "Duplicate rate: %{y:.1f}%"
                    "<extra></extra>"
                ),
            )
        )

        fig.add_hline(
            y=95,
            line_dash="dash",
            line_color="#A8A9B4",
            annotation_text="95% acceptance threshold",
            annotation_position="bottom right",
        )

        fig.update_layout(
            title="Data Quality Trends",
            yaxis_title="Rate",
            xaxis_title=None,
        )

        fig.update_yaxes(
            range=[-3, 105],
            ticksuffix="%",
        )

        st.plotly_chart(
            style_chart(fig, height=400),
            use_container_width=True,
            theme=None,
        )

    with right:

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=batches["batch_label"],
                y=batches["cumulative_processed"],
                mode="lines+markers",
                fill="tozeroy",
                line=dict(
                    color=PALETTE[0],
                    width=2.5,
                ),
                fillcolor="rgba(113,150,186,0.18)",
                marker=dict(size=8),
                hovertemplate=(
                    "%{x}<br>"
                    "Cumulative records: %{y}"
                    "<extra></extra>"
                ),
            )
        )

        fig.update_layout(
            title="Cumulative Records Processed",
            xaxis_title=None,
            yaxis_title="Processed records",
            showlegend=False,
        )

        fig.update_yaxes(rangemode="tozero")

        st.plotly_chart(
            style_chart(fig, height=400),
            use_container_width=True,
            theme=None,
        )

    st.caption(
        "Cumulative processed records include jobs "
        "that may appear in multiple batches. "
        "This is not the same as unique database jobs."
    )

    # ----------------------------------
    # Record reconciliation
    # ----------------------------------

    st.divider()
    st.subheader("Data Quality and Reconciliation")

    left, right = st.columns([3, 2])

    with left:

        fig = go.Figure(
            go.Waterfall(
                orientation="v",
                measure=[
                    "absolute",
                    "relative",
                    "relative",
                    "total",
                ],
                x=[
                    "Raw records",
                    "Rejected",
                    "Duplicates",
                    "Processed",
                ],
                y=[
                    total_raw,
                    -total_rejected,
                    -total_duplicates,
                    0,
                ],
                text=[
                    f"{total_raw:,}",
                    f"-{total_rejected:,}",
                    f"-{total_duplicates:,}",
                    f"{total_processed:,}",
                ],
                textposition="outside",
                connector=dict(
                    line=dict(
                        color="#A8A9B4",
                        dash="dot",
                    )
                ),
                increasing=dict(
                    marker=dict(color=PALETTE[0])
                ),
                decreasing=dict(
                    marker=dict(color=PALETTE[1])
                ),
                totals=dict(
                    marker=dict(color=PALETTE[2])
                ),
            )
        )

        fig.update_layout(
            title="Overall Record Reconciliation",
            yaxis_title="Records",
            showlegend=False,
        )

        fig.update_yaxes(
            range=[
                0,
                max(total_raw * 1.18, 1),
            ]
        )

        st.plotly_chart(
            style_chart(fig, height=400),
            use_container_width=True,
            theme=None,
        )

    with right:

        st.markdown("**Integrity checks**")

        checks = {
            "Raw record reconciliation": (
                total_raw
                == total_accepted + total_rejected
            ),

            "Transformation reconciliation": (
                total_accepted
                == total_processed + total_duplicates
            ),

            "Batch-level reconciliation": (
                (
                    batches["raw_count"]
                    == batches["processed_count"]
                    + batches["duplicates_removed"]
                    + batches["rejected_count"]
                ).all()
            ),

            "Unique job count consistency": (
                unique_jobs <= total_processed
            ),

            "Recorded batch quality": (
                batches["quality_status"].isin(
                    ["PASS", "PASS_WITH_WARNINGS"]
                ).all()
            ),
        }

        for label, passed in checks.items():

            if passed:

                st.success(f"PASS — {label}")

            else:

                st.error(f"FAIL — {label}")

    # ----------------------------------
    # Batch execution history
    # ----------------------------------

    st.divider()
    st.subheader("Batch Execution History")

    history = batches.iloc[::-1][
        [
            "batch_id",
            "ingested_ist",
            "loaded_ist",
            "raw_count",
            "accepted_count",
            "rejected_count",
            "duplicates_removed",
            "processed_count",
            "acceptance_rate",
            "duplicate_rate",
            "quality_status",
        ]
    ]

    st.dataframe(
        history,
        hide_index=True,
        use_container_width=True,
        column_config={
            "batch_id": "Batch ID",

            "ingested_ist":
                st.column_config.DatetimeColumn(
                    "Ingested (IST)",
                    format="DD MMM YYYY, HH:mm",
                    timezone="Asia/Kolkata",
                ),

            "loaded_ist":
                st.column_config.DatetimeColumn(
                    "Loaded (IST)",
                    format="DD MMM YYYY, HH:mm",
                    timezone="Asia/Kolkata",
                ),

            "raw_count": "Raw",

            "accepted_count": "Accepted",

            "rejected_count": "Rejected",

            "duplicates_removed": "Duplicates",

            "processed_count": "Processed",

            "acceptance_rate":
                st.column_config.NumberColumn(
                    "Acceptance",
                    format="%.1f%%",
                ),

            "duplicate_rate":
                st.column_config.NumberColumn(
                    "Duplicate Rate",
                    format="%.1f%%",
                ),

            "quality_status": "Quality Status",
        },
    )

    st.download_button(
        label="Download pipeline history",
        data=history.to_csv(index=False).encode("utf-8"),
        file_name="pipeline_history.csv",
        mime="text/csv",
    )

    # ----------------------------------
    # Orchestration information
    # ----------------------------------

    st.divider()
    st.subheader("Workflow Orchestration")

    with st.container(border=True):

        left, right = st.columns(2)

        with left:

            st.markdown("**Orchestrator:** Apache Airflow")

            st.markdown(
                "**DAG:** `job_market_intelligence`"
            )

            st.markdown(
                "**Configured schedule:** Daily, 9:30 AM IST"
            )

        with right:

            st.markdown("**Database:** PostgreSQL")

            st.markdown("**Workflow tasks:** 6")

            st.markdown(
                "**Execution environment:** Docker"
            )

        st.link_button(
            "Open Apache Airflow",
            "http://localhost:8080",
        )

    st.caption(
        "This dashboard monitors successfully registered "
        "database batches. Failed Airflow runs before "
        "database loading are not represented here. "
        "Use the Airflow interface for live task states, "
        "execution failures and retry logs."
    )